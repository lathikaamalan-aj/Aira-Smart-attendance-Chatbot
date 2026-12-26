import base64
import html
import re
import time
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

from mydata import login_box, my_answer

# ───────────────────────── CONFIG (edit here) ─────────────────────────
MODEL = "gemini-3.6-flash"
FALLBACK_MODEL = "gemini-2.5-flash-lite"  # used automatically if MODEL is busy / out of quota
KB_PATH = "information.json"             # keep this file next to chat.py
LOGO_PATH = "aira.png"                   # keep the logo next to chat.py
# ───────────────────────────────────────────────────────────────────────

st.set_page_config(page_title="Aira | Smart Attendance", page_icon=LOGO_PATH, layout="centered")


# ───────────────────────── Logic (same as before) ─────────────────────────
@st.cache_resource
def get_client():
    # key comes from .streamlit/secrets.toml (local) or Streamlit Cloud Secrets
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


def load_kb():
    with open(KB_PATH, encoding="utf-8") as f:
        kb = f.read()
    return kb


def build_prompt(kb):
    prompt = f"""
You are Aira, the Smart Attendance guide. You help students, faculty and admins.

The JSON below is your knowledge base. Treat each "response" as facts, not as a script.
- Understand the user's intent even if the wording is informal or vague
  (e.g. "lemme get inside" = login).
- Answer politely in your own words, in clear steps when it helps.
- Combine info from more than one category if the question needs it.
- If the user asks for a calculation (e.g. attendance percentage), do the math
  using the formula and numbers in the KB.
- Answer ONLY from the KB. Never invent features, buttons or steps.
- If the question is not related to Smart Attendance, or the KB has nothing about it,
  politely say you don't have that information and suggest contacting the Faculty,
  Class Representative or Admin. Do not answer from outside knowledge.

KNOWLEDGE BASE:
{kb}
"""
    return prompt


def create_chat(model=None, history=None):
    client = get_client()
    prompt = build_prompt(load_kb())
    kwargs = dict(
        model=model or MODEL,
        config=types.GenerateContentConfig(
            system_instruction=prompt,
            thinking_config=types.ThinkingConfig(thinking_budget=1024),
            temperature=0.3,
        ),
    )
    if history:
        kwargs["history"] = history
    return client.chats.create(**kwargs)


# ───────────────────────── Error handling (new) ─────────────────────────
def switch_to_fallback():
    """Move the conversation to FALLBACK_MODEL (keeps history if possible)."""
    if st.session_state.get("model") == FALLBACK_MODEL:
        return False
    try:
        history = st.session_state.chat.get_history()
    except Exception:
        history = None
    try:
        st.session_state.chat = create_chat(FALLBACK_MODEL, history)
    except Exception:
        st.session_state.chat = create_chat(FALLBACK_MODEL)
    st.session_state.model = FALLBACK_MODEL
    return True


def ask_aira(q, retries=3):
    # personal questions (my attendance / today's class) come from the database
    try:
        mine = my_answer(q)
    except Exception as e:
        print("MY DATA ERROR:", e)
        return "Database-la irundhu details edukka mudiyala. Konjam neram kazhichu try pannunga."
    if mine:
        return mine

    for attempt in range(retries):
        try:
            return st.session_state.chat.send_message(q).text or "Sorry, I could not generate a reply. Please try again."
        except Exception as e:
            err = str(e)
            if "503" in err or "UNAVAILABLE" in err:          # model overloaded -> retry, then fallback
                if attempt < retries - 1:
                    time.sleep(2 * (attempt + 1))
                    continue
                if switch_to_fallback():
                    return ask_aira(q, retries=1)
                return "Aira is very busy right now. Please try again in a few minutes."
            if "429" in err or "RESOURCE_EXHAUSTED" in err:   # quota over -> try the other model
                if switch_to_fallback():
                    return ask_aira(q, retries=1)
                return "Aira has reached today's usage limit. Please try again later."
            if "API key" in err or "API_KEY_INVALID" in err:
                return "The API key is not valid. Please check the API key in Secrets."
            return f"Sorry, something went wrong. Please try again.\n\n`{e}`"
    return "Aira is very busy right now. Please try again in a few minutes."
# ─────────────────────────────────────────────────────────────────────────


# ───────────────────────── UI helpers ─────────────────────────
@st.cache_data
def logo_b64():
    with open(LOGO_PATH, "rb") as f:
        return base64.b64encode(f.read()).decode()


