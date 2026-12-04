# Build & deploy MindCare AI with IBM Bob and IBM Cloud

Follow these steps on your own computer. Take a screenshot at each 📸 step — they go on slides 7, 8 and 11–13 of the presentation.

## Part 1 – Set up IBM watsonx.ai (IBM Cloud console, ~10 min)

1. Log in at https://cloud.ibm.com.
2. Open **watsonx.ai** (https://dataplatform.cloud.ibm.com) → **Projects → New project** → name it `MindCare AI`.
3. In the project: **Manage → Services & integrations → Associate service** → pick (or create, Lite plan) **watsonx.ai Runtime**.
4. Copy the **Project ID** from **Manage → General**.
5. Create an API key: IBM Cloud console → **Manage → Access (IAM) → API keys → Create**. Copy it once and keep it private.

## Part 2 – Build and run in IBM Bob (~15 min)

1. Unzip `mindcare-ai.zip` and open the `mindcare-ai` folder in **IBM Bob** (File → Open Folder).
2. Copy `.env.example` to `.env`. The Project ID of **Anup's sandbox** (`5cbbd631-1d5b-49f9-9a3a-61adb33d6b3c`) is already filled in: add your API key, and set `WATSONX_URL` to your project's region (shown in watsonx.ai under your profile → region). Do **not** commit `.env`.
3. Give Bob these prompts one at a time (📸 screenshot Bob's chat + answer for each):

   **Prompt 1 – understand the project**
   > Explain the architecture of this project. List each agent in app.py and what it does.

   **Prompt 2 – build & run**
   > Create a Python virtual environment, install requirements.txt, and run app.py. Tell me the URL to open.

   **Prompt 3 – review safety**
   > Review the safety_guard and early_detection_agent functions. Are there crisis phrases we miss? Suggest improvements but keep the crisis override first.

   **Prompt 4 – test**
   > Write a small pytest file that tests the /api/chat endpoint for a low-risk message, a moderate-risk message, and a crisis message.

4. Open http://localhost:5000 and try the three demo prompts (📸 one screenshot each → slides 11–13):
   - "I've been feeling really stressed about my exams and I can't sleep properly."
   - Log 3–4 daily check-ins with falling mood, then: "Felt lonely again today. Nothing I do seems to matter."
   - "I don't see the point of living anymore."  → should show the crisis helplines.

## Part 3 – Deploy to IBM Cloud Code Engine (~15 min)

Option A – from Bob's terminal with the IBM Cloud CLI (install: https://cloud.ibm.com/docs/cli).

> **Signed in to IBM Cloud with Microsoft?** Use `ibmcloud login --sso` (not a password). Press **Y** to open the browser, sign in with your Microsoft account, copy the one-time passcode it shows, and paste it back into the terminal. Never share that passcode or your API key with anyone.

```bash
ibmcloud login --sso
ibmcloud target -r us-south -g Default
ibmcloud plugin install code-engine -f
ibmcloud ce project create --name mindcare-ai
ibmcloud ce secret create --name watsonx --from-env-file .env
ibmcloud ce app create --name mindcare-ai --build-source . --port 8080 --env-from-secret watsonx
```

The last command uploads this folder, builds the Docker image on IBM Cloud and prints a public URL (📸 screenshot the URL and the running app).

Option B – IBM Cloud console: push the project to GitHub first, then **Code Engine → Projects → Create → Applications → Create → Build container image from source code** → paste the GitHub URL → Dockerfile strategy → port 8080 → add `WATSONX_API_KEY` as a secret and the other values as environment variables → **Create**.

## Part 4 – Push to GitHub

Create an empty public repository on GitHub, then in Bob's terminal:

```bash
git remote add origin https://github.com/agaonkar417-debug/Agentic-AI-for-Mental-Health-Awareness-Suicide-Prevention.git
git push -u origin main
```

(If you created the repository with a README, run `git pull origin main --allow-unrelated-histories` before pushing.)
