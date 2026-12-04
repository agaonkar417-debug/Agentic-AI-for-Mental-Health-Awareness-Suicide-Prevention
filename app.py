"""
MindCare AI - Agentic Mental Health Awareness & Suicide Prevention Agent
Multi-agent Flask backend using IBM watsonx.ai Granite models + RAG.

DISCLAIMER: MindCare AI is a supportive tool, NOT a substitute for
professional medical advice, diagnosis or treatment.
"""
import os
import re
import math
import time
from collections import Counter
from datetime import datetime

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

load_dotenv()

WATSONX_API_KEY = os.getenv("WATSONX_API_KEY", "")
WATSONX_PROJECT_ID = os.getenv("WATSONX_PROJECT_ID", "")
WATSONX_URL = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
GRANITE_MODEL_ID = os.getenv("GRANITE_MODEL_ID", "ibm/granite-4-h-small")

DISCLAIMER = ("MindCare AI is not a substitute for professional medical advice. "
              "If you are in danger, please call Tele-MANAS 14416 or emergency 112.")

HELPLINES = [
    {"name": "Tele-MANAS (24x7, free)", "contact": "14416 / 1-800-891-4416"},
    {"name": "Emergency services", "contact": "112"},
]

app = Flask(__name__)
MOOD_LOG = []          # demo in-memory store: {"date", "mood", "sleep", "note"}
CONSENT = {"alerts": False, "trusted_contact": ""}

# ---------------------------------------------------------------------------
# RAG knowledge base (WHO mhGAP / NIMH-style guidance, coping strategies)
# ---------------------------------------------------------------------------
KNOWLEDGE_BASE = [
    {"id": "breathing", "text": "Box breathing: inhale 4 seconds, hold 4, exhale 4, hold 4. "
     "Repeat for 2-3 minutes to calm anxiety and stress."},
    {"id": "grounding", "text": "5-4-3-2-1 grounding: name 5 things you see, 4 you can touch, "
     "3 you hear, 2 you smell and 1 you taste to manage panic or overwhelm."},
    {"id": "sleep", "text": "Sleep hygiene: keep a fixed sleep time, avoid screens 1 hour before bed, "
     "limit caffeine after 4 pm. Poor sleep increases stress and low mood."},
    {"id": "exam_stress", "text": "Exam stress: break study into 25-minute blocks with short breaks, "
     "focus on what you can control, and talk to a friend or mentor."},
    {"id": "loneliness", "text": "Loneliness: reach out to one trusted person today, join a club or "
     "community group, and schedule small social activities."},
    {"id": "depression_signs", "text": "Warning signs of depression: persistent sadness, hopelessness, "
     "loss of interest, sleep changes, withdrawal. Professional help is effective."},
    {"id": "suicide_warning", "text": "Suicide warning signs: talking about wanting to die, feeling "
     "trapped or a burden, giving away belongings. Connect to crisis support immediately."},
    {"id": "self_care", "text": "Self-care basics: regular meals, 20 minutes of movement, sunlight, "
     "journaling feelings, and limiting doom-scrolling."},
]

def _tokens(text):
    return re.findall(r"[a-z']+", text.lower())

def _vector(text):
    return Counter(_tokens(text))

def _cosine(a, b):
    dot = sum(a[t] * b.get(t, 0) for t in a)
    norm = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return dot / norm if norm else 0.0

KB_VECTORS = [(doc, _vector(doc["text"])) for doc in KNOWLEDGE_BASE]

def retrieve(query, k=2):
    """Retrieve top-k knowledge snippets (swap for watsonx.ai embeddings + FAISS/Chroma in prod)."""
    qv = _vector(query)
    ranked = sorted(KB_VECTORS, key=lambda d: _cosine(qv, d[1]), reverse=True)
    return [doc["text"] for doc, vec in ranked[:k] if _cosine(qv, vec) > 0]

# ---------------------------------------------------------------------------
# watsonx.ai Granite client
# ---------------------------------------------------------------------------
_token_cache = {"token": None, "expires": 0}

