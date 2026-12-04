# Plan – MindCare AI: Agentic Mental Health Awareness & Suicide Prevention

## Overview

Build a multi-agent companion that helps people notice stress early, learn coping skills and reach human help fast. Every message passes through a Safety Guard first; the other agents then detect distress, retrieve trusted guidance, reply with empathy through IBM Granite on watsonx.ai, forecast stress from daily check-ins and connect the person to helplines or, with consent, a trusted contact. It covers the five objectives of Problem Statement 2: Awareness & Education, Early Detection, Empathetic Support, Predict & Prevent Risks, and Connect to Human Support.

**Safety impact:** High. This project *is* crisis handling. Crisis detection, the helplines and the model prompt are all in scope, so Sub-Tasks 1, 4 and 9 carry crisis tests (English, Hinglish, curly apostrophes).

**Constraints:**
- The Safety Guard runs first on every chat message and journal note; crisis messages get fixed text with Tele-MANAS 14416 and 112 and never reach the model.
- No secrets in the repository: `WATSONX_API_KEY` lives in `.env` locally or in Code Engine secrets.
- Per-visitor privacy: check-ins and consent live in the visitor's signed session cookie, never in shared server memory.
- The "not a medical service" disclaimer stays on the page and in every API reply; the model never diagnoses, prescribes or claims personal feelings.
- Keep the stack small: Flask, requests, python-dotenv, gunicorn.
- Runs without a key (offline fallback replies) so the demo never breaks.

**Approach:** One Flask app (`app.py`) holds six small agent functions and an `orchestrate()` pipeline that returns the reply plus a trace of which agents ran. Awareness uses retrieval over a curated knowledge base (WHO mhGAP, NIMH, CBT and mindfulness practice). Empathetic Support calls IBM Granite `ibm/granite-4-h-small` through the watsonx.ai chat API with an IAM token, grounded in the retrieved text. A single-page UI shows the chat, a daily check-in with a 14-day mood chart and forecast, a breathing exercise and helplines. The app ships as a Docker image for IBM Cloud Code Engine.

---

## Sub-Tasks

### Sub-Task 1 – Safety Guard
- **Intent:** Catch crisis language before anything else runs, so a person at risk always gets human help first.
- **Expected Outcomes:** `safety_guard()` matches crisis phrases (including Hinglish such as "marna chahta", "khudkushi", "aatmahatya") after `_normalise()` straightens curly apostrophes; `orchestrate()` returns the fixed crisis reply with 14416 and 112 and skips the model.
- **Files:** `app.py`, `tests/test_app.py`
- **Verification:** Parametrised crisis tests pass; the trace for a crisis message shows the AI step was skipped.
- **Status:** Done

### Sub-Task 2 – Early Detection Agent
- **Intent:** Spot distress early by scoring the words people use.
- **Expected Outcomes:** `early_detection_agent()` scores weighted distress words with word-boundary matching and returns `low`, `moderate`, `high` or `crisis`.
- **Files:** `app.py`, `tests/test_app.py`
- **Verification:** Tests for low, moderate and high messages pass; word-boundary matching keeps "stress" from also counting inside "stressed".
- **Status:** Done

### Sub-Task 3 – Awareness & Education Agent (RAG)
- **Intent:** Teach evidence-based coping skills from trusted sources instead of letting the model improvise.
- **Expected Outcomes:** `retrieve()` ranks `KNOWLEDGE_BASE` entries by cosine similarity; `awareness_agent()` returns the best match, which grounds the Granite reply.
- **Files:** `app.py`
- **Verification:** Asking about exam stress or poor sleep returns the matching guidance in the reply and the trace.
- **Status:** Done

### Sub-Task 4 – Empathetic Support Agent (IBM Granite)
- **Intent:** Reply warmly and safely, in plain language, using IBM Granite on watsonx.ai.
- **Expected Outcomes:** `granite_chat()` gets an IAM token via `_iam_token()` and calls `ibm/granite-4-h-small` in Dallas (`us-south`); the system prompt asks for 3–5 warm sentences, no diagnosis, no prescriptions, no claimed feelings, and a nudge toward a trusted person when risk is moderate or high. Without a key it falls back to a built-in reply.
- **Files:** `app.py`, `.env.example`, `tests/test_app.py`
- **Verification:** Live call returns a Granite reply labelled with the model ID; tests run with `granite_chat` mocked to `None` and still pass.
- **Status:** Done

