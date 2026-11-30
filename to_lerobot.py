"""Convert episode_*.hdf5 demonstrations into a LeRobot dataset (run in the lerobot env).

    python to_lerobot.py data/demos data/lerobot/demos
"""
import argparse
import shutil
from pathlib import Path

import h5py
from lerobot.datasets.lerobot_dataset import LeRobotDataset

from sim import CONTROL_HZ, IMAGE_HW, OBS_CAMERAS, STATE_NAMES


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src")
    p.add_argument("dst")
    p.add_argument("--include-failures", action="store_true")
    args = p.parse_args()

    files = sorted(Path(args.src).glob("episode_*.hdf5"), key=lambda f: int(f.stem.split("_")[1]))
    if not files:
        raise SystemExit(f"no episodes in {args.src}")
    dst = Path(args.dst)
    if dst.exists():
        if not (dst / "meta" / "info.json").exists():
            raise SystemExit(f"{dst} exists and is not a LeRobot dataset; not touching it")
        shutil.rmtree(dst)  # derived data, rebuilt from the hdf5 files

    vector = {"dtype": "float32", "shape": (len(STATE_NAMES),), "names": STATE_NAMES}
    features = {"observation.state": vector, "action": vector}
    for cam in OBS_CAMERAS:
        features[f"observation.images.{cam}"] = {
            "dtype": "image", "shape": (*IMAGE_HW, 3), "names": ["height", "width", "channels"]}
    ds = LeRobotDataset.create(repo_id=f"local/{dst.name}", root=dst, fps=CONTROL_HZ,
                               features=features, use_videos=False, image_writer_threads=4)
    used = 0
    for path in files:
        with h5py.File(path) as f:
            if not f.attrs["success"] and not args.include_failures:
                print("skip (not successful):", path.name)
                continue
            qpos, action = f["observations/qpos"][()], f["action"][()]
            images = {c: f[f"observations/images/{c}"][()] for c in OBS_CAMERAS}
            task = str(f.attrs["task"])
        for t in range(len(action)):
            frame = {"observation.state": qpos[t], "action": action[t], "task": task}
            frame.update({f"observation.images.{c}": images[c][t] for c in OBS_CAMERAS})
            ds.add_frame(frame)
        ds.save_episode()
        used += 1
    ds.finalize()
    print(f"wrote {used} episodes to {dst}")


if __name__ == "__main__":
    main()
