#!/bin/bash
set -euo pipefail

MODEL_NAME="Ternary-Bonsai-2-2B-PQ2_0"
MODEL_PATH="${MODEL_PATH:-/app/models/${MODEL_NAME}.gguf}"
MODEL_REPOSITORY="prism-ml/Ternary-Bonsai-2-2B-gguf"
MODEL_REVISION="a6032a5089ac27e96be3a80c7b42d1ad0bd89887"
MODEL_URL="https://huggingface.co/${MODEL_REPOSITORY}/resolve/${MODEL_REVISION}/${MODEL_NAME}.gguf"

# Download the model on first start instead of baking it into the image.
if [ ! -s "$MODEL_PATH" ]; then
  echo "Downloading ${MODEL_NAME}..."
  mkdir -p "$(dirname "$MODEL_PATH")"
  curl -fL --retry 3 --retry-delay 2 "$MODEL_URL" -o "${MODEL_PATH}.part"
  mv "${MODEL_PATH}.part" "$MODEL_PATH"
fi

echo "Starting PrismML llama.cpp..."
/opt/llama/llama-server \
  --model "$MODEL_PATH" \
  --alias "${LLAMA_MODEL:-ternary-bonsai-2-2b-pq2}" \
  --host 127.0.0.1 \
  --port 8080 \
  --ctx-size "${LLAMA_CTX_SIZE:-8192}" \
  --threads "${LLAMA_THREADS:-2}" \
  --threads-batch "${LLAMA_THREADS_BATCH:-2}" \
  --n-gpu-layers 0 \
  --jinja &
LLAMA_PID=$!
trap 'kill "$LLAMA_PID" 2>/dev/null || true; wait "$LLAMA_PID" 2>/dev/null || true' EXIT

echo "Waiting for llama.cpp model to load..."
until curl -fsS http://127.0.0.1:8080/health > /dev/null; do
  if ! kill -0 "$LLAMA_PID" 2>/dev/null; then
    wait "$LLAMA_PID"
    exit 1
  fi
  sleep 2
done

# Launch Streamlit on the standard HF port
echo "Launching Finance Fox..."
streamlit run app_ui.py --server.port 8501 --server.address 0.0.0.0
