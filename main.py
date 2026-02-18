"""
Council Tax Verification API Server.

This FastAPI server exposes a POST /api/verify endpoint that Salesforce
calls when a document is uploaded. It processes the document through
the full pipeline and returns structured JSON results.

Run with:
    uvicorn main:app --host 0.0.0.0 --port 8000
"""
import base64
import logging
from typing import Optional
from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel

from pipeline.orchestrator import process_document
from config.settings import API_HOST, API_PORT, LOG_LEVEL, API_SECRET_KEY

# ── Logging Setup ──
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/verifier.log"),
    ],
)
logger = logging.getLogger(__name__)

# ── FastAPI App ──
app = FastAPI(
    title="Document Verification API",
    description="AI-powered document verification for mortgage applications",
    version="1.0.0",
)


# ── API Key Authentication ──
if not API_SECRET_KEY:
    logger.warning("API_SECRET_KEY is not set — all endpoints are unauthenticated. "
                    "Set API_SECRET_KEY in .env before deploying to production.")


async def verify_api_key(x_api_key: Optional[str] = Header(None)):
    """Validate API key from X-API-Key header. Skips auth if no key configured."""
    if not API_SECRET_KEY:
        return  # Dev mode: no key configured, skip auth
    if not x_api_key or x_api_key != API_SECRET_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


# ── Request/Response Models ──
class VerifyRequest(BaseModel):
    """Request body for document verification."""
    document_base64: str  # Base64-encoded document file
    file_type: str = "pdf"  # pdf, jpg, png
    document_type: str = "council_tax"  # extensible
    # Salesforce context for validation:
    applicant_name: Optional[str] = None
    property_address: Optional[str] = None
    record_id: Optional[str] = None


class VerifyFromSalesforceRequest(BaseModel):
    """Request when Salesforce sends just the record ID and we fetch the doc."""
    record_id: str
    document_type: str = "council_tax"
    applicant_name: Optional[str] = None
    property_address: Optional[str] = None


# ── Endpoints ──

@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {"status": "healthy", "service": "council-tax-verifier"}


@app.post("/api/verify", dependencies=[Depends(verify_api_key)])
async def verify_document(req: VerifyRequest):
    """
    Main verification endpoint.

    Salesforce sends the document as base64 along with applicant context.
    Returns structured verification result with pass/fail status,
    extracted fields, calculations, and validation details.
    """
    logger.info(f"Received verification request: type={req.document_type}, "
                f"file_type={req.file_type}, record={req.record_id}")

    MAX_DOCUMENT_SIZE = 50 * 1024 * 1024  # 50 MB

    try:
        # Decode the document
        file_bytes = base64.b64decode(req.document_base64)

        if len(file_bytes) > MAX_DOCUMENT_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"Document too large. Maximum size is {MAX_DOCUMENT_SIZE // (1024 * 1024)} MB",
            )

        logger.info(f"Decoded document: {len(file_bytes)} bytes")

        # Build SF context
        sf_data = {
            "applicant_name": req.applicant_name,
            "property_address": req.property_address,
            "record_id": req.record_id,
        }

        # Run the full pipeline
        result = process_document(
            file_bytes=file_bytes,
            file_type=req.file_type,
            document_type=req.document_type,
            sf_data=sf_data,
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Verification failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/verify-local", dependencies=[Depends(verify_api_key)])
async def verify_local_file(filepath: str, document_type: str = "council_tax",
                            applicant_name: str = None, property_address: str = None):
    """
    Development/testing endpoint: verify a file from local disk.
    Not used in production - only for testing during development.
    """
    result = process_document(
        filepath=filepath,
        document_type=document_type,
        sf_data={
            "applicant_name": applicant_name,
            "property_address": property_address,
        },
    )
    return result


# ── Run ──
if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting server on {API_HOST}:{API_PORT}")
    uvicorn.run(app, host=API_HOST, port=API_PORT)