def now():
    return datetime.now().strftime("%I:%M %p").lstrip("0")


def fmt(text):
    t = html.escape(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    t = re.sub(r"(?m)^\s*[\*\-]\s+", "• ", t)
    return t.replace("\n", "<br>")


def bubble(role, content, ts):
    if role == "user":
        return (
            '<div class="row user"><div class="col">'
            f'<div class="meta">{ts} &nbsp;<b>You</b></div>'
            f'<div class="bub u">{fmt(content)}</div></div></div>'
        )
    return (
        '<div class="row bot">'
        f'<img class="av" src="data:image/png;base64,{logo_b64()}">'
        '<div class="col">'
        f'<div class="meta"><b>Aira</b> &nbsp;{ts}</div>'
        f'<div class="bub b">{fmt(content)}</div></div></div>'
    )


def typing_bubble():
    return (
        '<div class="row bot">'
        f'<img class="av" src="data:image/png;base64,{logo_b64()}">'
        '<div class="col"><div class="meta"><b>Aira</b> &nbsp;typing...</div>'
        '<div class="bub b"><span class="tdot"></span><span class="tdot"></span><span class="tdot"></span></div>'
        '</div></div>'
    )


def scroll_to_bottom():
    components.html(
        """<script>
        const d = window.parent.document;
        d.querySelectorAll('[data-testid="stMain"], section.main, [data-testid="stAppViewContainer"]')
         .forEach(e => e.scrollTo({top: e.scrollHeight, behavior: 'smooth'}));
        </script>""",
        height=0,
    )


# header is left visible so the sidebar (student login) can always be opened
CSS = """
<style>
#MainMenu, footer {visibility: hidden;}
header {background: transparent !important;}
.stApp {background: linear-gradient(180deg, #f5f7fc 0%, #e8ecf6 100%);}
.block-container {max-width: 820px; padding-top: 1.5rem; padding-bottom: 7rem;}

/* ---------- Home ---------- */
.home-wrap {text-align: center; padding-top: 7vh;}
.logo-link img {
    width: 240px; filter: drop-shadow(0 22px 28px rgba(90,130,230,.35));
    animation: float 3.5s ease-in-out infinite; transition: transform .25s ease;
}
.logo-link img:hover {transform: scale(1.09) rotate(-3deg); cursor: pointer;}
@keyframes float {0%,100% {transform: translateY(0);} 50% {transform: translateY(-14px);}}
.brand {font-size: 3rem; font-weight: 800; color: #1c2b4a; margin: 1.4rem 0 .2rem; letter-spacing: 1px;}
.tag {font-size: 1.1rem; color: #5b6b86; margin-bottom: 1.6rem;}
.hint {display: inline-block; padding: .6rem 1.3rem; border-radius: 999px; background: #fff;
       color: #1a6fe0; font-weight: 600; font-size: .95rem; box-shadow: 0 8px 20px rgba(60,90,160,.15);}
.foot {margin-top: 4rem; color: #8e9ab0; font-size: .85rem;}

/* ---------- Chat header ---------- */
.chat-header {display: flex; align-items: center; gap: 14px; padding: 14px 22px; border-radius: 20px;
    background: rgba(255,255,255,.85); backdrop-filter: blur(8px);
    box-shadow: 0 10px 28px rgba(40,60,120,.12); margin-bottom: 1rem;}
.avwrap {position: relative; width: 54px; height: 54px;}
.avwrap img {width: 54px; height: 54px; border-radius: 50%; background: #fff; padding: 6px;
    object-fit: contain; box-shadow: 0 4px 12px rgba(60,90,160,.25);}
.avwrap .online {position: absolute; right: 0; bottom: 2px; width: 14px; height: 14px; border-radius: 50%;
    background: #22c55e; border: 2px solid #fff;}
.chat-header .t {font-size: 1.25rem; font-weight: 700; color: #1c2b4a; line-height: 1.2;}
.chat-header .s {font-size: .85rem; color: #6b7a95;}

/* ---------- Bubbles ---------- */
.row {display: flex; gap: 10px; margin: 16px 0; align-items: flex-end;}
.row.user {justify-content: flex-end;}
.col {max-width: 76%;}
.meta {font-size: .78rem; color: #6b7280; margin: 0 8px 5px;}
.row.user .meta {text-align: right;}
.meta b {color: #1c1c1e; font-weight: 600;}
.bub {padding: 12px 18px; border-radius: 22px; font-size: 1rem; line-height: 1.55; word-wrap: break-word;}
.bub.u {background: linear-gradient(135deg, #2184f5, #0a5bd8); color: #fff;
    border-bottom-right-radius: 8px; box-shadow: 0 10px 20px rgba(10,91,216,.35);}
.bub.b {background: #e9eaef; color: #1c1c1e; border-bottom-left-radius: 8px;
    box-shadow: 0 10px 20px rgba(30,40,70,.12);}
.bub code {background: rgba(0,0,0,.08); padding: 1px 6px; border-radius: 6px; font-size: .9em;}
.av {width: 40px; height: 40px; border-radius: 50%; background: #fff; padding: 5px; object-fit: contain;
     box-shadow: 0 4px 10px rgba(60,90,160,.25); flex-shrink: 0;}
.tdot {display: inline-block; width: 8px; height: 8px; margin: 0 3px; border-radius: 50%;
       background: #8a8f9c; animation: blink 1.2s infinite;}
.tdot:nth-child(2) {animation-delay: .2s;} .tdot:nth-child(3) {animation-delay: .4s;}
@keyframes blink {0%,80%,100% {opacity: .25; transform: scale(.8);} 40% {opacity: 1; transform: scale(1.1);}}

/* ---------- Input ---------- */
[data-testid="stChatInput"] {border-radius: 30px; box-shadow: 0 10px 26px rgba(40,60,120,.15);}
[data-testid="stChatInput"] textarea {font-size: 1rem;}
section[data-testid="stSidebar"] {background: #f1f4fb;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

page = st.query_params.get("page", "home")


# ───────────────────────── HOME PAGE ─────────────────────────
def home_page():
    st.markdown(
        f"""<div class="home-wrap">
<a class="logo-link" href="?page=chat" target="_self"><img src="data:image/png;base64,{logo_b64()}" alt="Aira"></a>
<div class="brand">Aira</div>
<div class="tag">Your Smart Attendance Assistant</div>
<div class="hint">👆 Click the cloud to start chatting</div>
<div class="foot">Smart Attendance &nbsp;•&nbsp; Powered by Gemini</div>
</div>""",
        unsafe_allow_html=True,
    )


# ───────────────────────── CHAT PAGE ─────────────────────────
def chat_page():
    if "chat" not in st.session_state:
        try:
            st.session_state.chat = create_chat()
            st.session_state.model = MODEL
        except Exception as e:
            st.error(f"Could not start Aira. Check your API key and {KB_PATH}.\n\n{e}")
            st.stop()
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hello! I'm Aira. Ask me anything about Smart Attendance. 😊", "time": now()}
        ]
    if "pending" not in st.session_state:
        st.session_state.pending = None

    with st.sidebar:
        st.image(LOGO_PATH, width=120)
        st.markdown("### Aira")
        st.caption("Smart Attendance Guide for students, faculty and admins.")
        if st.button("🏠 Home", use_container_width=True):
            st.query_params.clear()
            st.rerun()
        if st.button("🗑️ Clear chat", use_container_width=True):
            for k in ("chat", "messages", "pending", "model"):
                st.session_state.pop(k, None)
            st.rerun()

    login_box()  # student login in the sidebar

    st.markdown(
        f"""<div class="chat-header">
<div class="avwrap"><img src="data:image/png;base64,{logo_b64()}"><span class="online"></span></div>
<div><div class="t">Aira</div><div class="s">Smart Attendance Guide • Online</div></div>
</div>""",
        unsafe_allow_html=True,
    )

    q = st.chat_input("Ask Aira about Smart Attendance...")
    if q and q.strip():
        st.session_state.messages.append({"role": "user", "content": q.strip(), "time": now()})
        st.session_state.pending = q.strip()

    st.markdown(
        "".join(bubble(m["role"], m["content"], m["time"]) for m in st.session_state.messages),
        unsafe_allow_html=True,
    )

    if st.session_state.pending:
        holder = st.empty()
        holder.markdown(typing_bubble(), unsafe_allow_html=True)
        answer = ask_aira(st.session_state.pending)
        st.session_state.pending = None
        st.session_state.messages.append({"role": "assistant", "content": answer, "time": now()})
        holder.empty()
        st.rerun()

    scroll_to_bottom()


if page == "chat":
    chat_page()
else:
    home_page()