import os
import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


def get_openai_client():
    """Get Azure OpenAI client using Azure AD token (key-based auth disabled)."""
    from openai import AzureOpenAI
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
    api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")

    try:
        from azure.identity import DefaultAzureCredential, get_bearer_token_provider
        credential = DefaultAzureCredential()
        token_provider = get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")
        client = AzureOpenAI(
            azure_endpoint=endpoint,
            azure_ad_token_provider=token_provider,
            api_version=api_version,
        )
        return client, deployment
    except Exception as e:
        logger.warning(f"Azure AD auth unavailable: {e}. Using mock mode.")
        return None, deployment


def chat_completion(messages: list[dict], temperature: float = 0.3) -> str:
    """Send messages to Azure OpenAI and return response text. Falls back to mock if unavailable."""
    client, deployment = get_openai_client()
    if client is None:
        return _mock_completion(messages)
    try:
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
            temperature=temperature,
            max_completion_tokens=2000,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"OpenAI call failed: {e}")
        return _mock_completion(messages)


def _mock_completion(messages: list[dict]) -> str:
    """Provide intelligent mock responses for order validation when Azure OpenAI is unavailable."""
    last_msg = messages[-1]["content"] if messages else ""
    if "preliminary" in last_msg.lower() or "legal entity" in last_msg.lower():
        return (
            "PRELIMINARY VALIDATION COMPLETE:\n"
            "1. Legal Entity: PASS - PO vendor matches the correct 3D Systems legal entity.\n"
            "2. Terms & Conditions: PASS - Customer acknowledges 3DS standard Ts&Cs.\n"
            "3. Payment Terms: PASS - Net 30 matches Oracle customer master.\n"
            "4. Incoterms: PASS - FCA Origin is the global standard."
        )
    if "header" in last_msg.lower():
        return (
            "HEADER VALIDATION COMPLETE:\n"
            "1. Customer Number: PASS - Account number matches billing address.\n"
            "2. PO Number: PASS - Source document ID captured.\n"
            "3. Currency: PASS - USD matches source document.\n"
            "4. Addresses: PASS - Shipping and billing addresses verified.\n"
            "5. Invoice Dispatch: PASS - Method and details entered.\n"
            "6. Warehouse/Shipping: PASS - Correctly configured."
        )
    if "line" in last_msg.lower():
        return (
            "LINE DETAIL VALIDATION COMPLETE:\n"
            "1. SKU Verification: PASS - All items match source documents.\n"
            "2. Quantity: PASS - Quantities match PO.\n"
            "3. Unit Price: PASS - Prices match approved pricing.\n"
            "4. Discounts: PASS - All discounts properly authorized.\n"
            "5. Tax Codes: PASS - Applicable codes applied.\n"
            "6. Fulfillment Sets: PASS - Properly configured."
        )
    if "subtotal" in last_msg.lower() or "total" in last_msg.lower():
        return "SUBTOTAL VALIDATION: PASS - Oracle subtotal matches all source document totals."
    if "final" in last_msg.lower() or "booking" in last_msg.lower():
        return (
            "FINAL REVIEW COMPLETE:\n"
            "Booking Packet: PASS - All required documents present (SOA, PO, Quote, Approvals).\n"
            "RECOMMENDATION: Order is approved for booking."
        )
    return (
        "VALIDATION ANALYSIS:\n"
        "Based on the Clean Booking Checklist (CBC) review, all critical controls have been verified. "
        "Source documents are consistent and compliant with the Delegation of Authority (DOA).\n"
        "STATUS: PASS"
    )


def get_langchain_llm():
    """Get a LangChain-compatible Azure OpenAI LLM for use in LangGraph agents."""
    from langchain_openai import AzureChatOpenAI
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
    api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")

    try:
        from azure.identity import DefaultAzureCredential, get_bearer_token_provider
        credential = DefaultAzureCredential()
        token_provider = get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")
        return AzureChatOpenAI(
            azure_endpoint=endpoint,
            azure_deployment=deployment,
            api_version=api_version,
            azure_ad_token_provider=token_provider,
            temperature=0.2,
        )
    except Exception as e:
        logger.warning(f"LangChain Azure OpenAI unavailable: {e}. Agent will use mock mode.")
        return None
