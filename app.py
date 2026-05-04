from streamlit_autorefresh import st_autorefresh
import streamlit as st
import json
import re
import threading
import os
from datetime import datetime
from rapidfuzz import fuzz
from streamlit_autorefresh import st_autorefresh
import firebase_admin
from firebase_admin import credentials, db

if not firebase_admin._apps:
    cred = credentials.Certificate("firebase_key.json")
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://nlp-rule-based-chatbot-default-rtdb.firebaseio.com/'
    })
# ---------- Speech ----------
def speak(text): 
    def run():
        os.system(f'say -v Samantha "{text}"')
    threading.Thread(target=run).start()

# ---------- Greeting ----------
def get_greeting():
    hour = datetime.now().hour
    time_now = datetime.now().strftime("%I:%M %p")

    if hour < 12:
        return "Good Morning ☀️", time_now
    elif hour < 18:
        return "Good Afternoon 🌤️", time_now
    else:
        return "Good Evening 🌙", time_now

# ---------- Files ----------
def load_kb():
    try:
        return json.load(open("knowledge_base.json"))
    except:
        return {}

def save_kb(kb):
    json.dump(kb, open("knowledge_base.json","w"), indent=2)

def load_history():
    try:
        return json.load(open("chat_history.json"))
    except:
        return []

def save_history(h):
    json.dump(h, open("chat_history.json","w"), indent=2)

def load_visits():
    try:
        return json.load(open("visits.json"))
    except:
        return {"visits":0}

def save_visits(v):
    json.dump(v, open("visits.json","w"))

# ---------- NLP ----------
def preprocess(text):
    return re.sub(r'[^a-z\s]', '', text.lower()).strip()

def get_response(user_input, kb):
    user_input = preprocess(user_input)
    best_match, best_score = None, 0

    for q, a in kb.items():
        score = fuzz.token_sort_ratio(user_input, preprocess(q))
        if score > best_score:
            best_score = score
            best_match = a

    return best_match if best_score > 60 else None

# ---------- Setup ----------
st.set_page_config(page_title="SR University Bot", layout="wide")

# ---------- GLOBAL CSS ----------
st.markdown("""
<style>
.user {text-align:right;}
.bot {text-align:left;}

.bubble {
    display:inline-block;
    padding:10px;
    border-radius:12px;
    margin:5px;
    max-width:70%;
    word-wrap: break-word;
}

.user-bubble {background:#4CAF50;color:white;}
.bot-bubble {background:#2b2b2b;color:white;}

@media (max-width: 768px) {
    .bubble {
        max-width: 90% !important;
        font-size: 14px;
        padding: 8px;
    }
}
</style>
""", unsafe_allow_html=True)

kb = load_kb() 
history = load_history()

visits = load_visits()
visits["visits"] += 1
save_visits(visits)

greeting, time_now = get_greeting()

# ---------- Session ----------
if "chat" not in st.session_state:
    st.session_state.chat = []
if "chat_id" not in st.session_state:
    st.session_state.chat_id = None

if "current_chat_id" not in st.session_state:
    st.session_state.current_chat_id = None

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None

# ---------- Sidebar ----------
st.sidebar.title("SR University Bot")
st.sidebar.write("Active Users: 1")

if st.sidebar.button("➕ New Chat"):
    new_chat = {
        "chat_id": f"chat_{len(history)+1}",
        "title": "New Chat",
        "messages": [],
        "pinned": False
    }
    history.append(new_chat)
    save_history(history)

    st.session_state.chat = []
    st.session_state.current_chat_id = new_chat["chat_id"]
    st.rerun()

search = st.sidebar.text_input("🔍 Search chats")

st.sidebar.subheader("📂 My Chats")

sorted_chats = sorted(history, key=lambda x: x.get("pinned", False), reverse=True)

