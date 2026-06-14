# AEGIS — AI-Powered Order Validation Platform

> **One-word name:** AEGIS (meaning *shield/protection* — guarding revenue recognition compliance)

---

## Overview

AEGIS is an AI Agentic application built for **3D Systems** to automate and validate the **Order Entry** process against the **Clean Booking Checklist (CBC)** framework. It ensures SOX-compliant revenue recognition by validating sales orders across three categories: **Materials**, **Spare Parts**, and **Service Contracts**.

---

## Architecture & Design

### Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python, FastAPI, SQLAlchemy |
| **AI/Agents** | LangChain, LangGraph, Azure OpenAI (Azure AD auth — key-based auth disabled) |
| **Voice** | Azure Speech Services (Speech-to-Text, Text-to-Speech) |
| **Search** | Azure AI Search (optional, for document indexing) |
| **Database** | SQLite (local `./data/db/aegis.db`) |
| **Frontend** | HTML5, CSS3 (Glassmorphism), Vanilla JavaScript, Chart.js |
| **Auth** | Role-Based Access Control (RBAC) with JWT tokens |

### Design System

- **Glassmorphism UI** — Semi-transparent glass cards with backdrop blur, soft gradients, and depth
- **Dark Theme** (default) — Deep navy/dark blue palette with cyan accents
- **Light Theme** — Clean white/light purple palette (toggle button in header)
- **Responsive** — Adapts to desktop, tablet, and mobile viewports

---

## Order Validation Workflow (LangGraph Agent)

The validation workflow follows the 3D Systems CBC process:

```
┌──────────────────────────────────────────────────────────┐
│                   AEGIS Validation Flow                   │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  START                                                   │
│    │                                                     │
│    ▼                                                     │
│  ┌─────────────────┐                                     │
│  │ Parse Documents  │  Extract text from uploaded PO/     │
│  │ (PDF, Excel)     │  Quote/SOA documents               │
│  └────────┬────────┘                                     │
│           ▼                                              │
│  ┌─────────────────┐                                     │
│  │  Preliminary     │  ✓ Legal Entity match              │
│  │  Validation      │  ✓ Ts&Cs acceptance                │
│  │                  │  ✓ Payment Terms (Net 30 std)      │
│  │                  │  ✓ Incoterms (FCA Origin std)      │
│  └────────┬────────┘                                     │
│           ▼                                              │
│  ┌─────────────────┐                                     │
│  │  Header          │  ✓ Customer Number & PO Number     │
│  │  Validation      │  ✓ Currency & Price List           │
│  │                  │  ✓ Shipping/Billing Addresses      │
│  │                  │  ✓ Warehouse & Shipping Method     │
│  │                  │  ✓ Invoice Dispatch details        │
│  └────────┬────────┘                                     │
│           ▼                                              │
│  ┌─────────────────┐                                     │
│  │  Line Detail     │  ✓ SKU/Item verification           │
│  │  Validation      │  ✓ Quantity match                  │
│  │                  │  ✓ Unit price (positive, approved)  │
│  │                  │  ✓ Discount approval per DOA       │
│  │                  │  ✓ Tax codes applied               │
│  │                  │  ✓ Fulfillment sets configured     │
│  └────────┬────────┘                                     │
│           ▼                                              │
│  ┌─────────────────┐                                     │
│  │  Subtotal        │  ✓ Calculated vs stated subtotal   │
│  │  Validation      │  ✓ Match across all source docs    │
│  └────────┬────────┘                                     │
│           ▼                                              │
│  ┌─────────────────┐                                     │
│  │  Final Review    │  ✓ Booking packet completeness     │
│  │  & Scoring       │  ✓ Overall pass/fail determination │
│  │                  │  ✓ Validation score calculation     │
│  └────────┬────────┘                                     │
│           ▼                                              │
│         END                                              │
│                                                          │
│  Statuses: Draft → Pending Validation → Validated/Failed │
│            Validated → Booked (reviewer approval)        │
└──────────────────────────────────────────────────────────┘
```

---

## CBC (Clean Booking Checklist) Rules Implemented

### Preliminary Checks (Pre-Order Entry)
1. **Legal Entity** — PO vendor must match the correct 3D Systems entity for the region
2. **Terms & Conditions** — Customer must acknowledge 3DS Ts&Cs (resellers auto-accepted)
3. **Payment Terms** — Standard: Net 30 (materials/spares), 20/70/10 Net 30 (printers). Non-standard requires AR approval
4. **Incoterms** — Standard: FCA Origin. Exceptions: DDP (EMEA/APAC), DAP (export-controlled), CIF (LATAM)

### Header Details
- Customer Number, Order Entry Type, PO Number, Salesperson
- Currency and Price List matching
- Shipping, Billing, and End User addresses
- Invoice Dispatch Method & Details, Collect Account
- Warehouse, Shipping Method, Priority, Freight Terms

### Line Details
- Ordered Item/SKU, Quantity, Line Type matching source documents
- Unit Selling Price verification (must be positive)
- Discount approvals: Reseller Agreement, Quote, Email, VPA, DAF, FOC
- Shipping/Request dates, Tax Codes, Fulfillment Sets
- Service contract lines: Accounting Rule, Start/End Date, Duration, Period

### Subtotal & Booking Packet
- Subtotal verification across all source documents
- Booking packet: SOA, PO, Quote, DAF, Source emails, Clarification Letters, Approvals

---

## Roles & Permissions

