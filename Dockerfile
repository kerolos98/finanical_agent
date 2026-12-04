FROM ubuntu:24.04

USER root

RUN apt-get update \
    && apt-get install -y \
        python3 \
        python3-pip \
        python3-venv \
        curl \
        ca-certificates \
        ffmpeg \
        libgomp1 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ARG LLAMA_CPP_RELEASE=prism-b12232-f702476
RUN curl -fL "https://github.com/PrismML-Eng/llama.cpp/releases/download/${LLAMA_CPP_RELEASE}/llama-${LLAMA_CPP_RELEASE}-bin-ubuntu-x64.tar.gz" \
        -o /tmp/llama.tar.gz \
    && mkdir -p /opt/llama \
    && tar -xzf /tmp/llama.tar.gz -C /opt/llama --strip-components=1 \
    && rm /tmp/llama.tar.gz

ENV PATH="/opt/venv/bin:${PATH}"
RUN python3 -m venv /opt/venv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

ADD app /app

RUN chmod +x /app/start.sh
ENV LLAMA_API_URL="http://127.0.0.1:8080/v1/chat/completions"
ENV LLAMA_MODEL="ternary-bonsai-2-2b-pq2"

ENTRYPOINT []

EXPOSE 8501

CMD ["/bin/bash", "/app/start.sh"]