# WhatsApp AI Automation System (Python + FastAPI)

A minimal **WhatsApp AI** solution that:
1. Receives WhatsApp messages via **Twilio Sandbox** webhook
2. Generates auto-replies using **Gemini API**
3. Stores all inquiries in **MongoDB**
4. Displays them in a **Bootstrap Dashboard** with search & filter
5. Exposes REST API: `/api/inquiries`

> Built for fast submission without React/Node.js.

---

## 1) Tech Stack
- **Backend:** FastAPI (Python)
- **Database:** MongoDB (Atlas recommended)
- **AI:** Google Gemini API
- **WhatsApp:** Twilio WhatsApp Sandbox
- **Frontend:** HTML + Bootstrap via Jinja templates

---

## 2) Setup

### (A) Clone & install
```bash
pip install -r requirements.txt
```

### (B) Environment
Copy `.env.example` to `.env` and fill values:
```
MONGO_URL=...
MONGO_DB=whatsapp_ai_db
GEMINI_API_KEY=...
# (Optional for REST send)
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
```

### (C) Run locally
```bash
uvicorn main:app --reload --port 8000
```
Visit dashboard: http://localhost:8000/dashboard

---

## 3) Twilio WhatsApp Sandbox

1. Go to **Twilio Console → Messaging → Try it out → WhatsApp Sandbox**  
2. Join sandbox by sending the join code from your phone to the sandbox number  
3. Set **"WHEN A MESSAGE COMES IN"** webhook to your public URL:
   - For local testing use ngrok:
     ```bash
     ngrok http 8000
     ```
     Then set:
     ```
     https://<your-ngrok-id>.ngrok.io/webhook
     ```

4. Send a WhatsApp message to the sandbox number → You should see an AI reply

> This app replies using **TwiML** (XML) directly in the webhook response (simpler).  
> If you prefer sending via REST API instead, there is commented code in `main.py` to enable it.

---

## 4) API Endpoints

- `POST /webhook` — Twilio hits this for inbound messages (WhatsApp → Bot)  
- `GET /api/inquiries` — Returns JSON (supports `q`, `type`, `date_from`, `date_to`)  
- `GET /dashboard` — HTML dashboard with search/filter

---

## 5) Notes
- Basic "type" classification is rule-based (services, pricing, jobs, other). You can later switch to an LLM classification if needed.
- Keep your `.env` secrets safe. Never commit real keys.

Good luck! 🚀
