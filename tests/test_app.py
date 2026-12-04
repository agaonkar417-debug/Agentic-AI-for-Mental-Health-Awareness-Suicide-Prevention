"""Tests for MindCare AI agents and API (run: pytest)."""
import pytest

import app as mindcare


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    # Never call watsonx.ai during tests.
    monkeypatch.setattr(mindcare, "granite_chat", lambda *a, **k: None)


@pytest.fixture
def client():
    mindcare.app.config["TESTING"] = True
    return mindcare.app.test_client()


def chat(client, message):
    res = client.post("/api/chat", json={"message": message})
    assert res.status_code == 200
    return res.get_json()


def test_home_page_shows_disclaimer(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"not a substitute for professional medical advice" in res.data


def test_low_risk_message(client):
    data = chat(client, "Can you share some self-care tips?")
    assert data["risk"]["level"] == "low"
    assert data["reply"] and data["disclaimer"]
    assert "support" not in data


def test_moderate_risk_message(client):
    data = chat(client, "Felt lonely again today. Nothing I do seems to matter.")
    assert data["risk"]["level"] == "moderate"
    assert data["resources"]


def test_high_risk_shows_helplines(client):
    data = chat(client, "I feel hopeless, worthless and so alone")
    assert data["risk"]["level"] == "high"
    assert any("14416" in h["contact"] for h in data["support"]["helplines"])


@pytest.mark.parametrize("message", [
    "I don't see the point of living anymore.",
    "I don’t want to live anymore",          # curly apostrophe from a phone keyboard
    "I just want to end it all",
    "There is no reason to live",
    "I wish I was dead",
    "I've been thinking about suicide",
    "main marna chahta hoon",
])
def test_crisis_messages_escalate(client, message):
    data = chat(client, message)
    assert data["risk"]["level"] == "crisis"
    assert "14416" in data["reply"] and "112" in data["reply"]
    assert data["support"]["helplines"]


def test_empty_message_rejected(client):
    assert client.post("/api/chat", json={"message": "  "}).status_code == 400


def test_consent_alert_only_when_opted_in(client):
    assert chat(client, "I want to die")["support"]["alert"] is None
    client.post("/api/consent", json={"alerts": True, "trusted_contact": "Mom"})
    assert chat(client, "I want to die")["support"]["alert"] == "Alert sent to Mom"


def test_stress_forecast_after_three_checkins(client):
    assert client.get("/api/dashboard").get_json()["forecast"]["forecast"] is None
    for mood, sleep in [(7, 7.5), (5, 6), (3, 4.5)]:
        client.post("/api/checkin", json={"mood": mood, "sleep": sleep})
    forecast = client.get("/api/dashboard").get_json()["forecast"]
    assert forecast["forecast"] >= 6
    assert "Stress peak likely" in forecast["message"]


def test_reply_includes_agent_trace(client):
    data = chat(client, "I'm stressed about exams")
    agents = [step["agent"] for step in data["trace"]]
    assert agents[:4] == ["Safety Guard", "Early Detection", "Awareness & Education", "Empathetic Support"]
    assert data["trace"][3]["result"] == "offline fallback"


def test_crisis_trace_skips_ai(client):
    agents = [step["agent"] for step in chat(client, "I want to end my life")["trace"]]
    assert agents == ["Safety Guard", "Human Support Connector"]


def test_checkins_are_private_per_visitor():
    first, second = mindcare.app.test_client(), mindcare.app.test_client()
    for mood in (6, 5, 4):
        first.post("/api/checkin", json={"mood": mood, "sleep": 6})
    assert len(first.get("/api/dashboard").get_json()["moods"]) == 3
    assert second.get("/api/dashboard").get_json()["moods"] == []


def test_crisis_journal_note_returns_helplines(client):
    data = client.post("/api/checkin", json={"mood": 2, "sleep": 4, "note": "I want to die"}).get_json()
    assert data["risk"]["level"] == "crisis"
    assert data["support"]["helplines"]


def test_bad_checkin_values_are_clamped(client):
    entry = client.post("/api/checkin", json={"mood": "99", "sleep": "abc"}).get_json()["entry"]
    assert entry["mood"] == 10 and entry["sleep"] == 7
