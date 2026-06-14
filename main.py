"""AEGIS — AI-Powered Order Validation Application for 3D Systems."""
import os
import datetime
import uuid
import logging
import base64

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func
from dotenv import load_dotenv

load_dotenv()

from database.connection import get_db, engine, Base, UPLOAD_DIR
from database.models import User, Order, OrderLine, ValidationResult, Document, AuditLog
from database.seed import seed_database
from auth.rbac import (
    verify_password, create_access_token, get_current_user,
    has_permission, hash_password,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("aegis")

# ── Initialize ──
Base.metadata.create_all(bind=engine)
seed_database()

app = FastAPI(title="AEGIS", version="1.0.0", description="AI Order Validation Platform")

os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)
os.makedirs("templates", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ══════════════════════════════════════════════
#  AUTH ENDPOINTS
# ══════════════════════════════════════════════
@app.post("/api/auth/login")
async def login(request: Request, db: Session = Depends(get_db)):
    body = await request.json()
    username = body.get("username", "").strip()
    password = body.get("password", "")
    user = db.query(User).filter(User.username == username, User.is_active == True).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token({"sub": user.username, "role": user.role})
    return {
        "token": token,
        "user": {
            "id": user.id, "username": user.username, "full_name": user.full_name,
            "email": user.email, "role": user.role, "region": user.region,
        },
    }


@app.get("/api/auth/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id, "username": current_user.username,
        "full_name": current_user.full_name, "email": current_user.email,
        "role": current_user.role, "region": current_user.region,
    }


# ══════════════════════════════════════════════
#  DASHBOARD ENDPOINTS
# ══════════════════════════════════════════════
@app.get("/api/dashboard/summary")
async def dashboard_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    total_orders = db.query(Order).count()
    total_booked = db.query(Order).filter(Order.status == "Booked").count()
    total_pending = db.query(Order).filter(Order.status.in_(["Pending Validation", "Draft"])).count()
    total_failed = db.query(Order).filter(Order.status.in_(["Failed", "Rejected"])).count()
    total_validated = db.query(Order).filter(Order.status == "Validated").count()

    total_revenue = db.query(func.sum(Order.total_amount)).filter(Order.status == "Booked").scalar() or 0
    avg_score = db.query(func.avg(Order.validation_score)).filter(Order.validation_score > 0).scalar() or 0

    by_type = db.query(Order.order_type, func.count(Order.id)).group_by(Order.order_type).all()
    by_status = db.query(Order.status, func.count(Order.id)).group_by(Order.status).all()
    by_region = db.query(Order.region, func.count(Order.id)).group_by(Order.region).all()

    recent = db.query(Order).order_by(Order.created_at.desc()).limit(5).all()
    recent_list = [{
        "id": o.id, "sales_order_number": o.sales_order_number,
        "customer_name": o.customer_name, "order_type": o.order_type,
        "total_amount": o.total_amount, "currency": o.currency,
        "status": o.status, "validation_score": o.validation_score,
        "created_at": o.created_at.isoformat() if o.created_at else None,
    } for o in recent]

    # Monthly trend (last 6 months)
    six_months_ago = datetime.datetime.utcnow() - datetime.timedelta(days=180)
    monthly = db.query(
        func.strftime('%Y-%m', Order.created_at).label('month'),
        func.count(Order.id),
        func.sum(Order.total_amount),
    ).filter(Order.created_at >= six_months_ago).group_by('month').order_by('month').all()

    return {
        "total_orders": total_orders,
        "total_booked": total_booked,
        "total_pending": total_pending,
        "total_failed": total_failed,
        "total_validated": total_validated,
        "total_revenue": round(total_revenue, 2),
        "avg_validation_score": round(avg_score, 1),
        "pass_rate": round(total_booked / total_orders * 100, 1) if total_orders > 0 else 0,
        "by_type": {t: c for t, c in by_type},
        "by_status": {s: c for s, c in by_status},
        "by_region": {r: c for r, c in by_region},
        "recent_orders": recent_list,
        "monthly_trend": [{"month": m, "count": c, "revenue": float(r or 0)} for m, c, r in monthly],
    }


# ══════════════════════════════════════════════
#  ANALYTICS ENDPOINTS
# ══════════════════════════════════════════════
@app.get("/api/analytics/validation-breakdown")
async def validation_breakdown(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    by_category = db.query(
        ValidationResult.check_category,
        ValidationResult.status,
        func.count(ValidationResult.id),
    ).group_by(ValidationResult.check_category, ValidationResult.status).all()

    breakdown = {}
    for cat, st, cnt in by_category:
        if cat not in breakdown:
            breakdown[cat] = {}
        breakdown[cat][st] = cnt

    top_failures = db.query(
        ValidationResult.check_name,
        func.count(ValidationResult.id).label("cnt"),
    ).filter(ValidationResult.status == "Fail").group_by(ValidationResult.check_name).order_by(func.count(ValidationResult.id).desc()).limit(10).all()

    return {
        "category_breakdown": breakdown,
        "top_failures": [{"check": n, "count": c} for n, c in top_failures],
    }


@app.get("/api/analytics/revenue-by-type")
async def revenue_by_type(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = db.query(
        Order.order_type,
        func.sum(Order.total_amount),
        func.count(Order.id),
    ).filter(Order.status == "Booked").group_by(Order.order_type).all()
    return [{"type": t, "revenue": float(r or 0), "count": c} for t, r, c in data]


@app.get("/api/analytics/processor-performance")
async def processor_performance(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = db.query(
        Order.created_by,
        func.count(Order.id),
        func.avg(Order.validation_score),
    ).group_by(Order.created_by).all()

    users = {u.username: u.full_name for u in db.query(User).all()}
    return [{
        "processor": users.get(p, p), "username": p,
        "order_count": c, "avg_score": round(float(s or 0), 1),
    } for p, c, s in data]


# ══════════════════════════════════════════════
#  ORDER ENDPOINTS
# ══════════════════════════════════════════════
@app.get("/api/orders")
async def list_orders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = db.query(Order).order_by(Order.created_at.desc()).all()
    return [{
        "id": o.id, "sales_order_number": o.sales_order_number,
        "order_type": o.order_type, "customer_name": o.customer_name,
        "po_number": o.po_number, "currency": o.currency,
        "total_amount": o.total_amount, "status": o.status,
        "validation_score": o.validation_score, "region": o.region,
        "created_by": o.created_by, "created_at": o.created_at.isoformat() if o.created_at else None,
    } for o in orders]


@app.get("/api/orders/{order_id}")
async def get_order(order_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    lines = [{
        "id": l.id, "line_number": l.line_number, "sku": l.sku, "description": l.description,
        "quantity": l.quantity, "unit_price": l.unit_price, "discount_percent": l.discount_percent,
        "line_total": l.line_total, "line_type": l.line_type, "accounting_rule": l.accounting_rule,
        "service_start_date": l.service_start_date.isoformat() if l.service_start_date else None,
        "service_end_date": l.service_end_date.isoformat() if l.service_end_date else None,
        "service_duration": l.service_duration, "service_period": l.service_period,
    } for l in order.lines]
    validations = [{
        "id": v.id, "check_category": v.check_category, "check_name": v.check_name,
        "status": v.status, "explanation": v.explanation,
        "validated_at": v.validated_at.isoformat() if v.validated_at else None,
    } for v in order.validations]
    documents = [{
        "id": d.id, "filename": d.filename, "file_type": d.file_type,
        "uploaded_at": d.uploaded_at.isoformat() if d.uploaded_at else None,
    } for d in order.documents]
    audit = [{
        "action": a.action, "details": a.details, "performed_by": a.performed_by,
        "performed_at": a.performed_at.isoformat() if a.performed_at else None,
    } for a in order.audit_logs]

    return {
        "id": order.id, "sales_order_number": order.sales_order_number,
        "order_type": order.order_type, "customer_name": order.customer_name,
        "customer_number": order.customer_number, "po_number": order.po_number,
        "legal_entity": order.legal_entity, "currency": order.currency,
        "price_list": order.price_list, "payment_terms": order.payment_terms,
        "incoterms": order.incoterms, "freight_terms": order.freight_terms,
        "shipping_address": order.shipping_address, "billing_address": order.billing_address,
        "end_user_address": order.end_user_address, "warehouse": order.warehouse,
        "shipping_method": order.shipping_method, "shipment_priority": order.shipment_priority,
        "subtotal": order.subtotal, "tax_amount": order.tax_amount,
        "total_amount": order.total_amount, "status": order.status,
        "validation_score": order.validation_score, "salesperson": order.salesperson,
        "created_by": order.created_by, "reviewed_by": order.reviewed_by,
        "region": order.region,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "lines": lines, "validations": validations, "documents": documents, "audit_logs": audit,
    }


@app.post("/api/orders")
async def create_order(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not has_permission(current_user, "orders:create"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    body = await request.json()
    so_num = f"SO-2026-{str(uuid.uuid4().int)[:4]}"
    order = Order(
        sales_order_number=body.get("sales_order_number", so_num),
        order_type=body.get("order_type", "Materials"),
        customer_name=body.get("customer_name", ""),
        customer_number=body.get("customer_number", ""),
        po_number=body.get("po_number", ""),
        legal_entity=body.get("legal_entity", "3D Systems, Inc."),
        currency=body.get("currency", "USD"),
        price_list=body.get("price_list", "CorpUS"),
        shipping_address=body.get("shipping_address", ""),
        billing_address=body.get("billing_address", ""),
        end_user_address=body.get("end_user_address", ""),
        payment_terms=body.get("payment_terms", "Net 30"),
        incoterms=body.get("incoterms", "FCA"),
        freight_terms=body.get("freight_terms", ""),
        warehouse=body.get("warehouse", ""),
        shipping_method=body.get("shipping_method", ""),
        shipment_priority=body.get("shipment_priority", "Standard"),
        subtotal=float(body.get("subtotal", 0)),
        tax_amount=float(body.get("tax_amount", 0)),
        total_amount=float(body.get("total_amount", 0)),
        salesperson=body.get("salesperson", ""),
        status="Draft",
        created_by=current_user.username,
        region=current_user.region,
    )
    db.add(order)
    db.flush()

    for ln in body.get("lines", []):
        line = OrderLine(
            order_id=order.id,
            line_number=int(ln.get("line_number", 1)),
            sku=ln.get("sku", ""),
            description=ln.get("description", ""),
            quantity=float(ln.get("quantity", 1)),
            unit_price=float(ln.get("unit_price", 0)),
            discount_percent=float(ln.get("discount_percent", 0)),
            line_total=float(ln.get("line_total", 0)),
            line_type=ln.get("line_type", "Standard"),
            accounting_rule=ln.get("accounting_rule"),
            service_duration=ln.get("service_duration"),
            service_period=ln.get("service_period"),
        )
        db.add(line)

    db.add(AuditLog(order_id=order.id, action="Order Created", details=f"Created by {current_user.full_name}", performed_by=current_user.username))
    db.commit()
    return {"id": order.id, "sales_order_number": order.sales_order_number, "status": "Draft"}


# ══════════════════════════════════════════════
#  VALIDATION ENDPOINTS
# ══════════════════════════════════════════════
@app.post("/api/orders/{order_id}/validate")
async def validate_order(order_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not has_permission(current_user, "validations:run"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order_data = {
        "id": order.id, "order_type": order.order_type,
        "customer_name": order.customer_name, "customer_number": order.customer_number,
        "po_number": order.po_number, "legal_entity": order.legal_entity,
        "currency": order.currency, "payment_terms": order.payment_terms,
        "incoterms": order.incoterms, "shipping_address": order.shipping_address,
        "billing_address": order.billing_address, "end_user_address": order.end_user_address,
        "warehouse": order.warehouse, "shipping_method": order.shipping_method,
        "freight_terms": order.freight_terms, "shipment_priority": order.shipment_priority,
        "subtotal": order.subtotal, "region": order.region, "price_list": order.price_list,
    }
    lines_data = [{
        "line_number": l.line_number, "sku": l.sku, "description": l.description,
        "quantity": l.quantity, "unit_price": l.unit_price,
        "discount_percent": l.discount_percent, "line_total": l.line_total,
        "line_type": l.line_type,
    } for l in order.lines]

    doc_paths = [d.file_path for d in order.documents if os.path.exists(d.file_path)]

    from agents.graph import run_validation
    result = run_validation(order_data, lines_data, doc_paths)

    # Clear old validations
    db.query(ValidationResult).filter(ValidationResult.order_id == order_id).delete()

    for vr in result.get("validation_results", []):
        db.add(ValidationResult(
            order_id=order_id, check_category=vr["category"],
            check_name=vr["name"], check_description=vr.get("description", ""),
            status=vr["status"], explanation=vr.get("explanation", ""),
            validated_by=current_user.username,
        ))

    order.status = result.get("overall_status", "Failed")
    order.validation_score = result.get("score", 0)
    order.updated_at = datetime.datetime.utcnow()

    db.add(AuditLog(
        order_id=order_id, action="Validation Run",
        details=f"Score: {result.get('score')}% — {result.get('summary')}",
        performed_by=current_user.username,
    ))
    db.commit()

    return {
        "order_id": order_id, "status": result.get("overall_status"),
        "score": result.get("score"), "summary": result.get("summary"),
        "checks": result.get("validation_results", []),
    }


@app.post("/api/orders/{order_id}/book")
async def book_order(order_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not has_permission(current_user, "validations:approve"):
        raise HTTPException(status_code=403, detail="Insufficient permissions — reviewer role required")
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status != "Validated":
        raise HTTPException(status_code=400, detail="Only validated orders can be booked")
    order.status = "Booked"
    order.reviewed_by = current_user.username
    order.updated_at = datetime.datetime.utcnow()
    db.add(AuditLog(order_id=order_id, action="Order Booked", details=f"Approved by {current_user.full_name}", performed_by=current_user.username))
    db.commit()
    return {"order_id": order_id, "status": "Booked"}


# ══════════════════════════════════════════════
#  FILE UPLOAD ENDPOINTS
# ══════════════════════════════════════════════
@app.post("/api/orders/{order_id}/upload")
async def upload_document(
    order_id: int,
    file: UploadFile = File(...),
    file_type: str = Form("PO"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not has_permission(current_user, "documents:upload"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    max_size = int(os.getenv("UPLOAD_MAX_SIZE_MB", "25")) * 1024 * 1024
    allowed_ext = os.getenv("UPLOAD_ALLOWED_EXTENSIONS", ".pdf,.xlsx,.xlsm,.csv,.png,.jpg,.doc,.docx").split(",")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_ext:
        raise HTTPException(status_code=400, detail=f"File type '{ext}' not allowed")

    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(status_code=400, detail=f"File exceeds {max_size // (1024*1024)}MB limit")

    order_dir = os.path.join(UPLOAD_DIR, str(order_id))
    os.makedirs(order_dir, exist_ok=True)

    safe_filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(order_dir, safe_filename)
    with open(filepath, "wb") as f:
        f.write(content)

    doc = Document(
        order_id=order_id,
        filename=file.filename,
        file_path=filepath,
        file_type=file_type,
        file_size=len(content),
        uploaded_by=current_user.username,
    )
    db.add(doc)
    db.add(AuditLog(order_id=order_id, action="Document Uploaded", details=f"{file_type}: {file.filename}", performed_by=current_user.username))
    db.commit()
    return {"id": doc.id, "filename": file.filename, "file_type": file_type, "size": len(content)}


# ══════════════════════════════════════════════
#  SPEECH ENDPOINTS
# ══════════════════════════════════════════════
@app.post("/api/speech/to-text")
async def speech_to_text_endpoint(request: Request, current_user: User = Depends(get_current_user)):
    body = await request.json()
    audio_b64 = body.get("audio", "")
    if not audio_b64:
        raise HTTPException(status_code=400, detail="No audio data provided")
    from services.speech_service import speech_to_text
    audio_bytes = base64.b64decode(audio_b64)
    text = speech_to_text(audio_bytes)
    return {"text": text}


@app.post("/api/speech/to-audio")
async def text_to_speech_endpoint(request: Request, current_user: User = Depends(get_current_user)):
    body = await request.json()
    text = body.get("text", "")
    if not text:
        raise HTTPException(status_code=400, detail="No text provided")
    from services.speech_service import text_to_speech
    audio = text_to_speech(text)
    if audio:
        return {"audio": base64.b64encode(audio).decode("utf-8")}
    return {"audio": ""}


# ══════════════════════════════════════════════
#  AI CHAT ENDPOINT
# ══════════════════════════════════════════════
@app.post("/api/chat")
async def ai_chat(request: Request, current_user: User = Depends(get_current_user)):
    body = await request.json()
    message = body.get("message", "")
    context = body.get("context", "")

    from services.openai_service import chat_completion
    system_msg = (
        "You are AEGIS, an AI assistant for 3D Systems order validation. "
        "Help users understand CBC (Clean Booking Checklist) validation results, "
        "order entry requirements, and compliance rules. Be concise and helpful."
    )
    if context:
        system_msg += f"\n\nCurrent context:\n{context}"

    response = chat_completion([
        {"role": "system", "content": system_msg},
        {"role": "user", "content": message},
    ])
    return {"response": response}


# ══════════════════════════════════════════════
#  ADMIN ENDPOINTS
# ══════════════════════════════════════════════
@app.get("/api/admin/users")
async def list_users(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    users = db.query(User).all()
    return [{
        "id": u.id, "username": u.username, "full_name": u.full_name,
        "email": u.email, "role": u.role, "region": u.region, "is_active": u.is_active,
    } for u in users]


# ══════════════════════════════════════════════
#  PO EXTRACTION ENDPOINT
# ══════════════════════════════════════════════
@app.post("/api/po/extract")
async def extract_po(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a PO document, extract data, and return structured fields for review."""
    if not has_permission(current_user, "orders:create"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    ext = os.path.splitext(file.filename)[1].lower()
    allowed = [".pdf", ".xlsx", ".xlsm", ".csv", ".doc", ".docx"]
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"File type '{ext}' not supported for PO extraction")

    content = await file.read()
    max_size = int(os.getenv("UPLOAD_MAX_SIZE_MB", "25")) * 1024 * 1024
    if len(content) > max_size:
        raise HTTPException(status_code=400, detail="File too large")

    # Save file temporarily
    temp_dir = os.path.join(UPLOAD_DIR, "_temp")
    os.makedirs(temp_dir, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}{ext}"
    temp_path = os.path.join(temp_dir, safe_name)
    with open(temp_path, "wb") as f:
        f.write(content)

    # Extract text
    extracted_text = ""
    if ext == ".pdf":
        try:
            import PyPDF2
            with open(temp_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    t = page.extract_text()
                    if t:
                        extracted_text += t + "\n"
        except Exception as e:
            logger.error(f"PDF extraction error: {e}")
    elif ext in (".xlsx", ".xlsm"):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(temp_path, read_only=True)
            for ws in wb.worksheets:
                for row in ws.iter_rows(values_only=True):
                    vals = [str(v) for v in row if v is not None]
                    if vals:
                        extracted_text += " | ".join(vals) + "\n"
            wb.close()
        except Exception as e:
            logger.error(f"Excel extraction error: {e}")

    if not extracted_text.strip():
        os.remove(temp_path)
        raise HTTPException(status_code=422, detail="Could not extract text from the uploaded document")

    # Use AI to parse structured fields from extracted text
    from services.openai_service import chat_completion
    parse_prompt = (
        "Extract the following fields from this Purchase Order text. "
        "Return ONLY valid JSON with these keys: "
        "customer_name, po_number, currency (USD/EUR/JPY), payment_terms, "
        "shipping_address, billing_address, total_amount (number), "
        "order_type (Materials/Spares/Services), "
        "lines (array of {sku, description, quantity, unit_price, line_total}). "
        "If a field is not found, use empty string or 0. "
        "PO Text:\n" + extracted_text[:3000]
    )
    ai_response = chat_completion([
        {"role": "system", "content": "You extract structured data from purchase orders. Return only valid JSON."},
        {"role": "user", "content": parse_prompt},
    ])

    # Parse AI response or use fallback extraction
    import json as json_mod
    extracted = _fallback_po_parse(extracted_text)
    try:
        # Try to parse AI JSON response
        cleaned = ai_response.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0]
        parsed = json_mod.loads(cleaned)
        if isinstance(parsed, dict):
            for key in extracted:
                if key in parsed and parsed[key]:
                    extracted[key] = parsed[key]
    except (json_mod.JSONDecodeError, ValueError):
        pass  # use fallback

    extracted["_temp_file"] = temp_path
    extracted["_original_filename"] = file.filename
    return extracted


def _fallback_po_parse(text: str) -> dict:
    """Regex-based fallback to extract PO fields when AI is unavailable."""
    import re
    result = {
        "customer_name": "", "po_number": "", "currency": "USD",
        "payment_terms": "Net 30", "shipping_address": "", "billing_address": "",
        "total_amount": 0, "order_type": "Materials", "lines": [],
    }

    # PO Number
    po_match = re.search(r'(?:P\.?O\.?\s*(?:No\.?|Number|#)?[:\s]*)([\w\-]+)', text, re.IGNORECASE)
    if po_match:
        result["po_number"] = po_match.group(1).strip()

    # Currency
    if "EUR" in text or "€" in text:
        result["currency"] = "EUR"
    elif "JPY" in text or "¥" in text:
        result["currency"] = "JPY"

    # Payment terms
    terms_match = re.search(r'(Net\s*\d+|CIA|Credit\s*Card|20/70/10)', text, re.IGNORECASE)
    if terms_match:
        result["payment_terms"] = terms_match.group(1).strip()

    # Total
    total_match = re.search(r'(?:Total|ORDER\s*TOTAL|TOTAL\s*(?:INC|AMOUNT))[:\s]*\$?([\d,]+\.?\d*)', text, re.IGNORECASE)
    if total_match:
        result["total_amount"] = float(total_match.group(1).replace(",", ""))

    # Customer — look for SHIP TO or VENDOR TO
    cust_match = re.search(r'(?:SHIP\s*TO|SOLD\s*TO|Customer|BILL\s*TO)[:\s]*\n?\s*(.+?)(?:\n|ATTN)', text, re.IGNORECASE)
    if cust_match:
        result["customer_name"] = cust_match.group(1).strip()

    # Determine type from keywords
    text_lower = text.lower()
    if any(w in text_lower for w in ["service plan", "maintenance", "warranty", "contract"]):
        result["order_type"] = "Services"
    elif any(w in text_lower for w in ["repair", "labor", "spare", "work order", "field service"]):
        result["order_type"] = "Spares"

    return result


@app.post("/api/po/create-and-validate")
async def create_from_po_and_validate(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Handle PO actions: 'validate' only, 'create' order only, or 'both'."""
    if not has_permission(current_user, "orders:create"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    body = await request.json()
    action = body.get("action", "both")  # validate | create | both

    # Build order data dict from extracted PO fields
    subtotal = float(body.get("total_amount", 0))
    order_data = {
        "order_type": body.get("order_type", "Materials"),
        "customer_name": body.get("customer_name", ""),
        "customer_number": "",
        "po_number": body.get("po_number", ""),
        "legal_entity": "3D Systems, Inc.",
        "currency": body.get("currency", "USD"),
        "price_list": "CorpUS",
        "shipping_address": body.get("shipping_address", ""),
        "billing_address": body.get("billing_address", ""),
        "end_user_address": "",
        "payment_terms": body.get("payment_terms", "Net 30"),
        "incoterms": "FCA",
        "warehouse": "", "shipping_method": "", "freight_terms": "",
        "shipment_priority": "Standard",
        "subtotal": subtotal,
        "region": current_user.region,
    }
    lines_data = []
    for i, ln in enumerate(body.get("lines", []), 1):
        lines_data.append({
            "line_number": i, "sku": ln.get("sku", f"ITEM-{i}"),
            "description": ln.get("description", ""),
            "quantity": float(ln.get("quantity", 1)),
            "unit_price": float(ln.get("unit_price", 0)),
            "discount_percent": 0,
            "line_total": float(ln.get("line_total", 0)),
            "line_type": "Standard",
        })

    result = {"checks": [], "score": 0, "overall_status": "Pending", "summary": ""}
    order_id = None
    so_num = None

    # ── VALIDATE ──
    if action in ("validate", "both"):
        from agents.graph import run_validation
        order_data["id"] = 0
        result = run_validation(order_data, lines_data, [])

    # ── CREATE ORDER ──
    if action in ("create", "both"):
        so_num = f"SO-2026-{str(uuid.uuid4().int)[:4]}"
        order = Order(
            sales_order_number=so_num,
            order_type=order_data["order_type"],
            customer_name=order_data["customer_name"],
            po_number=order_data["po_number"],
            legal_entity=order_data["legal_entity"],
            currency=order_data["currency"],
            price_list=order_data["price_list"],
            shipping_address=order_data["shipping_address"],
            billing_address=order_data["billing_address"],
            payment_terms=order_data["payment_terms"],
            incoterms="FCA",
            subtotal=subtotal,
            total_amount=subtotal,
            status=result.get("overall_status", "Draft") if action == "both" else "Draft",
            validation_score=result.get("score", 0) if action == "both" else 0,
            created_by=current_user.username,
            region=current_user.region,
            po_receipt_date=datetime.datetime.utcnow(),
        )
        db.add(order)
        db.flush()
        order_id = order.id

        for ld in lines_data:
            db.add(OrderLine(
                order_id=order.id, line_number=ld["line_number"],
                sku=ld["sku"], description=ld["description"],
                quantity=ld["quantity"], unit_price=ld["unit_price"],
                line_total=ld["line_total"], line_type=ld["line_type"],
            ))

        # Attach PO file
        temp_path = body.get("_temp_file", "")
        if temp_path and os.path.exists(temp_path):
            order_dir = os.path.join(UPLOAD_DIR, str(order.id))
            os.makedirs(order_dir, exist_ok=True)
            ext = os.path.splitext(temp_path)[1]
            dest = os.path.join(order_dir, f"po_{uuid.uuid4().hex}{ext}")
            os.rename(temp_path, dest)
            db.add(Document(
                order_id=order.id, filename=body.get("_original_filename", "PO Document"),
                file_path=dest, file_type="PO", file_size=os.path.getsize(dest),
                uploaded_by=current_user.username,
            ))

        db.add(AuditLog(order_id=order.id, action="Order Created from PO", details=f"Created by {current_user.full_name} (action: {action})", performed_by=current_user.username))

        # Save validation results if both
        if action == "both":
            for vr in result.get("validation_results", []):
                db.add(ValidationResult(
                    order_id=order.id, check_category=vr["category"],
                    check_name=vr["name"], check_description=vr.get("description", ""),
                    status=vr["status"], explanation=vr.get("explanation", ""),
                    validated_by=current_user.username,
                ))
            db.add(AuditLog(order_id=order.id, action="Validation Run", details=f"Score: {result.get('score')}%", performed_by=current_user.username))

        db.commit()

    return {
        "order_id": order_id,
        "sales_order_number": so_num or "",
        "status": result.get("overall_status", "Draft"),
        "score": result.get("score", 0),
        "summary": result.get("summary", ""),
        "checks": result.get("validation_results", []),
    }


# ══════════════════════════════════════════════
#  SERVE FRONTEND
# ══════════════════════════════════════════════
@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