def _iam_token():
    if _token_cache["token"] and time.time() < _token_cache["expires"] - 60:
        return _token_cache["token"]
    resp = requests.post(
        "https://iam.cloud.ibm.com/identity/token",
        data={"grant_type": "urn:ibm:params:oauth:grant-type:apikey", "apikey": WATSONX_API_KEY},
        timeout=20)
    resp.raise_for_status()
    data = resp.json()
    _token_cache.update(token=data["access_token"], expires=data["expiration"])
    return data["access_token"]

def granite_chat(system_prompt, user_message):
    """Call IBM Granite on watsonx.ai. Returns None if not configured or on error."""
    if not (WATSONX_API_KEY and WATSONX_PROJECT_ID) or WATSONX_API_KEY.startswith("your_"):
        return None  # offline mode: agents fall back to built-in replies
    try:
        resp = requests.post(
            f"{WATSONX_URL}/ml/v1/text/chat?version=2024-05-31",
            headers={"Authorization": f"Bearer {_iam_token()}", "Content-Type": "application/json"},
            json={"model_id": GRANITE_MODEL_ID, "project_id": WATSONX_PROJECT_ID,
                  "max_tokens": 400, "temperature": 0.4,
                  "messages": [{"role": "system", "content": system_prompt},
                               {"role": "user", "content": user_message}]},
            timeout=40)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except requests.RequestException as err:
        app.logger.warning("watsonx.ai call failed: %s", err)
        return None

# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------
CRISIS_PATTERNS = [
    r"kill(ing)? myself", r"end(ing)? my (own )?life", r"take my (own )?life", r"suicid",
    r"(want|wanna|going) to die", r"wish i (was|were) dead", r"don'?t want to (live|be alive|be here|exist)",
    r"no (point|reason) (of |in |to )?(living|live|going on)", r"point of living", r"not worth living",
    r"end it all", r"can'?t go on", r"self[- ]?harm", r"hurt(ing)? myself", r"cut(ting)? myself",
    r"better off without me", r"overdose",
    # Hindi / Hinglish
    r"marna chahta", r"marna chahti", r"jeena nahi", r"khudkushi", r"aatmahatya", r"atmahatya",
]
DISTRESS_WORDS = {"hopeless": 3, "worthless": 3, "alone": 2, "lonely": 2, "empty": 2, "matter": 1,
                  "anxious": 2, "panic": 2, "stressed": 1, "can't sleep": 2, "cannot sleep": 2,
                  "tired": 1, "cry": 2, "crying": 2, "burden": 3, "trapped": 3, "sad": 1, "numb": 2}

def _normalise(text):
    """Lower-case and turn curly apostrophes (common on phones) into straight ones."""
    return text.lower().replace("\u2019", "'").replace("\u2018", "'")

def safety_guard(text):
    """Safety Guard: crisis override runs before every other agent."""
    lower = _normalise(text)
    return any(re.search(p, lower) for p in CRISIS_PATTERNS)

def early_detection_agent(text):
    """Early Detection Agent: score distress signals and assign a risk level."""
    lower = _normalise(text)
    if safety_guard(lower):
        return {"level": "crisis", "score": 10, "signals": ["self-harm language"]}
    signals = [w for w in DISTRESS_WORDS if re.search(rf"\b{re.escape(w)}\b", lower)]
    score = sum(DISTRESS_WORDS[w] for w in signals)
    level = "high" if score >= 6 else "moderate" if score >= 3 else "low"
    return {"level": level, "score": score, "signals": signals}

def awareness_agent(text):
    """Awareness & Education Agent: RAG-retrieved coping resources."""
    return retrieve(text) or [KNOWLEDGE_BASE[-1]["text"]]

