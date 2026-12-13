"""WhatsApp webhook (Twilio). Run: uvicorn main:app --reload --port 8000"""
from xml.sax.saxutils import escape

from fastapi import FastAPI, Form
from fastapi.responses import Response

from agent import reply

app = FastAPI(title="WhatsApp booking agent")


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/whatsapp")
def whatsapp(Body: str = Form(""), From: str = Form("")):
    """Twilio sends each incoming WhatsApp message here; we answer with TwiML."""
    answer = reply(phone=From, text=Body.strip())
    twiml = f'<?xml version="1.0" encoding="UTF-8"?><Response><Message>{escape(answer)}</Message></Response>'
    return Response(content=twiml, media_type="application/xml")
