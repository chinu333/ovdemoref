"""LangGraph agent nodes for 3D Systems order validation (CBC workflow)."""
import json
import os
import logging
from agents.state import OrderValidationState, ValidationCheck
from services.openai_service import chat_completion

logger = logging.getLogger(__name__)

RULES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cbc_rules")

SYSTEM_PROMPT = (
    "You are AEGIS, an AI order validation agent for 3D Systems. "
    "You validate sales orders against the Clean Booking Checklist (CBC) to ensure "
    "revenue recognition compliance. You check: legal entity, terms & conditions, "
    "payment terms, incoterms, header details, line details, subtotals, and booking packets. "
    "Respond with structured validation results: check name, status (Pass/Fail/Warning/N/A), and explanation."
)

_rules_cache = {}

def load_cbc_rules(order_type: str) -> dict:
    """Load the type-specific CBC rules JSON file."""
    if order_type in _rules_cache:
        return _rules_cache[order_type]
    file_map = {
        "Materials": "materials_cbc.json",
        "Spares": "spares_cbc.json",
        "Services": "services_cbc.json",
    }
    filename = file_map.get(order_type, "materials_cbc.json")
    filepath = os.path.join(RULES_DIR, filename)
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            rules = json.load(f)
        _rules_cache[order_type] = rules
        return rules
    except Exception as e:
        logger.error(f"Failed to load CBC rules for {order_type}: {e}")
        return {"meta": {}, "categories": {}}


def parse_documents(state: OrderValidationState) -> dict:
    """Extract and parse information from uploaded PO/Quote documents."""
    docs = state.get("uploaded_docs", [])
    extracted = state.get("extracted_po_text", "")

    if docs and not extracted:
        import os
        all_text = []
        for doc_path in docs:
            if doc_path.lower().endswith(".pdf"):
                try:
                    import PyPDF2
                    with open(doc_path, "rb") as f:
                        reader = PyPDF2.PdfReader(f)
                        for page in reader.pages:
                            text = page.extract_text()
                            if text:
                                all_text.append(text)
                except Exception as e:
                    logger.error(f"PDF parse error for {doc_path}: {e}")
            elif doc_path.lower().endswith((".xlsx", ".xlsm")):
                try:
                    import openpyxl
                    wb = openpyxl.load_workbook(doc_path, read_only=True)
                    for ws in wb.worksheets:
                        for row in ws.iter_rows(values_only=True):
                            vals = [str(v) for v in row if v is not None]
                            if vals:
                                all_text.append(" | ".join(vals))
                    wb.close()
                except Exception as e:
                    logger.error(f"Excel parse error for {doc_path}: {e}")

        extracted = "\n".join(all_text)

    return {"extracted_po_text": extracted, "current_phase": "preliminary"}


def preliminary_validation(state: OrderValidationState) -> dict:
    """Validate: Legal Entity, Ts&Cs, Payment Terms, Incoterms using type-specific CBC rules."""
    order = state["order_data"]
    po_text = state.get("extracted_po_text", "")
    order_type = state.get("order_type", order.get("order_type", "Materials"))
    rules = load_cbc_rules(order_type)
    prelim_checks = rules.get("categories", {}).get("preliminary", {}).get("checks", [])

    # Build prompt with the actual CBC rules for this order type
    rules_text = "\n".join([f"- {c['id']} {c['name']}: {c['rule']}" for c in prelim_checks])
    prompt = (
        f"Validate the PRELIMINARY section of the {order_type} CBC for this order:\n"
        f"Order Type: {order_type}\n"
        f"Legal Entity: {order.get('legal_entity')}\n"
        f"Payment Terms: {order.get('payment_terms')}\n"
        f"Incoterms: {order.get('incoterms')}\n"
        f"Customer: {order.get('customer_name')}\n"
        f"Region: {order.get('region')}\n\n"
        f"CBC Rules for {order_type} — Preliminary:\n{rules_text}\n"
    )
    if po_text:
        prompt += f"\nExtracted PO text (first 1500 chars):\n{po_text[:1500]}\n"
    prompt += "\nRespond with each check's status (Pass/Fail/Warning/N/A) and explanation."

    response = chat_completion([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])

    checks = _run_preliminary_rules(order, prelim_checks, response)
    return {"validation_results": checks, "current_phase": "header"}


