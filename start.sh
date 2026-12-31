#!/usr/bin/env bash
reflex run --env prod --backend-only --backend-host 127.0.0.1 --backend-port 8000 &
BACK=$!
for _ in $(seq 1 180); do
    curl -fsS http://127.0.0.1:8000/ping >/dev/null 2>&1 && break
    kill -0 "$BACK" 2>/dev/null || { echo "backend exited during boot"; exit 1; }
    sleep 1
done
curl -fsS http://127.0.0.1:8000/ping >/dev/null || { echo "backend not ready"; exit 1; }
caddy run --config /app/Caddyfile --adapter caddyfile &
wait -n
exit 1
