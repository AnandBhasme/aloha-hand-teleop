"""Turns hand states into 7-D arm actions, relative to the pose at engage time (clutch).

mode "ee"     : hand motion moves the gripper in space (IK). Recommended for natural demos.
    hand left/right, up/down, forward/back -> gripper x, z, y
    hand twist (easy) or full hand rotation (full) -> gripper orientation
    thumb-index pinch -> gripper
mode "manual" : direct independent actuator control via hand articulations (zero spatial motion).
    Moving your hand in space does NOTHING.
    wrist yaw (angle hand left/right)   -> waist
    index finger (extend vs curl)       -> shoulder (extend = reach, curl = lift/retract)
    middle finger (extend vs curl)      -> elbow (extend = straighten, curl = bend elbow)
    ring finger (extend vs curl)        -> forearm_roll
    wrist pitch (tilt wrist up/down)    -> wrist_angle
    wrist roll (twist like a dial)      -> wrist_rotate
    thumb-index pinch                   -> gripper (pinch = close, open = open)
mode "joints" : legacy joint-per-motion using spatial deltas.
"""
import numpy as np

from sim import MAX_JOINT_STEP, WORKSPACE_HI, WORKSPACE_LO, axis_angle, rotvec, top_down_rotation

PINCH_CLOSED, PINCH_OPEN = 0.25, 0.90


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def pinch_to_grip(pinch):
    g = float(np.clip((pinch - PINCH_CLOSED) / (PINCH_OPEN - PINCH_CLOSED), 0, 1))
    return 0.0 if g < 0.15 else g


class Mapper:
    def __init__(self, env, mode="ee", orientation="easy", gain=1.3, frame="world"):
        self.env, self.mode, self.orientation, self.gain = env, mode, orientation, gain
        self.frame = frame  # "wrist" (aligned to wrist camera) or "world" (aligned to top/table)
        self.ref = None

    @property
    def engaged(self):
        return self.ref is not None

    def engage(self, hand):
        """Anchor the current hand pose to the current arm command, so nothing jumps."""
        action = self.env.ctrl_action()
        q = action[:6].astype(float)
        pos, rot = self.env.ee_pose(q)
        curls = hand.curls.copy() if (hasattr(hand, "curls") and hand.curls is not None) else np.zeros(4)
        pitch = getattr(hand, "pitch", 0.0)
        yaw = getattr(hand, "yaw", 0.0)

        # Capture wrist camera coordinate frame at engage time for perspective alignment:
        cam_id = self.env.model.camera("wrist_cam_right").id
        R_cam = self.env.data.cam_xmat[cam_id].reshape(3, 3)
        u_right, u_up, u_fwd = R_cam[0].copy(), R_cam[1].copy(), -R_cam[2].copy()
        cam_frame = np.column_stack([u_right, u_fwd, u_up])

        self.ref = {"pos": hand.pos.copy(), "rot": hand.rot.copy(), "roll": hand.roll,
                    "pitch": pitch, "yaw": yaw, "curls": curls,
                    "ee_pos": pos, "ee_rot": rot, "q": q,
                    "cam_frame": cam_frame}
        self.q = q
        self.grip = float(action[6])
        self.gripper_armed = False

    def release(self):
        self.ref = None

    def __call__(self, hand):
        r = self.ref

        # Do not move the gripper until the pinch roughly matches it, so engaging
        # while holding the cube does not drop it.
        want = pinch_to_grip(hand.pinch)
        self.gripper_armed |= abs(want - self.grip) < 0.35
        if self.gripper_armed:
            self.grip = want

        if self.mode == "manual":
            # Hand translation in space does NOTHING.
            # Independent actuators driven purely by finger curls & wrist articulations:
            curls = hand.curls if (hasattr(hand, "curls") and hand.curls is not None) else np.zeros(4)
            d_curls = curls - r["curls"]
            d_yaw = wrap(getattr(hand, "yaw", 0.0) - r["yaw"])
            d_pitch = wrap(getattr(hand, "pitch", 0.0) - r["pitch"])
            d_roll = wrap(hand.roll - r["roll"])

            offset = np.array([
                2.5 * d_yaw,             # waist: wrist yaw (angle hand left/right)
                -2.0 * d_curls[0],       # shoulder: index finger (extend = reach, curl = lift/pull back)
                -2.5 * d_curls[1],       # elbow: middle finger (extend = reach, curl = bend elbow)
                3.0 * d_curls[2],        # forearm_roll: ring finger (curl = roll forearm)
                -2.5 * d_pitch,          # wrist_angle: wrist pitch (tilt wrist up/down)
                -2.5 * d_roll,           # wrist_rotate: wrist roll (twist wrist like dial)
            ]) * self.gain

            lo, hi = self.env.jrange[:, 0], self.env.jrange[:, 1]
            target = np.clip(r["q"] + offset, lo, hi)
            self.q = self.q + np.clip(target - self.q, -MAX_JOINT_STEP, MAX_JOINT_STEP)

        elif self.mode == "joints":
            delta = hand.pos - r["pos"]
            if self.frame == "wrist":
                delta = r["cam_frame"] @ delta
            turn = rotvec(hand.rot @ r["rot"].T)
            offset = np.array([
                -4.0 * delta[1],                 # waist
                -3.5 * delta[0],                 # shoulder
                -4.0 * delta[2],                 # elbow
                turn[2],                         # forearm_roll
                -turn[0],                        # wrist_angle
                wrap(hand.roll - r["roll"]),     # wrist_rotate
            ]) * np.array([self.gain] * 3 + [1.0] * 3)
            lo, hi = self.env.jrange[:, 0], self.env.jrange[:, 1]
            target = np.clip(r["q"] + offset, lo, hi)
            self.q = self.q + np.clip(target - self.q, -MAX_JOINT_STEP, MAX_JOINT_STEP)
        else:
            delta = hand.pos - r["pos"]
            if self.frame == "wrist":
                delta = r["cam_frame"] @ delta
            pos = np.clip(r["ee_pos"] + self.gain * delta, WORKSPACE_LO, WORKSPACE_HI)
            if self.orientation == "easy":
                axis = r["cam_frame"][:, 1] if self.frame == "wrist" else [0, 0, 1]
                rot = axis_angle(axis, -wrap(hand.roll - r["roll"])) @ r["ee_rot"]
            else:
                rot_delta = hand.rot @ r["rot"].T
                if self.frame == "wrist":
                    M = r["cam_frame"]
                    rot_delta = M @ rot_delta @ M.T
                rot = rot_delta @ r["ee_rot"]
            self.q = self.env.ik(pos, rot, self.q)
        return np.append(self.q, self.grip).astype(np.float32)


def start_rotation():
    return top_down_rotation(0)