for chat_block in sorted_chats:

    if not chat_block.get("messages"):
        continue

    title = chat_block.get("title", "Chat")

    if search.lower() not in title.lower():
        continue

    pin_icon = "📌" if chat_block.get("pinned") else ""

    with st.sidebar.expander(f"{pin_icon} {title[:30]}"):

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("Open", key=f"open_{chat_block['chat_id']}"):
                st.session_state.chat = [
                    (m["role"], m["text"], "") for m in chat_block["messages"]
                ]
                st.session_state.current_chat_id = chat_block["chat_id"]
                st.rerun()

        with col2:
            if st.button(pin_icon, key=f"pin_{chat_block['chat_id']}"):
                chat_block["pinned"] = not chat_block.get("pinned", False)
                save_history(history)
                st.rerun()

        with col3:
            if st.button("🗑", key=f"delete_{chat_block['chat_id']}"):
                history.remove(chat_block)
                save_history(history)
                st.session_state.chat = []
                st.session_state.current_chat_id = None
                st.rerun()

# ---------- NAVBAR ----------
nav1, nav2 = st.columns([10, 1])

with nav1:
    st.markdown("### 🎓 SR University Admissions Assistant")

with nav2:
    dark_mode = st.toggle("🌙", key="dark_mode")

# ---------- Dark Mode ----------
if dark_mode:
    st.markdown("""
    <style>
    .stApp {background-color:#0e1117 !important;color:white;}
    section[data-testid="stSidebar"] {background-color:#161b22 !important;}
    textarea, input {background:#1e1e1e !important;color:white !important;}
    </style>
    """, unsafe_allow_html=True)

# ---------- Welcome ----------
if len(st.session_state.chat) == 0:
    st.markdown(f"""
    <div style="text-align:center;margin-top:80px;">
    <h1>SR University Admissions Assistant</h1>
    <h3>{greeting}</h3>
    <p>Current Time : {time_now}</p>
    </div>
    """, unsafe_allow_html=True)

    welcome = f"{greeting}! 👋\n\nI am the official SR University Admissions Assistant.\n\nHow can I help you today?"
    st.session_state.chat.append(("bot", welcome, time_now))

# ---------- Chat UI ----------
for sender, msg, t in st.session_state.chat:
    if sender == "user":
        st.markdown(f'<div class="user"><div class="bubble user-bubble">{msg}</div></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="bot"><div class="bubble bot-bubble">{msg}</div></div>', unsafe_allow_html=True)

# ---------- FAQ DATA ----------
faq_data = {
    "Why Study at SRU ?": """• 50 Years of Academic Excellence  
• 5 Lakhs+ Alumni Across the Globe  
• 450+ Ph.D Faculty Members  

• 1200+ Placements in 2025  
• Highest Package: 51 LPA (Microsoft)  
• Highest Internship: 1.25 LPM (Microsoft)  

• Ranked #7 Private University in India  
• Global Rank Band: 801–1000""",

    "University Rankings": """• NIRF Ranking: 91st in Engineering (India)  

• THE Impact Rankings: 50th Rank (SDGs)  

• NBA Accreditation: Tier 1  
  (All B.Tech Programs)  

• UI Green Metric Ranking: 23rd in India""",

    "Programs": """• CSE (AI & ML)  
• CSE (Cybersecurity)  
• CSE (Data Science)  
• CSE (AR/VR)  
• CSE (Robotics & Automation)  

• ECE (VLSI, Robotics)  
• EEE (Renewable Energy, EV, Robotics)  

• Mechanical Engineering  
• Civil Engineering  

Also Available:  
• Business  
• Agriculture  
• B.Sc  
• B.Com  
• BCA""",

    "Infrastructure": """• University Library  
• Sports & Gym  
• Hostel Facilities  
• Dining Hall  
• Green Campus  
• SRiX Innovation Center  
• Canteen""",

    "Address": """SR University  
Ananthasagar, Hasanparthy  
Warangal - 506371  
Telangana, India"""
}

# ---------- FAQ BUTTONS ----------
st.markdown("### 💡 Quick Help")

faq_order = [
    "Why Study at SRU ?",
    "University Rankings",
    "Programs",
    "Infrastructure",
    "Address"
]

faq_cols = st.columns(5)

