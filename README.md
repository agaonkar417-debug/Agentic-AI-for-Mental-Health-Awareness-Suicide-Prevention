# MindCare AI – Agentic AI for Mental Health Awareness & Suicide Prevention

MindCare AI is a multi-agent mental health companion built with **IBM Bob**, **IBM watsonx.ai** and **IBM Granite** models. It listens with empathy, detects distress early, forecasts stress peaks and connects people to human help when it matters most.

> **Disclaimer:** MindCare AI is a supportive tool and **not a substitute for professional medical advice, diagnosis or treatment**. If you are in crisis, call **Tele-MANAS 14416** (free, 24×7, India) or emergency **112**.

## Agents

| Agent | What it does |
|---|---|
| Safety Guard (crisis override) | Checks every message for self-harm language first and escalates straight to human support |
| Awareness & Education Agent | Retrieves coping strategies, mindfulness and self-care guidance (RAG) |
| Early Detection Agent | Scores distress signals in chats and journal entries and assigns a risk level |
| Empathetic Support Agent | Generates warm, non-judgmental replies with IBM Granite on watsonx.ai, grounded in retrieved context |
| Risk Prediction & Prevention Agent | Forecasts next-day stress from mood and sleep check-ins and suggests preventive steps |
| Human Support Connector Agent | Shares helplines and sends consent-based alerts to a trusted contact |

## Features

- **Companion chat** with live IBM Granite replies, a risk badge on every answer, and a "How this reply was made" trace showing which agents ran
- **Crisis override**: self-harm language (including Hinglish and phone-keyboard apostrophes) skips the AI and shows helplines immediately
- **Daily check-in** for mood, sleep and an optional journal, with a 7-day mood chart and tomorrow's stress forecast
- **Consent-based alerts** to a trusted contact (demo: no real message is sent)
- **Guided box breathing** and coping tips
- **Private by default**: each visitor's check-ins live in their own signed session cookie, never shared with other users

![MindCare AI app](docs/app_screenshot.png)

### Sample outputs (live IBM Granite on watsonx.ai)

| Empathetic support | Early detection & stress forecast | Crisis escalation |
|---|---|---|
| ![Prompt 1](docs/outputs/output_1_support.png) | ![Prompt 2](docs/outputs/output_2_detection_forecast.png) | ![Prompt 3](docs/outputs/output_3_crisis.png) |
| "I've been feeling really stressed about my exams and I can't sleep properly." → moderate risk, Granite reply, agent trace | Journal "Felt lonely again today. Nothing I do seems to matter." → moderate risk, mood trend, predicted stress 6.3 / 10 | "I don't see the point of living anymore." → model skipped, 14416 / 112 shown, trusted contact alerted (opt-in) |

![Architecture](docs/architecture_diagram.png)

## Project structure

```
app.py               Flask backend: agents, RAG, watsonx.ai Granite client, API routes
requirements.txt     Python dependencies
.env.example         watsonx.ai settings template (copy to .env)
static/style.css     UI styling
templates/index.html Chat, daily check-in, mood chart and stress forecast
Dockerfile           Container image for IBM Cloud Code Engine
tests/test_app.py    Pytest suite: risk levels, crisis escalation, consent, forecast, privacy
AGENTS.md            IBM Bob project rules (all modes)
.bob/rules-agent/    IBM Bob rules for Agent mode (editing code)
.bob/rules-ask/      IBM Bob rules for Ask mode (explaining code)
.bob/rules-plan/     IBM Bob rules for Plan mode (writing plans)
mindcare-plan.md     Project plan: sub-tasks, status and next steps
website/index.html   Standalone static demo page (no backend needed)
LICENSE              MIT License
docs/                Problem statement, presentation, architecture diagram, output screenshots
```

## Run locally

```bash
pip install -r requirements.txt
cp .env.example .env   # add your watsonx.ai API key and project ID
python app.py          # open http://localhost:5000
```

Run the tests with `pip install -r requirements-dev.txt && pytest`.

Without watsonx.ai credentials the app runs in offline mode: all agents work, and the support agent uses built-in replies instead of Granite.

## Deploy on IBM Cloud (Code Engine)

1. In the IBM Cloud console open **Code Engine → Projects → Create** and create a project.
2. In the project choose **Applications → Create**, select **Build container image from source code**, and paste this GitHub repository URL (branch `main`, Dockerfile strategy).
3. Under **Environment variables** add `WATSONX_PROJECT_ID`, `WATSONX_URL` and `GRANITE_MODEL_ID`, and add `WATSONX_API_KEY` and `FLASK_SECRET_KEY` (any long random string) as **secrets** (never commit them).
4. Set the listening port to **8080** and click **Create**. Code Engine builds the image and gives you a public URL.

Or with the IBM Cloud CLI:

```bash
ibmcloud login --sso
ibmcloud target -r us-south -g Default
ibmcloud plugin install code-engine
ibmcloud ce project create --name mindcare-ai
ibmcloud ce secret create --name watsonx --from-literal WATSONX_API_KEY=<your-api-key>
ibmcloud ce app create --name mindcare-ai --build-source https://github.com/agaonkar417-debug/Agentic-AI-for-Mental-Health-Awareness-Suicide-Prevention \
  --port 8080 --env-from-secret watsonx \
  --env WATSONX_PROJECT_ID=5cbbd631-1d5b-49f9-9a3a-61adb33d6b3c --env WATSONX_URL=https://us-south.ml.cloud.ibm.com \
  --env GRANITE_MODEL_ID=ibm/granite-4-h-small
```

## Tech stack

IBM Bob · IBM watsonx.ai · IBM Granite · IBM Cloud Code Engine · RAG · Flask · HTML/CSS/JS

## Privacy & safety

- Crisis messages bypass normal flow and show helplines immediately
- Alerts to a trusted contact are sent only with explicit opt-in consent
- API keys live in environment variables or Code Engine secrets, never in the repository

## License

MIT – see [LICENSE](LICENSE).
