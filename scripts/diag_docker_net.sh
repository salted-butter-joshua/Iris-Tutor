#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "=== HOST network ==="
for url in https://huggingface.co https://hf-mirror.com https://pypi.org; do
  code=$(curl -s --connect-timeout 8 -o /dev/null -w '%{http_code}' "$url" || echo fail)
  echo "host $url -> $code"
done

echo
echo "=== KOKORO container network ==="
docker compose exec -T kokoro python -c '
import socket, ssl, urllib.request
for host in ("huggingface.co", "hf-mirror.com", "pypi.org"):
    try:
        print("dns", host, "->", socket.getaddrinfo(host, 443)[0][4])
    except Exception as e:
        print("dns", host, "FAIL", e)
ctx = ssl.create_default_context()
for url in ("https://huggingface.co", "https://hf-mirror.com", "https://pypi.org"):
    try:
        r = urllib.request.urlopen(url, timeout=8, context=ctx)
        print("http", url, "->", r.status)
    except Exception as e:
        print("http", url, "FAIL", type(e).__name__, str(e)[:150])
'

echo
echo "=== Container env (proxy) ==="
docker compose exec -T kokoro env | grep -iE '^(HTTP|HTTPS|NO)_PROXY|^HF_' || echo "(no proxy/HF env)"

echo
echo "=== Docker network inspect ==="
docker network ls
NET=$(docker compose ps -q kokoro | xargs docker inspect -f '{{range $k,$v := .NetworkSettings.Networks}}{{$k}}{{end}}' 2>/dev/null | head -1)
echo "kokoro network: $NET"
if [[ -n "$NET" ]]; then
  docker network inspect "$NET" --format '{{json .IPAM.Config}}' 2>/dev/null || true
fi
