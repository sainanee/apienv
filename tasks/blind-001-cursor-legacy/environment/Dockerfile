FROM python:3.12-slim

# tmux is for the terminus-2 bash agent (baseline/RL scaffold), which fails
# to self-install it at runtime on this slim image.
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates tmux \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1001 apiclient

WORKDIR /app
COPY app/ /app/
RUN python -OO -m compileall -b /app/server.py /app/datagen.py \
    && rm /app/server.py /app/datagen.py
