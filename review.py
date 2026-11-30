"""Check recorded demos before sending them for training.

    python review.py data/demos              # table of all episodes
    python review.py data/demos --play 3     # watch episode 3 (q quits)
    python review.py data/demos --reject 3   # move it to data/demos/rejected/
"""
import argparse
from pathlib import Path

import cv2
import h5py
import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--play", type=int)
    p.add_argument("--reject", type=int, nargs="+")
    args = p.parse_args()
    folder = Path(args.folder)

    if args.reject:
        (folder / "rejected").mkdir(exist_ok=True)
        for i in args.reject:
            src = folder / f"episode_{i}.hdf5"
            dst = folder / "rejected" / src.name
            n = 1
            while dst.exists():
                dst, n = folder / "rejected" / f"episode_{i}_{n}.hdf5", n + 1
            src.rename(dst)
            print("moved", src, "->", dst)
        return
    if args.play is not None:
        with h5py.File(folder / f"episode_{args.play}.hdf5") as f:
            views = [f[f"observations/images/{c}"][()] for c in ("top", "wrist")]
            fps = f.attrs["fps"]
        for frames in zip(*views):
            img = cv2.cvtColor(np.hstack(frames), cv2.COLOR_RGB2BGR)
            cv2.imshow("review", cv2.resize(img, None, fx=2, fy=2))
            if cv2.waitKey(int(1000 / fps)) & 0xFF == ord("q"):
                break
        return

    files = sorted(folder.glob("episode_*.hdf5"), key=lambda f: int(f.stem.split("_")[1]))
    seconds = []
    for path in files:
        with h5py.File(path) as f:
            n, fps = len(f["action"]), f.attrs["fps"]
            step = np.abs(np.diff(f["action"][:, :6], axis=0)).max() if n > 1 else 0
            seconds.append(n / fps)
            print(f"{path.name:18s} {n / fps:5.1f}s  {'success' if f.attrs['success'] else 'FAILED '}  "
                  f"max joint step {step:.3f} rad  {f.attrs.get('mode', '')} / {f.attrs.get('depth', '')}")
    if seconds:
        print(f"\n{len(seconds)} episodes, median {np.median(seconds):.1f}s, longest {max(seconds):.1f}s")
    else:
        print("no episodes")


if __name__ == "__main__":
    main()
