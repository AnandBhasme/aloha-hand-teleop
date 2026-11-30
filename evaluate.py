"""Closed-loop rollouts of a trained LeRobot policy in the sim (run in the lerobot env).

    python evaluate.py runs/<run>/checkpoints/last/pretrained_model --episodes 50 [--show]
"""
import argparse
import os

os.environ.setdefault("MUJOCO_GL", "egl")

import mujoco
import numpy as np
import torch
from lerobot.configs.policies import PreTrainedConfig
from lerobot.policies.factory import get_policy_class, make_pre_post_processors

from sim import CONTROL_HZ, IMAGE_HW, OBS_CAMERAS, PickPlaceEnv


def load(path, ensemble):
    cfg = PreTrainedConfig.from_pretrained(path)
    cfg.pretrained_path = path
    if ensemble is not None:
        if cfg.type != "act":
            raise SystemExit("--temporal-ensemble only applies to ACT")
        cfg.temporal_ensemble_coeff, cfg.n_action_steps = ensemble, 1
    policy = get_policy_class(cfg.type).from_pretrained(path, config=cfg)
    policy.to(cfg.device).eval()
    pre, post = make_pre_post_processors(cfg, pretrained_path=path)
    return policy, pre, post


def main():
    p = argparse.ArgumentParser()
    p.add_argument("checkpoint")
    p.add_argument("--episodes", type=int, default=50)
    p.add_argument("--seed", type=int, default=10_000, help="cube positions; keep fixed to compare")
    p.add_argument("--max-seconds", type=float, default=20)
    p.add_argument("--temporal-ensemble", type=float, nargs="?", const=0.01)
    p.add_argument("--show", action="store_true")
    args = p.parse_args()

    torch.manual_seed(0)
    policy, pre, post = load(args.checkpoint, args.temporal_ensemble)
    env = PickPlaceEnv()
    renderer = mujoco.Renderer(env.model, *IMAGE_HW)
    view = mujoco.Renderer(env.model, 480, 640) if args.show else None
    stages = []
    for ep in range(args.episodes):
        env.reset(seed=args.seed + ep)
        policy.reset()
        pre.reset()
        post.reset()
        for _ in range(int(args.max_seconds * CONTROL_HZ)):
            obs = {"observation.state": torch.from_numpy(env.state())}
            for key, cam in OBS_CAMERAS.items():
                renderer.update_scene(env.data, camera=cam)
                img = torch.from_numpy(renderer.render().copy())
                obs[f"observation.images.{key}"] = img.permute(2, 0, 1).float() / 255
            with torch.inference_mode():
                action = post(policy.select_action(pre(obs)))
            info = env.step(action.squeeze(0).float().cpu().numpy())
            if view is not None:
                import cv2
                view.update_scene(env.data, camera="operator")
                cv2.imshow("policy rollout", cv2.cvtColor(view.render(), cv2.COLOR_RGB2BGR))
                cv2.waitKey(1)
            if info["success"]:
                break
        stages.append(env.max_stage)
        print(f"episode {ep}: stage {env.max_stage}{'  SUCCESS' if env.max_stage == 4 else ''}", flush=True)

    s, n = np.array(stages), len(stages)
    k = int((s == 4).sum())
    z = 1.96  # Wilson 95% interval
    mid = (k / n + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(k / n * (1 - k / n) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    print(f"\ntouched {(s >= 1).mean():.0%}  lifted {(s >= 2).mean():.0%}  over target {(s >= 3).mean():.0%}")
    print(f"success {k}/{n} = {k / n:.0%}  (95% interval {max(mid - half, 0):.0%}-{min(mid + half, 1):.0%})")


if __name__ == "__main__":
    main()