def empathetic_support_agent(text, risk, resources):
    """Empathetic Support Agent: Granite-generated empathetic reply grounded in retrieved context."""
    system = ("You are MindCare AI, a supportive wellbeing companion inside a mental health awareness app. "
              "The app's safety layer has already handled any crisis, so it is safe and appropriate for you "
              "to respond. Never refuse or say you cannot help. In 3-5 warm sentences: reflect the person's "
              "feelings in your own words, validate them, offer one or two gentle coping ideas drawn ONLY from "
              "the context below, and end with a caring open question. If the risk level is moderate or high, "
              "also gently encourage talking to someone they trust or a counselor. Never diagnose or prescribe, "
              "and never claim personal feelings or experiences of your own.\n"
              f"Context: {' '.join(resources)}\nUser risk level: {risk['level']}")
    reply = granite_chat(system, text)
    if reply:
        return reply
    # Offline fallback so the demo works without watsonx credentials
    return ("Thank you for sharing this with me. It sounds like you're carrying a lot right now, "
            "and your feelings are completely valid. Here is something that may help: "
            f"{resources[0]} Would you like to talk more about what's been on your mind?")

def risk_prediction_agent():
    """Risk Prediction & Prevention Agent: forecast next-day stress from mood and sleep trends."""
    if len(MOOD_LOG) < 3:
        return {"forecast": None, "message": "Log at least 3 check-ins to see your stress forecast."}
    recent = MOOD_LOG[-7:]
    moods = [m["mood"] for m in recent]
    trend = (moods[-1] - moods[0]) / (len(moods) - 1)
    avg_sleep = sum(m["sleep"] for m in recent) / len(recent)
    predicted_mood = max(1, min(10, moods[-1] + trend))
    stress = round(min(10, (10 - predicted_mood) * 0.7 + max(0, 7 - avg_sleep) * 0.8), 1)
    tip = ("Stress peak likely - plan a lighter day, protect your sleep and try box breathing."
           if stress >= 6 else "Stress looks manageable - keep up your routine.")
    return {"forecast": stress, "predicted_mood": round(predicted_mood, 1), "message": tip}

def human_support_agent(risk):
    """Human Support Connector Agent: helplines + consent-based alert."""
    alert_sent = risk["level"] in ("high", "crisis") and CONSENT["alerts"] and CONSENT["trusted_contact"]
    return {"helplines": HELPLINES,
            "alert": f"Alert sent to {CONSENT['trusted_contact']}" if alert_sent else None}

# ---------------------------------------------------------------------------
# Orchestrator (IBM Bob designs/coordinates this workflow)
# ---------------------------------------------------------------------------
def orchestrate(message):
    risk = early_detection_agent(message)
    if risk["level"] == "crisis":
        support = human_support_agent(risk)
        reply = ("I'm really sorry you're feeling this way, and I'm glad you told me. You don't have to "
                 "face this alone. Please reach out right now to a trained counselor: "
                 "Tele-MANAS 14416 (free, 24x7) or emergency 112. Would you like me to share these "
                 "with someone you trust?")
        return {"reply": reply, "risk": risk, "support": support, "disclaimer": DISCLAIMER}
    resources = awareness_agent(message)
    reply = empathetic_support_agent(message, risk, resources)
    result = {"reply": reply, "risk": risk, "resources": resources, "disclaimer": DISCLAIMER}
    if risk["level"] == "high":
        result["support"] = human_support_agent(risk)
    return result

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html", disclaimer=DISCLAIMER)

@app.post("/api/chat")
def chat():
    message = (request.json or {}).get("message", "").strip()
    if not message:
        return jsonify({"error": "Message is required"}), 400
    return jsonify(orchestrate(message))

@app.post("/api/checkin")
def checkin():
    data = request.json or {}
    entry = {"day": f"Day {len(MOOD_LOG) + 1}", "date": datetime.now().strftime("%d %b"), "mood": int(data.get("mood", 5)),
             "sleep": float(data.get("sleep", 7)), "note": data.get("note", "")}
    MOOD_LOG.append(entry)
    risk = early_detection_agent(entry["note"]) if entry["note"] else {"level": "low"}
    return jsonify({"entry": entry, "risk": risk, "forecast": risk_prediction_agent()})

@app.get("/api/dashboard")
def dashboard():
    return jsonify({"moods": MOOD_LOG[-7:], "forecast": risk_prediction_agent()})

@app.post("/api/consent")
def consent():
    data = request.json or {}
    CONSENT.update(alerts=bool(data.get("alerts")), trusted_contact=data.get("trusted_contact", ""))
    return jsonify(CONSENT)

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1", port=int(os.getenv("PORT", "5000")))