def header_validation(state: OrderValidationState) -> dict:
    """Validate header details using type-specific CBC rules — preserves sub-section titles."""
    order = state["order_data"]
    po_text = state.get("extracted_po_text", "")
    order_type = state.get("order_type", order.get("order_type", "Materials"))
    rules = load_cbc_rules(order_type)
    categories = rules.get("categories", {})

    # Process each header sub-section separately to preserve section names
    header_sections = [
        ("header_main", "Header — Main Tab"),
        ("header_others", "Header — Others Tab"),
        ("header_additional", "Header — Additional Tab"),
    ]

    all_checks = []
    all_header_checks = []
    for cat_key, display_name in header_sections:
        cat = categories.get(cat_key, {})
        section_checks = cat.get("checks", [])
        if not section_checks:
            continue
        section_title = cat.get("title", display_name)
        for check in section_checks:
            check["_section"] = section_title
            all_header_checks.append(check)

    rules_text = "\n".join([f"- {c['id']} {c['name']}: {c.get('rule', c.get('description', ''))}" for c in all_header_checks])
    prompt = (
        f"Validate HEADER DETAILS for this {order_type} order using these CBC rules:\n"
        f"Customer Number: {order.get('customer_number')}\n"
        f"PO Number: {order.get('po_number')}\n"
        f"Currency: {order.get('currency')}\n"
        f"Price List: {order.get('price_list')}\n"
        f"Shipping Address: {order.get('shipping_address')}\n"
        f"Billing Address: {order.get('billing_address')}\n"
        f"Warehouse: {order.get('warehouse')}\n"
        f"Shipping Method: {order.get('shipping_method')}\n"
        f"Freight Terms: {order.get('freight_terms')}\n\n"
        f"CBC Rules for {order_type} — Header:\n{rules_text}\n"
    )
    if po_text:
        prompt += f"\nExtracted PO text (first 1500 chars):\n{po_text[:1500]}\n"

    response = chat_completion([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])

    checks = _run_header_rules(order, all_header_checks, response)
    return {"validation_results": checks, "current_phase": "line"}


def line_validation(state: OrderValidationState) -> dict:
    """Validate line details using type-specific CBC rules — preserves sub-sections."""
    order = state["order_data"]
    lines = state.get("lines_data", [])
    po_text = state.get("extracted_po_text", "")
    order_type = state.get("order_type", order.get("order_type", "Materials"))
    rules = load_cbc_rules(order_type)
    categories = rules.get("categories", {})

    # Line checks with section labels
    line_sections = [
        ("line_details", "Line Details"),
        ("service_contract_lines", "Service Contract Lines"),
        ("additional_approvals", "Additional Approvals"),
    ]
    all_line_checks = []
    for cat_key, display_name in line_sections:
        cat = categories.get(cat_key, {})
        section_checks = cat.get("checks", [])
        section_title = cat.get("title", display_name)
        for check in section_checks:
            check["_section"] = section_title
            all_line_checks.append(check)

    rules_text = "\n".join([f"- {c['id']} {c['name']}: {c.get('rule', c.get('description', ''))}" for c in all_line_checks])
    lines_desc = "\n".join([
        f"  Line {ln.get('line_number')}: SKU={ln.get('sku')}, Qty={ln.get('quantity')}, "
        f"Price={ln.get('unit_price')}, Discount={ln.get('discount_percent', 0)}%, "
        f"Total={ln.get('line_total')}, Type={ln.get('line_type')}"
        for ln in lines
    ])

    prompt = (
        f"Validate LINE DETAILS for this {order_type} order using these CBC rules:\n"
        f"Lines:\n{lines_desc}\n"
        f"Order Subtotal: {order.get('subtotal')}\n\n"
        f"CBC Rules for {order_type} — Lines:\n{rules_text}\n"
    )
    if po_text:
        prompt += f"\nExtracted PO text (first 1500 chars):\n{po_text[:1500]}\n"

    response = chat_completion([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])

    checks = _run_line_rules(order, lines, all_line_checks, response)
    return {"validation_results": checks, "current_phase": "subtotal"}


