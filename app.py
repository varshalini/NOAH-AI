"""NOAH AI - Intelligence Beyond Imagination."""
import json
import os
import uuid
from datetime import datetime
from pathlib import Path

import groq
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="NOAH AI", page_icon="🤖", layout="wide")

HISTORY = Path(__file__).with_name("chats.json")
PERSONAS = {
    "Balanced": "Be clear, friendly and accurate.",
    "Professional": "Be formal, precise and concise.",
    "Creative": "Be imaginative and offer fresh ideas.",
    "Teacher": "Explain simply, step by step, with examples.",
    "Coder": "Act as a senior engineer. Give complete, working code.",
}
SUGGESTIONS = [
    ("💻 Coding Assistant", "Help me write and debug Python code."),
    ("🧠 Knowledge Explorer", "Explain complex topics in simple language."),
    ("✍️ Creative Writer", "Help me create professional content."),
    ("🚀 Productivity Assistant", "Help me organize my work and ideas."),
]
LOGO = """<svg width="44" height="44" viewBox="0 0 48 48" class="logo">
<defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#22d3ee"/>
<stop offset="1" stop-color="#8b5cf6"/></linearGradient></defs>
<path d="M24 2 43 13v22L24 46 5 35V13Z" fill="url(#g)"/>
<path d="M16 33V15l16 18V15" stroke="#fff" stroke-width="4" fill="none"
 stroke-linecap="round" stroke-linejoin="round"/></svg>"""


# ---------- state and storage ----------
def new_chat():
    cid = uuid.uuid4().hex[:8]
    st.session_state.chats[cid] = {"title": "New chat", "messages": []}
    st.session_state.current = cid
    st.session_state.editing = None


