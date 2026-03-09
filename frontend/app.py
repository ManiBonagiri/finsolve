
import streamlit as st
import requests
import time
from datetime import datetime

# ── Config ────────────────────────────────────────────────────────────────────

API_BASE = "http://localhost:8000"

DEPT_COLORS = {
    "finance":     "#10B981",
    "hr":          "#6366F1",
    "marketing":   "#F59E0B",
    "engineering": "#3B82F6",
    "general":     "#8B5CF6",
}

DEPT_ICONS = {
    "finance":     "💰",
    "hr":          "👥",
    "marketing":   "📣",
    "engineering": "⚙️",
    "general":     "🌐",
}

ROLE_ICONS = {
    "c_level":     "👑",
    "finance":     "💰",
    "hr":          "👥",
    "marketing":   "📣",
    "engineering": "⚙️",
    "employee":    "🧑‍💼",
}

# ── Page Config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title = "FinSolve AI",
    page_icon  = "🤖",
    layout     = "wide",
    initial_sidebar_state = "expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:ital,wght@0,300;0,400;0,500;1,300&display=swap');

/* ── Root ── */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1.5rem !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(160deg, #0F172A 0%, #1E293B 100%);
    border-right: 1px solid rgba(255,255,255,0.07);
}
[data-testid="stSidebar"] * { color: #E2E8F0 !important; }

/* ── Logo ── */
.finsolve-logo {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.6rem;
    letter-spacing: -0.5px;
    background: linear-gradient(135deg, #38BDF8, #818CF8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.2rem;
}
.finsolve-tagline {
    font-size: 0.72rem;
    color: #64748B !important;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 1.5rem;
}

/* ── User badge ── */
.user-badge {
    background: rgba(56, 189, 248, 0.08);
    border: 1px solid rgba(56, 189, 248, 0.2);
    border-radius: 12px;
    padding: 14px 16px;
    margin-bottom: 1.2rem;
}
.user-badge .name {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 0.95rem;
    color: #F1F5F9 !important;
}
.user-badge .role-tag {
    font-size: 0.72rem;
    color: #38BDF8 !important;
    letter-spacing: 1px;
    text-transform: uppercase;
    margin-top: 2px;
}

/* ── Dept pill ── */
.dept-pill {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.7rem;
    font-weight: 500;
    margin: 2px 2px;
    letter-spacing: 0.5px;
    background: rgba(255,255,255,0.07);
    color: #CBD5E1 !important;
}

/* ── Chat container ── */
.chat-header {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1.5rem;
    color: #0F172A;
    margin-bottom: 0.2rem;
}
.chat-subheader {
    font-size: 0.82rem;
    color: #64748B;
    margin-bottom: 1.5rem;
}

/* ── Message bubbles ── */
.msg-user {
    background: linear-gradient(135deg, #1D4ED8, #3B82F6);
    color: white !important;
    border-radius: 18px 18px 4px 18px;
    padding: 12px 18px;
    margin: 6px 0;
    max-width: 75%;
    margin-left: auto;
    font-size: 0.92rem;
    line-height: 1.6;
    box-shadow: 0 4px 15px rgba(59, 130, 246, 0.25);
}
.msg-assistant {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 18px 18px 18px 4px;
    padding: 14px 18px;
    margin: 6px 0;
    max-width: 80%;
    font-size: 0.92rem;
    line-height: 1.7;
    color: #1E293B !important;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05);
}
.msg-denied {
    background: #FEF2F2;
    border: 1px solid #FECACA;
    border-radius: 18px 18px 18px 4px;
    padding: 14px 18px;
    max-width: 80%;
    color: #991B1B !important;
    font-size: 0.88rem;
}
.msg-time {
    font-size: 0.68rem;
    color: #94A3B8;
    margin-top: 4px;
    text-align: right;
}

/* ── Source chips ── */
.source-row { margin-top: 10px; display: flex; flex-wrap: wrap; gap: 6px; }
.source-chip {
    font-size: 0.68rem;
    padding: 3px 9px;
    border-radius: 20px;
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    color: #1D4ED8 !important;
    font-weight: 500;
}

/* ── Stats bar ── */
.stats-bar {
    font-size: 0.7rem;
    color: #94A3B8;
    margin-top: 8px;
    display: flex;
    gap: 16px;
}

/* ── Welcome card ── */
.welcome-card {
    background: linear-gradient(135deg, #EFF6FF 0%, #F5F3FF 100%);
    border: 1px solid #DBEAFE;
    border-radius: 16px;
    padding: 28px 32px;
    text-align: center;
    margin: 2rem auto;
    max-width: 500px;
}
.welcome-card h2 {
    font-family: 'Syne', sans-serif;
    font-size: 1.4rem;
    color: #1E3A8A;
    margin-bottom: 8px;
}
.welcome-card p { color: #475569; font-size: 0.88rem; line-height: 1.6; }

/* ── Login form ── */
.login-wrap {
    max-width: 400px;
    margin: 3rem auto;
    background: white;
    border-radius: 20px;
    padding: 36px;
    box-shadow: 0 20px 60px rgba(0,0,0,0.08);
    border: 1px solid #E2E8F0;
}
.login-title {
    font-family: 'Syne', sans-serif;
    font-size: 1.6rem;
    font-weight: 800;
    color: #0F172A;
    text-align: center;
    margin-bottom: 4px;
}
.login-sub {
    text-align: center;
    color: #64748B;
    font-size: 0.82rem;
    margin-bottom: 1.8rem;
}

/* ── Divider ── */
.divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, #E2E8F0, transparent);
    margin: 1rem 0;
}

/* ── Input styling ── */
.stTextInput input, .stTextInput input:focus {
    border-radius: 10px !important;
    border: 1.5px solid #E2E8F0 !important;
    font-family: 'DM Sans', sans-serif !important;
}
.stTextInput input:focus {
    border-color: #3B82F6 !important;
    box-shadow: 0 0 0 3px rgba(59,130,246,0.1) !important;
}

/* ── Buttons ── */
.stButton > button {
    border-radius: 10px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
    transition: all 0.2s ease !important;
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    color: #CBD5E1 !important;
    text-align: left !important;
}
.stButton > button:hover {
    background: rgba(56,189,248,0.1) !important;
    border-color: rgba(56,189,248,0.3) !important;
    color: #38BDF8 !important;
    transform: translateY(-1px) !important;
}
/* ── Sign In & Send buttons permanently RED ── */
div[data-testid="stFormSubmitButton"] button {
    background-color: #E53E3E !important;
    border: none !important;
    color: white !important;
    font-weight: 600 !important;
    border-radius: 10px !important;
    width: 100% !important;
}

div[data-testid="stFormSubmitButton"] button:hover {
    background-color: #C53030 !important;
    color: white !important;
}

div[data-testid="stFormSubmitButton"] button:active {
    background-color: #9B2C2C !important;
}
/* ── Chat input area pinned to bottom ── */
/* Fix chat input permanently at bottom */
section.main div[data-testid="stForm"]:has(input[placeholder="Ask Tony anything..."]) {
    position: fixed !important;
    bottom: 0 !important;
    left: calc(21rem + 1px) !important;
    right: 0 !important;
    background: white !important;
    padding: 16px 24px !important;
    border-top: 1px solid #E2E8F0 !important;
    z-index: 1000 !important;
}

/* prevent chat messages from hiding under input */
.block-container {
    padding-bottom: 140px !important;
}
</style>
""", unsafe_allow_html=True)


# ── Session State Init ────────────────────────────────────────────────────────

def init_state():
    defaults = {
        "logged_in":   False,
        "token":       None,
        "user":        None,
        "messages":    [],
        "session_id":  None,
        "login_error": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()


# ── API Helpers ───────────────────────────────────────────────────────────────

def api_login(email: str, password: str) -> dict | None:
    try:
        r = requests.post(
            f"{API_BASE}/api/auth/login",
            json={"email": email, "password": password},
            timeout=10,
        )
        if r.status_code == 200:
            return r.json()
        return {"error": r.json().get("detail", "Login failed.")}
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to backend. Is the server running?"}
    except Exception as e:
        return {"error": str(e)}


def api_chat(message: str) -> dict | None:
    try:
        r = requests.post(
            f"{API_BASE}/api/chat/query",
            json={
                "message":         message,
                "session_id":      st.session_state.session_id,
                "include_sources": True,
            },
            headers={"Authorization": f"Bearer {st.session_state.token}"},
            timeout=120,
        )
        if r.status_code == 200:
            return r.json()
        # Try to parse error detail
        try:
            detail = r.json().get("detail", f"HTTP {r.status_code}")
        except Exception:
            detail = f"HTTP {r.status_code}: {r.text[:200]}"
        return {"error": detail}
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to backend. Is uvicorn running on port 8000?"}
    except requests.exceptions.Timeout:
        return {"error": "Request timed out. The LLM is taking too long — try again."}
    except Exception as e:
        return {"error": str(e)}


def api_clear_history() -> bool:
    try:
        requests.delete(
            f"{API_BASE}/api/chat/history",
            params={"session_id": st.session_state.session_id},
            headers={"Authorization": f"Bearer {st.session_state.token}"},
            timeout=10,
        )
        return True
    except:
        return False


# ── Login Page ────────────────────────────────────────────────────────────────

def render_login():
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("""
        <div style="text-align:center; margin-bottom: 2rem;">
            <div class="finsolve-logo" style="font-size:2.2rem;">FinSolve AI</div>
            <div class="finsolve-tagline">Internal Intelligence Platform</div>
        </div>
        """, unsafe_allow_html=True)

        with st.form("login_form"):
            st.markdown("**Email Address**")
            email = st.text_input("", placeholder="you@finsolve.com", label_visibility="collapsed")

            st.markdown("**Password**")
            password = st.text_input("", placeholder="••••••••", type="password", label_visibility="collapsed")

            st.markdown("<br>", unsafe_allow_html=True)
            submit = st.form_submit_button("Sign In →", use_container_width=True)

        if submit:
            if not email or not password:
                st.error("Please enter both email and password.")
            else:
                with st.spinner("Authenticating..."):
                    result = api_login(email.strip(), password.strip())

                if result and "error" not in result:
                    st.session_state.logged_in  = True
                    st.session_state.token      = result["access_token"]
                    st.session_state.user       = result
                    st.session_state.session_id = f"sess_{result['user_id']}_{int(time.time())}"
                    st.session_state.messages   = []
                    st.rerun()
                else:
                    err = result.get("error", "Login failed.") if result else "Login failed."
                    st.error(f"❌ {err}")

        # Demo credentials hint
        st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style="font-size:0.75rem; color:#94A3B8; text-align:center; line-height:2;">
            <b style="color:#64748B;">Demo Accounts</b><br>
            peter.pandey@finsolve.com &nbsp;/&nbsp; clevel123<br>
            alice@finsolve.com &nbsp;/&nbsp; finance123<br>
            bob@finsolve.com &nbsp;/&nbsp; hr123<br>
            carol@finsolve.com &nbsp;/&nbsp; marketing123<br>
            dave@finsolve.com &nbsp;/&nbsp; eng123
        </div>
        """, unsafe_allow_html=True)


# ── Sidebar ───────────────────────────────────────────────────────────────────

def render_sidebar():
    user = st.session_state.user

    with st.sidebar:
        st.markdown('<div class="finsolve-logo">FinSolve AI</div>', unsafe_allow_html=True)
        st.markdown('<div class="finsolve-tagline">Internal Intelligence</div>', unsafe_allow_html=True)

        # User badge
        st.markdown(f"""
        <div class="user-badge">
            <div class="name">{user['name']}</div>
            <div class="role-tag">{user.get('role_label', user['role'])}</div>
        </div>
        """, unsafe_allow_html=True)

        # Accessible depts
        st.markdown("<div style='font-size:0.72rem; color:#475569; text-transform:uppercase; letter-spacing:1px; margin-bottom:6px;'>Data Access</div>", unsafe_allow_html=True)
        dept_pills = " ".join([
            f'<span class="dept-pill">{d.upper()}</span>'
            for d in user["depts"]
        ])
        st.markdown(f"<div>{dept_pills}</div>", unsafe_allow_html=True)

        st.markdown("<div class='divider' style='margin:1.2rem 0'></div>", unsafe_allow_html=True)

        # Suggested questions
        st.markdown("<div style='font-size:0.72rem; color:#64748B; text-transform:uppercase; letter-spacing:1.5px; margin-bottom:8px;'>Try asking...</div>", unsafe_allow_html=True)

        suggestions = _get_suggestions(user["role"])
        for s in suggestions:
            if st.button(s, use_container_width=True, key=f"sug_{s[:20]}"):
                _send_message(s)
                st.rerun()

        st.markdown("<div class='divider' style='margin:1.2rem 0'></div>", unsafe_allow_html=True)

        # Actions
        col1, col2 = st.columns(2)
        with col1:
            if st.button(" Clear", use_container_width=True):
                api_clear_history()
                st.session_state.messages = []
                st.rerun()
        with col2:
            if st.button(" Logout", use_container_width=True):
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                init_state()
                st.rerun()

        # Stats
        st.markdown("<div class='divider' style='margin:1.2rem 0'></div>", unsafe_allow_html=True)
        total = len([m for m in st.session_state.messages if m["role"] == "user"])
        st.markdown(f"""
        <div style="font-size:0.72rem; color:#475569; text-align:center;">
            {total} message{'s' if total != 1 else ''} this session
        </div>
        """, unsafe_allow_html=True)


def _get_suggestions(role: str) -> list[str]:
    base = ["What are the company policies?", "Who should I contact for support?"]
    extras = {
        "c_level":     ["Show Q3 financial summary", "What's the headcount by dept?", "Marketing campaign ROI?"],
        "finance":     ["What's our Q3 revenue?", "Show expense breakdown", "Budget vs actuals?"],
        "hr":          ["What's the leave policy?", "How many employees joined this year?", "Payroll schedule?"],
        "marketing":   ["Campaign performance this quarter?", "Top lead sources?", "Ad spend breakdown?"],
        "engineering": ["Current sprint status?", "Any open incidents?", "Deployment schedule?"],
        "employee":    ["What are office hours?", "How do I apply for leave?"],
    }
    return (extras.get(role, []) + base)[:4]


# ── Chat Page ─────────────────────────────────────────────────────────────────

def render_chat():
    render_sidebar()

    user = st.session_state.user

    # Header
    st.markdown(f"""
    <div class="chat-header">Hello, {user['name'].split()[0]}</div>
    <div class="chat-subheader">Ask me anything about FinSolve — I'll only show you what you're authorised to see.</div>
    """, unsafe_allow_html=True)

    # Welcome card if no messages
    if not st.session_state.messages:
        st.markdown("""
        <div style="display:flex; align-items:center; justify-content:center; min-height:55vh;">
            <div class="welcome-card">
                <h2>Tony is ready...</h2>
                <p>Your intelligent RAG-powered assistant.<br>
                Ask about policies, reports, team data, or anything in your knowledge base.</p>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Chat history
        # Chat history
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(f"""
            <div style="display:flex; justify-content:flex-end; margin: 8px 0;">
                <div>
                    <div class="msg-user">{msg['content']}</div>
                    <div class="msg-time">{msg.get('time','')}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        elif msg["role"] == "assistant":
            denied = msg.get("access_denied", False)
            bubble_class = "msg-denied" if denied else "msg-assistant"

            st.markdown(f"""
            <div style="display:flex; justify-content:flex-start; margin: 8px 0 2px 0;">
                <div style="max-width:82%;">
                    <div class="{bubble_class}">{msg['content']}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            latency  = msg.get("latency_ms", 0)
            chunks   = msg.get("retrieved_chunks", 0)
            t        = msg.get("time", "")

            st.markdown(
                f'<div style="font-size:0.7rem;color:#94A3B8;padding-left:4px;margin-bottom:6px;">'
                f'⚡ {latency}ms &nbsp;|&nbsp; 📦 {chunks} chunks &nbsp;&nbsp;|&nbsp; {t}</div>',
                unsafe_allow_html=True
            )

    # Scroll anchor
    st.markdown('<div id="chat-bottom"></div>', unsafe_allow_html=True)

    # Auto-scroll
    st.markdown("""
    <script>
    const chatBottom = document.getElementById("chat-bottom");
    if (chatBottom) {
        chatBottom.scrollIntoView({behavior: "instant"});
    }
    </script>
    """, unsafe_allow_html=True)

    # Spacer
    st.markdown("<div style='height:90px'></div>", unsafe_allow_html=True)

    # Input
    with st.form("chat_form", clear_on_submit=True):
        col1, col2 = st.columns([6, 1])
        with col1:
            user_input = st.text_input(
                "",
                placeholder="Ask Tony anything...",
                label_visibility="collapsed",
            )
        with col2:
            send = st.form_submit_button("Send →", use_container_width=True)

    if send and user_input.strip():
        _send_message(user_input.strip())
        st.rerun()


def _send_message(message: str):
    """Add user message, call API, store response."""
    now = datetime.now().strftime("%H:%M")

    # Add user message
    st.session_state.messages.append({
        "role":    "user",
        "content": message,
        "time":    now,
    })

    # Call backend
    with st.spinner("Tony is thinking..."):
        result = api_chat(message)

    if result and "error" not in result:
        st.session_state.messages.append({
            "role":             "assistant",
            "content":          result["answer"],
            "sources":          result.get("sources", []),
            "latency_ms":       result.get("latency_ms", 0),
            "retrieved_chunks": result.get("retrieved_chunks", 0),
            "model_used":       result.get("model_used", ""),
            "access_denied":    result.get("access_denied", False),
            "time":             now,
        })
    else:
        err = result.get("error", "Unknown error") if result else "No response from server."
        st.session_state.messages.append({
            "role":    "assistant",
            "content": f"⚠️ Error: {err}",
            "time":    now,
        })


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    if st.session_state.logged_in and st.session_state.token:
        render_chat()
    else:
        render_login()


if __name__ == "__main__":
    main()