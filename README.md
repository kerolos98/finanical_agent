---
title: Finance Fox
emoji: 🦊
colorFrom: blue
colorTo: green
sdk: docker
app_port: 8501
pinned: false
---

# Financial Agent
Financial analyst using PrismML's Ternary Bonsai 2 2B GGUF model and MCP.

The Docker image runs the `PQ2_0` model (about 517 MB) through PrismML's
llama.cpp fork. On first start, `app/start.sh` downloads it from Hugging Face;
it is not included in the Docker image. The default configuration runs on CPU.
`MODEL_PATH` can point to a persistent model cache.

The model server listens on localhost port 8080, and the Streamlit app listens
on port 8501. AgentGrid orchestrates tool selection against the local
OpenAI-compatible llama.cpp endpoint. Set `LLAMA_API_BASE` or `LLAMA_MODEL` to
connect to a different endpoint or model alias.
CPU inference uses two llama.cpp threads by default. Adjust `LLAMA_THREADS` and
`LLAMA_THREADS_BATCH` for other CPU allocations. Replies are capped at 1,536
tokens by default; raise `LLAMA_MAX_TOKENS` if you prefer longer answers over
response speed.

Chat requests run in a background worker, so the text chat input remains
available while work is in progress. Submitted requests are queued and
processed one at a time to avoid overloading the CPU model. Voice input and
Whisper transcription have been removed.

Here is a demo link [kerolos98/financial-agent](https://huggingface.co/spaces/kerolos98/financial-agent). The app also supports Gemini integration.

An AI agent that follows MCP standards where the LLM got access to tools and resources , prompts and interacts with the server through a client to trigger them
