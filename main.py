import sqlite3
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

app = FastAPI(title="TanaCloud Digital Agency")
DB_FILE = "tanacloud_orders.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            client_name TEXT,
            business_name TEXT,
            phone TEXT,
            service_type TEXT,
            notes TEXT,
            status TEXT DEFAULT 'New'
        )
    """)
    conn.commit()
    conn.close()

init_db()

class OrderIn(BaseModel):
    client_name: str
    business_name: str = ""
    phone: str
    service_type: str
    notes: str = ""


@app.head("/")
def uptime_ping():
    return Response(status_code=200)

@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.post("/api/orders")
def create_order(item: OrderIn):
    if not item.client_name.strip() or not item.phone.strip():
        raise HTTPException(status_code=400, detail="እባክዎ ስም እና ስልክ ቁጥር ያስገቡ")
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute(
        "INSERT INTO orders (created_at, client_name, business_name, phone, service_type, notes) VALUES (?, ?, ?, ?, ?, ?)",
        (now, item.client_name.strip(), item.business_name.strip(), item.phone.strip(), item.service_type, item.notes.strip())
    )
    conn.commit()
    oid = c.lastrowid
    conn.close()
    return {"id": oid, "message": "Order received"}

@app.get("/api/orders")
def list_orders():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]




# --- TanaCloud Digital Telegram Bot Integration ---
import os
import threading
import telebot
from telebot import types

BOT_TOKEN = os.getenv("BOT_TOKEN", "9011377093:AAF0dzLnFHzozgvwsRK46ENWgSn30mfj59c")
ADMIN_ID = os.getenv("ADMIN_ID", "")

if BOT_TOKEN:
    tg_bot = telebot.TeleBot(BOT_TOKEN)

    @tg_bot.message_handler(commands=['start', 'menu'])
    def tg_welcome(message):
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(
            types.InlineKeyboardButton("🌐 TanaCloud Digital ክፈት", web_app=types.WebAppInfo(url="https://tanacloud-digital.onrender.com")),
            types.InlineKeyboardButton("💊 Pharmacy & Clinic POS (Demo)", url="https://pharmacy-clinic-system.onrender.com"),
            types.InlineKeyboardButton("👥 HRMS & Payroll (Demo)", url="https://hrms-project-75ji.onrender.com"),
            types.InlineKeyboardButton("📝 ሲስተም ይዘዙ (Order Now)", callback_data="tg_order")
        )
        text = (
            f"👋 *እንኳን ወደ TanaCloud Digital በደህና መጡ!*\n\n"
            f"🆔 የእርስዎ Chat ID: `{message.chat.id}`\n\n"
            f"ከታች ያሉትን ቁልፎች በመጫን ሲስተሞቻችንን በቀጥታ ይሞክሩ ወይም ይዘዙ፦"
        )
        tg_bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=markup)

    @tg_bot.callback_query_handler(func=lambda call: call.data == "tg_order")
    def tg_ask_order(call):
        msg = tg_bot.send_message(call.message.chat.id, "📞 እባክዎ የድርጅትዎን ስም፣ የሚፈልጉትን ሲስተም እና ስልክ ቁጥርዎን ይጻፉልን፦")
        tg_bot.register_next_step_handler(msg, tg_forward_order)

    def tg_forward_order(message):
        user = message.from_user
        lead = f"🔔 *አዲስ ትዕዛዝ (Telegram Bot)*\n👤 {user.first_name} (@{user.username or 'N/A'})\n📝 {message.text}"
        if ADMIN_ID:
            try:
                tg_bot.send_message(ADMIN_ID, lead, parse_mode="Markdown")
            except Exception:
                pass
        tg_bot.send_message(message.chat.id, "✅ እናመሰግናለን! መልዕክትዎ ደርሶናል፤ በቅርቡ በ 0918370953 እንደውልልዎታለን።")

    def start_tg_bot():
        try:
            tg_bot.infinity_polling(skip_pending=True)
        except Exception as e:
            print("Telegram Bot Error:", e)

    threading.Thread(target=start_tg_bot, daemon=True).start()
