"""Booking 'backend': a tiny SQLite store for appointments. Swap it for Google Sheets / a CRM for a client."""
import sqlite3
from datetime import date, datetime
from pathlib import Path

DB = Path(__file__).parent / "bookings.db"

# Business settings for the demo (a hair salon / clinic / restaurant: change freely)
BUSINESS_NAME = "Bella Hair Studio"
CURRENCY = "USD"
OPEN_DAYS = {0, 1, 2, 3, 4, 5}          # Monday..Saturday
SLOTS = ["09:00", "10:00", "11:00", "12:00", "14:00", "15:00", "16:00", "17:00"]
SERVICES = {"haircut": 35, "blow-dry": 25, "coloring": 90}  # prices in CURRENCY


def _conn():
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT, phone TEXT, name TEXT, service TEXT,
        day TEXT, slot TEXT, created_at TEXT, UNIQUE(day, slot))""")
    return con


def check_availability(day: str, period: str = "any") -> dict:
    """Free slots for a day (YYYY-MM-DD). period: "morning" (before 12:00), "afternoon" (from 12:00) or "any"."""
    try:
        d = date.fromisoformat(day)
    except ValueError:
        return {"error": "Date must be YYYY-MM-DD"}
    if d < date.today():
        return {"error": "That date is in the past"}
    if d.weekday() not in OPEN_DAYS:
        return {"day": day, "free_slots": [], "note": "Closed that day"}
    with _conn() as con:
        taken = {r[0] for r in con.execute("SELECT slot FROM bookings WHERE day=?", (day,))}
    free = [s for s in SLOTS if s not in taken]
    if period == "morning":
        free = [s for s in free if s < "12:00"]
    elif period == "afternoon":
        free = [s for s in free if s >= "12:00"]
    return {"day": day, "free_slots": free}


def book_appointment(phone: str, name: str, service: str, day: str, slot: str) -> dict:
    if service not in SERVICES:
        return {"error": f"Unknown service. Options: {', '.join(SERVICES)}"}
    avail = check_availability(day)
    if "error" in avail:
        return avail
    if slot not in avail["free_slots"]:
        return {"error": "Slot not available", "free_slots": avail["free_slots"]}
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO bookings (phone, name, service, day, slot, created_at) VALUES (?,?,?,?,?,?)",
            (phone, name, service, day, slot, datetime.now().isoformat(timespec="seconds")))
    return {"ok": True, "booking_id": cur.lastrowid, "service": service, "day": day, "slot": slot,
            "price": f"{SERVICES[service]} {CURRENCY}"}


def all_bookings() -> list[dict]:
    """Every upcoming booking (for the owner's dashboard)."""
    with _conn() as con:
        rows = con.execute("SELECT id, name, phone, service, day, slot FROM bookings WHERE day>=? ORDER BY day, slot",
                           (date.today().isoformat(),)).fetchall()
    return [dict(zip(["id", "name", "phone", "service", "day", "slot"], r)) for r in rows]


def my_bookings(phone: str) -> dict:
    with _conn() as con:
        rows = con.execute("SELECT id, service, day, slot FROM bookings WHERE phone=? AND day>=? ORDER BY day, slot",
                           (phone, date.today().isoformat())).fetchall()
    return {"bookings": [{"id": r[0], "service": r[1], "day": r[2], "slot": r[3]} for r in rows]}


def cancel_booking(phone: str, booking_id: int | None = None) -> dict:
    """Cancel a booking. Without an id, cancels the customer's only upcoming booking."""
    upcoming = my_bookings(phone)["bookings"]
    if not upcoming:
        return {"error": "This customer has no upcoming bookings"}
    if booking_id is None:
        if len(upcoming) > 1:
            return {"error": "Several bookings: ask which one", "bookings": upcoming}
        booking_id = upcoming[0]["id"]
    target = next((b for b in upcoming if str(b["id"]) == str(booking_id)), None)
    if target is None:
        return {"error": "No booking with this id for this customer", "bookings": upcoming}
    with _conn() as con:
        con.execute("DELETE FROM bookings WHERE id=? AND phone=?", (target["id"], phone))
    return {"ok": True, "cancelled": target}
