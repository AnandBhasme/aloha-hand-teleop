"""Demonstration storage. Only simulator state is kept while you teleoperate; the
camera images are rendered afterwards by replaying those states, so recording
costs no frame rate.

episode_N.hdf5 (same layout as the ACT repo, with 7-D state/action):
    /observations/qpos, /observations/qvel   (T, 7)
    /observations/images/{top,wrist}         (T, 240, 320, 3) uint8
    /action                                  (T, 7)
    /sim_qpos                                (T, nq)  full state, for re-rendering
"""
from pathlib import Path

import h5py
import mujoco
import numpy as np

from sim import CONTROL_HZ, IMAGE_HW, OBS_CAMERAS


class Recorder:
    def __init__(self, env, directory, task="pick up the red cube and place it on the green target"):
        self.env, self.dir, self.task = env, Path(directory), task
        self.dir.mkdir(parents=True, exist_ok=True)
        self.renderer = None
        self.clear()

    def clear(self):
        self.rows = []

    def add(self, action):
        """Call BEFORE env.step(action): the observation the action was chosen from."""
        e = self.env
        self.rows.append((e.state(), e.velocity(), np.array(action, np.float32), e.data.qpos.copy()))

    def __len__(self):
        return len(self.rows)

    def count(self):
        return len(list(self.dir.glob("episode_*.hdf5")))

    def save(self, success, meta=None):
        if len(self.rows) < CONTROL_HZ:  # under a second: nothing useful
            self.clear()
            return None
        qpos, qvel, action, full = (np.stack(c) for c in zip(*self.rows))
        used = [int(p.stem.split("_")[1]) for p in self.dir.glob("episode_*.hdf5")]
        path = self.dir / f"episode_{max(used, default=-1) + 1}.hdf5"
        h, w = IMAGE_HW
        if self.renderer is None:
            self.renderer = mujoco.Renderer(self.env.model, h, w)
        data = mujoco.MjData(self.env.model)
        tmp = path.with_suffix(".tmp")
        with h5py.File(tmp, "w") as f:
            f.attrs.update(sim=True, success=bool(success), fps=CONTROL_HZ, task=self.task)
            f.attrs.update(meta or {})
            f.create_dataset("observations/qpos", data=qpos)
            f.create_dataset("observations/qvel", data=qvel)
            f.create_dataset("action", data=action)
            f.create_dataset("sim_qpos", data=full)
            images = {k: f.create_dataset(f"observations/images/{k}", (len(full), h, w, 3), "uint8",
                                          chunks=(1, h, w, 3), compression="lzf")
                      for k in OBS_CAMERAS}
            for t, q in enumerate(full):
                data.qpos[:] = q
                mujoco.mj_forward(self.env.model, data)
                for key, cam in OBS_CAMERAS.items():
                    self.renderer.update_scene(data, camera=cam)
                    images[key][t] = self.renderer.render()
        tmp.rename(path)
        self.clear()
        return path
