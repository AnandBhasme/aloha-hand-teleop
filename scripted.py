"""Scripted pick-and-place expert. Used to check the physics and the training
pipeline without a human; also a source of baseline data.

    python scripted.py --episodes 50 --out data/scripted
    python scripted.py --episodes 100 --no-save      # just report success rate
"""
import argparse
import os

os.environ.setdefault("MUJOCO_GL", "egl")

import numpy as np

from recorder import Recorder
from sim import CONTROL_HZ, CUBE_HALF, GOAL_XY, ROOT, PickPlaceEnv, top_down_rotation


def run_episode(env, seed, recorder=None):
    env.reset(seed=seed)
    rng = np.random.default_rng(seed + 12345)
    cube = env.cube_pos()
    above = np.array([cube[0], cube[1], 0.11])
    grasp = np.array([cube[0], cube[1], CUBE_HALF])
    over_goal = np.array([*GOAL_XY, 0.11])
    place = np.array([*GOAL_XY, CUBE_HALF + 0.006])
    # (target, gripper, seconds)
    plan = [(above, 1, 1.4), (grasp, 1, 1.0), (grasp, 0, 0.7), (above, 0, 0.7),
            (over_goal, 0, 1.2), (place, 0, 1.0), (place, 1, 0.5), (over_goal, 1, 0.8),
            (over_goal, 1, 1.0)]
    rot = top_down_rotation(0)
    q = env.ctrl_action()[:6].astype(float)
    prev, _ = env.ee_pose(q)
    prev_grip = 1.0
    info = None
    for target, grip, seconds in plan:
        n = int(seconds * CONTROL_HZ * rng.uniform(0.9, 1.1))
        for i in range(n):
            a = min(1.0, (i + 1) / (0.8 * n))
            s = a * a * (3 - 2 * a)
            q = env.ik(prev + s * (target - prev), rot, q)
            action = np.append(q, prev_grip + a * (grip - prev_grip)).astype(np.float32)
            if recorder is not None:
                recorder.add(action)
            info = env.step(action)
            if info["success"]:
                return True
        prev, prev_grip = target, grip
    return info["success"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--episodes", type=int, default=50)
    p.add_argument("--out", default=str(ROOT / "data" / "scripted"))
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--no-save", action="store_true")
    args = p.parse_args()

    env = PickPlaceEnv()
    recorder = None if args.no_save else Recorder(env, args.out)
    wins = saved = 0
    for i in range(args.episodes):
        ok = run_episode(env, args.seed + i, recorder)
        wins += ok
        if recorder is not None:
            if ok:
                saved += recorder.save(True, {"mode": "scripted"}) is not None
            else:
                recorder.clear()
        print(f"episode {i}: {'success' if ok else 'fail'} (stage {env.max_stage})", flush=True)
    print(f"success {wins}/{args.episodes}" + ("" if recorder is None else f", saved {saved} to {args.out}"))


if __name__ == "__main__":
    main()
