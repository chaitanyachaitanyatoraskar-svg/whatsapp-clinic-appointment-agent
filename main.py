from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
import sqlite3
from pydantic import BaseModel
from typing import Dict
from twilio.twiml.messaging_response import MessagingResponse

app = FastAPI()

DB_FILE = "appointments.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone_number TEXT,
            patient_name TEXT,
            appointment_date TEXT,
            appointment_time TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# In-memory store for dummy AI agent conversation state
# Format: { "phone_number": { "state": "INIT", "name": "", "date": "", "time": "" } }
conversation_states: Dict[str, dict] = {}

class BookRequest(BaseModel):
    phone_number: str
    patient_name: str
    appointment_date: str
    appointment_time: str

@app.get("/appointments/available")
def get_available(date: str):
    # simple logic: doctor works 9 AM to 5 PM, top of the hour.
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT appointment_time FROM appointments WHERE appointment_date = ?", (date,))
    booked_times = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    all_times = [f"{hour:02d}:00" for hour in range(9, 17)]
    available = [t for t in all_times if t not in booked_times]
    
    return {"date": date, "available_slots": available}

@app.post("/appointments/book")
def book_appointment(req: BookRequest):
    # Check if already booked
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM appointments WHERE appointment_date = ? AND appointment_time = ?", 
                   (req.appointment_date, req.appointment_time))
    if cursor.fetchone():
        conn.close()
        return {"success": False, "message": "Time slot already booked."}
    
    cursor.execute("INSERT INTO appointments (phone_number, patient_name, appointment_date, appointment_time) VALUES (?, ?, ?, ?)",
                   (req.phone_number, req.patient_name, req.appointment_date, req.appointment_time))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Appointment booked successfully."}

@app.get("/appointments")
def get_all_appointments():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id, phone_number, patient_name, appointment_date, appointment_time FROM appointments")
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "phone": r[1], "name": r[2], "date": r[3], "time": r[4]} for r in rows]

@app.post("/whatsapp")
async def whatsapp_webhook(request: Request):
    form_data = await request.form()
    sender = form_data.get('From', '')
    incoming_msg = str(form_data.get('Body', '')).strip()
    
    # Send response back to Twilio
    resp = MessagingResponse()
    msg = resp.message()
    
    reply_text = handle_conversational_agent(sender, incoming_msg)
    msg.body(reply_text)
    
    return PlainTextResponse(str(resp), media_type='application/xml')

class ChatMessage(BaseModel):
    sender: str
    text: str

@app.post("/api/chat")
def api_chat(msg: ChatMessage):
    reply = handle_conversational_agent(msg.sender, msg.text)
    return {"reply": reply}

def handle_conversational_agent(sender: str, text: str) -> str:
    global conversation_states
    
    if sender not in conversation_states or text.lower() in ['hello', 'hi', 'restart']:
        conversation_states[sender] = {"state": "INIT"}
        
    state_data = conversation_states[sender]
    state = state_data["state"]
    
    if state == "INIT":
        state_data["state"] = "ASK_NAME"
        return "Hello! I am the Clinic's Virtual Assistant. To book an appointment, please tell me your full name."
        
    elif state == "ASK_NAME":
        state_data["name"] = text
        state_data["state"] = "ASK_DATE"
        return f"Nice to meet you, {text}. What date would you like to visit? (Please reply in YYYY-MM-DD format, e.g. 2026-04-15)"
        
    elif state == "ASK_DATE":
        date = text
        if len(date) != 10 or "-" not in date:
             return "Please use the exact format YYYY-MM-DD. (Example: 2026-04-15)"
        
        # Check availability
        availability = get_available(date)
        slots = availability["available_slots"]
        
        if not slots:
             return f"Sorry, there are no slots available on {date}. Please send another date (YYYY-MM-DD)."
             
        state_data["date"] = date
        state_data["state"] = "ASK_TIME"
        slots_str = ", ".join(slots)
        return f"Great. On {date}, the doctor has these slots available:\n{slots_str}\n\nPlease reply with the requested time (e.g., 10:00)."
        
    elif state == "ASK_TIME":
        time = text.upper()
        
        if len(time) == 4 and ":" in time: # Handle "9:00" -> "09:00"
            time = "0" + time
            
        req = BookRequest(
            phone_number=sender,
            patient_name=state_data["name"],
            appointment_date=state_data["date"],
            appointment_time=time
        )
        
        result = book_appointment(req)
        if result["success"]:
            state_data["state"] = "DONE"
            return f"Success! Your appointment is confirmed for {req.appointment_date} at {req.appointment_time}. See you then!"
        else:
            return f"Unfortunately that slot is taken or invalid. Please reply with another time. Available: {get_available(state_data['date'])['available_slots']}"
            
    elif state == "DONE":
        return "Your appointment is already confirmed. Reply 'Hi' if you'd like to book another one."
        
    return "I'm not sure how to help. Reply 'Hi' to start over."
