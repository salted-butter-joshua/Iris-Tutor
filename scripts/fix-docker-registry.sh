#!/usr/bin/env bash
# Remove broken registry mirrors (e.g. docker.mirrors.tuna.tsinghua.edu.cn, shut down)
# and optionally apply DOCKER_REGISTRY_MIRROR from .env.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

DAEMON_JSON="/etc/docker/daemon.json"

if [[ -f .env ]]; then
  # shellcheck disable=SC1091
  source .env
fi

CHANGED=0

if [[ -f "$DAEMON_JSON" ]]; then
  echo "==> checking $DAEMON_JSON ..."
  set +e
  out=$(sudo python3 - "$DAEMON_JSON" "${DOCKER_REGISTRY_MIRROR:-}" <<'PY'
import json, sys

path = sys.argv[1]
want_mirror = (sys.argv[2] if len(sys.argv) > 2 else "").strip()
dead = (
    "docker.mirrors.tuna.tsinghua.edu.cn",
    "mirrors.tuna.tsinghua.edu.cn",
)

with open(path, encoding="utf-8") as f:
    data = json.load(f)

before = list(data.get("registry-mirrors") or [])
mirrors = [m for m in before if not any(d in m for d in dead)]

if want_mirror and want_mirror not in mirrors:
    mirrors.insert(0, want_mirror)

if mirrors:
    data["registry-mirrors"] = mirrors
else:
    data.pop("registry-mirrors", None)

after = list(data.get("registry-mirrors") or [])
if after != before:
  import shutil, os
  bak = path + ".bak"
  if not os.path.exists(bak):
    shutil.copy2(path, bak)
  with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
    f.write("\n")
  print("CHANGED")
  print("before:", before or "(none)")
  print("after: ", after or "(direct docker.io)")
else:
  print("OK")
  print("mirrors:", after or "(direct docker.io)")
PY
)
  code=$?
  set -e
  echo "$out"
  if [[ "$code" -ne 0 ]]; then
    echo "WARN: could not update $DAEMON_JSON" >&2
  elif echo "$out" | grep -q "^CHANGED"; then
    CHANGED=1
  fi
else
  echo "no $DAEMON_JSON (using default docker.io)"
fi

if [[ "$CHANGED" -eq 1 ]]; then
  echo "==> restarting docker..."
  sudo systemctl restart docker
  sleep 3
  docker info 2>/dev/null | grep -A3 "Registry Mirrors" || true
fi

echo "==> probe pull python:3.11-slim..."
if docker pull python:3.11-slim >/dev/null 2>&1; then
  echo "docker pull OK"
else
  echo "ERROR: still cannot pull python:3.11-slim." >&2
  echo "  Edit /etc/docker/daemon.json: remove registry-mirrors or use a working mirror." >&2
  echo "  Optional .env: DOCKER_REGISTRY_MIRROR=https://your-mirror" >&2
  echo "  Then: sudo systemctl restart docker && bash scripts/fix-docker-registry.sh" >&2
  exit 1
fi
