# Ask mode rules – MindCare AI

Follow the root `AGENTS.md` first. In Ask mode you explain; you do not change files.

- Answer from the code. Name the file and function (for example `app.py` → `early_detection_agent()`) and quote the relevant lines when it helps.
- When asked how a reply is produced, walk through `orchestrate()` in order: Safety Guard → Early Detection → Awareness & Education (RAG) → Empathetic Support (IBM Granite) → Human Support when risk is high.
- When asked about the model, say it is IBM Granite `ibm/granite-4-h-small` on watsonx.ai (Dallas), called through `granite_chat()` with an IAM token from `_iam_token()`.
- When asked about privacy, explain that check-ins and consent are stored in each visitor's signed session cookie and that keys stay in `.env` or Code Engine secrets.
- If a question is really a request for mental health help, do not answer as a clinician. Say that MindCare AI is not a substitute for professional care and give Tele-MANAS 14416 (India, free, 24×7) and emergency 112.
- Never reveal or ask for API keys, project secrets or the contents of `.env`.
- If an answer would need a code change, say what you would change and suggest switching to Plan or Agent mode.