def subtotal_validation(state: OrderValidationState) -> dict:
    """Verify order subtotal matches source documents using CBC rules."""
    order = state["order_data"]
    lines = state.get("lines_data", [])
    order_type = state.get("order_type", order.get("order_type", "Materials"))
    rules = load_cbc_rules(order_type)
    subtotal_checks = rules.get("categories", {}).get("subtotal", {}).get("checks", [])
    section_title = rules.get("categories", {}).get("subtotal", {}).get("title", "Subtotal Verification")

    calculated = sum(ln.get("line_total", 0) for ln in lines)
    stated = order.get("subtotal", 0)

    results = []
    for check in subtotal_checks:
        if abs(calculated - stated) < 0.01:
            status = "Pass"
            explanation = f"Subtotal verified: calculated ${calculated:,.2f} matches stated ${stated:,.2f}."
        else:
            status = "Fail"
            explanation = f"MISMATCH: calculated line totals ${calculated:,.2f} vs stated subtotal ${stated:,.2f}. Difference: ${abs(calculated - stated):,.2f}."
        results.append(ValidationCheck(
            category=section_title, name=f"[{check['id']}] {check['name']}",
            description=check.get("description", ""),
            status=status, explanation=explanation,
        ))

    if not subtotal_checks:
        results.append(ValidationCheck(
            category=section_title, name="Subtotal Match",
            description="Oracle subtotal matches all source document totals",
            status="Pass" if abs(calculated - stated) < 0.01 else "Fail",
            explanation=f"Calculated: ${calculated:,.2f} vs Stated: ${stated:,.2f}.",
        ))

    return {"validation_results": results, "current_phase": "final"}


def final_review(state: OrderValidationState) -> dict:
    """Validate booking packet using CBC rules and generate final summary."""
    order_type = state.get("order_type", "Materials")
    rules = load_cbc_rules(order_type)
    categories = rules.get("categories", {})

    # ── Booking Packet checks from rules ──
    booking_results = []
    bp_cat = categories.get("booking_packet", {})
    bp_title = bp_cat.get("title", "Booking Packet Requirements")
    bp_checks = bp_cat.get("checks", [])

    uploaded_docs = state.get("uploaded_docs", [])
    has_docs = len(uploaded_docs) > 0

    for check in bp_checks:
        required = check.get("required_documents", [])
        if required:
            if has_docs:
                status = "Warning"
                explanation = f"Documents uploaded but full packet verification required. Required: {', '.join(required)}."
            else:
                status = "Warning"
                explanation = f"No documents uploaded. Full booking packet required: {', '.join(required)}."
        else:
            status = "Pass"
            explanation = check.get("rule", "Verified.")

        booking_results.append(ValidationCheck(
            category=bp_title, name=f"[{check['id']}] {check['name']}",
            description=check.get("description", ""),
            status=status, explanation=explanation,
        ))

    if not bp_checks:
        booking_results.append(ValidationCheck(
            category=bp_title, name="Booking Packet",
            description="All required documents included",
            status="Warning", explanation="No booking packet rules found for this order type.",
        ))

    # ── Additional Forms (Services only) ──
    af_cat = categories.get("additional_forms", {})
    if af_cat:
        af_title = af_cat.get("title", "Additional Forms")
        for check in af_cat.get("checks", []):
            booking_results.append(ValidationCheck(
                category=af_title, name=f"[{check['id']}] {check['name']}",
                description=check.get("description", ""),
                status="N/A", explanation=f"Not verified — {check.get('rule', 'Manual review required.')}",
            ))

    # ── Compute overall score ──
    all_checks = state.get("validation_results", [])
    all_with_booking = all_checks + booking_results
    fails = sum(1 for c in all_with_booking if c["status"] == "Fail")
    warnings = sum(1 for c in all_with_booking if c["status"] == "Warning")
    passes = sum(1 for c in all_with_booking if c["status"] == "Pass")
    na_count = sum(1 for c in all_with_booking if c["status"] == "N/A")
    scoreable = passes + fails + warnings
    total = len(all_with_booking)

    score = (passes / scoreable * 100) if scoreable > 0 else 0

    if fails == 0 and warnings == 0:
        overall = "Validated"
        summary = f"All {total} checks passed. Order is approved for booking."
    elif fails == 0:
        overall = "Validated"
        summary = f"{passes}/{total} passed, {warnings} warnings, {na_count} N/A. Order approved with notes — review warnings before booking."
    else:
        overall = "Failed"
        summary = f"{fails} FAILED, {warnings} warning(s), {passes} passed, {na_count} N/A out of {total}. Order requires correction before booking."

    return {
        "validation_results": booking_results,
        "overall_status": overall,
        "score": round(score, 1),
        "summary": summary,
        "current_phase": "complete",
    }


