#!/usr/bin/env bash
# ./pack.sh hp [user@host]     files the side-camera laptop needs (and send them there)
# ./pack.sh train [demo_dir]   demos + training/eval code          -> dist/train_<name>.tar
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
mkdir -p dist
case ${1:-} in
  hp)
    tar -czf dist/hp_camera.tar.gz --transform 's,^,hand_teleop/,' \
      tracker.py remote_hand.py setup.sh run.sh models/hand_landmarker.task
    ls -lh dist/hp_camera.tar.gz
    if [ -n "${2:-}" ]; then  # ./pack.sh hp user@host: copy and unpack there
      ssh -- "$2" 'tar -xzf - -C ~' < dist/hp_camera.tar.gz && echo "updated $2:~/hand_teleop"
    fi ;;
  train)
    DEMOS=$(realpath --relative-to=. "${2:-data/demos}")
    OUT=dist/train_$(basename "$DEMOS").tar
    tar -cf "$OUT" --exclude=rejected --exclude='*.tmp' \
      sim.py recorder.py to_lerobot.py evaluate.py train.sh run.sh setup.sh README.md assets "$DEMOS"
    ls -lh "$OUT" ;;
  *) sed -n '2,3p' "$(basename "$0")"; exit 1 ;;
esac
