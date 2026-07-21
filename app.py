from flask import Flask, request, jsonify  # type: ignore
from flask_cors import CORS  # type: ignore
import sqlite3
import os
import requests
from dotenv import load_dotenv  # type: ignore
from datetime import datetime

load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

# ── Groq AI ───────────────────────────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

def ask_groq(system_prompt: str, user_prompt: str, max_tokens: int = 300) -> str:
    if not GROQ_API_KEY:
        return "AI unavailable — set GROQ_API_KEY in .env"
    try:
        response = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "max_tokens": max_tokens,
                "temperature": 0.3,
            },
            timeout=15,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"AI unavailable: {str(e)}"


# ── Database Setup ─────────────────────────────────────────────────────────────
DB_PATH = "crm.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    # Customers table
    c.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            company TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    # Interactions table
    c.execute("""
        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            type TEXT NOT NULL,
            notes TEXT,
            date TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    # Deals table
    c.execute("""
        CREATE TABLE IF NOT EXISTS deals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            deal_name TEXT NOT NULL,
            value REAL NOT NULL,
            stage TEXT NOT NULL DEFAULT 'Prospect',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    conn.commit()
    conn.close()
    print("Database initialised.")

init_db()


# ── Helper ─────────────────────────────────────────────────────────────────────
def row_to_dict(row):
    return dict(row) if row else None

def rows_to_list(rows):
    return [dict(r) for r in rows]


# ════════════════════════════════════════════════════════════════════════════
# CUSTOMERS
# ════════════════════════════════════════════════════════════════════════════

@app.route("/customers", methods=["GET"])
def get_customers():
    query = request.args.get("q", "").strip().lower()
    conn = get_db()
    if query:
        rows = conn.execute(
            "SELECT * FROM customers WHERE LOWER(name) LIKE ? OR LOWER(company) LIKE ? ORDER BY created_at DESC",
            (f"%{query}%", f"%{query}%")
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM customers ORDER BY created_at DESC").fetchall()
    conn.close()
    return jsonify(rows_to_list(rows))

@app.route("/customers/<int:cid>", methods=["GET"])
def get_customer(cid):
    conn = get_db()
    customer = row_to_dict(conn.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone())
    if not customer:
        conn.close()
        return jsonify({"error": "Customer not found"}), 404
    interactions = rows_to_list(conn.execute(
        "SELECT * FROM interactions WHERE customer_id=? ORDER BY date DESC", (cid,)
    ).fetchall())
    deals = rows_to_list(conn.execute(
        "SELECT * FROM deals WHERE customer_id=? ORDER BY created_at DESC", (cid,)
    ).fetchall())
    conn.close()
    return jsonify({"customer": customer, "interactions": interactions, "deals": deals})

@app.route("/customers", methods=["POST"])
def add_customer():
    body = request.get_json(silent=True) or {}
    name = body.get("name", "").strip()
    email = body.get("email", "").strip()
    phone = body.get("phone", "").strip()
    company = body.get("company", "").strip()
    if not name or not email:
        return jsonify({"error": "Name and email are required"}), 400
    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO customers (name, email, phone, company) VALUES (?,?,?,?)",
            (name, email, phone, company)
        )
        conn.commit()
        conn.close()
        return jsonify({"message": f"Customer '{name}' added successfully"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "A customer with this email already exists"}), 409

@app.route("/customers/<int:cid>", methods=["DELETE"])
def delete_customer(cid):
    conn = get_db()
    conn.execute("DELETE FROM interactions WHERE customer_id=?", (cid,))
    conn.execute("DELETE FROM deals WHERE customer_id=?", (cid,))
    conn.execute("DELETE FROM customers WHERE id=?", (cid,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Customer and related data deleted"})


# ════════════════════════════════════════════════════════════════════════════
# INTERACTIONS
# ════════════════════════════════════════════════════════════════════════════

@app.route("/interactions", methods=["POST"])
def add_interaction():
    body = request.get_json(silent=True) or {}
    customer_id = body.get("customer_id")
    itype = body.get("type", "").strip()
    notes = body.get("notes", "").strip()
    if not customer_id or not itype:
        return jsonify({"error": "customer_id and type are required"}), 400
    conn = get_db()
    conn.execute(
        "INSERT INTO interactions (customer_id, type, notes) VALUES (?,?,?)",
        (customer_id, itype, notes)
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Interaction logged"}), 201


# ════════════════════════════════════════════════════════════════════════════
# DEALS
# ════════════════════════════════════════════════════════════════════════════

VALID_STAGES = {"Prospect", "Proposal", "Negotiation", "Closed Won", "Closed Lost"}

@app.route("/deals", methods=["POST"])
def add_deal():
    body = request.get_json(silent=True) or {}
    customer_id = body.get("customer_id")
    deal_name = body.get("deal_name", "").strip()
    value = body.get("value", 0)
    stage = body.get("stage", "Prospect").strip()
    if not customer_id or not deal_name:
        return jsonify({"error": "customer_id and deal_name are required"}), 400
    if stage not in VALID_STAGES:
        return jsonify({"error": f"Stage must be one of: {', '.join(VALID_STAGES)}"}), 400
    conn = get_db()
    conn.execute(
        "INSERT INTO deals (customer_id, deal_name, value, stage) VALUES (?,?,?,?)",
        (customer_id, deal_name, float(value), stage)
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Deal added"}), 201

@app.route("/deals/<int:did>", methods=["PUT"])
def update_deal_stage(did):
    body = request.get_json(silent=True) or {}
    stage = body.get("stage", "").strip()
    if stage not in VALID_STAGES:
        return jsonify({"error": f"Stage must be one of: {', '.join(VALID_STAGES)}"}), 400
    conn = get_db()
    conn.execute("UPDATE deals SET stage=? WHERE id=?", (stage, did))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Deal stage updated to {stage}"})


# ════════════════════════════════════════════════════════════════════════════
# DASHBOARD
# ════════════════════════════════════════════════════════════════════════════

@app.route("/dashboard", methods=["GET"])
def dashboard():
    conn = get_db()
    total_customers = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    total_interactions = conn.execute("SELECT COUNT(*) FROM interactions").fetchone()[0]
    total_deal_value = conn.execute("SELECT SUM(value) FROM deals").fetchone()[0] or 0
    deals_by_stage = rows_to_list(conn.execute(
        "SELECT stage, COUNT(*) as count, SUM(value) as total_value FROM deals GROUP BY stage"
    ).fetchall())
    recent_customers = rows_to_list(conn.execute(
        "SELECT * FROM customers ORDER BY created_at DESC LIMIT 5"
    ).fetchall())
    recent_interactions = rows_to_list(conn.execute(
        """SELECT i.*, c.name as customer_name 
           FROM interactions i 
           JOIN customers c ON i.customer_id = c.id 
           ORDER BY i.date DESC LIMIT 5"""
    ).fetchall())
    conn.close()
    return jsonify({
        "total_customers": total_customers,
        "total_interactions": total_interactions,
        "total_deal_value": round(total_deal_value, 2),
        "deals_by_stage": deals_by_stage,
        "recent_customers": recent_customers,
        "recent_interactions": recent_interactions,
    })


# ════════════════════════════════════════════════════════════════════════════
# AI — Customer Summary
# ════════════════════════════════════════════════════════════════════════════

@app.route("/customers/<int:cid>/summary", methods=["GET"])
def customer_summary(cid):
    conn = get_db()
    customer = row_to_dict(conn.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone())
    if not customer:
        conn.close()
        return jsonify({"error": "Customer not found"}), 404
    interactions = rows_to_list(conn.execute(
        "SELECT * FROM interactions WHERE customer_id=? ORDER BY date DESC", (cid,)
    ).fetchall())
    deals = rows_to_list(conn.execute(
        "SELECT * FROM deals WHERE customer_id=? ORDER BY created_at DESC", (cid,)
    ).fetchall())
    conn.close()

    total_deal_value = sum(d["value"] for d in deals)
    interaction_summary = ", ".join([f"{i['type']} ({i['date'][:10]})" for i in interactions[:5]])
    deal_summary = ", ".join([f"{d['deal_name']} ₹{d['value']} [{d['stage']}]" for d in deals])

    system_prompt = (
        "You are a CRM analyst assistant. Given a customer's profile, interactions, and deals, "
        "write a brief professional summary (3-4 sentences) for a sales consultant. "
        "Include relationship status, deal potential, and a clear recommendation on next steps."
    )
    user_prompt = (
        f"Customer: {customer['name']} from {customer.get('company', 'Unknown Company')}\n"
        f"Total Deal Value: ₹{total_deal_value:,.0f}\n"
        f"Recent Interactions: {interaction_summary or 'None yet'}\n"
        f"Deals: {deal_summary or 'No deals yet'}"
    )

    summary = ask_groq(system_prompt, user_prompt, max_tokens=200)
    return jsonify({
        "customer": customer["name"],
        "company": customer.get("company"),
        "total_deal_value": total_deal_value,
        "interaction_count": len(interactions),
        "deal_count": len(deals),
        "ai_summary": summary,
    })


# ════════════════════════════════════════════════════════════════════════════
# DEALS - GET ALL
# ════════════════════════════════════════════════════════════════════════════

@app.route("/deals", methods=["GET"])
def get_deals():
    conn = get_db()
    rows = conn.execute("""
        SELECT d.*, c.name as customer_name, c.company as customer_company
        FROM deals d
        JOIN customers c ON d.customer_id = c.id
        ORDER BY d.created_at DESC
    """).fetchall()
    conn.close()
    return jsonify(rows_to_list(rows))


# ════════════════════════════════════════════════════════════════════════════
# HOME
# ════════════════════════════════════════════════════════════════════════════

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "MiniCRM Backend Running",
        "ai_status": "connected" if GROQ_API_KEY else "not configured",
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)