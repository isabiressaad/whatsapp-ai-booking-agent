"""The AI agent: an LLM with tools (check availability, book, list, cancel). One conversation per phone number."""
import inspect
import json
import os
import re
from datetime import date

from dotenv import load_dotenv
from openai import OpenAI

import booking

load_dotenv()
client = OpenAI(base_url=os.getenv("OPENAI_BASE_URL") or None)
MODEL = os.getenv("MODEL", "gpt-4o-mini")

TOOLS = [
    {"type": "function", "function": {
        "name": "check_availability", "description": "Get free time slots for a date.",
        "parameters": {"type": "object", "properties": {
            "day": {"type": "string", "description": "YYYY-MM-DD"},
            "period": {"type": "string", "enum": ["morning", "afternoon", "any"],
                       "description": "Use morning/afternoon if the customer said so"}},
            "required": ["day"]}}},
    {"type": "function", "function": {
        "name": "book_appointment",
        "description": "Book a slot. Use the exact name the customer gave in the chat. Call it as soon as name, service, day and time are known.",
        "parameters": {"type": "object", "properties": {
            "name": {"type": "string"}, "service": {"type": "string", "enum": list(booking.SERVICES)},
            "day": {"type": "string", "description": "YYYY-MM-DD"}, "slot": {"type": "string", "description": "HH:MM"}},
            "required": ["name", "service", "day", "slot"]}}},
    {"type": "function", "function": {
        "name": "my_bookings", "description": "List this customer's upcoming bookings.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "cancel_booking",
        "description": "Cancel one of this customer's bookings. Leave booking_id empty if they have only one; otherwise use an id from my_bookings.",
        "parameters": {"type": "object", "properties": {"booking_id": {"type": "integer"}}}}},
]


def system_prompt() -> str:
    services = ", ".join(f"{k} ({v} {booking.CURRENCY})" for k, v in booking.SERVICES.items())
    return f"""You are the WhatsApp booking assistant of {booking.BUSINESS_NAME}.
Today is {date.today().isoformat()} ({date.today().strftime('%A')}).
Services: {services}. Open Monday to Saturday.
- Reply in the customer's language (English, French, Spanish, Arabic...).
- Keep messages short, friendly, WhatsApp style.
- As soon as the customer mentions a day, call check_availability and list the free slots
  (pass period="morning" or "afternoon" if they said so). Don't ask for their name first.
- To book you need name, service, day and time. Ask for whatever is missing, and as soon as you have
  all four, call book_appointment right away (no extra confirmation question).
- Only say something is booked or cancelled after the tool returned ok. Never write tool calls as text.
- Convert relative dates ("tomorrow", "next Monday", "demain") to YYYY-MM-DD yourself.
- After booking, confirm with the service, date, time and price.
- Never invent prices or slots: use the tools."""


_conversations: dict[str, list[dict]] = {}


TOOL_FUNCTIONS = {
    "check_availability": booking.check_availability,
    "book_appointment": booking.book_appointment,
    "my_bookings": booking.my_bookings,
    "cancel_booking": booking.cancel_booking,
}


def _run_tool(phone: str, name: str, raw_args: str) -> dict:
    """Run a tool safely. Small local models sometimes send extra or missing arguments:
    extra ones are dropped, and any problem is returned to the model as an error so it can retry."""
    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return {"error": f"Unknown tool {name}"}
    try:
        args = json.loads(raw_args or "{}")
    except json.JSONDecodeError:
        return {"error": "Arguments must be valid JSON"}
    accepted = inspect.signature(func).parameters
    args = {k: v for k, v in args.items() if k in accepted}
    if "phone" in accepted:
        args["phone"] = phone  # always the real sender, never what the model says
    try:
        return func(**args)
    except TypeError as e:
        return {"error": f"Wrong arguments for {name}: {e}"}
    except Exception as e:  # keep the conversation alive whatever happens
        return {"error": f"{name} failed: {e}"}


TEXT_TOOL_CALL = re.compile(r"\b(" + "|".join(TOOL_FUNCTIONS) + r")\b\s*(\{[^{}]*\})?")


def _guard(history: list[dict], name: str, raw_args: str) -> dict | None:
    """Business checks the model can't skip. Returns an error dict to send back instead of running the tool."""
    if name == "book_appointment":
        try:
            customer = str(json.loads(raw_args or "{}").get("name", "")).strip()
        except json.JSONDecodeError:
            return None
        said = " ".join(m["content"].lower() for m in history if m["role"] == "user" and m.get("content") and not m["content"].startswith("[system]"))
        if not customer or customer.split()[0].lower() not in said:
            return {"error": "The customer has not told you this name. Ask for their name and use exactly what they write."}
    return None


def _recent(history: list[dict], n: int = 24) -> list[dict]:
    """Last messages, starting on a user message so tool results are never cut from their call."""
    tail = history[-n:]
    while tail and tail[0]["role"] != "user":
        tail = tail[1:]
    return tail


def reply(phone: str, text: str) -> str:
    history = _conversations.setdefault(phone, [])
    history.append({"role": "user", "content": text})
    messages = [{"role": "system", "content": system_prompt()}] + _recent(history)
    start = len(messages)

    for _ in range(6):  # allow a few tool calls in a row
        msg = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS).choices[0].message

        if msg.tool_calls:
            messages.append(msg.model_dump(exclude_none=True))
            for call in msg.tool_calls:
                result = (_guard(history, call.function.name, call.function.arguments)
                          or _run_tool(phone, call.function.name, call.function.arguments))
                messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})
            continue

        content = msg.content or ""
        # Some local models write the tool call as text ("cancel_booking {...}") instead of calling it.
        if m := TEXT_TOOL_CALL.search(content):
            name, raw = m.group(1), m.group(2) or "{}"
            result = _guard(history, name, raw) or _run_tool(phone, name, raw)
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": f"[system] Result of {name}: {json.dumps(result)}. "
                                                        "Now answer the customer in plain words, without tool names."})
            continue

        history.extend(messages[start:])  # keep this turn's tool calls and results as memory
        history.append({"role": "assistant", "content": content})
        return content
    return "Sorry, something went wrong. Please try again."
