"""Demo UI: a WhatsApp-style chat on the left, the owner's live bookings on the right.
Run: streamlit run demo_ui.py
"""
from html import escape

import streamlit as st

import booking
from agent import reply

st.set_page_config(page_title=f"{booking.BUSINESS_NAME} — AI booking agent", page_icon="💈", layout="wide")
st.markdown("""<style>
.bubble {padding:10px 14px;border-radius:14px;margin:6px 0;max-width:80%;line-height:1.45;font-size:15px}
.me {background:#d9fdd3;color:#111;margin-left:auto;border-bottom-right-radius:4px}
.bot {background:#ffffff;color:#111;border:1px solid #e6e6e6;border-bottom-left-radius:4px}
.chat {background:#efeae2;border-radius:16px;padding:14px;min-height:430px;display:flex;flex-direction:column}
.head {background:#075e54;color:#fff;border-radius:16px 16px 0 0;padding:12px 16px;font-weight:600;margin-bottom:-14px}
</style>""", unsafe_allow_html=True)

PHONE = "whatsapp:+15550001111"
if "chat" not in st.session_state:
    st.session_state.chat = []

left, right = st.columns([3, 2], gap="large")

with left:
    st.markdown(f'<div class="head">💈 {booking.BUSINESS_NAME} · AI assistant</div>', unsafe_allow_html=True)
    html = "".join(f'<div class="bubble {"me" if r == "user" else "bot"}">{escape(t).replace(chr(10), "<br>")}</div>' for r, t in st.session_state.chat)
    st.markdown(f'<div class="chat">{html or "<i>Say hi to book an appointment…</i>"}</div>', unsafe_allow_html=True)
    if text := st.chat_input("Type a message"):
        st.session_state.chat.append(("user", text))
        with st.spinner("typing…"):
            st.session_state.chat.append(("bot", reply(PHONE, text)))
        st.rerun()

with right:
    st.subheader("📅 Owner view: upcoming bookings")
    rows = booking.all_bookings()
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch")
    else:
        st.info("No bookings yet. They appear here as soon as the agent books one.")
    st.caption("Services: " + " · ".join(f"{k} {v} {booking.CURRENCY}" for k, v in booking.SERVICES.items())
               + " · Open Monday–Saturday")