| Role | Dashboard | Orders | Validate | Analytics | Book |
|------|:---------:|:------:|:--------:|:---------:|:----:|
| **admin** | ✓ | ✓ CRUD | ✓ | ✓ | ✓ |
| **leadership** | ✓ | Read | — | ✓ | — |
| **om_processor** | ✓ | Create/Edit | ✓ Run | ✓ | — |
| **reviewer** | ✓ | Read/Review | ✓ Read | ✓ | ✓ |
| **contracts_admin** | ✓ | Create/Edit | ✓ Run | ✓ | — |

---

## Project Structure

```
ovdemo/
├── .env                        # Environment variables (all config)
├── README.md                   # This file
├── requirements.txt            # Python dependencies
├── main.py                     # FastAPI application entry point
├── database/
│   ├── __init__.py
│   ├── connection.py           # SQLAlchemy engine & session
│   ├── models.py               # ORM models (User, Order, OrderLine, etc.)
│   └── seed.py                 # Mock data seeding
├── agents/
│   ├── __init__.py
│   ├── state.py                # LangGraph state definition
│   ├── nodes.py                # Agent validation nodes (CBC checks)
│   └── graph.py                # LangGraph workflow compilation
├── auth/
│   ├── __init__.py
│   └── rbac.py                 # RBAC, JWT, password hashing
├── services/
│   ├── __init__.py
│   ├── openai_service.py       # Azure OpenAI (AD auth, mock fallback)
│   └── speech_service.py       # Azure Speech (STT, TTS)
├── templates/
│   └── index.html              # Main HTML (SPA)
├── static/
│   ├── css/
│   │   └── styles.css          # Glassmorphism + dark/light themes
│   └── js/
│       ├── theme.js            # Theme toggle logic
│       ├── app.js              # Main app (auth, nav, orders, chat, upload)
│       ├── dashboard.js        # Dashboard KPIs & charts
│       └── analytics.js        # Analytics charts & tables
├── data/
│   ├── db/
│   │   └── aegis.db            # SQLite database (auto-created)
│   ├── uploads/                # Uploaded documents (per order)
│   └── exports/                # Export files
└── docs/                       # Source business documents
    ├── Materials CBC.pdf
    ├── Materials PO.pdf
    ├── Service PO.pdf
    ├── Service-Contracts CBC.xlsm
    ├── Spares CBC.pdf
    ├── Spares PO.pdf
    └── Materials,Services, Spares Workflows(2).pdf
```

---

## Database Schema

| Table | Purpose |
|-------|---------|
| `users` | RBAC users with roles (admin, leadership, om_processor, reviewer, contracts_admin) |
| `orders` | Sales orders with header details, status, validation score |
| `order_lines` | Line items (SKU, qty, price, discounts, service contract fields) |
| `validation_results` | CBC check results (category, check name, pass/fail, explanation) |
| `documents` | Uploaded file metadata (PO, Quote, SOA, DAF, approvals) |
| `audit_logs` | Audit trail (order created, validated, booked, etc.) |

---

## Demo Accounts

| Username | Password | Role | Region |
|----------|----------|------|--------|
| `admin` | `admin123` | Admin | AMS |
| `jthompson` | `pass123` | Leadership | AMS |
| `smartinez` | `pass123` | Leadership | EMEA |
| `mwilson` | `pass123` | OM Processor | AMS |
| `akim` | `pass123` | OM Processor | APAC |
| `rjones` | `pass123` | Reviewer | AMS |
| `lchen` | `pass123` | Contracts Admin | AMS |
| `dmueller` | `pass123` | OM Processor | EMEA |

---

## Setup & Run

```bash
# 1. Activate virtual environment
cd ovdemo
Scripts\Activate.ps1    # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure .env (update Azure endpoints if available)

# 4. Run the application
python main.py
# or
uvicorn main:app --reload --port 8000

# 5. Open browser
# http://localhost:8000
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login` | Authenticate user |
| GET | `/api/auth/me` | Get current user |
| GET | `/api/dashboard/summary` | Dashboard KPIs & charts |
| GET | `/api/analytics/validation-breakdown` | Validation analytics |
| GET | `/api/analytics/revenue-by-type` | Revenue analytics |
| GET | `/api/analytics/processor-performance` | Processor metrics |
| GET | `/api/orders` | List all orders |
| GET | `/api/orders/{id}` | Get order detail |
| POST | `/api/orders` | Create new order |
| POST | `/api/orders/{id}/validate` | Run AI validation |
| POST | `/api/orders/{id}/book` | Book a validated order |
| POST | `/api/orders/{id}/upload` | Upload document |
| POST | `/api/speech/to-text` | Speech-to-text |
| POST | `/api/speech/to-audio` | Text-to-speech |
| POST | `/api/chat` | AI assistant chat |
| GET | `/api/admin/users` | List users (admin only) |

---

## Features

- **AI-Powered Validation** — LangGraph agent runs CBC checklist using Azure OpenAI (with mock fallback)
- **Voice Support** — Azure Speech for voice input and readout; browser Web Speech API as fallback
- **File Upload** — Upload PO, Quote, SOA, DAF, approval documents per order; auto-parsed during validation
- **Executive Dashboard** — KPI cards, status/category/region charts, recent orders table
- **Analytics** — Validation breakdown by category, top failure analysis, revenue by type, processor performance
- **Role-Based Access** — 5 roles with granular permissions; JWT authentication
- **Dark/Light Theme** — Glassmorphism design with smooth theme toggle
- **Audit Trail** — Full audit log per order (creation, validation, booking)
- **Responsive Design** — Desktop, tablet, and mobile support

---

*AEGIS — Shielding Revenue Recognition Compliance*
