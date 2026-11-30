"""ALOHA 2 right arm + cube pick-and-place, built on mujoco_menagerie/aloha.

Action / state layout (7,): waist, shoulder, elbow, forearm_roll, wrist_angle,
wrist_rotate, gripper (0 = closed, 1 = open).  The left arm stays parked.
"""
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parent
LOCAL_SCENE = ROOT / "assets" / "aloha" / "scene.xml"
PARENT_SCENE = ROOT.parent / "mujoco_menagerie" / "aloha" / "scene.xml"
SCENE_XML = LOCAL_SCENE if LOCAL_SCENE.exists() else PARENT_SCENE

CONTROL_HZ = 25
JOINTS = ["waist", "shoulder", "elbow", "forearm_roll", "wrist_angle", "wrist_rotate"]
STATE_NAMES = JOINTS + ["gripper"]
GRIP_CLOSED, GRIP_OPEN = 0.002, 0.037  # finger slide, metres

CUBE_HALF = 0.0175
GOAL_XY = np.array([0.24, 0.0])
GOAL_RADIUS = 0.05
CUBE_X = (0.02, 0.13)
CUBE_Y = (-0.09, 0.11)

# Gripper targets are clamped to this box, which also keeps the fingers out of the table.
WORKSPACE_LO = np.array([-0.05, -0.18, 0.015])
WORKSPACE_HI = np.array([0.36, 0.20, 0.35])
MAX_JOINT_STEP = 2.5 / CONTROL_HZ  # rad per control step

# cameras saved with each demonstration: dataset key -> MuJoCo camera
OBS_CAMERAS = {"top": "top_work", "wrist": "wrist_cam_right"}
IMAGE_HW = (240, 320)


def look_at(pos, target):
    """xyaxes for a MuJoCo camera at `pos` looking at `target`."""
    fwd = np.asarray(target, float) - pos
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1])
    if np.linalg.norm(right) < 1e-6:
        right = np.array([1.0, 0, 0])
    right /= np.linalg.norm(right)
    return np.concatenate([right, np.cross(right, fwd)])


def build_model():
    spec = mujoco.MjSpec.from_file(str(SCENE_XML))
    world = spec.worldbody

    cube = world.add_body(name="cube", pos=[0.08, 0, CUBE_HALF])
    cube.add_freejoint(name="cube_joint")
    cube.add_geom(name="cube", type=mujoco.mjtGeom.mjGEOM_BOX, size=[CUBE_HALF] * 3,
                  rgba=[0.85, 0.15, 0.1, 1], mass=0.05, condim=4,
                  friction=[1.0, 0.01, 0.001])
    world.add_geom(name="goal", type=mujoco.mjtGeom.mjGEOM_CYLINDER,
                   size=[GOAL_RADIUS, 0.001, 0], pos=[*GOAL_XY, 0.001],
                   rgba=[0.1, 0.8, 0.25, 0.8], contype=0, conaffinity=0)

    # operator = view from where you sit; side = depth/height check; top_work = policy input
    for name, pos, target, fovy in [
        ("operator", [0.13, -0.74, 0.60], [0.13, 0.02, 0.09], 48),
        ("side", [-0.50, 0.00, 0.22], [0.15, 0.00, 0.07], 45),
        ("top_work", [0.13, -0.16, 0.65], [0.13, 0.01, 0.0], 50),
    ]:
        world.add_camera(name=name, pos=pos, xyaxes=look_at(pos, target), fovy=fovy)

    # Gravity compensation so the arm does not sag under its own weight.
    for body in spec.bodies:
        if body.name.startswith(("left/", "right/")):
            body.gravcomp = 1.0

    spec.visual.global_.offwidth = 1280
    spec.visual.global_.offheight = 960
    return spec.compile()


