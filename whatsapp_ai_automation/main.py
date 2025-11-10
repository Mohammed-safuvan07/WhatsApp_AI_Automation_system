import os
from fastapi import FastAPI, Form, Request, Response, Query
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv
from pymongo import MongoClient
from datetime import datetime, timedelta
import requests
import re

load_dotenv()

app = FastAPI(title="WhatsApp AI Automation System")

# ---- Static & Templates ----
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ---- DB ----
MONGO_URL = os.getenv("MONGO_URL")
MONGO_DB = os.getenv("MONGO_DB", "whatsapp_ai_db")

client = MongoClient(MONGO_URL) if MONGO_URL is not None else None
db = client[MONGO_DB] if client is not None else None
inquiries = db.inquiries if db is not None else None

# ---- Gemini ----
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"

def call_gemini(prompt: str) -> str:
    """Call Gemini and return plain text reply; safe fallback if API fails."""
    try:
        print("Prompt sent to Gemini:", prompt)
        payload = {
            "contents": [ { "parts": [ { "text": prompt } ] } ]
        }
        r = requests.post(GEMINI_URL, json=payload, timeout=20)
        r.raise_for_status()
        data = r.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return text.strip()
    except Exception as e:
        return "Thanks for your message. Our team will reach out shortly."

def classify_type(text: str) -> str:
    """Very simple keyword-based classifier for inquiry type."""
    t = text.lower()
    if any(k in t for k in ["price", "pricing", "cost", "fee", "charge", "quote"]):
        return "pricing"
    if any(k in t for k in ["job", "jobs", "career", "vacancy", "hiring", "opening", "recruit"]):
        return "jobs"
    if any(k in t for k in ["service", "services", "offer", "provide", "project", "solution"]):
        return "services"
    return "other"

# ---- Home ----
@app.get("/", response_class=PlainTextResponse)
def home():
    return "WhatsApp AI Automation System is running."

# ---- Twilio Webhook ----
# Twilio will POST form-encoded fields like: From, Body, ProfileName, etc.
@app.post("/webhook")
async def webhook(
    From: str = Form(...),
    Body: str = Form(...),
    ProfileName: str = Form(default="")
):
    # Build AI reply
    guidance = (
        "You are a helpful assistant for GESSDEMN GLOBAL SERVICES. "
        "Answer briefly and professionally. If user asks for services, pricing, or jobs, "
        "respond with clear next steps and ask 1 follow-up question if needed. "
        "Keep messages under 50 words."
    )
    prompt = f"{guidance}\n\nUser: {Body}\nAssistant:"
    reply_text = call_gemini(prompt)


    itype = classify_type(Body)


    doc = {
        "phone": From,
        "name": ProfileName or "",
        "message": Body,
        "reply": reply_text,
        "type": itype,
        "date": datetime.utcnow()
    }
    if inquiries is not None:
        inquiries.insert_one(doc)

    # Respond to Twilio using TwiML (simplest way to reply)
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
    <Response>
      <Message>{reply_text}</Message>
    </Response>"""
    return Response(content=twiml, media_type="application/xml")

# ---- API: list inquiries (search/filter) ----
@app.get("/api/inquiries", response_class=JSONResponse)
def list_inquiries(
    q: str | None = Query(default=None, description="Search in message / reply / phone / name"),
    type: str | None = Query(default=None, description="services | pricing | jobs | other"),
    date_from: str | None = Query(default=None, description="YYYY-MM-DD"),
    date_to: str | None = Query(default=None, description="YYYY-MM-DD")
):
    if inquiries is None:
        return []

    filt = {}
    if q:
        import re as _re
        regex = {"$regex": _re.escape(q), "$options": "i"}
        filt["$or"] = [
            {"message": regex},
            {"reply": regex},
            {"phone": regex},
            {"name": regex}
        ]

    if type:
        filt["type"] = type

    # Date range (UTC)
    from datetime import datetime as _dt, timedelta as _td
    start = _dt.strptime(date_from, "%Y-%m-%d") if date_from else None
    end = (_dt.strptime(date_to, "%Y-%m-%d") + _td(days=1)) if date_to else None
    if start or end:
        filt["date"] = {}
        if start: filt["date"]["$gte"] = start
        if end:   filt["date"]["$lt"] = end

    items = list(inquiries.find(filt).sort("date", -1))
    # Convert ObjectId & datetime for JSON
    out = []
    for x in items:
        x["_id"] = str(x["_id"])
        if isinstance(x.get("date"), datetime):
            x["date"] = x["date"].isoformat()
        out.append(x)
    return out

# ---- Dashboard (Server-rendered HTML) ----
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    q: str | None = None,
    type: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None
):
    items_json = list_inquiries(q=q, type=type, date_from=date_from, date_to=date_to)
    # Convert ISO dates back to datetime for template formatting
    parsed = []
    for it in items_json:
        try:
            it["date"] = datetime.fromisoformat(it["date"])
        except Exception:
            it["date"] = None
        parsed.append(it)
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "items": parsed,
            "q": q, "type": type,
            "date_from": date_from, "date_to": date_to
        }
    )
