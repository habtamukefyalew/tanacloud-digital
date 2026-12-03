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

    def main_menu():
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(
            types.InlineKeyboardButton("🌐 TanaCloud Digital ክፈት (Mini App)", web_app=types.WebAppInfo(url="https://tanacloud-digital.onrender.com")),
            types.InlineKeyboardButton("💊 Pharmacy & Clinic POS (Live Demo)", url="https://pharmacy-clinic-system.onrender.com"),
            types.InlineKeyboardButton("👥 HRMS & Payroll (Live Demo)", url="https://hrms-project-75ji.onrender.com"),
            types.InlineKeyboardButton("💰 የዋጋ ዝርዝር (Pricing & Packages)", callback_data="tg_pricing"),
            types.InlineKeyboardButton("📝 ሲስተም ይዘዙ (Order Now)", callback_data="tg_order"),
            types.InlineKeyboardButton("🤝 በኮሚሽን አብረን እንስራ (15% Commission)", callback_data="tg_partner")
        )
        return markup

    @tg_bot.message_handler(commands=['start', 'menu', 'help'])
    def tg_welcome(message):
        text = (
            "👋 *እንኳን ወደ TanaCloud Tec (ጣና ክላውድ ቴክ) በደህና መጡ!*\n\n"
            "በባህር ዳር እና በመላው ኢትዮጵያ ለሚገኙ ፋርማሲዎች፣ ክሊኒኮች፣ ሆቴሎች እና ድርጅቶች ዘመናዊ የአስተዳደር ሲስተሞችን እንገነባለን።\n\n"
            "👇 ከታች ያሉትን ቁልፎች በመጫን ሲስተሞቻችንን በቀጥታ ይሞክሩ (Demo: `admin` / `admin123`)፦"
        )
        tg_bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=main_menu())

    @tg_bot.callback_query_handler(func=lambda call: call.data == "tg_pricing")
    def tg_pricing(call):
        price_text = (
            "💰 *የ TanaCloud Tec የአገልግሎት ዋጋ ዝርዝር*\n\n"
            "1️⃣ *Business Website & Order Portal:* `15,000 ETB`\n"
            "2️⃣ *Pharmacy & Clinic POS System:* `25,000 ETB`\n"
            "   _(የመድኃኒት ክምችት፣ Expiry ማስጠንቀቂያ፣ ደረሰኝ እና ትርፍ ስሌት)_\n"
            "3️⃣ *HRMS & Automated Payroll System:* `35,000 ETB`\n"
            "   _(ደመወዝ፣ ታክስ፣ ጡረታ እና ዲጂታል የሥራ ልምድ ደብዳቤ)_\n\n"
            "✅ በድርጅትዎ ስም እና አርማ በ 24 ሰዓት ውስጥ ገጥመን እናስረክብዎታለን!"
        )
        tg_bot.send_message(call.message.chat.id, price_text, parse_mode="Markdown", reply_markup=main_menu())

    @tg_bot.callback_query_handler(func=lambda call: call.data == "tg_order")
    def tg_ask_order(call):
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
        kb.add(types.KeyboardButton("📱 ስልክ ቁጥሬን ላክ (Share Phone)", request_contact=True))
        msg = tg_bot.send_message(
            call.message.chat.id,
            "📞 እባክዎ ከታች ያለውን *«📱 ስልክ ቁጥሬን ላክ»* የሚለውን ቁልፍ ይጫኑ ወይም የድርጅትዎን ስም እና ስልክ ቁጥር ይጻፉልን፦",
            parse_mode="Markdown",
            reply_markup=kb
        )
        tg_bot.register_next_step_handler(msg, tg_forward_order)

    def tg_forward_order(message):
        user = message.from_user
        contact_info = message.contact.phone_number if message.contact else message.text
        lead = (
            f"🔔 *አዲስ የደንበኛ ትዕዛዝ (TanaCloud Bot)*\n"
            f"👤 ስም: {user.first_name} (@{user.username or 'N/A'})\n"
            f"📞 መረጃ/ስልክ: `{contact_info}`"
        )
        if ADMIN_ID:
            try:
                tg_bot.send_message(ADMIN_ID, lead, parse_mode="Markdown")
            except Exception:
                pass
        tg_bot.send_message(
            message.chat.id,
            "✅ እናመሰግናለን! ትዕዛዝዎ ደርሶናል፤ በቅርቡ በ `0918370953` እንደውልልዎታለን።",
            parse_mode="Markdown",
            reply_markup=types.ReplyKeyboardRemove()
        )

    @tg_bot.callback_query_handler(func=lambda call: call.data == "tg_partner")
    def tg_ask_partner(call):
        msg = tg_bot.send_message(
            call.message.chat.id,
            "🤝 *የሽያጭ አጋርነት (15% ኮሚሽን)*\n\nለሚያመጡት እያንዳንዱ ደንበኛ **15% (እስከ 5,250 ብር)** ኮሚሽን ይከፈልዎታል።\nእባክዎ ሙሉ ስምዎን፣ ከተማዎን እና ስልክ ቁጥርዎን ይጻፉልን፦",
            parse_mode="Markdown"
        )
        tg_bot.register_next_step_handler(msg, tg_forward_partner)

    def tg_forward_partner(message):
        user = message.from_user
        partner_lead = (
            f"🤝 *አዲስ የሽያጭ አጋር (Partner)*\n"
            f"👤 ስም: {user.first_name} (@{user.username or 'N/A'})\n"
            f"📝 መረጃ: {message.text}"
        )
        if ADMIN_ID:
            try:
                tg_bot.send_message(ADMIN_ID, partner_lead, parse_mode="Markdown")
            except Exception:
                pass
        tg_bot.send_message(message.chat.id, "✅ ምዝገባዎ ተጠናቋል! ደንበኛ ሲያገኙ በ `0918370953` ያግኙን።", parse_mode="Markdown")

    def start_tg_bot():
        try:
            tg_bot.infinity_polling(skip_pending=True)
        except Exception as e:
            print("Telegram Bot Error:", e)

    threading.Thread(target=start_tg_bot, daemon=True).start()


# --- Google Search Console SEO (robots.txt & sitemap.xml) ---
from fastapi.responses import Response

@app.get("/robots.txt", include_in_schema=False)
def robots_txt():
    content = "User-agent: *\nAllow: /\nSitemap: https://onrender.com\n"
    return Response(content=content, media_type="text/plain")

@app.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://sitemaps.org">
  <url>
    <loc>https://onrender.com</loc>
    <priority>1.0</priority>
  </url>
</urlset>"""
    return Response(content=xml, media_type="application/xml")
