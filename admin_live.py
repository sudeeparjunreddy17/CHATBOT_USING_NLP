import json

def load_kb():
    try:
        with open("knowledge_base.json","r") as f:
            return json.load(f)
    except:
        return {}

def save_kb(kb):
    with open("knowledge_base.json","w") as f:
        json.dump(kb,f,indent=2)

import streamlit as st
import firebase_admin
from firebase_admin import credentials, db
from datetime import datetime

# ---------- FIREBASE ----------
if not firebase_admin._apps:
    cred = credentials.Certificate("firebase_key.json")
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://nlp-rule-based-chatbot-default-rtdb.firebaseio.com/'
    })

st.title("🛠 Customer Support Panel")

ref = db.reference("support_chats")
chats = ref.get() or {}

# ---------- SHOW WAITING USERS ----------
st.subheader("🟡 Waiting Requests")

for chat_id, chat in chats.items():

    if chat.get("status") == "waiting":

        first_msg = list(chat["messages"].values())[0]["text"]

        st.write(f"💬 {first_msg}")

        if st.button(f"Join Chat {chat_id}"):

            ref.child(chat_id).update({
                "status": "active"
            })

            st.session_state.active_chat = chat_id
            st.rerun()

# ---------- ACTIVE CHAT ----------
if "active_chat" in st.session_state:

    chat_id = st.session_state.active_chat
    chat = ref.child(chat_id).get()

    st.divider()
    st.subheader("💬 Live Chat")

    messages = chat.get("messages", {})

    # Show chat messages
    for msg in messages.values():

        if msg["sender"] == "user":
            st.markdown(f"**User:** {msg['text']}")
        else:
            st.markdown(f"**You:** {msg['text']}")

    # Input box
    reply = st.text_input("Type your reply")

    if st.button("Send Reply"):

    # ---------- GET ORIGINAL QUESTION ----------
        messages = chat.get("messages", {})
    first_msg = list(messages.values())[0]["text"]

    # ---------- PREPROCESS ----------
    import re
    def preprocess(text):
        text = text.lower()
        text = re.sub(r'[^a-z\s]', '', text)
        return text.strip()

    # ---------- LOAD KB ----------
    kb = load_kb()

    # ---------- SAVE TO KB ----------
    kb[preprocess(first_msg)] = reply

    save_kb(kb)

    # ---------- SEND MESSAGE ----------
    ref.child(chat_id).child("messages").push({
        "sender": "admin",
        "text": reply,
        "time": datetime.now().strftime("%I:%M %p")
    })

    st.success("Reply sent & learned ✅")

    st.rerun()