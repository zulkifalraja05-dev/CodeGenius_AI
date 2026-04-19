"""
CodeGenius AI — Single-file Streamlit chatbot.
Run:  streamlit run app.py
Requires: pip install streamlit groq

FIXES applied:
  1. Chat input text now visible — dark bg + light text via -webkit-text-fill-color
  2. Groq API key is hardcoded in call_groq() — works automatically in background
"""

import json
import hashlib
import os
import re
import time

import streamlit as st

# ══════════════════════════════════════════════
# PAGE CONFIG  — must be FIRST Streamlit call
# ══════════════════════════════════════════════
st.set_page_config(
    page_title="CodeGenius AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════
# CONSTANTS
# ══════════════════════════════════════════════
MODELS = {
    "⚡ Fast (8B)": "llama-3.1-8b-instant",
    "🔥 Powerful (70B)": "llama-3.3-70b-versatile",
    "🔥 Mixtral 8x7B  (Creative)": "mixtral-8x7b-32768",
}

MODES = {
    "💬 Chat":       "chat",
    "🔴 Fix Bugs":   "error",
    "🟢 Improve":    "improve",
    "🟣 Generate":   "generate",
    "📖 Explain":    "explain",
    "🔍 Review":     "review",
    "📝 Document":   "document",
    "🧪 Test":       "test",
    "🔄 Convert":    "convert",
}

MODE_META = {
    "chat":     {"icon": "💬", "color": "#2196f3", "bg": "#0a1a2e", "desc": "General AI assistant"},
    "error":    {"icon": "🔴", "color": "#ef5350", "bg": "#2d1a1a", "desc": "Debug & fix bugs"},
    "improve":  {"icon": "🟢", "color": "#4caf50", "bg": "#0d2018", "desc": "Optimise your code"},
    "generate": {"icon": "🟣", "color": "#ab47bc", "bg": "#1a0d2a", "desc": "Build from scratch"},
    "explain":  {"icon": "📖", "color": "#42a5f5", "bg": "#0a1a2e", "desc": "Step-by-step guide"},
    "review":   {"icon": "🔍", "color": "#ffa726", "bg": "#2a1a00", "desc": "Code quality review"},
    "document": {"icon": "📝", "color": "#26c6da", "bg": "#001a1e", "desc": "Auto-generate docs"},
    "test":     {"icon": "🧪", "color": "#66bb6a", "bg": "#0a200a", "desc": "Write unit tests"},
    "convert":  {"icon": "🔄", "color": "#ec407a", "bg": "#2a001a", "desc": "Convert languages"},
}

SYSTEM_PROMPTS = {
    "chat": (
        "You are CodeGenius AI, an expert programming assistant. "
        "Answer concisely and helpfully. Use markdown and code blocks when relevant."
    ),
    "error": (
        "You are an expert Python debugger. Find ALL bugs and return:\n"
        "1. The corrected code inside a ```python block.\n"
        "2. A bullet-point list explaining every fix."
    ),
    "improve": (
        "You are a senior Python engineer. Return:\n"
        "1. An improved version inside a ```python block.\n"
        "2. A bullet-point list of every improvement and why."
    ),
    "generate": (
        "You are an expert Python developer. Generate clean, well-commented, "
        "production-quality code based on the user description. "
        "Return the code in a ```python block then a brief explanation."
    ),
    "explain": (
        "You are a patient Python teacher. Explain the code step by step "
        "in plain English with analogies. Format clearly with headings."
    ),
    "review": (
        "You are a senior code reviewer. Review the provided code and return:\n"
        "1. Overall quality score (1-10)\n"
        "2. Security issues found\n"
        "3. Performance concerns\n"
        "4. Best practices violations\n"
        "5. Specific actionable improvements with examples."
    ),
    "document": (
        "You are a technical writer and Python expert. Generate comprehensive documentation:\n"
        "1. Module/function docstrings in Google style\n"
        "2. Inline comments for complex logic\n"
        "3. A README-style overview\n"
        "Return the fully documented code in a ```python block."
    ),
    "test": (
        "You are a Python testing expert. Generate comprehensive unit tests:\n"
        "1. Use pytest framework\n"
        "2. Cover happy path, edge cases, and error cases\n"
        "3. Include fixtures and mocks where needed\n"
        "Return tests in a ```python block with brief explanations."
    ),
    "convert": (
        "You are a polyglot programming expert. Convert the provided code to the target language "
        "specified by the user. Return:\n"
        "1. The converted code in the appropriate code block\n"
        "2. Key differences and gotchas between the languages."
    ),
}

QUICK_PROMPTS = {
    "chat":     ["How does a transformer work?", "What is Big-O notation?", "Explain async/await"],
    "error":    ["Fix the IndexError in my list loop", "Debug API call returning None", "Fix this TypeError"],
    "improve":  ["Optimise with list comprehension", "Add proper error handling", "Make this more Pythonic"],
    "generate": ["Create a REST API with FastAPI", "Build a CSV reader & analyser", "Make a CLI todo app"],
    "explain":  ["Explain this recursion", "What does this decorator do?", "Walk through this class"],
    "review":   ["Review this function for security", "Check my code quality", "Find performance issues"],
    "document": ["Add docstrings to my functions", "Generate README for my module", "Comment this complex code"],
    "test":     ["Write tests for my function", "Generate edge case tests", "Create pytest fixtures"],
    "convert":  ["Convert Python to JavaScript", "Rewrite in TypeScript", "Port this to Go"],
}

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.json")


# ══════════════════════════════════════════════
# CSS  — dark futuristic theme
# ══════════════════════════════════════════════
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

/* ── Base — blue/black theme ── */
html, body, [data-testid="stAppViewContainer"] {
    background: #020b18 !important;
    color: #e0eeff !important;
    font-family: 'Outfit', sans-serif !important;
}
[data-testid="stMain"]  { background: #020b18 !important; }
#MainMenu, footer, header { visibility: hidden; }
[data-testid="stToolbar"]   { display: none !important; }
[data-testid="stDecoration"]{ display: none !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #040f1e !important;
    border-right: 1px solid #0d2a4a !important;
}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, #1565c0, #0d47a1) !important;
    color: #fff !important; border: none !important;
    border-radius: 10px !important;
    font-family: 'Outfit', sans-serif !important;
    font-weight: 600 !important;
    transition: all .2s !important;
    box-shadow: 0 4px 14px rgba(21,101,192,.3) !important;
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 24px rgba(21,101,192,.55) !important;
    background: linear-gradient(135deg, #1976d2, #1565c0) !important;
}

/* ── Inputs & textareas ── */
.stTextInput > div > div > input,
.stPasswordInput > div > div > input,
.stTextArea > div > textarea {
    background: #061525 !important;
    background-color: #061525 !important;
    border: 1px solid #0d2a4a !important;
    border-radius: 10px !important;
    color: #e0eeff !important;
    -webkit-text-fill-color: #e0eeff !important;
    caret-color: #2196f3 !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: .82rem !important;
}
.stTextInput > div > div > input::placeholder,
.stPasswordInput > div > div > input::placeholder,
.stTextArea > div > textarea::placeholder {
    color: #3a6080 !important;
    -webkit-text-fill-color: #3a6080 !important;
    opacity: 1 !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > textarea:focus {
    border-color: #2196f3 !important;
    box-shadow: 0 0 0 3px rgba(33,150,243,.2) !important;
}

/* ── Selectbox ── */
.stSelectbox > div > div {
    background: #061525 !important;
    border: 1px solid #0d2a4a !important;
    border-radius: 10px !important;
    color: #e0eeff !important;
}

/* ── Radio ── */
.stRadio > div > label {
    background: #061525 !important;
    border: 1px solid #0d2a4a !important;
    border-radius: 8px !important;
    padding: 6px 12px !important;
    transition: all .15s !important;
    color: #e0eeff !important;
}
.stRadio > div > label:has(input:checked) {
    border-color: #2196f3 !important;
    background: #0a2240 !important;
}

/* ── Chat messages ── */
[data-testid="stChatMessage"] > div {
    background: #061525 !important;
    border: 1px solid #0d2a4a !important;
    border-radius: 14px !important;
    padding: 14px 18px !important;
}
[data-testid="stChatMessageContent"] p {
    color: #c8ddf0 !important;
    line-height: 1.75 !important;
    font-size: .91rem !important;
    font-weight: 400 !important;
    letter-spacing: .01em !important;
}
[data-testid="stChatMessageContent"] h1,
[data-testid="stChatMessageContent"] h2,
[data-testid="stChatMessageContent"] h3 {
    color: #e0eeff !important;
    font-weight: 600 !important;
    letter-spacing: -.2px !important;
    margin-top: 1.1em !important;
}
[data-testid="stChatMessageContent"] strong {
    color: #d4e8ff !important;
    font-weight: 600 !important;
}
[data-testid="stChatMessageContent"] li {
    color: #b8cfe8 !important;
    font-size: .9rem !important;
    line-height: 1.7 !important;
    font-weight: 400 !important;
}
[data-testid="stChatMessageContent"] code {
    background: #0a1e35 !important;
    color: #7ec8e3 !important;
    border-radius: 5px !important;
    padding: 1px 6px !important;
    font-size: .83rem !important;
    font-weight: 400 !important;
}

/* ── Code blocks ── */
pre, code { font-family: 'JetBrains Mono', monospace !important; }
.stCode, pre {
    background: #030e1c !important;
    border: 1px solid #0d2a4a !important;
    border-radius: 10px !important;
    font-size: .82rem !important;
    line-height: 1.65 !important;
}

/* ── Chat input box ── */
[data-testid="stBottom"],
[data-testid="stBottom"] > div {
    background: #020b18 !important;
}
[data-testid="stChatInput"],
[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] > div > div {
    background: #061525 !important;
    border: 1.5px solid #0d2a4a !important;
    border-radius: 14px !important;
}
[data-testid="stChatInput"] textarea,
div[data-testid="stChatInput"] textarea,
[data-testid="stBottom"] textarea,
section[data-testid="stBottom"] textarea {
    background: #061525 !important;
    background-color: #061525 !important;
    color: #e0eeff !important;
    -webkit-text-fill-color: #e0eeff !important;
    caret-color: #2196f3 !important;
    font-family: 'Outfit', sans-serif !important;
    font-size: .92rem !important;
    border: none !important;
    outline: none !important;
}
[data-testid="stChatInput"] textarea::placeholder,
[data-testid="stBottom"] textarea::placeholder {
    color: #2a5070 !important;
    -webkit-text-fill-color: #2a5070 !important;
    opacity: 1 !important;
}
[data-testid="stChatInput"] button {
    background: #1565c0 !important;
    border: none !important;
    border-radius: 8px !important;
    color: #fff !important;
}

/* ── Metrics ── */
[data-testid="stMetric"] {
    background: #040d1a !important;
    border: 1px solid #0d2a4a !important;
    border-radius: 10px !important;
    padding: 12px 14px !important;
}
[data-testid="stMetricLabel"] {
    color: #4a6a8a !important;
    font-size: .72rem !important;
    font-weight: 500 !important;
    letter-spacing: .04em !important;
    text-transform: uppercase !important;
}
[data-testid="stMetricValue"] {
    color: #c8ddf0 !important;
    font-size: 1.35rem !important;
    font-weight: 500 !important;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background: #040d1a !important;
    border-radius: 10px !important;
    padding: 3px !important; gap: 3px !important;
    border: 1px solid #0d2a4a !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important; color: #3a6080 !important;
    border-radius: 7px !important;
    font-family: 'Outfit', sans-serif !important;
    font-weight: 500 !important;
    font-size: .83rem !important;
    letter-spacing: .02em !important;
}
.stTabs [aria-selected="true"] {
    background: #0e2d50 !important;
    color: #a8ccee !important;
    font-weight: 600 !important;
}

/* ── Divider & scrollbar ── */
hr { border-color: #0d2a4a !important; }
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: #020b18; }
::-webkit-scrollbar-thumb { background: #0d2a4a; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #1565c0; }

/* ── Auth page animations ── */
@keyframes fadeUp     { from{opacity:0;transform:translateY(20px)} to{opacity:1;transform:translateY(0)} }
@keyframes slideRight { from{opacity:0;transform:translateX(40px)} to{opacity:1;transform:translateX(0)} }
@keyframes gridMove   { to{background-position:40px 40px} }
@keyframes gemPulse   { 0%,100%{box-shadow:0 0 24px rgba(21,101,192,.5)} 50%{box-shadow:0 0 40px rgba(33,150,243,.7)} }
@keyframes progressFill{ from{width:0} to{width:100%} }

/* ── Auth card (success screen) ── */
.auth-card {
    background: rgba(4,15,30,.97);
    border: 1px solid #0d2a4a;
    border-radius: 20px;
    padding: 40px 36px;
    box-shadow: 0 32px 80px rgba(0,0,0,.7), 0 0 0 1px rgba(21,101,192,.15);
    max-width: 440px;
    margin: 0 auto;
    animation: fadeUp .5s ease;
}
.logo-gem {
    width:52px; height:52px;
    background: linear-gradient(135deg, #1565c0, #42a5f5);
    border-radius: 16px; display:flex; align-items:center; justify-content:center;
    font-size:22px; margin-bottom:24px;
    animation: gemPulse 3s ease-in-out infinite;
}
.auth-title { font-size:2rem; font-weight:800; color:#e0eeff; letter-spacing:-1px; line-height:1.1; margin-bottom:6px; }
.auth-sub   { font-size:.85rem; color:#4a80b0; margin-bottom:28px; line-height:1.5; }
.progress-bar  { height:3px; background:#0d2a4a; border-radius:2px; overflow:hidden; margin-top:20px; }
.progress-fill { height:100%; background:linear-gradient(90deg,#1565c0,#42a5f5); border-radius:2px; animation:progressFill 1.8s linear forwards; }

/* ── Chat header ── */
.chat-header {
    display:flex; align-items:center; gap:14px;
    padding:18px 0 16px;
    border-bottom: 1px solid #0d2a4a;
    margin-bottom: 16px;
}
.chat-logo {
    width:44px; height:44px;
    background: linear-gradient(135deg, #1565c0, #42a5f5);
    border-radius:13px; display:flex; align-items:center; justify-content:center;
    font-size:20px; flex-shrink:0;
    box-shadow: 0 4px 20px rgba(21,101,192,.4);
}

a { color:#42a5f5 !important; }

/* ── Mode Cards ── */
.mode-card {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    border-radius: 12px;
    border: 1.5px solid transparent;
    cursor: pointer;
    margin-bottom: 6px;
    transition: all .2s;
    background: #061525;
    font-family: 'Outfit', sans-serif;
}
.mode-card:hover { transform: translateX(4px); filter: brightness(1.15); }
.mode-card.active { border-color: currentColor; background: #0a1e35; box-shadow: 0 0 12px rgba(33,150,243,.2); }
.mode-icon { font-size: 1.2rem; flex-shrink: 0; }
.mode-info { flex: 1; }
.mode-name { font-size: .88rem; font-weight: 700; color: #e0eeff; line-height: 1.2; }
.mode-desc { font-size: .70rem; color: #4a80b0; margin-top: 1px; }
.mode-badge {
    font-size: .6rem; font-weight: 700; padding: 2px 7px;
    border-radius: 20px; text-transform: uppercase; letter-spacing: .5px;
    flex-shrink: 0;
}

/* ── Auto-scroll anchor ── */
#chat-bottom { height: 1px; }

/* ── Quick prompt pills ── */
.stButton > button[data-testid] { border-radius: 20px !important; }
</style>
"""

AUTH_PAGE_CSS = """
<style>
/* Full-width layout */
[data-testid="stAppViewContainer"] > .main > .block-container {
    max-width: 100% !important;
    padding: 0 !important;
    margin: 0 !important;
}
[data-testid="stAppViewContainer"] > .main { padding: 0 !important; }

/* Remove gap between columns, stretch to match height */
[data-testid="stHorizontalBlock"] {
    gap: 0 !important;
    align-items: stretch !important;
}

/* Left column styling — no fixed min-height, fills naturally */
[data-testid="stHorizontalBlock"] > div:first-child {
    background: linear-gradient(135deg, #020b18 0%, #051530 100%) !important;
    padding: 60px 50px 40px !important;
}

/* Right column styling */
[data-testid="stHorizontalBlock"] > div:last-child {
    background: #040f1e !important;
    padding: 60px 50px 40px !important;
}

/* Make both columns same height by stretching inner stVerticalBlock */
[data-testid="stHorizontalBlock"] > div > [data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stHorizontalBlock"] > div > div[data-testid="stVerticalBlock"] {
    height: 100% !important;
}

@keyframes gridMove { to { background-position: 40px 40px; } }

/* Left panel content styles */
.lp-wrap { max-width: 460px; text-align: center; width: 100%; margin: 0 auto; }
.lp-logo {
    width: 100px; height: 100px;
    background: linear-gradient(135deg, #1565c0, #42a5f5);
    border-radius: 24px;
    display: flex; align-items: center; justify-content: center;
    font-size: 48px; margin: 0 auto 20px;
    box-shadow: 0 20px 60px rgba(108,85,245,.4);
    animation: gemPulse 3s ease-in-out infinite;
}
.lp-brand { font-size:.85rem; font-weight:700; color:#42a5f5; letter-spacing:2px; text-transform:uppercase; margin-bottom:10px; }
.lp-title { font-size:2.8rem; font-weight:800; color:#e0eeff; margin-bottom:14px; line-height:1.15; letter-spacing:-1px; }
.lp-sub   { font-size:1rem; color:#4a80b0; margin-bottom:36px; line-height:1.6; }
.lp-features { text-align:left; width:100%; }
.lp-feature {
    display:flex; align-items:flex-start; gap:14px;
    margin-bottom:14px; padding:14px 16px;
    background:rgba(4,20,40,.6); border-radius:12px;
    border:1px solid rgba(21,101,192,.15);
}
.lp-feature-icon {
    width:40px; height:40px; flex-shrink:0;
    background:linear-gradient(135deg,#1565c0,#42a5f5);
    border-radius:10px; display:flex; align-items:center; justify-content:center; font-size:18px;
}
.lp-feature h3 { color:#e0eeff; font-size:.93rem; font-weight:600; margin:0 0 3px; }
.lp-feature p  { color:#4a80b0; font-size:.80rem; margin:0; line-height:1.4; }
.lp-tagline { margin-top:28px; font-size:.92rem; font-style:italic; color:#42a5f5; }

/* Footer credit */
.lp-footer {
    margin-top: 36px;
    padding-top: 20px;
    border-top: 1px solid rgba(21,101,192,.2);
    font-size: .75rem;
    color: #3a3a6a;
    text-align: center;
    letter-spacing: .5px;
}
.lp-footer span { color: #42a5f5; font-weight: 600; }

/* Right panel header */
.rp-icon {
    width:52px; height:52px;
    background:linear-gradient(135deg,#1565c0,#42a5f5);
    border-radius:16px; display:flex; align-items:center; justify-content:center;
    font-size:22px; margin-bottom:18px;
    animation:gemPulse 3s ease-in-out infinite;
}
.rp-title { font-size:1.85rem; font-weight:800; color:#e0eeff; letter-spacing:-.5px; margin-bottom:6px; }
.rp-sub   { font-size:.85rem; color:#4a80b0; line-height:1.5; margin-bottom:28px; }
</style>
"""


# ══════════════════════════════════════════════
# AUTH HELPERS
# ══════════════════════════════════════════════
def _hash(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()

def _load_users() -> dict:
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def _save_users(u: dict):
    with open(DATA_FILE, "w") as f:
        json.dump(u, f, indent=2)

def do_signup(username, email, password):
    u, e = username.strip().lower(), email.strip().lower()
    if len(u) < 3:          return False, "Username must be ≥ 3 characters."
    if "@" not in e:        return False, "Enter a valid email."
    if len(password) < 6:  return False, "Password must be ≥ 6 characters."
    users = _load_users()
    if u in users:                                       return False, "Username taken."
    if any(v.get("email") == e for v in users.values()): return False, "Email already registered."
    users[u] = {"email": e, "password": _hash(password)}
    _save_users(users)
    return True, "Account created!"

def do_signin(username, password):
    u     = username.strip().lower()
    users = _load_users()
    if u not in users:                           return False, "Username not found."
    if users[u]["password"] != _hash(password): return False, "Incorrect password."
    st.session_state["auth"]     = True
    st.session_state["username"] = u
    st.session_state["email"]    = users[u]["email"]
    return True, "Welcome back!"

def do_signout():
    for k in ["auth", "username", "email", "messages", "total_msgs"]:
        st.session_state.pop(k, None)


# ══════════════════════════════════════════════
def call_groq(mode: str, prompt: str, model_label: str) -> str:
    try:
        from groq import Groq
    except ImportError:
        return "❌ `groq` not installed — run: pip install groq"

    # ── API key hardcoded — works automatically in background ──
    GROQ_API_KEY = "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"

    model_id = MODELS.get(model_label, list(MODELS.values())[0])
    system   = SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS["chat"])

    try:
        client = Groq(api_key=GROQ_API_KEY)

        resp = client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=0.35,
            max_tokens=2800,
        )

        return resp.choices[0].message.content

    except Exception as exc:
        return f"❌ groq API error: {exc}"
# ══════════════════════════════════════════════
# CODE UTILITIES
# ══════════════════════════════════════════════
def extract_code(text: str):
    pat  = re.compile(r"```(?:python)?\s*\n?([\s\S]*?)```", re.IGNORECASE)
    code = (pat.findall(text) or [""])[0].strip()
    expl = re.sub(r"\n{3,}", "\n\n", pat.sub("", text).strip())
    return code, expl

def syntax_check(code: str):
    if not code.strip(): return False, "No code"
    try:
        compile(code, "<>", "exec"); return True, "OK"
    except SyntaxError as e:
        return False, f"Line {e.lineno}: {e.msg}"

def code_stats(code: str) -> dict:
    return {
        "Lines":     len(code.splitlines()),
        "Functions": len(re.findall(r"^def ", code, re.M)),
        "Classes":   len(re.findall(r"^class ", code, re.M)),
    }


# ══════════════════════════════════════════════
# SESSION STATE INIT
# ══════════════════════════════════════════════
_DEFAULTS = {
    "auth":               False,
    "username":           "",
    "email":              "",
    "auth_page":          "signup",
    "signup_done":        False,
    "presign":            "",
    "messages":           [],
    "total_msgs":         0,
}
for _k, _v in _DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v


# ══════════════════════════════════════════════
# INJECT CSS
# ══════════════════════════════════════════════
st.markdown(CSS, unsafe_allow_html=True)


# ══════════════════════════════════════════════
# AUTH GATE
# ══════════════════════════════════════════════
if not st.session_state["auth"]:
    st.markdown(AUTH_PAGE_CSS, unsafe_allow_html=True)

    # ══ LEFT PANEL HTML (pure markup, no widgets) ══════════════════════
    LEFT_HTML = """
    <div class="lp-wrap">
      <div class="lp-logo">🧠</div>
      <p class="lp-brand">CodeGenius AI (ChatBot)</p>
      <h1 class="lp-title">Welcome Back</h1>
      <p class="lp-sub">Sign in to continue your journey<br>or create a new account — it's free!</p>
      <div class="lp-features">
        <div class="lp-feature">
          <div class="lp-feature-icon">⚡</div>
          <div><h3>Fast &amp; Secure</h3><p>Your data is always protected</p></div>
        </div>
        <div class="lp-feature">
          <div class="lp-feature-icon">⭐</div>
          <div><h3>Personalized</h3><p>Experience built just for you</p></div>
        </div>
        <div class="lp-feature">
          <div class="lp-feature-icon">💖</div>
          <div><h3>Always with you</h3><p>Access your account anywhere</p></div>
        </div>
      </div>
      <p class="lp-tagline">Smooth · Simple · Yours</p>
      <div class="lp-footer">Created by <span>Zulkifal Raja</span></div>
    </div>
    """

    # ══ SIGNUP DONE SUCCESS SCREEN ══════════════════════════════════════
    if st.session_state["auth_page"] == "signup" and st.session_state["signup_done"]:
        st.markdown(f"""
        <div style="display:flex;min-height:100vh;align-items:center;justify-content:center;
             background:#07070e;font-family:'Outfit',sans-serif;">
          <div class="auth-card" style="text-align:center;max-width:420px;">
            <div class="logo-gem" style="margin:0 auto 20px;background:linear-gradient(135deg,#4ade80,#6c55f5);">✅</div>
            <h2 class="auth-title" style="font-size:1.6rem;">Account Created!</h2>
            <p class="auth-sub">Sliding you to sign in as
                <b style="color:#9080f5">{st.session_state["presign"]}</b>…</p>
            <div class="progress-bar"><div class="progress-fill"></div></div>
          </div>
        </div>
        """, unsafe_allow_html=True)
        time.sleep(1.9)
        st.session_state["signup_done"] = False
        st.session_state["auth_page"]   = "signin"
        st.rerun()

    # ══ SPLIT LAYOUT: left col = HTML panel, right col = widgets ════════
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown(LEFT_HTML, unsafe_allow_html=True)

    with col_right:
        # ── SIGN UP ──────────────────────────────────────────────────────
        if st.session_state["auth_page"] == "signup":
            st.markdown("""
            <div class="rp-icon">🧠</div>
            <p class="rp-title">Create Account</p>
            <p class="rp-sub">Join CodeGenius AI — your AI-powered Python coding companion.</p>
            """, unsafe_allow_html=True)

            username = st.text_input("Username", placeholder="your_handle",     key="su_u")
            email    = st.text_input("Email",    placeholder="you@example.com", key="su_e")
            password = st.text_input("Password", placeholder="min. 6 chars",
                                      type="password", key="su_p")

            if st.button("Create Account →", use_container_width=True):
                if username and email and password:
                    ok, msg = do_signup(username, email, password)
                    if ok:
                        st.session_state["signup_done"] = True
                        st.session_state["presign"]     = username.strip().lower()
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("Please fill in all fields.")

            st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
            c1, c2 = st.columns([3, 2])
            with c1:
                st.markdown("<p style='font-size:.82rem;color:#7070a0;padding-top:9px;'>Already have an account?</p>",
                            unsafe_allow_html=True)
            with c2:
                if st.button("Sign In →", use_container_width=True):
                    st.session_state["auth_page"] = "signin"
                    st.rerun()

            st.markdown("""
            <div style='margin-top:36px;padding-top:18px;border-top:1px solid rgba(21,101,192,.2);
                 text-align:center;font-size:.73rem;color:#1a3a5a;letter-spacing:.5px;'>
                Created by <span style='color:#42a5f5;font-weight:600;'>Zulkifal Raja</span>
            </div>
            """, unsafe_allow_html=True)

        # ── SIGN IN ──────────────────────────────────────────────────────
        else:
            came = bool(st.session_state.get("presign"))
            anim = "slideRight .55s cubic-bezier(.77,0,.18,1)" if came else "fadeUp .45s ease"
            st.markdown(f"""
            <div style="animation:{anim};">
              <div class="rp-icon" style="background:linear-gradient(135deg,#0d47a1,#42a5f5);">🔐</div>
              <p class="rp-title">Welcome back</p>
              <p class="rp-sub">Sign in to your account to continue</p>
            </div>
            """, unsafe_allow_html=True)

            default_u = st.session_state.pop("presign", "")
            username  = st.text_input("Username", value=default_u,
                                       placeholder="your_handle", key="si_u")
            password  = st.text_input("Password", placeholder="your password",
                                       type="password", key="si_p")

            if st.button("Sign In →", use_container_width=True):
                if username and password:
                    ok, msg = do_signin(username, password)
                    if ok:
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("Please fill in all fields.")

            st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
            c1, c2 = st.columns([3, 2])
            with c1:
                st.markdown("<p style='font-size:.82rem;color:#7070a0;padding-top:9px;'>No account yet?</p>",
                            unsafe_allow_html=True)
            with c2:
                if st.button("Sign Up →", use_container_width=True):
                    st.session_state["auth_page"] = "signup"
                    st.rerun()

            st.markdown("""
            <div style='margin-top:36px;padding-top:18px;border-top:1px solid rgba(21,101,192,.2);
                 text-align:center;font-size:.73rem;color:#1a3a5a;letter-spacing:.5px;'>
                Created by <span style='color:#42a5f5;font-weight:600;'>Zulkifal Raja</span>
            </div>
            """, unsafe_allow_html=True)

    st.stop()


# ══════════════════════════════════════════════
# MAIN APP
# ══════════════════════════════════════════════

# ── SIDEBAR ─────────────────────────────────
with st.sidebar:
    uname    = st.session_state["username"]
    initials = uname[:2].upper()

    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:12px;
        padding:18px 0 22px;border-bottom:1px solid #1e1e35;margin-bottom:18px;">
      <div style="width:42px;height:42px;border-radius:12px;flex-shrink:0;
          background:linear-gradient(135deg,#1565c0,#42a5f5);
          display:flex;align-items:center;justify-content:center;
          font-weight:700;font-size:15px;color:#fff;">{initials}</div>
      <div>
        <div style="font-weight:700;font-size:.92rem;color:#e0eeff;">{uname}</div>
        <div style="font-size:.72rem;color:#4a80b0;">{st.session_state['email']}</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── MODEL ──
    st.markdown(
        "<p style='font-size:.7rem;font-weight:700;letter-spacing:.7px;"
        "color:#7070a0;text-transform:uppercase;margin-bottom:5px;'>Model</p>",
        unsafe_allow_html=True,
    )
    model = st.selectbox("", list(MODELS.keys()),
                          label_visibility="collapsed", key="model_select")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── MODE — extraordinary cards ──
    st.markdown(
        "<p style='font-size:.7rem;font-weight:700;letter-spacing:.7px;"
        "color:#4a80b0;text-transform:uppercase;margin-bottom:10px;'>Mode</p>",
        unsafe_allow_html=True,
    )

    # Store selected mode in session state
    if "mode_radio" not in st.session_state:
        st.session_state["mode_radio"] = list(MODES.keys())[0]

    for lbl, key in MODES.items():
        meta = MODE_META.get(key, {})
        is_active = st.session_state["mode_radio"] == lbl
        border_style = f"border-color:{meta.get('color','#2196f3')};" if is_active else ""
        bg_style     = f"background:{meta.get('bg','#061525')};" if is_active else ""
        glow         = f"box-shadow:0 0 14px {meta.get('color','#2196f3')}33;" if is_active else ""
        card_html = f"""
        <div class="mode-card {'active' if is_active else ''}"
             style="{border_style}{bg_style}{glow}color:{meta.get('color','#2196f3')};">
          <span class="mode-icon">{meta.get('icon','💬')}</span>
          <div class="mode-info">
            <div class="mode-name">{lbl.split(maxsplit=1)[-1]}</div>
            <div class="mode-desc">{meta.get('desc','')}</div>
          </div>
          <span class="mode-badge"
                style="background:{meta.get('color','#2196f3')}22;color:{meta.get('color','#2196f3')};">
            {'ON' if is_active else ''}
          </span>
        </div>"""
        st.markdown(card_html, unsafe_allow_html=True)
        if st.button(f"{lbl}", key=f"mode_btn_{key}", use_container_width=True,
                     help=meta.get('desc','')):
            st.session_state["mode_radio"] = lbl
            st.session_state["messages"]   = []  # fresh chat on mode switch
            st.rerun()

    mode_label = st.session_state["mode_radio"]
    mode_key   = MODES[mode_label]

    # mode buttons are styled via cards above — hide their default pill appearance
    st.markdown("""
    <style>
    /* Style mode buttons to be invisible overlays behind cards */
    div[data-testid="stVerticalBlock"] .stButton > button[kind="secondary"] {
        position: relative;
        margin-top: -58px !important;
        opacity: 0 !important;
        height: 52px !important;
        z-index: 10;
        cursor: pointer !important;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()

    msgs  = len(st.session_state["messages"])
    total = st.session_state["total_msgs"]
    c1, c2 = st.columns(2)
    c1.metric("Session", msgs // 2)
    c2.metric("Total",   total)

    st.divider()

    if st.button("🗑  Clear Chat", use_container_width=True):
        st.session_state["messages"] = []
        st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)

    if st.button("🚪  Sign Out", use_container_width=True):
        do_signout()
        st.rerun()

    st.markdown("""
    <div style="margin-top:20px;padding-top:16px;border-top:1px solid #1e1e35;
        text-align:center;font-size:.68rem;color:#1a3a5a;line-height:1.8;">
        CodeGenius AI · Groq-powered<br>Llama 3.1 · Llama 3.3 · Mixtral
    </div>""", unsafe_allow_html=True)


# ── HEADER ──────────────────────────────────
_mc = {
    "chat":"#2196f3","error":"#ef5350","improve":"#4caf50",
    "generate":"#ab47bc","explain":"#42a5f5",
    "review":"#ffa726","document":"#26c6da","test":"#66bb6a","convert":"#ec407a"
}
_bg = {
    "chat":"#0a1a2e","error":"#2d1a1a","improve":"#0d2018",
    "generate":"#1a0d2a","explain":"#0a1a2e",
    "review":"#2a1a00","document":"#001a1e","test":"#0a200a","convert":"#2a001a"
}
mc  = _mc.get(mode_key, "#9080f5")
mbg = _bg.get(mode_key, "#1a1535")

st.markdown(f"""
<div class="chat-header">
  <div class="chat-logo">🧠</div>
  <div>
    <h1 style="margin:0;font-family:'Outfit',sans-serif;font-size:1.45rem;
        font-weight:600;color:#d0e4f8;letter-spacing:-.3px;">CodeGenius AI</h1>
    <p style="margin:0;font-size:.78rem;color:#4a80b0;">
        {model.split("(")[0].strip()} ·
        <span style="background:{mbg};color:{mc};padding:2px 9px;
            border-radius:10px;font-size:.72rem;font-weight:600;">{mode_label}</span>
    </p>
  </div>
</div>
""", unsafe_allow_html=True)


# ── QUICK PROMPTS ────────────────────────────
qps = QUICK_PROMPTS.get(mode_key, [])[:3]   # always exactly 3
selected_qp = None

mode_color = _mc.get(mode_key, "#2196f3")

st.markdown(f"""
<style>
.qp-wrap {{
    display: flex;
    gap: 10px;
    margin: 10px 0 18px 0;
    flex-wrap: wrap;
}}
.qp-pill {{
    flex: 1;
    min-width: 180px;
    background: #040d1a;
    border: 1px solid {mode_color}33;
    border-radius: 12px;
    padding: 10px 14px;
    cursor: pointer;
    transition: all .2s;
}}
.qp-pill:hover {{
    border-color: {mode_color}88;
    background: #071828;
    transform: translateY(-1px);
    box-shadow: 0 4px 16px {mode_color}22;
}}
.qp-label {{
    font-size: .68rem;
    font-weight: 600;
    letter-spacing: .07em;
    text-transform: uppercase;
    color: {mode_color};
    margin-bottom: 4px;
}}
.qp-text {{
    font-size: .84rem;
    color: #8aaac8;
    font-family: 'Outfit', sans-serif;
    line-height: 1.35;
    font-weight: 400;
}}
</style>
<div class="qp-wrap">
  {''.join(f'<div class="qp-pill"><div class="qp-label">Suggestion</div><div class="qp-text">{qp}</div></div>' for qp in qps)}
</div>
""", unsafe_allow_html=True)

# Invisible Streamlit buttons behind each pill (same order)
_qp_cols = st.columns(len(qps))
for i, (col, qp) in enumerate(zip(_qp_cols, qps)):
    with col:
        if st.button(qp, key=f"qp_{mode_key}_{i}", use_container_width=True):
            selected_qp = qp

st.markdown("""
<style>
/* Push invisible buttons behind the visual pill cards */
div[data-testid="stHorizontalBlock"]:has(button[kind="secondary"]) {
    margin-top: -78px !important;
    position: relative;
    z-index: 5;
}
div[data-testid="stHorizontalBlock"]:has(button[kind="secondary"]) .stButton > button {
    opacity: 0 !important;
    height: 72px !important;
    border-radius: 12px !important;
    cursor: pointer !important;
}
</style>
""", unsafe_allow_html=True)


# ── CHAT HISTORY ─────────────────────────────
messages = st.session_state["messages"]

for msg in messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant" and msg.get("code"):
            st.markdown(msg["content"] or "_Here is the result:_")
            t1, t2 = st.tabs(["  Code  ", "  Explanation  "])
            with t1:
                ok, err = syntax_check(msg["code"])
                s       = code_stats(msg["code"])
                a, b, c, d = st.columns(4)
                a.metric("Lines", s["Lines"])
                b.metric("Functions", s["Functions"])
                c.metric("Classes", s["Classes"])
                d.metric("Syntax", "✓" if ok else "✗")
                st.code(msg["code"], language="python")
                if not ok: st.error(err)
                st.download_button("Download .py", data=msg["code"],
                                   file_name="codegeniusai.py", mime="text/plain",
                                   key=f"dl_{id(msg)}")
            with t2:
                st.markdown(msg.get("expl") or "_No explanation._")
        else:
            st.markdown(msg["content"])


# Scroll anchor — JS scrolls here after each message
st.markdown('<div id="chat-bottom"></div>', unsafe_allow_html=True)
st.markdown("""
<script>
(function() {
    const el = document.getElementById('chat-bottom');
    if (el) el.scrollIntoView({behavior: 'smooth'});
    // Also scroll the main block container
    const main = window.parent.document.querySelector('.main');
    if (main) main.scrollTop = main.scrollHeight;
})();
</script>
""", unsafe_allow_html=True)

# ── CHAT INPUT ───────────────────────────────
placeholder_map = {
    "chat":     "Ask anything about Python or programming…",
    "error":    "Paste your buggy Python code here…",
    "improve":  "Paste code to improve and optimise…",
    "generate": "Describe what you want to build…",
    "explain":  "Paste the code you want explained…",
    "review":   "Paste your code for a quality review…",
    "document": "Paste code to generate documentation…",
    "test":     "Paste your function/class to test…",
    "convert":  "Paste code + target language (e.g. 'Convert to JavaScript')…",
}

user_input = st.chat_input(placeholder_map.get(mode_key, "Type a message…"))
if not user_input and selected_qp:
    user_input = selected_qp

if user_input:
    with st.chat_message("user"):
        st.markdown(user_input)
    messages.append({"role": "user", "content": user_input, "code": "", "expl": ""})

    with st.chat_message("assistant"):
        with st.spinner("🧠 CodeGenius is thinking…"):
            raw = call_groq(mode_key, user_input, model)

        code, expl = extract_code(raw)

        if code and mode_key != "chat":
            st.markdown(expl or "_Here is the result:_")
            t1, t2 = st.tabs(["  Code  ", "  Explanation  "])
            with t1:
                ok, err = syntax_check(code)
                s       = code_stats(code)
                a, b, c, d = st.columns(4)
                a.metric("Lines", s["Lines"])
                b.metric("Functions", s["Functions"])
                c.metric("Classes", s["Classes"])
                d.metric("Syntax", "✓" if ok else "✗")
                st.code(code, language="python")
                if not ok: st.error(err)
                st.download_button("Download .py", data=code,
                                   file_name="codegeniusai.py", mime="text/plain",
                                   key=f"dl_new_{len(messages)}")
            with t2:
                st.markdown(expl or "_No explanation returned._")
            messages.append({"role":"assistant","content":expl or raw,"code":code,"expl":expl})
        else:
            st.markdown(raw)
            messages.append({"role":"assistant","content":raw,"code":"","expl":""})

    st.session_state["messages"]   = messages
    st.session_state["total_msgs"] = total + 1
    # Auto-scroll to bottom
    st.markdown(
        "<script>window.scrollTo(0, document.body.scrollHeight);</script>",
        unsafe_allow_html=True
    )
    st.rerun()
