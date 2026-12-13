"""Test the agent in your terminal, without WhatsApp. Run: python chat_cli.py"""
from agent import reply

print("Booking agent — type 'quit' to exit")
while True:
    text = input("\nYou: ").strip()
    if text.lower() in {"quit", "exit"}:
        break
    print("Bot:", reply(phone="whatsapp:+15550001111", text=text))