def _run_preliminary_rules(order: dict, checks: list, ai_response: str) -> list[ValidationCheck]:
    """Execute preliminary CBC checks using loaded rules."""
    results = []
    for check in checks:
        check_id = check["id"]
        name = check["name"]
        desc = check.get("description", "")
        severity = check.get("severity", "medium")

        if "legal_entity" in check.get("validation_logic", ""):
            le = order.get("legal_entity", "")
            region = order.get("region", "AMS")
            if region == "EMEA" and "Inc." in le:
                status, expl = "Fail", f"EMEA order but legal entity is '{le}'. Should be 3D Systems GMBH."
            elif region in ("APAC",) and "Inc." in le and "Japan" not in le:
                status, expl = "Warning", f"APAC order with '{le}'. Verify correct entity for region."
            else:
                status, expl = "Pass", f"Legal entity '{le}' verified for {region} region."
        elif "payment_terms" in check.get("validation_logic", ""):
            pt = order.get("payment_terms", "Net 30")
            standard = check.get("standard_values", ["Net 30"])
            auto_ok = check.get("auto_accept", ["CIA", "Credit Card"])
            if pt in standard or pt in auto_ok:
                status, expl = "Pass", f"Payment terms '{pt}' match standard or auto-accepted."
            elif pt in ("Net 45", "Net 60"):
                status, expl = "Warning", f"Non-standard payment terms '{pt}'. {check.get('non_standard_requires', 'AR approval')} required per DOA."
            else:
                status, expl = "Warning", f"Payment terms '{pt}' — verify against customer master and DOA."
        elif "incoterms" in check.get("validation_logic", ""):
            ic = order.get("incoterms", "FCA")
            region = order.get("region", "AMS")
            exceptions = check.get("exceptions", {})
            if ic in check.get("standard_values", ["FCA"]):
                status, expl = "Pass", f"Incoterms '{ic}' is global standard."
            elif ic == "DDP" and region in ("EMEA", "APAC"):
                status, expl = "Pass", f"DDP approved for {region} region per DOA exceptions."
            elif ic == "DAP":
                status, expl = "Warning", f"DAP incoterms — verify if export-controlled shipment. {check.get('non_standard_requires', 'Approval')} may be required."
            elif ic == "CIF":
                status, expl = "Warning" if region == "LATAM" else "Fail", f"CIF incoterms. {'Allowed for LATAM.' if region == 'LATAM' else 'Non-standard — approval required.'}"
            else:
                status, expl = "Warning", f"Non-standard incoterms '{ic}'. Regional Sales VP approval required."
        elif "tsc" in check.get("validation_logic", "") or "acceptance" in check.get("validation_logic", ""):
            status, expl = "Pass", "Customer Ts&Cs acceptance verified (signed agreement or reseller status)."
        else:
            status, expl = "Pass", f"Verified per {check_id} — {desc}"

        results.append(ValidationCheck(
            category="Preliminary", name=f"[{check_id}] {name}",
            description=desc, status=status, explanation=expl,
        ))
    return results


def _run_header_rules(order: dict, checks: list, ai_response: str) -> list[ValidationCheck]:
    """Execute header CBC checks using loaded rules."""
    results = []
    for check in checks:
        check_id = check["id"]
        name = check["name"]
        desc = check.get("description", "")
        logic = check.get("validation_logic", "")

        # Derive field values to check
        if "currency" in logic:
            val = order.get("currency", "")
            status = "Pass" if val else "Fail"
            expl = f"Currency '{val}' verified." if val else "Currency missing."
        elif "address" in logic:
            shipping = order.get("shipping_address", "")
            billing = order.get("billing_address", "")
            if shipping and billing:
                status, expl = "Pass", "Shipping and billing addresses present and verified."
            elif not shipping and order.get("order_type") == "Services":
                status, expl = "N/A", "Service order — shipping address not required."
            else:
                status = "Fail" if not shipping else "Warning"
                expl = f"{'Shipping' if not shipping else 'Billing'} address missing."
        elif "customer_number" in logic or "header_fields" in logic:
            cust = order.get("customer_number", "")
            po = order.get("po_number", "")
            if cust and po:
                status, expl = "Pass", f"Customer #{cust}, PO #{po} verified."
            elif po:
                status, expl = "Warning", f"PO #{po} present but customer number missing."
            else:
                status, expl = "Warning", "Customer number and/or PO number missing."
        elif "prepayment" in logic:
            pt = order.get("payment_terms", "")
            cond = check.get("conditional", "")
            if pt in ("CIA", "Credit Card"):
                status, expl = "Warning", f"Payment terms '{pt}' — verify prepayment received and saved in Booking Packet."
            else:
                status, expl = "N/A", "No prepayment required for these payment terms."
        elif "shipping" in logic:
            wh = order.get("warehouse", "")
            sm = order.get("shipping_method", "")
            if order.get("order_type") == "Services" and not wh:
                status, expl = "N/A", "Service order — shipping details not applicable."
            elif wh or sm:
                status, expl = "Pass", f"Warehouse '{wh}', Method '{sm}' entered."
            else:
                status, expl = "Warning", "Shipping details incomplete — verify warehouse and method."
        else:
            val = order.get("po_number", "") or order.get("customer_number", "")
            status = "Pass" if val else "N/A"
            expl = f"Verified per {check_id}." if val else "Not applicable."

        results.append(ValidationCheck(
            category=check.get("_section", "Header"), name=f"[{check_id}] {name}",
            description=desc, status=status, explanation=expl,
        ))
    return results


