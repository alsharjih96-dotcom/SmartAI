
import streamlit as st
from openai import OpenAI
import json
from pathlib import Path
from uuid import uuid4
from datetime import datetime

# إعداد الصفحة
st.set_page_config(
    page_title="Smart AI",
    page_icon="🤖",
    layout="wide"
)

# تصميم الواجهة
st.markdown("""
<style>
.stApp {
    background: #212121;
    color: white;
}
[data-testid="stSidebar"] {
    background: #171717;
}
.stChatMessage {
    border-radius: 15px;
    padding: 12px;
}
.stChatInput {
    border-radius: 20px;
}
h1, h2, h3, p, label {
    color: white;
}
header[data-testid="stHeader"] {
    background: transparent;
}
</style>
""", unsafe_allow_html=True)

# ملف حفظ المحادثات على الكمبيوتر
DATA_FILE = Path(__file__).with_name("smartai_chats.json")

def load_chats():
    try:
        if DATA_FILE.exists():
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}

def save_chats():
    DATA_FILE.write_text(
        json.dumps(st.session_state.chats, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

# تحميل المحادثات
if "chats" not in st.session_state:
    st.session_state.chats = load_chats()

if "active_chat" not in st.session_state:
    st.session_state.active_chat = None

# إنشاء محادثة جديدة
def new_chat():
    chat_id = str(uuid4())
    st.session_state.chats[chat_id] = {
        "title": "محادثة جديدة",
        "messages": [],
        "created": datetime.now().isoformat()
    }
    st.session_state.active_chat = chat_id
    save_chats()

# إنشاء أول محادثة عند الحاجة
if not st.session_state.chats:
    new_chat()

if st.session_state.active_chat not in st.session_state.chats:
    st.session_state.active_chat = next(iter(st.session_state.chats))

# القائمة الجانبية
with st.sidebar:
    st.title("🤖 Smart AI")
    st.caption("مساعدك الذكي")

    if st.button("＋ محادثة جديدة", use_container_width=True):
        new_chat()
        st.rerun()

    st.divider()
    st.subheader("محادثاتك")

    for chat_id, chat in reversed(list(st.session_state.chats.items())):
        if st.button(
            "💬 " + chat["title"][:28],
            key="chat_" + chat_id,
            use_container_width=True
        ):
            st.session_state.active_chat = chat_id
            st.rerun()

    st.divider()

    api_key = st.text_input(
        "مفتاح Groq API",
        type="password",
        key="groq_key"
    )

    if st.button("🗑️ حذف المحادثة الحالية", use_container_width=True):
        old_id = st.session_state.active_chat
        st.session_state.chats.pop(old_id, None)
        new_chat()
        st.rerun()

    st.caption("Smart AI © 2026")

# المحادثة الحالية
chat = st.session_state.chats[st.session_state.active_chat]

# عنوان التطبيق
st.title("كيف أستطيع مساعدتك اليوم؟")
st.caption("أنا Smart AI، مساعدك الذكي.")

# عرض الرسائل
for message in chat["messages"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# استقبال سؤال جديد
prompt = st.chat_input("اكتب رسالتك إلى Smart AI...")

if prompt:
    if not api_key:
        st.warning("أدخل مفتاح Groq API من القائمة الجانبية.")
    else:
        chat["messages"].append({
            "role": "user",
            "content": prompt
        })

        if chat["title"] == "محادثة جديدة":
            chat["title"] = prompt[:30]

        save_chats()

        with st.chat_message("user"):
            st.markdown(prompt)

        try:
            client = OpenAI(
                api_key=api_key,
                base_url="https://api.groq.com/openai/v1"
            )

            with st.chat_message("assistant"):
                with st.spinner("Smart AI يفكر..."):
                    response = client.chat.completions.create(
                        model="openai/gpt-oss-20b",
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "أنت Smart AI، مساعد ذكي وودود. "
                                    "أجب باللغة العربية إذا تحدث المستخدم بالعربية. "
                                    "استخدم تنسيقاً واضحاً ومفيداً."
                                )
                            }
                        ] + chat["messages"],
                        max_completion_tokens=2048
                    )

                    answer = response.choices[0].message.content
                    st.markdown(answer)

            chat["messages"].append({
                "role": "assistant",
                "content": answer
            })

            save_chats()

        except Exception as error:
            chat["messages"].pop()
            save_chats()
            st.error("حدث خطأ أثناء الاتصال بـ Groq.")
            st.code(str(error))