class PickPlaceEnv:
    def __init__(self):
        self.model = build_model()
        self.data = mujoco.MjData(self.model)
        self.ik_data = mujoco.MjData(self.model)
        m = self.model
        self.substeps = round(1 / CONTROL_HZ / m.opt.timestep)
        jids = [m.joint(f"right/{j}").id for j in JOINTS]
        self.qadr = np.array([m.jnt_qposadr[j] for j in jids])
        self.vadr = np.array([m.jnt_dofadr[j] for j in jids])
        self.jrange = m.jnt_range[jids].copy()
        self.act = np.array([m.actuator(f"right/{j}").id for j in JOINTS])
        self.grip_act = m.actuator("right/gripper").id
        self.finger_adr = m.jnt_qposadr[m.joint("right/left_finger").id]
        self.finger_vadr = m.jnt_dofadr[m.joint("right/left_finger").id]
        self.site = m.site("right/gripper").id
        self.cube_adr = m.jnt_qposadr[m.joint("cube_joint").id]
        self.cube_geom = m.geom("cube").id
        self.table_geom = m.geom("table").id
        self.finger_geoms = [self._geoms_of(f"right/{s}_finger_link") for s in ("left", "right")]
        self.arm_geoms = {g for g in range(m.ngeom)
                          if m.body(m.geom_bodyid[g]).name.startswith("right/")
                          and m.body(m.geom_bodyid[g]).name != "right/base_link"}
        self.rng = np.random.default_rng()
        self.reset()

    def _geoms_of(self, body):
        bid = self.model.body(body).id
        return {g for g in range(self.model.ngeom) if self.model.geom_bodyid[g] == bid}

    # ------------------------------------------------------------------ episode
    def reset(self, seed=None, cube_xy=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        m, d = self.model, self.data
        mujoco.mj_resetDataKeyframe(m, d, m.key("neutral_pose").id)
        if cube_xy is None:
            cube_xy = [self.rng.uniform(*CUBE_X), self.rng.uniform(*CUBE_Y)]
        d.qpos[self.cube_adr:self.cube_adr + 7] = [*cube_xy, CUBE_HALF, 1, 0, 0, 0]
        mujoco.mj_forward(m, d)
        # start with the gripper open, pointing down, above the middle of the table
        q = d.qpos[self.qadr].copy()
        for _ in range(200):
            q = self.ik([0.15, 0.0, 0.18], top_down_rotation(0), q, max_step=0.2)
        d.qpos[self.qadr] = q
        d.qpos[self.finger_adr:self.finger_adr + 2] = GRIP_OPEN
        d.ctrl[self.act] = q
        d.ctrl[self.grip_act] = GRIP_OPEN
        for _ in range(100):
            mujoco.mj_step(m, d)
        self.max_stage = 0
        self._settled = 0
        return self.state()

    def state(self):
        d = self.data
        grip = (d.qpos[self.finger_adr] - GRIP_CLOSED) / (GRIP_OPEN - GRIP_CLOSED)
        return np.append(d.qpos[self.qadr], grip).astype(np.float32)

    def velocity(self):
        d = self.data
        v = d.qvel[self.finger_vadr] / (GRIP_OPEN - GRIP_CLOSED)
        return np.append(d.qvel[self.vadr], v).astype(np.float32)

    def ctrl_action(self):
        """The command currently applied, in action layout."""
        grip = (self.data.ctrl[self.grip_act] - GRIP_CLOSED) / (GRIP_OPEN - GRIP_CLOSED)
        return np.append(self.data.ctrl[self.act], grip).astype(np.float32)

    def step(self, action):
        d = self.data
        d.ctrl[self.act] = np.clip(action[:6], self.jrange[:, 0], self.jrange[:, 1])
        d.ctrl[self.grip_act] = GRIP_CLOSED + np.clip(action[6], 0, 1) * (GRIP_OPEN - GRIP_CLOSED)
        for _ in range(self.substeps):
            mujoco.mj_step(self.model, d)
        info = self.contacts()
        info["stage"] = self._stage(info)
        info["success"] = info["stage"] == 4
        return info

    # ------------------------------------------------------------------ task
    def contacts(self):
        left = right = cube_table = arm_table = False
        for c in self.data.contact[:self.data.ncon]:
            pair = {int(c.geom1), int(c.geom2)}
            if self.cube_geom in pair:
                left |= bool(pair & self.finger_geoms[0])
                right |= bool(pair & self.finger_geoms[1])
                cube_table |= self.table_geom in pair
            elif self.table_geom in pair:
                arm_table |= bool(pair & self.arm_geoms)
        return {"touch": left or right, "grasp": left and right,
                "cube_table": cube_table, "arm_table": arm_table}

    def cube_pos(self):
        return self.data.qpos[self.cube_adr:self.cube_adr + 3].copy()

    def _stage(self, c):
        """1 touched, 2 lifted, 3 cube inside the target, 4 released and resting there."""
        pos = self.cube_pos()
        in_goal = np.linalg.norm(pos[:2] - GOAL_XY) < GOAL_RADIUS and pos[2] < CUBE_HALF + 0.01
        stage = 0
        if c["touch"]:
            stage = 1
        if c["grasp"] and not c["cube_table"]:
            stage = 2
        if self.max_stage >= 2 and in_goal:
            stage = 3
        resting = stage == 3 and not c["touch"] and c["cube_table"]
        self._settled = self._settled + 1 if resting else 0
        if self._settled >= CONTROL_HZ // 2:
            stage = 4
        self.max_stage = max(self.max_stage, stage)
        return stage

    # ------------------------------------------------------------------ kinematics
    def ee_pose(self, q=None):
        d = self.data
        if q is not None:
            d = self.ik_data
            d.qpos[:] = self.data.qpos
            d.qpos[self.qadr] = q
            mujoco.mj_kinematics(self.model, d)
        return d.site_xpos[self.site].copy(), d.site_xmat[self.site].reshape(3, 3).copy()

    def ik(self, pos, rot, q0, iters=6, max_step=MAX_JOINT_STEP, rot_weight=0.35, damping=0.04):
        """Damped least squares from q0 toward (pos, rot); joint change limited to max_step."""
        m, d = self.model, self.ik_data
        pos = np.clip(pos, WORKSPACE_LO, WORKSPACE_HI)
        d.qpos[:] = self.data.qpos
        q = np.array(q0, float)
        jp, jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        for _ in range(iters):
            d.qpos[self.qadr] = q
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            cur = d.site_xmat[self.site].reshape(3, 3)
            err = np.concatenate([pos - d.site_xpos[self.site],
                                  rot_weight * rotvec(rot @ cur.T)])
            mujoco.mj_jacSite(m, d, jp, jr, self.site)
            J = np.vstack([jp[:, self.vadr], rot_weight * jr[:, self.vadr]])
            dq = J.T @ np.linalg.solve(J @ J.T + damping**2 * np.eye(6), err)
            q = np.clip(q + dq, self.jrange[:, 0], self.jrange[:, 1])
        q = q0 + np.clip(q - q0, -max_step, max_step)
        return np.clip(q, self.jrange[:, 0], self.jrange[:, 1])


# ---------------------------------------------------------------------- rotations
def axis_angle(axis, angle):
    axis = np.asarray(axis, float)
    n = np.linalg.norm(axis)
    if n < 1e-9:
        return np.eye(3)
    x, y, z = axis / n
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(angle) * K + (1 - np.cos(angle)) * K @ K


def rotvec(R):
    quat, vel = np.zeros(4), np.zeros(3)
    mujoco.mju_mat2Quat(quat, np.asarray(R, float).reshape(9))
    mujoco.mju_quat2Vel(vel, quat, 1.0)
    return vel


def top_down_rotation(yaw, pitch_deg=80):
    """Gripper (site x axis) pointing down, rotated by `yaw` about the vertical.

    At yaw 0 the right arm's wrist is neutral, facing -x, fingers opening along y.
    """
    base = axis_angle([0, 0, 1], np.pi)             # face -x
    tilt = axis_angle([0, 1, 0], np.radians(pitch_deg))
    return axis_angle([0, 0, 1], yaw) @ base @ tilt
