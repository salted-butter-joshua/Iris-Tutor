"""API 冒烟测试：mock LLM，无需 API key。"""
import os
import tempfile

os.environ.pop("DATABASE_URL", None)
os.environ.pop("TUTOR_DATABASE_URL", None)
os.environ["TUTOR_DB"] = os.path.join(tempfile.mkdtemp(), "api_smoke.db")

from fastapi.testclient import TestClient

from tutor.api.main import app
from tutor.api import deps
from tutor.plugins.grammar import GrammarPlugin
from tutor.plugins.registry import Registry

deps.reset_store()


class MockLLM:
    def complete(self, *, system, messages, schema=None):
        return {
            "items": [
                {
                    "stem": "She ___ to London last year.",
                    "options": ["go", "goes", "went", "gone"],
                    "answer": 2,
                    "explanation_zh": "过去式。",
                }
            ]
        }


def main():
    reg = Registry()
    reg.register(GrammarPlugin(MockLLM()))
    deps.set_registry(reg)

    c = TestClient(app)
    r = c.post("/api/auth/register", json={"handle": "api_tester", "password": "1234"})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    s = c.post("/api/practice/start", json={"n": 1}, headers=h)
    assert s.status_code == 200, s.text
    sid = s.json()["session_id"]
    assert s.json()["question"]["payload"]["stem"]

    a = c.post(f"/api/practice/{sid}/answer", json={"answer": 2, "latency_ms": 50}, headers=h)
    assert a.status_code == 200, a.text
    assert a.json()["done"] is True
    assert a.json()["result"]["is_correct"] is True

    st = c.get("/api/stats", headers=h)
    assert st.status_code == 200
    print("API smoke OK:", st.json())
    print("\n✅ API 全链路通过（mock LLM）")


if __name__ == "__main__":
    main()
