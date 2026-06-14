"""LangGraph workflow definition for AEGIS order validation."""
from langgraph.graph import StateGraph, END
from agents.state import OrderValidationState
from agents.nodes import (
    parse_documents,
    preliminary_validation,
    header_validation,
    line_validation,
    subtotal_validation,
    final_review,
)


def build_validation_graph() -> StateGraph:
    """Build the order validation LangGraph workflow.

    Flow: parse_documents -> preliminary -> header -> line -> subtotal -> final_review -> END
    """
    graph = StateGraph(OrderValidationState)

    graph.add_node("parse_documents", parse_documents)
    graph.add_node("preliminary_validation", preliminary_validation)
    graph.add_node("header_validation", header_validation)
    graph.add_node("line_validation", line_validation)
    graph.add_node("subtotal_validation", subtotal_validation)
    graph.add_node("final_review", final_review)

    graph.set_entry_point("parse_documents")
    graph.add_edge("parse_documents", "preliminary_validation")
    graph.add_edge("preliminary_validation", "header_validation")
    graph.add_edge("header_validation", "line_validation")
    graph.add_edge("line_validation", "subtotal_validation")
    graph.add_edge("subtotal_validation", "final_review")
    graph.add_edge("final_review", END)

    return graph.compile()


validation_workflow = build_validation_graph()


def run_validation(order_data: dict, lines_data: list[dict], uploaded_docs: list[str] = None) -> dict:
    """Execute the full validation workflow for an order.

    Returns dict with: validation_results, overall_status, score, summary
    """
    initial_state = OrderValidationState(
        order_id=order_data.get("id", 0),
        order_type=order_data.get("order_type", "Materials"),
        order_data=order_data,
        lines_data=lines_data or [],
        uploaded_docs=uploaded_docs or [],
        extracted_po_text="",
        validation_results=[],
        current_phase="start",
        overall_status="Pending",
        score=0.0,
        summary="",
        error="",
    )

    result = validation_workflow.invoke(initial_state)

    return {
        "validation_results": result.get("validation_results", []),
        "overall_status": result.get("overall_status", "Failed"),
        "score": result.get("score", 0.0),
        "summary": result.get("summary", "Validation incomplete."),
    }
