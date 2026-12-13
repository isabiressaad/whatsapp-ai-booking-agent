# 💈 WhatsApp AI Booking Agent

**An AI assistant that books appointments on WhatsApp for small businesses, 24/7.**
It checks real availability, books, lists and cancels appointments, and never invents slots or prices,
because every action goes through **tool calling** on the business's booking system.
Runs locally with [Ollama](https://ollama.com) or with OpenAI.

<!-- Replace with your demo video and screenshot -->
> 🎥 **Demo video:** _coming soon_
>
> ![Screenshot](docs/screenshot.png)

---

## ✨ Features

- **Natural conversations**: "Can I get a haircut tomorrow afternoon?" → the agent proposes free slots.
- **Real actions, not just chat**: check availability, book, list and cancel appointments through tools.
- **No hallucinated slots or prices**: the agent can only offer what the booking system returns.
- **Understands relative dates**: "tomorrow", "next Monday", "demain"…
- **Multilingual**: replies in the customer's language.
- **One memory per phone number**: each customer has their own conversation and bookings.
- **WhatsApp-ready**: FastAPI webhook for Twilio (sandbox is free).

## 🧠 How it works

```
Customer (WhatsApp) ──► Twilio ──► FastAPI /whatsapp ──► AI agent (LLM + tools)
                                                              │
                         ┌────────────────────────────────────┼──────────────────────────┐
                         ▼                     ▼               ▼                          ▼
               check_availability()   book_appointment()   my_bookings()        cancel_booking()
                         └──────────────────── SQLite bookings database ─────────────────┘
```

The LLM decides which tool to call, the code runs it on the real data and sends the result back,
and the LLM writes a short WhatsApp-style reply. Up to 5 tool calls per message.

## 🚀 Quick start

```bash
# Local and free: install Ollama from https://ollama.com, then
ollama pull qwen2.5:7b

git clone https://github.com/isabiressaad/whatsapp-ai-booking-agent.git
cd whatsapp-ai-booking-agent
python -m venv .venv
.venv\Scripts\activate          # Windows  (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # Mac/Linux: cp .env.example .env
```

### 1. Demo UI (no WhatsApp needed)

```bash
streamlit run demo_ui.py
```

A WhatsApp-style chat on the left and the owner's live bookings on the right. Try:

| Message | What it shows |
|---|---|
| *Hi! Can I book a haircut tomorrow afternoon?* | Checks availability, proposes free slots |
| *3pm please, my name is Sarah* | Books it → appears in the owner table |
| *How much is coloring?* | Price from the system, not invented |
| *What appointments do I have?* | Lists the customer's bookings |
| *Please cancel my haircut* | Cancels → disappears from the table |

### 2. Terminal

```bash
python chat_cli.py
```

### 3. Real WhatsApp (Twilio sandbox, free)

1. Create a Twilio account → *Messaging → Try it out → Send a WhatsApp message* and join the sandbox from your phone.
2. Start the server: `uvicorn main:app --port 8000`
3. Expose it: `ngrok http 8000` (or `cloudflared tunnel --url http://localhost:8000`)
4. In the sandbox settings, set **When a message comes in** to `https://<your-url>/whatsapp` (POST).
5. Send a WhatsApp message to the sandbox number.

## ⚙️ Customize for a business

Edit the top of `booking.py`:

```python
BUSINESS_NAME = "Bella Hair Studio"
CURRENCY = "USD"
OPEN_DAYS = {0, 1, 2, 3, 4, 5}          # Monday..Saturday
SLOTS = ["09:00", "10:00", ...]
SERVICES = {"haircut": 35, "blow-dry": 25, "coloring": 90}
```

## 📁 Project structure

```
whatsapp-ai-booking-agent/
├── agent.py        # System prompt, tool definitions, tool-calling loop, memory per phone number
├── booking.py      # Business settings + booking functions on SQLite
├── main.py         # FastAPI webhook for Twilio WhatsApp (TwiML replies)
├── demo_ui.py      # Streamlit demo: WhatsApp-style chat + live owner dashboard
├── chat_cli.py     # Test in the terminal
├── requirements.txt
└── .env.example
```

## 🛠️ Tech stack

Python · OpenAI-compatible tool calling (OpenAI or Ollama) · FastAPI · Twilio WhatsApp · SQLite · Streamlit

## 🗺️ Roadmap

- [ ] Google Sheets / Google Calendar instead of SQLite
- [ ] Reminder message the day before each appointment
- [ ] Notify the owner on every new booking
- [ ] Store conversations in the database
- [ ] Official WhatsApp Cloud API (Meta) for production

## 👋 About

Built by **Sabir Essaad**, AI & Automation Engineer (Engineering degree in Computer Science & Networks + Master's in AI).
I build AI agents, chatbots and automations for businesses.

- 🌐 Portfolio: [sabiressaad.com](https://www.sabiressaad.com)
- 💼 Fiverr: [fiverr.com/sabiressaad](https://www.fiverr.com/sabiressaad)
- 🔗 LinkedIn: [linkedin.com/in/sabiressaad](https://www.linkedin.com/in/sabiressaad)