def load_chats():
    try:
        return json.loads(HISTORY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_chats():
    if st.session_state.get("save_history", True):
        try:
            HISTORY.write_text(json.dumps(st.session_state.chats), encoding="utf-8")
        except OSError:
            st.toast("Could not save chat history.")


def delete_chat(cid):
    st.session_state.chats.pop(cid, None)
    if not st.session_state.chats:
        new_chat()
    elif cid == st.session_state.current:
        st.session_state.current = list(st.session_state.chats)[-1]
    save_chats()


def clear_all():
    st.session_state.chats = {}
    new_chat()
    HISTORY.unlink(missing_ok=True)


def message(role, content):
    return {"role": role, "content": content,
            "time": datetime.now().strftime("%d %b, %H:%M")}


def submit(text):
    text = text.strip()
    if not text:
        return
    chat = st.session_state.chats[st.session_state.current]
    if not chat["messages"]:
        chat["title"] = text[:32]
    chat["messages"].append(message("user", text))
    st.session_state.generate = True


if "chats" not in st.session_state:
    st.session_state.chats = load_chats()
    st.session_state.generate = False
    st.session_state.editing = None
    if st.session_state.chats:
        st.session_state.current = list(st.session_state.chats)[-1]
    else:
        new_chat()


# ---------- Groq ----------
@st.cache_resource
def get_client(key):
    return groq.Groq(api_key=key, timeout=60, max_retries=2)


@st.cache_data(ttl=3600, show_spinner=False)
def list_models(key):
    """Ask Groq which models exist now, so no name goes out of date."""
    skip = ("whisper", "tts", "guard", "orpheus")
    ids = [m.id for m in get_client(key).models.list().data]
    return sorted(i for i in ids if not any(s in i.lower() for s in skip))


api_key = os.getenv("GROQ_API_KEY", "").strip()
models, api_error = [], None
if not api_key:
    api_error = "Add GROQ_API_KEY to your .env file, then restart the app."
else:
    try:
        models = list_models(api_key)
    except groq.AuthenticationError:
        api_error = "Groq rejected the API key. Check GROQ_API_KEY in .env."
    except groq.APIError:
        api_error = "Could not reach Groq. Check your connection and reload."


# ---------- sidebar ----------
with st.sidebar:
    st.markdown(f'<div class="brand">{LOGO}<b>NOAH AI</b></div>', unsafe_allow_html=True)
    st.button("➕ New chat", on_click=new_chat, use_container_width=True, type="primary")
    query = st.text_input("Search chats", placeholder="Title or message").lower()
    st.caption("Recent conversations")
    for cid, chat in reversed(list(st.session_state.chats.items())):
        text = chat["title"] + " ".join(m["content"] for m in chat["messages"])
        if query not in text.lower():
            continue
        left, right = st.columns([5, 1])
        mark = "● " if cid == st.session_state.current else ""
        if left.button(mark + chat["title"], key=f"open_{cid}", use_container_width=True):
            st.session_state.current = cid
            st.session_state.editing = None
            st.rerun()
        right.button("🗑", key=f"del_{cid}", on_click=delete_chat, args=(cid,))

    with st.expander("⚙️ Settings"):
        theme = st.radio("Theme", ["Dark", "Light"], horizontal=True)
        accent = st.color_picker("Accent color", "#3b82f6")
        size = st.slider("Font size", 13, 22, 16)
        preferred = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
        model = st.selectbox(
            "Model", models,
            index=models.index(preferred) if preferred in models else 0)
        persona = st.selectbox("Personality", list(PERSONAS))
        temperature = st.slider("Temperature", 0.0, 1.5, 0.7, 0.1)
        max_tokens = st.slider("Max response tokens", 256, 8192, 2048, 256)
        st.toggle("Save chat history", True, key="save_history")
        st.button("Clear all conversations", on_click=clear_all)

    with st.expander("✨ Explore features"):
        st.write("Streaming replies, stop, regenerate, edit, search and export.")
    with st.expander("ℹ️ About NOAH AI"):
        st.write("Intelligence Beyond Imagination. Built with Python and Streamlit.")
    st.markdown('<span class="dot"></span> Powered by Groq AI', unsafe_allow_html=True)


# ---------- styling ----------
bg, fg, card = (("#070b1f", "#e8ecff", "rgba(255,255,255,.06)") if theme == "Dark"
                else ("#f3f5ff", "#141936", "rgba(255,255,255,.85)"))
css = """<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700&display=swap');
.stApp {background:linear-gradient(-45deg,BG,BG,#8b5cf633,#22d3ee22);
  background-size:300% 300%; animation:drift 18s ease infinite; background-color:BG}
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3
  {color:FG; font-family:'Sora',sans-serif}
.stApp p, .stApp li {font-size:SIZEpx}
[data-testid="stSidebar"], [data-testid="stBottom"] > div,
[data-testid="stHeader"] {background:BG}
.stButton button, .stDownloadButton button, [data-testid="stPopover"] button,
[data-testid="stExpander"], input, textarea, [data-baseweb="select"] > div,
[data-testid="stChatInput"] > div
  {background:CARD !important; color:FG !important; border-color:ACCENT66 !important;
   border-radius:14px; transition:.2s}
.stButton button:hover {border-color:ACCENT !important; box-shadow:0 0 16px ACCENT88;
  transform:translateY(-2px)}
.stButton button[kind="primary"]
  {background:linear-gradient(90deg,ACCENT,#8b5cf6) !important}
.stButton button[kind="primary"] p {color:#fff}
[data-testid="stChatMessage"] {background:CARD; border:1px solid ACCENT44;
  border-radius:18px; backdrop-filter:blur(12px); animation:fade .4s}
[class*="st-key-usr"] [data-testid="stChatMessage"] {flex-direction:row-reverse;
  margin-left:auto; max-width:80%;
  background:linear-gradient(120deg,ACCENT55,#8b5cf655)}
.brand {display:flex; gap:12px; align-items:center; font-size:26px}
.logo {filter:drop-shadow(0 0 10px #22d3ee)}
.dot {display:inline-block; width:9px; height:9px; border-radius:50%;
  background:#22c55e; animation:pulse 1.5s infinite}
::-webkit-scrollbar {width:8px}
::-webkit-scrollbar-thumb {background:ACCENT; border-radius:8px}
@keyframes drift {50% {background-position:100% 100%}}
@keyframes fade {from {opacity:0; transform:translateY(8px)}}
@keyframes pulse {50% {box-shadow:0 0 0 6px #22c55e33}}
@media (max-width:640px) {[class*="st-key-usr"] [data-testid="stChatMessage"]
  {max-width:100%}}
@media (prefers-reduced-motion:reduce) {* {animation:none !important}}
</style>"""
for token, value in {"BG": bg, "FG": fg, "CARD": card,
                     "ACCENT": accent, "SIZE": str(size)}.items():
    css = css.replace(token, value)
st.markdown(css, unsafe_allow_html=True)


# ---------- main ----------
chat = st.session_state.chats[st.session_state.current]
msgs = chat["messages"]
status = "Offline" if api_error else "Online"
head, new_col, clear_col = st.columns([6, 1, 1])
head.markdown(
    f'<div class="brand">{LOGO}<div><b>NOAH AI</b><br><small>Intelligence Beyond '
    f'Imagination. <span class="dot"></span> {status}</small></div></div>',
    unsafe_allow_html=True)
new_col.button("New", on_click=new_chat, use_container_width=True, key="top_new")
if clear_col.button("Clear", use_container_width=True):
    msgs.clear()
    chat["title"] = "New chat"
    st.session_state.generate = False
    save_chats()
if api_error:
    st.error(api_error)

if not msgs:
    st.title("Hello! I'm NOAH AI.")
    st.write("Your intelligent companion for ideas, knowledge, creativity, and innovation.")
    cols = st.columns(2)
    for i, (title, prompt) in enumerate(SUGGESTIONS):
        cols[i % 2].button(f"{title}\n\n{prompt}", key=f"s{i}", on_click=submit,
                           args=(prompt,), use_container_width=True,
                           disabled=bool(api_error))

for i, m in enumerate(msgs):
    is_user = m["role"] == "user"
    with st.container(key=f"{'usr' if is_user else 'bot'}_{i}"):
        with st.chat_message(m["role"], avatar="🧑" if is_user else "🤖"):
            st.markdown(m["content"] or "_Stopped before a reply arrived._")
            st.caption(m["time"])
            if not is_user:
                with st.popover("📋 Copy"):
                    st.code(m["content"], language="markdown", wrap_lines=True)
            elif st.button("✏️ Edit", key=f"edit_{i}"):
                st.session_state.editing = i
            if is_user and st.session_state.editing == i:
                edited = st.text_area("Edit message", m["content"], key=f"box_{i}")
                if st.button("Save and resend", key=f"resend_{i}") and edited.strip():
                    del msgs[i:]
                    st.session_state.editing = None
                    submit(edited)
                    st.rerun()

prompt = st.chat_input("Message NOAH AI", max_chars=12000, disabled=bool(api_error))
if prompt:
    submit(prompt)
    st.rerun()

# ---------- generate ----------
if st.session_state.generate and msgs and msgs[-1]["role"] == "user" and not api_error:
    st.session_state.generate = False
    system = ("You are NOAH AI, an intelligent, professional, respectful assistant. "
              "Use Markdown and fenced code blocks. Admit uncertainty. "
              + PERSONAS[persona])
    history = [{"role": "system", "content": system}] + [
        {"role": m["role"], "content": m["content"]}
        for m in msgs[-20:] if m["content"]]
    reply = message("assistant", "")
    msgs.append(reply)  # stored first, so Stop keeps the partial text
    stop = st.empty()
    stop.button("⏹ Stop generating")  # a click reruns and ends the stream
    with st.chat_message("assistant", avatar="🤖"):
        box = st.empty()
        box.markdown("NOAH AI is typing…")
        error = None
        try:
            stream = get_client(api_key).chat.completions.create(
                model=model, messages=history, temperature=temperature,
                max_completion_tokens=max_tokens, stream=True)
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    reply["content"] += chunk.choices[0].delta.content
                    box.markdown(reply["content"] + " ▌")
        except groq.RateLimitError:
            error = "Rate limit reached. Wait a minute, then press Regenerate."
        except groq.APIConnectionError:
            error = "Connection lost. Check your network and press Regenerate."
        except groq.APIError:
            error = "Groq could not answer. Try another model or fewer tokens."
    stop.empty()
    if not reply["content"]:
        msgs.remove(reply)
        error = error or "No text came back. Raise max tokens and regenerate."
    save_chats()
    if error:
        st.error(error)
    else:
        st.rerun()

# ---------- actions ----------
save_chats()
if msgs:
    a, b, c = st.columns(3)
    if a.button("🔄 Regenerate", use_container_width=True, disabled=bool(api_error)):
        if msgs[-1]["role"] == "assistant":
            msgs.pop()
        st.session_state.generate = True
        st.rerun()
    export = f"# {chat['title']}\n\n" + "\n\n".join(
        f"**{m['role'].title()}** ({m['time']})\n\n{m['content']}" for m in msgs)
    b.download_button("⬇️ Markdown", export, "noah_chat.md", use_container_width=True)
    c.download_button("⬇️ TXT", export, "noah_chat.txt", use_container_width=True)