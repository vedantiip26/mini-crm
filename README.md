#  MiniCRM

A fully functional Customer Relationship Management system built from scratch to understand the business processes that enterprise CRM tools like Salesforce automate. Built with Python, Flask, SQLite, and Groq AI.

>  **Why I built this:** I'm exploring Salesforce consulting as a career path. Before working with an enterprise CRM tool, I wanted to understand CRM from the ground up — what accounts, contacts, activities, and opportunities actually mean at the data and workflow level. Building MiniCRM gave me that foundation.

---

## Features

| Feature | Description |
|---|---|
| **Customer Management** | Add, search, view, and delete customers with full contact details |
| **Interaction Tracking** | Log calls, emails, meetings, and demos against any customer |
| **Deal Pipeline** | Create deals with value and stage — Prospect → Proposal → Negotiation → Closed Won/Lost |
| **Live Dashboard** | Real-time stats — total customers, total pipeline value, deals by stage, recent activity |
| **AI Customer Summary** | One-click Groq AI briefing — generates a consultant-style analysis with relationship status, deal potential, and recommended next steps |
| **Customer Search** | Search customers by name or company instantly |

---

## Tech Stack

- **Backend:** Python, Flask, Flask-CORS
- **Database:** SQLite (via Python's built-in sqlite3)
- **Frontend:** Vanilla HTML, CSS, JavaScript
- **AI:** Groq API (llama-3.3-70b-versatile) — free tier
- **Environment:** python-dotenv

---

## Project Structure

```
MiniCRM/
├── app.py                  # Flask backend — all routes and AI integration
├── crm.db                  # SQLite database (auto-created on first run)
├── requirements.txt        # Python dependencies
├── .env                    # API keys (not committed)
├── .gitignore
├── README.md
└── frontend/
    └── index.html          # Complete dashboard UI
```

---

## Getting Started

### Prerequisites
- Python 3.10+
- Free Groq API key from [console.groq.com](https://console.groq.com)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/minicrm.git
cd minicrm

# 2. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your Groq API key
# Create a .env file and add:
GROQ_API_KEY=your_key_here

# 5. Run the backend
python app.py
```

### Running the Frontend

```bash
cd frontend
python -m http.server 8000
```

Open `http://localhost:8000` in your browser.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Health check |
| GET | `/dashboard` | Dashboard stats |
| GET | `/customers` | List all customers (supports `?q=search`) |
| POST | `/customers` | Add a customer |
| GET | `/customers/<id>` | Get customer with interactions and deals |
| DELETE | `/customers/<id>` | Delete customer and all related data |
| POST | `/interactions` | Log an interaction |
| POST | `/deals` | Add a deal |
| PUT | `/deals/<id>` | Update deal stage |
| GET | `/customers/<id>/summary` | AI-generated customer summary |

---

## What I Learned

Building this from scratch gave me a clear understanding of:
- Why Salesforce objects like **Account**, **Contact**, **Activity**, and **Opportunity** are structured the way they are
- How CRM pipelines work at the data level — stage tracking, deal values, conversion funnels
- The relationship between customer interactions and deal progression
- How AI can augment CRM workflows — similar to Salesforce Einstein AI features

---

## Built By

**Vedanti Papat** — Computer Engineering Student, PCCOE Pune
[LinkedIn](https://www.linkedin.com/in/vedanti-papat-236bb434b) · [GitHub](https://github.com/vedantiip26)