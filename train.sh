#!/usr/bin/env bash
# Train on recorded demos:  ./train.sh [demo_dir] [act|diffusion] [steps] [extra lerobot args...]
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
DEMOS=${1:-data/demos}
POLICY=${2:-act}
STEPS=${3:-40000}
shift $(($# < 3 ? $# : 3))
PY=${LEROBOT_ENV:-$HOME/envs/lerobot}/bin
NAME=$(basename "$DEMOS")
DATASET=data/lerobot/$NAME
OUT=runs/${POLICY}_${NAME}_$(date +%m%d_%H%M%S)

"$PY/python" to_lerobot.py "$DEMOS" "$DATASET"

# Sized for a 4 GB GPU. 25 Hz control: a 50-step chunk is 2 s of motion.
case $POLICY in
  act) ARGS=(--policy.type=act --policy.chunk_size=50 --policy.n_action_steps=25) ;;
  diffusion) ARGS=(--policy.type=diffusion "--policy.down_dims=[128,256,512]"
                   --policy.horizon=32 --policy.n_action_steps=16 --policy.drop_n_last_frames=15
                   --policy.noise_scheduler_type=DDIM --policy.num_inference_steps=10) ;;
  *) echo "policy must be act or diffusion" >&2; exit 1 ;;
esac

HF_HUB_DISABLE_TELEMETRY=1 "$PY/lerobot-train" \
  --dataset.repo_id="local/$NAME" --dataset.root="$DATASET" \
  "${ARGS[@]}" --policy.device=cuda --policy.push_to_hub=false \
  --batch_size=8 --num_workers=4 --steps="$STEPS" --save_freq=10000 --log_freq=200 \
  --env_eval_freq=0 --output_dir="$OUT" "$@"

echo "Evaluate with:  ./run.sh eval $OUT/checkpoints/last/pretrained_model"