for i, key in enumerate(faq_order):
    if faq_cols[i].button(key):

        answer = faq_data[key]
        current_time = datetime.now().strftime("%I:%M %p")

        # Show in chat
        st.session_state.chat.append(("user", key, current_time))
        st.session_state.chat.append(("bot", answer, current_time))

        # Save to history
        current_chat = next(
            (c for c in history if c["chat_id"] == st.session_state.current_chat_id),
            None
        )

        if current_chat is None:
            current_chat = {
                "chat_id": f"chat_{len(history)+1}",
                "title": key[:30],
                "messages": []
            }
            history.append(current_chat)
            st.session_state.current_chat_id = current_chat["chat_id"]

        current_chat["messages"].append({"role": "user", "text": key})
        current_chat["messages"].append({"role": "bot", "text": answer})

        save_history(history)
        st.rerun()

# ---------- Input ----------
user_input = st.chat_input("Message...")

# ---------- Handle Input ----------
if user_input:

    time_now = datetime.now().strftime("%I:%M %p")
    st.session_state.chat.append(("user", user_input, time_now))
    st.session_state.last_user_question = user_input


    answer = get_response(user_input, kb)

    current_chat = next(
        (c for c in history if c.get("chat_id") == st.session_state.current_chat_id),
        None
    )

    if current_chat is None:
        current_chat = {
            "chat_id": f"chat_{len(history)+1}",
            "title": "New Chat",
            "messages": []
        }
        history.append(current_chat)
        st.session_state.current_chat_id = current_chat["chat_id"]

    current_chat["messages"].append({"role":"user","text":user_input})

    if current_chat.get("title") == "New Chat":
        current_chat["title"] = user_input[:30]

    # ✅ CASE 1: BOT KNOWS ANSWER
    if answer:
        st.session_state.chat.append(("bot", answer, time_now))
        speak(answer)
        current_chat["messages"].append({"role":"bot","text":answer})

   # ✅ CASE 2: UNKNOWN → SEND TO FIREBASE
    else:
        # 1. Update UI to show connection and agent joined
        st.session_state.chat.append(("bot", "Connecting to support...", time_now))
        
        agent_joined_msg = "One of our customer service agents has joined the chat to assist you."
        st.session_state.chat.append(("bot", agent_joined_msg, time_now))
        
        # 2. Print to Terminal for debugging
        print("ONE OF OUR CUSTOMER SERVICE AGENT HAS JOINED THE CHAT TO ASSIST YOU")

        # 3. Push data to Firebase
        chat_ref = db.reference("support_chats").push({
            "status": "waiting",
            "messages": {
                "msg1": {
                    "sender": "user",
                    "text": user_input,
                    "time": time_now
                }
            }
        })

        st.session_state.chat_id = chat_ref.key

    save_history(history)
    st.rerun()
# ---------- LIVE SUPPORT LISTENER ----------
# ---------- LIVE CHAT RECEIVE ----------
# ---------- LIVE SUPPORT LISTENER ----------
if st.session_state.get("chat_id"):

    st_autorefresh(interval=2000, key="chat_refresh")  # auto refresh

    chat = db.reference("support_chats").child(st.session_state.chat_id).get()

    if chat:

        messages = chat.get("messages", {})

        for key in messages:
            msg = messages[key]

            # ✅ ONLY ADMIN MESSAGES
            if msg["sender"] == "admin":

                # ✅ AVOID DUPLICATES
                if msg["text"] not in [m[1] for m in st.session_state.chat]:

                    # ---------- SHOW MESSAGE ----------
                    st.session_state.chat.append((
                        "bot",
                        msg["text"],
                        msg["time"]
                    ))

                    # ---------- SAVE TO KNOWLEDGE BASE ----------
                    kb = load_kb()

                    user_q = st.session_state.get("last_user_question")

                    if user_q and msg["sender"] == "admin":

                     clean_q = preprocess(user_q)

                    # avoid overwriting same answer again
                    if clean_q not in kb:
                        kb[clean_q] = msg["text"]
                        save_kb(kb)
                        kb=load_kb

                        print("✅ SAVED TO KB:", clean_q, "->", msg["text"])