"""
Main validation engine. Runs all checks and returns the final verdict.
"""
import logging
from datetime import datetime
from validation.name_matcher import match_names
from validation.address_matcher import match_addresses
from validation.calculator import calculate_monthly_expenditure
from validation.messages import MESSAGES
from config.settings import STATUS_ACCEPTED, STATUS_NOT_ACCEPTED, STATUS_PENDING

logger = logging.getLogger(__name__)


def validate_council_tax(extracted, sf_data):
    """
    Run full validation on extracted council tax data.

    Args:
        extracted: dict from Claude AI extraction
        sf_data: dict with Salesforce applicant data
            - applicant_name (str or None)
            - property_address (str or None)

    Returns:
        dict with:
            status: Salesforce status value
            notes: Customer-friendly message
            needs_manual_review: bool
            calculations: dict from Y3S engine
            validation_details: dict of all check results
    """
    logger.info("Running council tax validation...")

    # ── Check 1: Did extraction succeed? ──
    if not extracted:
        return _reject("extraction_failed")

    # ── Check 2: AI confidence check ──
    confidence = extracted.get("confidence", 0)
    if confidence < 0.6:
        logger.warning(f"Low AI confidence: {confidence}")
        return _reject("low_confidence")

    # ── Check 3: Is this actually a council tax bill? ──
    band = extracted.get("council_tax_band")
    council = extracted.get("council_name")
    if not band and not council:
        return _reject("wrong_document")

    # ── Check 4: Calculate monthly expenditure (Y3S logic) ──
    calculations = calculate_monthly_expenditure(extracted)

    # ── Check 5: Name matching ──
    name_result = match_names(
        extracted.get("account_holder_names", []),
        sf_data.get("applicant_name"),
    )

    if not name_result["match"]:
        if name_result["score"] >= 70:
            # Partial match → manual review (don't auto-reject)
            return _manual_review("manual_review_name", calculations, {
                "name_check": name_result,
            })
        else:
            # Clear mismatch → reject
            return _reject("name_mismatch", calculations, {
                "name_check": name_result,
            })

    # ── Check 6: Address matching ──
    addr_result = match_addresses(
        extracted.get("property_address"),
        sf_data.get("property_address"),
    )

    if not addr_result["match"]:
        # BD's instruction: address mismatches should be flagged for manual review
        return _manual_review("manual_review_address", calculations, {
            "name_check": name_result,
            "address_check": addr_result,
        })

    # ── Check 7: Billing period recency ──
    period_end = extracted.get("billing_period_end")
    if period_end:
        try:
            end_date = datetime.strptime(period_end, "%Y-%m-%d")
            # Bill should cover current or recent financial year
            if end_date.year < datetime.now().year - 1:
                return _reject("outdated", calculations, {
                    "name_check": name_result,
                    "address_check": addr_result,
                })
        except ValueError:
            pass  # Can't parse date, skip this check

    # ── ALL CHECKS PASSED ──
    logger.info("All validation checks passed!")
    return {
        "status": STATUS_ACCEPTED,
        "notes": MESSAGES["success"],
        "needs_manual_review": False,
        "calculations": calculations,
        "validation_details": {
            "name_check": name_result,
            "address_check": addr_result,
            "confidence": confidence,
        },
    }


def _reject(reason_key, calculations=None, details=None):
    """Build a rejection response."""
    return {
        "status": STATUS_NOT_ACCEPTED,
        "notes": MESSAGES.get(reason_key, MESSAGES["extraction_failed"]),
        "needs_manual_review": False,
        "calculations": calculations,
        "validation_details": details or {},
    }


def _manual_review(reason_key, calculations=None, details=None):
    """Build a manual review response."""
    return {
        "status": STATUS_PENDING,  # Keep in Pending Review for manual check
        "notes": MESSAGES.get(reason_key, MESSAGES["manual_review_name"]),
        "needs_manual_review": True,
        "calculations": calculations,
        "validation_details": details or {},
    }