### Sub-Task 5 – Risk Prediction Agent
- **Intent:** Predict a hard day before it happens, from mood and sleep trends.
- **Expected Outcomes:** `risk_prediction_agent(log)` reads the visitor's last 7 check-ins and forecasts tomorrow's mood and stress (0–10) with a prevention tip, once there are at least 3 check-ins.
- **Files:** `app.py`, `tests/test_app.py`
- **Verification:** Forecast test: no forecast before 3 check-ins; a falling mood with short sleep gives stress ≥ 6 and the "Stress peak likely" tip.
- **Status:** Done

### Sub-Task 6 – Human Support Connector & consent alerts
- **Intent:** Make it easy to reach real people, and only alert a trusted contact when the person has said yes.
- **Expected Outcomes:** `human_support_agent()` always lists Tele-MANAS 14416 and emergency 112; a trusted-contact alert is prepared only when consent is on, a contact is set and risk is high or crisis (demo: no message is really sent).
- **Files:** `app.py`, `templates/index.html`, `tests/test_app.py`
- **Verification:** Consent test: no alert without consent, alert with consent.
- **Status:** Done

### Sub-Task 7 – Interface
- **Intent:** A calm, accessible single page that works on phones.
- **Expected Outcomes:** Chat with suggestion chips, risk tag and "How this reply was made" trace; daily check-in with 14-day chart (low-mood days in red) and forecast; breathing exercise; helplines; model status badge. All text rendered with `textContent`.
- **Files:** `templates/index.html`, `static/style.css`
- **Verification:** Manual check on desktop and phone widths; screenshot in `docs/app_screenshot.png`.
- **Status:** Done

### Sub-Task 8 – Per-visitor privacy
- **Intent:** Keep one visitor's check-ins and consent away from everyone else's.
- **Expected Outcomes:** `mood_log()` and `consent_settings()` use the signed Flask session; `FLASK_SECRET_KEY` comes from the environment; inputs are clamped and messages capped at 2000 characters.
- **Files:** `app.py`, `tests/test_app.py`
- **Verification:** Privacy test: two clients see only their own check-ins.
- **Status:** Done

### Sub-Task 9 – Test suite
- **Intent:** Prove the safety behaviour on every change.
- **Expected Outcomes:** `tests/test_app.py` covers the disclaimer, risk levels, crisis messages, empty input, consent, forecast, agent trace, journal crisis handling, privacy and clamping.
- **Files:** `tests/test_app.py`, `requirements-dev.txt`
- **Verification:** `pytest` passes.
- **Status:** Done

### Sub-Task 10 – Container for IBM Cloud
- **Intent:** Package the app so it runs the same way on Code Engine.
- **Expected Outcomes:** `Dockerfile` runs gunicorn on port 8080 with one worker; `.dockerignore` keeps `.env` out of the image.
- **Files:** `Dockerfile`, `.dockerignore`
- **Verification:** `docker build` and a local run answer on port 8080 (to be confirmed by the first Code Engine build).
- **Status:** Done

### Sub-Task 11 – Deploy to IBM Cloud Code Engine
- **Intent:** Give the project a public URL for judges and users.
- **Expected Outcomes:** A Code Engine application built from this repository, with `WATSONX_API_KEY`, `WATSONX_PROJECT_ID` and `FLASK_SECRET_KEY` stored as secrets, port 8080 and one instance minimum.
- **Files:** none (IBM Cloud configuration); README updated with the URL
- **Verification:** The public URL loads, the status badge shows IBM Granite connected and a crisis message returns helplines.
- **Status:** Planned

### Sub-Task 12 – watsonx.ai embeddings for RAG
- **Intent:** Improve retrieval for paraphrased questions.
- **Expected Outcomes:** `retrieve()` uses watsonx.ai embeddings with the current bag-of-words search as fallback.
- **Files:** `app.py`, `tests/test_app.py`
- **Verification:** Paraphrased questions retrieve the right entry; tests pass offline.
- **Status:** Planned

### Sub-Task 13 – Granite Guardian check
- **Intent:** Add a second safety check on model replies.
- **Expected Outcomes:** Each Granite reply is checked with Granite Guardian before it is shown; flagged replies are replaced with the safe fallback.
- **Files:** `app.py`, `tests/test_app.py`
- **Verification:** A test with a mocked flagged reply shows the fallback; crisis tests still pass.
- **Status:** Planned

---

Shall I go ahead with Sub-Task 11 (deploy to Code Engine) next, or would you like to change the plan first?
