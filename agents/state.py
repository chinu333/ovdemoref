from typing import TypedDict, Annotated, Literal
from operator import add


class ValidationCheck(TypedDict):
    category: str
    name: str
    description: str
    status: str  # Pass, Fail, Warning, N/A
    explanation: str


class OrderValidationState(TypedDict):
    order_id: int
    order_type: str  # Materials, Spares, Services
    order_data: dict
    lines_data: list[dict]
    uploaded_docs: list[str]
    extracted_po_text: str
    validation_results: Annotated[list[ValidationCheck], add]
    current_phase: str
    overall_status: str
    score: float
    summary: str
    error: str
