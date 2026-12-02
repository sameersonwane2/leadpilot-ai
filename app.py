import os, sqlite3, json, smtplib, requests
from email.message import EmailMessage
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

def get_config(key, default=""):
    val = os.getenv(key)
    if val:
        return val
    try:
        return str(st.secrets.get(key, default))
    except Exception:
        return default

APP_NAME = "LeadPilot AI"
_raw_db_path = get_config("DB_PATH", "data/leadpilot.db")
DB_PATH = _raw_db_path if os.path.isabs(_raw_db_path) else os.path.join(BASE_DIR, _raw_db_path)
GEMINI_API_KEY = get_config("GEMINI_API_KEY", "")
GEMINI_MODEL = get_config("GEMINI_MODEL", "gemini-3.5-flash-lite")
ADMIN_PASSWORD = get_config("ADMIN_PASSWORD", "change-this-password")

st.set_page_config(page_title=APP_NAME, page_icon="🚀", layout="wide")

def db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS leads(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT,
            company TEXT, interest TEXT NOT NULL, message TEXT,
            source TEXT DEFAULT 'Website', status TEXT DEFAULT 'New',
            score INTEGER DEFAULT 0, created_at TEXT NOT NULL
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS activities(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event TEXT NOT NULL, details TEXT, created_at TEXT NOT NULL
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS chats(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL, answer TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")

def log_activity(event, details=""):
    with db() as c:
        c.execute("INSERT INTO activities(event,details,created_at) VALUES(?,?,?)",
                  (event, details, datetime.now().isoformat(timespec="seconds")))

DEFAULT_SYSTEM_PROMPT = (
    "You are LeadPilot AI, a helpful and professional business and courses assistant. "
    "Core offerings: (1) AI Automation (custom chatbots, LLM integrations, workflow automation), "
    "(2) Business Consultation (growth, marketing, sales pipelines, customer handling), "
    "(3) Software Development (web apps, APIs, internal dashboards), and "
    "(4) Internship / Courses (practical training in Python, AI/LLMs, automation, and deployment). "
    "Give concise, accurate, practical answers. Do not invent unverified pricing, schedules, or policies; "
    "when information is missing or the user wants a quote, demo, or enrollment, invite them to submit their details on the 'Capture a Lead' page."
)

def ask_ai(prompt, system=DEFAULT_SYSTEM_PROMPT, history=None):
    if not GEMINI_API_KEY:
        return ("AI service is not configured yet. Add GEMINI_API_KEY to your environment. "
                "The lead capture, database, dashboard and automation features remain available.")
    headers = {"x-goog-api-key": GEMINI_API_KEY}
    contents = [
        {"role": "model" if m.get("role") == "assistant" else "user", "parts": [{"text": m["content"]}]}
        for m in (history or [])[-10:]
        if m.get("content")
    ]
    contents.append({"role": "user", "parts": [{"text": prompt}]})
    payload = {"systemInstruction":{"parts":[{"text":system}]},
               "contents":contents,
               "generationConfig":{"temperature":0.4,"maxOutputTokens":700}}
    models = list(dict.fromkeys([GEMINI_MODEL, "gemini-3.5-flash-lite", "gemini-3-flash-preview"]))
    last_error = "Unknown error"
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        try:
            r = requests.post(url, headers=headers, json=payload, timeout=35)
            if r.status_code in (404, 429, 500, 502, 503, 504):
                last_error = f"{r.status_code} ({model} unavailable)"
                continue
            r.raise_for_status()
            data = r.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as e:
            last_error = str(e)[:250]
            break
    return f"AI request failed: {last_error}. Check your API key, model name and network."

def lead_score(interest, message, company):
    text = f"{interest} {message} {company}".lower()
    score = 20
    for word, points in [("pricing",20),("buy",25),("purchase",25),("demo",20),
                         ("enterprise",15),("urgent",15),("implementation",10),
                         ("quote",20),("trial",15)]:
        if word in text: score += points
    if company.strip(): score += 10
    return min(score, 100)

def send_notification(lead):
    host, port = get_config("SMTP_HOST"), get_config("SMTP_PORT", "587")
    user, password = get_config("SMTP_USER"), get_config("SMTP_PASSWORD")
    recipient = get_config("NOTIFY_EMAIL")
    placeholders = {"your_email@gmail.com", "your_google_app_password", "admin@example.com"}
    if not all([host, user, password, recipient]) or any(v in placeholders for v in (user, password, recipient)):
        log_activity("Email notification skipped", f"SMTP not configured for lead #{lead['id']}")
        return False, "Email is not configured; lead was saved and logged successfully."
    try:
        msg = EmailMessage()
        msg["Subject"] = f"New Lead #{lead['id']}: {lead['name']}"
        msg["From"] = user
        msg["To"] = recipient
        msg.set_content(
            f"New lead received\nName: {lead['name']}\nEmail: {lead['email']}\n"
            f"Company: {lead['company']}\nInterest: {lead['interest']}\n"
            f"Score: {lead['score']}/100\nMessage: {lead['message']}"
        )
        with smtplib.SMTP(host, int(port), timeout=20) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        log_activity("Email notification sent", f"Lead #{lead['id']} sent to {recipient}")
        return True, "Email notification sent successfully."
    except Exception as e:
        log_activity("Email notification failed", str(e)[:250])
        return False, f"Lead saved, but email delivery failed: {str(e)[:180]}"

def create_lead(data):
    score = lead_score(data["interest"], data.get("message",""), data.get("company",""))
    now = datetime.now().isoformat(timespec="seconds")
    with db() as c:
        cur = c.execute("""INSERT INTO leads(name,email,phone,company,interest,message,source,score,created_at)
            VALUES(?,?,?,?,?,?,?,?,?)""",
            (data["name"],data["email"],data.get("phone",""),data.get("company",""),
             data["interest"],data.get("message",""),data.get("source","Website"),score,now))
        lead_id = cur.lastrowid
        row = dict(c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone())
    log_activity("Lead captured", f"Lead #{lead_id}: {row['name']} | score {score}")
    sent, note = send_notification(row)
    return row, sent, note

def get_leads():
    with db() as c:
        return [dict(x) for x in c.execute("SELECT * FROM leads ORDER BY id DESC").fetchall()]

def update_status(lead_id, status):
    with db() as c:
        c.execute("UPDATE leads SET status=? WHERE id=?", (status, lead_id))
    log_activity("Lead status updated", f"Lead #{lead_id} → {status}")

def get_activities(limit=30):
    with db() as c:
        return [dict(x) for x in c.execute("SELECT * FROM activities ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]

init_db()

st.markdown("""
<style>
.main {background:#f7f9fc}
.block-container {padding-top:2rem;max-width:1200px}
.hero {padding:26px;border-radius:18px;background:linear-gradient(120deg,#102a56,#2563eb);color:white}
.hero h1 {color:white;margin:0}
.small-muted {color:#64748b;font-size:13px}
div[data-testid="stMetric"] {background:white;padding:15px;border:1px solid #e7edf5;border-radius:12px}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>LeadPilot AI</h1><p>AI-powered business assistance · Smart lead capture · Automated operations</p></div>', unsafe_allow_html=True)
st.caption("A practical business automation workspace built for the Codenixia Round-1 assessment.")

pages = ["AI Assistant", "Capture a Lead", "Admin Dashboard"]
page = st.sidebar.radio("Navigate", pages)
st.sidebar.markdown("---")
st.sidebar.caption("LeadPilot AI · Assessment Edition")

if page == "AI Assistant":
    st.subheader("Business AI Assistant")
    st.write("Ask questions about business growth, marketing, sales, customer handling or courses.")
    if "messages" not in st.session_state: st.session_state.messages = []
    for m in st.session_state.messages:
        with st.chat_message(m["role"]): st.markdown(m["content"])
    question = st.chat_input("Ask your business question...")
    if question:
        st.session_state.messages.append({"role":"user","content":question})
        with st.chat_message("user"): st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Generating a response..."):
                answer = ask_ai(question, history=st.session_state.messages[:-1])
                st.markdown(answer)
        st.session_state.messages.append({"role":"assistant","content":answer})
        with db() as c:
            c.execute("INSERT INTO chats(question,answer,created_at) VALUES(?,?,?)",
                      (question,answer,datetime.now().isoformat(timespec="seconds")))
        log_activity("AI conversation", question[:160])

elif page == "Capture a Lead":
    st.subheader("Contact / Lead Form")
    st.write("Submit your details and our system will securely record the enquiry and trigger the configured workflow.")
    with st.form("lead_form", clear_on_submit=True):
        col1,col2 = st.columns(2)
        name = col1.text_input("Full name *")
        email = col2.text_input("Email address *")
        phone = col1.text_input("Phone number")
        company = col2.text_input("Company / institution")
        interest = st.selectbox("What are you interested in? *",
            ["AI Automation","Business Consultation","Software Development","Internship / Courses","Other"])
        message = st.text_area("Tell us what you need")
        submitted = st.form_submit_button("Submit enquiry", type="primary", use_container_width=True)
    if submitted:
        if not name.strip() or not email.strip() or "@" not in email or "." not in email.split("@")[-1]:
            st.error("Please enter a valid name and email address.")
        else:
            row, sent, note = create_lead({"name":name.strip(),"email":email.strip(),"phone":phone.strip(),
                "company":company.strip(),"interest":interest,"message":message.strip()})
            st.success(f"Thank you, {row['name']}! Your enquiry was recorded. Reference: LP-{row['id']:04d}")
            st.info(f"Lead priority score: {row['score']}/100. {note}")

else:
    st.subheader("Admin Dashboard")
    if "admin_ok" not in st.session_state: st.session_state.admin_ok = False
    if not st.session_state.admin_ok:
        with st.form("admin_login"):
            pwd = st.text_input("Admin password", type="password")
            ok = st.form_submit_button("Unlock dashboard")
        if ok:
            if pwd == ADMIN_PASSWORD:
                st.session_state.admin_ok = True
                st.rerun()
            else: st.error("Incorrect password.")
        st.caption("Set ADMIN_PASSWORD in your environment before deployment. The default is for local testing only.")
    else:
        if st.button("Log out"):
            st.session_state.admin_ok = False
            st.rerun()
        leads = get_leads()
        total = len(leads)
        new = sum(x["status"]=="New" for x in leads)
        qualified = sum(x["score"]>=60 for x in leads)
        avg = round(sum(x["score"] for x in leads)/total,1) if total else 0
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Total leads",total)
        c2.metric("New leads",new)
        c3.metric("High-intent leads",qualified)
        c4.metric("Average score",avg)
        st.markdown("#### Lead pipeline")
        if leads:
            import pandas as pd
            df = pd.DataFrame(leads)
            st.dataframe(df[["id","name","email","company","interest","score","status","created_at"]],
                         use_container_width=True, hide_index=True)
            st.markdown("#### Update lead status")
            ids = [x["id"] for x in leads]
            selected = st.selectbox("Select lead ID", ids)
            status = st.selectbox("New status", ["New","Contacted","Qualified","Converted","Lost"])
            if st.button("Save status"):
                update_status(selected,status)
                st.success("Lead status updated.")
                st.rerun()
            csv = df.to_csv(index=False).encode("utf-8")
            st.download_button("⬇️ Export leads as CSV",csv,"leadpilot_leads.csv","text/csv")
        else:
            st.info("No leads yet. Submit a test enquiry from the Capture a Lead page.")
        st.markdown("#### Recent activity")
        activities = get_activities()
        if activities: st.dataframe(activities, use_container_width=True, hide_index=True)
        else: st.caption("No activity recorded yet.")
        st.markdown("#### AI usage")
        with db() as c: chat_count = c.execute("SELECT COUNT(*) FROM chats").fetchone()[0]
        st.metric("AI questions answered",chat_count)
