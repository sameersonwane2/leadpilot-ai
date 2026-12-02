# LeadPilot AI — Architecture Diagram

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

## Data flow

- Chat questions are sent to Gemini; answers are displayed and chat history is stored locally.
- Lead form submissions are validated, scored, stored in SQLite, and recorded in the activity log.
- If SMTP credentials are configured, the system sends an admin notification. Otherwise, it records that email delivery was skipped; the lead capture itself still succeeds.
- The admin dashboard reads leads and activity, supports status updates, and exports lead records as CSV.
