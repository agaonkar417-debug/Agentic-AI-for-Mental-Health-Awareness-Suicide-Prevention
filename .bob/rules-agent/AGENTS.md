# Agent mode rules – MindCare AI

Follow the root `AGENTS.md` first. In Agent mode, when you change code:

## Before editing
- Read the sub-task in `mindcare-plan.md` you are implementing and keep to its scope.
- Check which agent function in `app.py` the change touches and read its tests in `tests/test_app.py`.

## While editing
- Keep `safety_guard()` as the first step of `orchestrate()` and of `/api/checkin`. Never call `granite_chat()` for a crisis-level message.
- New crisis phrases go in `CRISIS_PATTERNS` as lower-case regexes. Text is normalised by `_normalise()` (curly apostrophes become straight ones) before matching.
- New coping content goes in `KNOWLEDGE_BASE` as `{"id", "text"}`. Keep it short, practical and from trusted sources (WHO mhGAP, NIMH, CBT / mindfulness practice).
- Per-visitor data goes through `mood_log()` and `consent_settings()` (Flask session). Do not add module-level lists or dicts for user data.
- Validate and clamp every request field, as `/api/checkin` does with `_clamp()`.
- In `templates/index.html`, build DOM with the `el()` helper and `textContent`. Keep the UI in the existing files: `app.py`, `templates/index.html`, `static/style.css`.
- Add a dependency only if it is essential, and pin it in `requirements.txt`.

## After editing
- Run `pytest` and make sure every test passes. Add a test for any behaviour you added or changed.
- Start the app with `python app.py` and try the three demo messages:
  1. "I'm stressed about my exams and can't sleep" → moderate, Granite reply
  2. "I feel lonely and nothing seems to matter" → moderate
  3. "I don't see the point of living anymore." → crisis, helplines, no model call
- Update the sub-task status in `mindcare-plan.md`.
- Never commit `.env`, API keys or project secrets.
