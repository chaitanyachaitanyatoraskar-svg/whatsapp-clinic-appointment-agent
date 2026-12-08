# WhatsApp Clinic Appointment Agent

An automated clinic appointment scheduling system combining a **FastAPI + SQLite** scheduling backend with a headless **Node.js WhatsApp bot** (`whatsapp-web.js`).

## Architecture

- **Backend (`main.py`)**: FastAPI REST service managing doctor slot availability (`09:00`–`16:00`), appointment persistence in SQLite (`appointments.db`), and stateful conversational booking logic (`/api/chat`, `/appointments/available`, `/appointments/book`).
- **WhatsApp Bot (`whatsapp-bot/bot.js`)**: Headless WhatsApp Web client using `LocalAuth` and terminal QR code pairing (`qrcode-terminal`) to receive patient messages and forward them to the FastAPI agent.

## Tech Stack

- **Backend:** Python, FastAPI, SQLite, Pydantic, Twilio TwiML
- **Bot Client:** Node.js, `whatsapp-web.js`, `axios`, `qrcode-terminal`

## Running Locally

### 1. Start the FastAPI Backend
```bash
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn pydantic twilio
uvicorn main:app --reload --port 8000
```

### 2. Start the WhatsApp Bot
```bash
cd whatsapp-bot
npm install
npm start
```
Scan the terminal QR code via **WhatsApp → Linked Devices** to connect.
