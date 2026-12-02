# LeadPilot AI — Business Automation Assistant

An intermediate-level AI-powered business assistant built for the Codenixia Round-1 AI / LLM / Automation assessment.

## Features

- **AI assistant:** Gemini API integration for business and course-related questions.
- **Lead capture:** Validated enquiry form.
- **Persistent storage:** SQLite database for leads, chat history and activity logs.
- **Automation workflow:** Form submission → lead scoring → database storage → activity log → optional SMTP email notification.
- **Admin dashboard:** Password-protected lead pipeline, status updates, analytics and CSV export.
- **Deployment-ready:** Render configuration with a persistent disk.

## Screenshots

### 1. Business AI Assistant
![Business AI Assistant](assets/ai-assistant.png)

### 2. Contact / Lead Capture Form
![Contact and Lead Capture Form](assets/lead-capture.png)

### 3. Admin Login
![Admin Dashboard Login](assets/admin-login.png)

### 4. Admin Dashboard & Activity Log
![Admin Dashboard](assets/admin-dashboard.png)

## Architecture

```mermaid
flowchart TD
    U[Website Visitor] --> UI[Streamlit User Interface]
    UI --> CHAT[AI Assistant]
    CHAT --> GEM[Google Gemini API]
    UI --> FORM[Lead Capture Form]
    FORM --> SCORE[Lead Scoring Engine]
    SCORE --> DB[(SQLite Database)]
    SCORE --> LOG[Activity Logger]
    SCORE --> EMAIL[SMTP Email Notification]
    ADMIN[Admin Dashboard] --> DB
    ADMIN --> LOG
```

## Local setup

1. Install Python 3.10 or newer.
2. Clone this repository.
3. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows:
   .venv\\Scripts\\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env` and configure:
   - `GEMINI_API_KEY` for real AI answers.
   - `ADMIN_PASSWORD` with a strong password.
   - SMTP variables if email notifications are required.

6. Run:

   ```bash
   streamlit run app.py
   ```

7. Open the local URL printed by Streamlit (usually http://localhost:8501).

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| GEMINI_API_KEY | For live AI | Google AI Studio API key |
| GEMINI_MODEL | No | Gemini model identifier |
| ADMIN_PASSWORD | Yes for deployment | Dashboard access password |
| SMTP_HOST / SMTP_PORT | Optional | SMTP server |
| SMTP_USER / SMTP_PASSWORD | Optional | SMTP credentials |
| NOTIFY_EMAIL | Optional | Notification recipient |
| DB_PATH | No | SQLite file path |

Never commit `.env`, API keys, passwords or database files to GitHub.

## Automation flow

1. A visitor submits the lead form.
2. The app validates required fields.
3. The lead scoring engine assigns a 0–100 intent score based on the enquiry text and company details.
4. Lead details are inserted into SQLite.
5. An activity event is recorded.
6. If SMTP is configured, an email notification is sent to the admin. If SMTP is not configured, the lead is still stored and the skipped notification is logged.
7. An administrator reviews the lead, updates its status and can export records to CSV.

## Deployment on Render

1. Push this repository to your GitHub account.
2. In Render, choose **New → Blueprint** and connect the repository.
3. Render reads `render.yaml`. Confirm the service and persistent disk.
4. Add environment variables in the Render dashboard:
   - `ADMIN_PASSWORD` (strong unique password)
   - `GEMINI_API_KEY`
   - SMTP variables if email is required.
5. Deploy and wait for the build to finish.
6. Open the public `onrender.com` URL and test the chatbot, lead form and dashboard.

**Important:** The free web service may spin down when idle. Persistent disk availability and pricing depend on the hosting plan. Confirm the current Render plan before relying on persistent storage. For a production deployment, use a paid persistent disk or a managed database.

## Testing

Run:

```bash
pytest -q
```

The tests cover the lead scoring logic. Also perform the manual end-to-end checklist below before submission.

## End-to-end verification checklist

- [ ] AI answer returns from Gemini with a valid API key.
- [ ] Invalid email is rejected.
- [ ] Valid lead appears in the dashboard.
- [ ] Lead score is calculated and activity is logged.
- [ ] SMTP notification arrives when SMTP is configured.
- [ ] Lead status can be changed.
- [ ] CSV export downloads.
- [ ] App remains accessible from a public browser after deployment.

## Security notes

- Set a strong `ADMIN_PASSWORD` before making the app public.
- Keep all API and SMTP credentials in environment variables.
- Do not commit secrets or real customer data.
- This assessment implementation is a compact demonstration, not a hardened multi-tenant production CRM. For production use, add proper user authentication, rate limiting, CSRF protections, database backups and privacy/consent controls.

## Demo video (5–7 minutes)

Suggested walkthrough:
1. (0:00–0:40) Introduce the business problem and application.
2. (0:40–1:50) Ask the AI assistant a business question and show the Gemini-generated answer.
3. (1:50–2:50) Submit a new lead with contact information.
4. (2:50–3:40) Explain automatic scoring, database storage and email notification.
5. (3:40–5:00) Log into the admin dashboard, update lead status and export CSV.
6. (5:00–6:00) Explain the architecture and technology choices.
7. (6:00–6:30) Show the GitHub repository and live hosted URL.

## Technology stack

Python · Streamlit · Google Gemini API · SQLite · SMTP · Pandas · Render
