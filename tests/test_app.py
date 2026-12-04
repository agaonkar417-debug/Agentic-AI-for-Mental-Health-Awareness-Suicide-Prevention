"""Tests for MindCare AI agents and API (run: pytest)."""
import pytest

import app as mindcare


@pytest.fixture(autouse=True)
def offline_and_clean(monkeypatch):
    # Never call watsonx.ai during tests; reset in-memory state.
    monkeypatch.setattr(mindcare, "granite_chat", lambda *a, **k: None)
    mindcare.MOOD_LOG.clear()
    mindcare.CONSENT.update(alerts=False, trusted_contact="")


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
