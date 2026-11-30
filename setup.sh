#!/usr/bin/env bash
# Create the environments (needs `uv`).
#   ./setup.sh           teleop only (enough for the second laptop)
#   ./setup.sh train     also the LeRobot training environment (several GB, NVIDIA GPU)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

TELEOP=${TELEOP_ENV:-$HOME/envs/hand-teleop}
[ -x "$TELEOP/bin/python" ] || uv venv "$TELEOP" --python 3.12
VIRTUAL_ENV=$TELEOP uv pip install mujoco==4.0.1 mediapipe==1.2.3 numpy h5py opencv-python

mkdir -p models
[ -s models/hand_landmarker.task ] || curl -sSfLo models/hand_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task

if [ "${1:-}" = train ]; then
  TRAIN=${LEROBOT_ENV:-$HOME/envs/lerobot}
  [ -x "$TRAIN/bin/python" ] || uv venv "$TRAIN" --python 3.12
  VIRTUAL_ENV=$TRAIN uv pip install 'lerobot[training,dataset,diffusion]==0.7.0' mujoco==4.0.1 h5py
fi
echo "done"
