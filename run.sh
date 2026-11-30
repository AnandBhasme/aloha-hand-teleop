#!/usr/bin/env bash
# ./run.sh teleop [options]       drive the arm and record demos
# ./run.sh calibrate [options]    calibrate two-camera angle & cross-talk
# ./run.sh remote --host IP       (second laptop) stream hand tracking
# ./run.sh scripted [options]     scripted expert
# ./run.sh eval CHECKPOINT        evaluate a trained policy
# ./run.sh review FOLDER          list / play / reject recorded demos
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
TELEOP=${TELEOP_ENV:-$HOME/envs/hand-teleop}/bin/python
TRAIN=${LEROBOT_ENV:-$HOME/envs/lerobot}/bin/python
cmd=${1:-teleop}
[ $# -gt 0 ] && shift
case $cmd in
  teleop) exec "$TELEOP" teleop.py "$@" ;;
  calibrate) exec "$TELEOP" calibrate.py "$@" ;;
  remote) exec "$TELEOP" remote_hand.py "$@" ;;
  scripted) exec "$TELEOP" scripted.py "$@" ;;
  review) exec "$TELEOP" review.py "$@" ;;
  eval) exec "$TRAIN" evaluate.py "$@" ;;
  *) sed -n '2,6p' "$(basename "$0")"; exit 1 ;;
esac
