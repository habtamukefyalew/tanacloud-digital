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



