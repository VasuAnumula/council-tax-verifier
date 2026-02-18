"""
Main processing pipeline. Coordinates the full document verification flow:
  1. Pre-process image(s)
  2. AI extraction (Claude Vision)
  3. Y3S calculations
  4. Validation against Salesforce data
  5. Return structured result
"""
import time
import logging
from ocr.preprocessor import preprocess
from ocr.ai_parser import extract_document
from validation.rules import validate_council_tax

logger = logging.getLogger(__name__)


def process_document(file_bytes=None, file_type="pdf", filepath=None,
                     document_type="council_tax", sf_data=None):
    """
    Full verification pipeline for a single document.

    Args:
        file_bytes: Raw document bytes (API mode)
        file_type: 'pdf', 'jpg', 'png'
        filepath: Path to file on disk (alternative to bytes)
        document_type: 'council_tax' (extensible for future types)
        sf_data: dict with Salesforce context for validation
            - applicant_name
            - property_address
            - record_id

    Returns:
        dict with complete verification result
    """
    start_time = time.time()
    sf_data = sf_data or {}

    logger.info(f"Starting {document_type} verification pipeline...")

    # ── Step 1: Pre-process ──
    try:
        images = preprocess(
            file_bytes=file_bytes,
            file_type=file_type,
            filepath=filepath,
        )
        logger.info(f"Pre-processed {len(images)} page(s)")
    except Exception as e:
        logger.error(f"Pre-processing failed: {e}", exc_info=True)
        elapsed = time.time() - start_time
        return {
            "status": "Received - Not Accepted",
            "notes": "The uploaded file could not be processed. Please try uploading again in PDF or image format.",
            "processing_time_seconds": round(elapsed, 2),
            "extracted_fields": None,
            "calculations": None,
            "needs_manual_review": False,
        }

    # ── Step 2: AI Extraction ──
    try:
        extracted = extract_document(images, document_type)
    except Exception as e:
        logger.error(f"AI extraction failed: {e}", exc_info=True)
        extracted = None

    # ── Step 3 & 4: Validate (includes Y3S calculations) ──
    if document_type == "council_tax":
        result = validate_council_tax(extracted, sf_data)
    else:
        # Future: route to other validators
        result = validate_council_tax(extracted, sf_data)

    # ── Build final response ──
    elapsed = time.time() - start_time

    response = {
        "status": result["status"],
        "notes": result["notes"],
        "processing_time_seconds": round(elapsed, 2),
        "extracted_fields": extracted,
        "calculations": result.get("calculations"),
        "needs_manual_review": result.get("needs_manual_review", False),
        "validation_details": result.get("validation_details"),
    }

    logger.info(f"Pipeline complete: {result['status']} in {elapsed:.1f}s")

    # ── Write back to Salesforce if record context is available ──
    record_id = sf_data.get("record_id")
    if record_id:
        from config.settings import SF_USERNAME
        if SF_USERNAME:
            try:
                from salesforce.client import get_salesforce_connection
                from salesforce.updater import update_shopping_list
                sf = get_salesforce_connection()
                update_shopping_list(sf, record_id, response["status"], response["notes"])
                logger.info(f"Salesforce write-back succeeded for {record_id}")
            except Exception as e:
                logger.error(f"Salesforce write-back failed for {record_id}: {e}", exc_info=True)

    return response
