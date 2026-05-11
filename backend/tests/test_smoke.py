from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_root():
    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["status"] == "running"

def test_seed_and_reliability():
    res = client.post("/api/integrations/sync/mock?reset=true")
    assert res.status_code == 200
    rel = client.get("/api/ai/reliability?user_email=admin@demo.com")
    assert rel.status_code == 200
    data = rel.json()
    assert data["robust_ai_controls"]["requires_evidence"] is True

def test_standup():
    client.post("/api/integrations/sync/mock?reset=true")
    res = client.post("/api/ai/generate-standup?user_email=vishal@demo.com")
    assert res.status_code == 200
    assert "standup_honesty_score" in res.json()
