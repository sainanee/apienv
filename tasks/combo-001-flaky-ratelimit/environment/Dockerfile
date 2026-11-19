FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1001 apiclient

WORKDIR /app
COPY app/ /app/
ENV APIENV_FEATURES="flaky,ratelimit"
