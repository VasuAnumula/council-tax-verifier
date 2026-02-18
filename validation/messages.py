"""
Customer-acceptable rejection messages.
BD requires all rejections to have clear, friendly wording.
"""

MESSAGES = {
    "poor_scan": (
        "The uploaded document could not be read clearly. "
        "Please upload a clearer photo or scan of your council tax bill."
    ),
    "wrong_document": (
        "The uploaded document does not appear to be a council tax bill. "
        "Please upload your most recent council tax bill."
    ),
    "name_mismatch": (
        "The name on the uploaded council tax bill does not match the application. "
        "Please upload a council tax bill in the applicant's name."
    ),
    "address_mismatch": (
        "The address on the uploaded council tax bill does not match the property "
        "on the application. Please check and re-upload."
    ),
    "outdated": (
        "The uploaded council tax bill is not from the current financial year. "
        "Please upload your most recent council tax bill."
    ),
    "incomplete": (
        "The uploaded document appears to be incomplete or partially cut off. "
        "Please upload the full council tax bill."
    ),
    "extraction_failed": (
        "We were unable to process the uploaded document. Please ensure it is "
        "a clear, complete photo or scan of your council tax bill and try again."
    ),
    "low_confidence": (
        "The uploaded document could not be verified with sufficient confidence. "
        "Please upload a clearer copy of your council tax bill."
    ),
    "manual_review_name": (
        "The document has been received and requires manual review. "
        "Our team will review it shortly."
    ),
    "manual_review_address": (
        "The document has been received and requires manual review "
        "due to an address discrepancy. Our team will review it shortly."
    ),
    "success": "Council tax bill verified successfully.",
}
