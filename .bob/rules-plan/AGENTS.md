# Plan mode rules – MindCare AI

Follow the root `AGENTS.md` first. Write every plan as a Markdown file named `<topic>-plan.md` at the repository root, in this shape:

```
# Plan – <title>

## Overview
What will change and why, in a short paragraph. Which agents are affected.

**Constraints:**
- What must not change (always include: safety guard stays first, no secrets in the repo,
  per-visitor privacy, disclaimer kept)

**Approach:** The design in a few sentences.

---

## Sub-Tasks

### Sub-Task N – <name>
- **Intent:** why this step exists.
- **Expected Outcomes:** what is true when it is done.
- **Files:** the files it touches.
- **Verification:** the tests or manual checks that prove it.
- **Status:** Planned / In progress / Done
```

Rules for every plan:
- Include a **Safety impact** line in the Overview: does this change touch crisis detection, the helplines or the model prompt? If it does, add a sub-task with tests for crisis messages (English, Hinglish, curly apostrophes).
- Keep sub-tasks small enough to implement and verify one at a time in Agent mode.
- Prefer changes inside `app.py`, `templates/index.html` and `static/style.css`; justify any new file or dependency.
- For IBM Cloud work, plan for Code Engine with secrets (`WATSONX_API_KEY`, `FLASK_SECRET_KEY`), port 8080 and one gunicorn worker.
- End with a question asking the user to confirm the plan before switching to Agent mode.
