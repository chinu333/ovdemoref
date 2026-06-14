---
markmap:
  colorFreezeLevel: 2
  maxWidth: 300
---

# — AEGIS Order Validation Platform

## 🧑‍💼 The Problem (Legacy Process)
### 30+ Manual CBC Checklist Steps
### Disconnected Tools (Oracle, Salesforce, ServiceMax, SharePoint)
### Result
- Revenue recognition delays
- Compliance risk (SOX)
- Human error in order entry

## ✅ The Solution: AEGIS
### AI-powered order validation platform
### End-to-end: Upload PO → Extract → Validate → Book
### Browser-based (no desktop software needed)
### AI agents at every validation stage

## 📋 End-to-End Workflow
### 1. 📄 PO Upload & Data Extraction
- Upload PO (PDF, Excel, CSV)
- AI extracts: Customer, PO#, Currency, Addresses, Line Items
- Auto-detects order type (Materials / Spares / Services)
### 2. 🔍 Preliminary Validation
- Legal Entity verification
- Terms & Conditions acceptance
- Payment Terms (Net 30 standard, DOA exceptions)
- Incoterms (FCA Origin standard, regional exceptions)
### 3. 📝 Header Validation — Main Tab
- Customer Number & PO Number
- Currency & Price List match
- Shipping / Billing / End User addresses
### 4. 📝 Header Validation — Others Tab
- Prepayment verification (CIA/CC)
- Warehouse & Shipping Method
- Freight Terms & Packing Instructions
### 5. 📦 Line Detail Validation
- SKU / Quantity / Price match against PO
- Discount approval (Reseller, VPA, DAF, FOC)
- Tax codes & Fulfillment sets
### 6. 🔧 Service Contract Lines (Services Only)
- Accounting Rule (Immediate, 12/24/36-Month)
- Service Start & End Dates
- Service Duration & Period
### 7. 💰 Subtotal Verification
- Calculated vs. stated subtotal match
- Cross-reference across all source documents
### 8. 📁 Booking Packet Requirements
- SOA, PO, Quote, DAF, Approvals
- Clarification Letters, Payment Receipts
### 9. ✅ Order Booking
- Reviewer approval workflow
- Audit trail logging

## 📊 Executive Dashboard & Analytics
### KPI Cards
- Total Orders, Pass Rate, Booked Revenue, Pending Review
### Charts
- Order Status Distribution (Doughnut)
- Orders by Category (Bar)
- Regional Distribution (Pie)
### Analytics
- Validation Results by Category (Stacked Bar)
- Top Validation Failures (Horizontal Bar)
- Revenue by Order Type (Doughnut)
- Processor Performance (Table with Ratings)

## 🤖 AI & Intelligence Layer
### Azure OpenAI (GPT-5.4)
- PO text extraction & structured parsing
- CBC rule validation with AI reasoning
- Conversational AI assistant for compliance Q&A
### LangGraph Agent Workflow
- Multi-step validation pipeline
- 6 sequential nodes: Parse → Preliminary → Header → Line → Subtotal → Final
### Azure Speech Services
- Voice input for hands-free operation
- Text-to-speech for result readout
### CBC Rules Engine
- 3 type-specific JSON rule files
- Materials: 19 checks (GOM-CBC-M01 v2.0.2)
- Spares: 21 checks (GOM-CBC-SP01 v2.0.1)
- Services: 36 checks (GOM-CBC-SVC v1.0)

## 🏗️ Architecture & Tech Stack
### Backend
- Python, FastAPI, SQLAlchemy
- SQLite (local ./data/db/)
### AI / Agents
- LangChain, LangGraph
- Azure OpenAI (Azure AD auth — key-based disabled)
### Frontend
- HTML5, CSS3 (Glassmorphism), Vanilla JS
- Chart.js for analytics
- Dark / Light theme toggle
### Authentication
- Role-Based Access Control (RBAC)
- JWT tokens, 5 roles (Admin, Leadership, OM Processor, Reviewer, Contracts Admin)
### Document Processing
- PyPDF2 (PDF extraction)
- openpyxl (Excel extraction)
- File upload with type classification

## 🔗 Connected Pipeline (Integration Points)
### Oracle EBS
- Order entry, header/line details, booking
### Salesforce
- Opportunity tracking, contract management
### ServiceMax
- Work orders, installation tracking
### SharePoint
- Booking packet document storage
### Azure AI Search (Optional)
- Document indexing for cross-reference
