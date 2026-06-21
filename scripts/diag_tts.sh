#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "=== API TTS config ==="
docker compose exec -T api python -c "
from tutor.api.deps import get_tts
t = get_tts()
print('enabled:', t.enabled())
print('voice:', t.voice)
print('providers:', [p.name for p in t.providers])
print('storage:', type(t.storage).__name__ if t.storage else None)
if t.storage:
    print('public_url:', getattr(t.storage, 'public_url', None))
"

echo "=== API -> Kokoro ==="
docker compose exec -T api python -c "
import httpx
from tutor import config
print('KOKORO_URL:', config.KOKORO_URL)
print('TTS_VOICE:', config.TTS_VOICE)
for voice in ('af_heart', config.TTS_VOICE):
    try:
        r = httpx.post(config.KOKORO_URL, json={'text':'Hello from api','voice':voice,'speed':1.0}, timeout=180.0)
        print(voice, '->', r.status_code, 'bytes', len(r.content))
        if r.status_code != 200:
            print('  body:', r.text[:300])
    except Exception as e:
        print(voice, '-> FAIL', e)
"

echo "=== Full synthesize ==="
docker compose exec -T api python -c "
from tutor.api.deps import get_tts
t = get_tts()
ref = t.synthesize('This is a listening comprehension test.')
print('result:', ref)
"

echo "=== Kokoro logs ==="
docker compose logs kokoro --tail 20