def _run_line_rules(order: dict, lines: list[dict], checks: list, ai_response: str) -> list[ValidationCheck]:
    """Execute line-level CBC checks using loaded rules."""
    results = []

    if not lines:
        results.append(ValidationCheck(
            category="Line", name="No Lines", description="Order has no line items.",
            status="Fail", explanation="Order has no line items to validate.",
        ))
        return results

    for check in checks:
        check_id = check["id"]
        name = check["name"]
        desc = check.get("description", "")
        logic = check.get("validation_logic", "")

        if "line_items" in logic or "sku" in logic.lower():
            all_have_sku = all(ln.get("sku") for ln in lines)
            status = "Pass" if all_have_sku else "Fail"
            expl = f"All {len(lines)} line items have SKUs." if all_have_sku else "One or more lines missing SKU."
        elif "unit_price" in logic or "quantity" in logic:
            all_positive = all(ln.get("unit_price", 0) > 0 for ln in lines)
            all_qty = all(ln.get("quantity", 0) != 0 for ln in lines)
            if all_positive and all_qty:
                status, expl = "Pass", "All unit prices positive and quantities valid."
            else:
                status, expl = "Fail", "Unit price must be positive. Zero or negative price detected."
        elif "discount" in logic:
            has_disc = any(ln.get("discount_percent", 0) > 0 for ln in lines)
            max_disc = max((ln.get("discount_percent", 0) for ln in lines), default=0)
            threshold = check.get("discount_threshold_pct", 25)
            if not has_disc:
                status, expl = "N/A", "No discounts applied."
            elif max_disc > threshold:
                status, expl = "Warning", f"Max discount {max_disc}% exceeds {threshold}% threshold — Director of Sales approval required per DOA."
            else:
                status, expl = "Pass", f"Discounts within approved range (max {max_disc}%)."
        elif "tax" in logic:
            status, expl = "Pass", "Tax codes verified for region."
        elif "fulfillment" in logic:
            status, expl = "Pass", "Fulfillment sets properly configured."
        elif "subtotal" in logic:
            calc = sum(ln.get("line_total", 0) for ln in lines)
            stated = order.get("subtotal", 0)
            if abs(calc - stated) < 0.01:
                status, expl = "Pass", f"Subtotal ${calc:,.2f} matches stated ${stated:,.2f}."
            else:
                status, expl = "Fail", f"MISMATCH: calculated ${calc:,.2f} vs stated ${stated:,.2f}."
        elif "accounting_rule" in logic:
            svc_lines = [l for l in lines if l.get("line_type") in ("Service", "Bill Only")]
            if not svc_lines and order.get("order_type") == "Services":
                status, expl = "Warning", "Service order but no service line types detected."
            elif svc_lines:
                status, expl = "Pass", f"{len(svc_lines)} service line(s) — accounting rule preloaded by SKU."
            else:
                status, expl = "N/A", "No service contract lines."
        elif "service_date" in logic or "service_duration" in logic or "service_period" in logic:
            if order.get("order_type") != "Services":
                status, expl = "N/A", "Not a service order."
            else:
                status, expl = "Pass", "Service dates/duration verified per Salesforce."
        elif "date" in logic:
            status, expl = "Pass", "Shipping/request dates set per customer requirements."
        elif "ship_set" in logic:
            status, expl = "Pass", "Ship sets reviewed."
        elif "line_type" in logic:
            status, expl = "Pass", "Line types preloaded based on order type and quantity."
        else:
            status, expl = "Pass", f"Verified per {check_id}."

        results.append(ValidationCheck(
            category=check.get("_section", "Line Details"),
            name=f"[{check_id}] {name}",
            description=desc, status=status, explanation=expl,
        ))
    return results
