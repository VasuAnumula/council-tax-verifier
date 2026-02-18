"""
AI-powered field extraction using Claude Vision.

This is the CORE of the system. Instead of writing regex rules for each
council's layout, Claude reads the document image directly and extracts
structured data. This handles the 300+ UK council format variation
automatically because Claude understands document structure.
"""
import base64
import io
import json
import logging
import anthropic
from PIL import Image
from config.settings import ANTHROPIC_API_KEY, CLAUDE_MODEL

logger = logging.getLogger(__name__)

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# ──────────────────────────────────────────────────────────────────────
# COUNCIL TAX EXTRACTION PROMPT
#
# This prompt is designed to work with ANY UK council tax bill format.
# Claude's language understanding handles the layout variation.
# The prompt focuses on WHAT to extract, not WHERE to find it.
# ──────────────────────────────────────────────────────────────────────

COUNCIL_TAX_PROMPT = """You are an expert UK council tax bill analyser. You will be shown an image of a council tax bill from any UK council. Each council has a completely different layout and format, but they all contain similar information.

Your task: Extract ALL fields below and return ONLY a valid JSON object. No other text.

FIELDS TO EXTRACT:
{
  "account_holder_names": ["list", "of", "all", "names"],
  "property_address": "full address including postcode",
  "bill_date": "YYYY-MM-DD or null",
  "council_tax_band": "A/B/C/D/E/F/G/H",
  "gross_annual_charge": 0.00,
  "discount_type": "e.g. Single Person 25% or null if none",
  "discount_percentage": 0,
  "discount_amount": 0.00,
  "net_annual_charge": 0.00,
  "billing_period_start": "YYYY-MM-DD",
  "billing_period_end": "YYYY-MM-DD",
  "billing_months": 12,
  "total_amount_payable": 0.00,
  "payments_already_made": 0.00,
  "payment_schedule_type": "e.g. 10 monthly instalments / 12 monthly / employee deduction",
  "payment_schedule_details": "brief description of instalment amounts",
  "council_name": "name of the billing authority",
  "account_reference": "council account number/reference",
  "includes_water_charges": false,
  "water_charges_amount": 0.00,
  "council_tax_only_amount": 0.00,
  "confidence": 0.0
}

CRITICAL EXTRACTION RULES:
1. NAMES: Extract ALL names. Joint applicants may appear as "Mr A Smith and Mrs B Smith" on one line, or on separate lines. Include titles (Mr/Mrs/Miss/Ms/Dr).
2. GROSS vs NET: If a discount is applied, gross_annual_charge is BEFORE discount, net_annual_charge is AFTER. If NO discount, both should be the same value.
3. DISCOUNTS: Look for "single person", "single occupancy", "25% discount", or similar. The bill may show the deduction as a negative line item.
4. SCOTTISH BILLS: Scottish councils (e.g. South Lanarkshire, Edinburgh, Glasgow) often include water charges from Scottish Water. If water charges are present, set includes_water_charges=true, extract the water_charges_amount, and set council_tax_only_amount to the council tax portion EXCLUDING water.
5. PAYMENTS MADE: If the bill shows a remaining balance after deducting payments, extract the original total and the payments made separately.
6. BILLING PERIOD: Usually 01 April to 31 March. If the bill covers a partial year (e.g. starts November), set billing_months to the actual number of months covered.
7. TOTAL AMOUNT PAYABLE: This is the actual amount the customer must pay - after discounts and after deducting any payments already made.
8. PAYMENT SCHEDULE: Look for instalment dates and amounts. Note whether it's 10 monthly, 12 monthly, or another arrangement.
9. NUMBERS: Return all monetary values as numbers (not strings). No £ signs. Round to 2 decimal places.
10. NULL VALUES: If a field genuinely cannot be found, set it to null. But try hard - the information is almost always there somewhere.
11. CONFIDENCE: Rate your overall confidence 0.0-1.0. Below 0.7 means you're uncertain about key fields.

REMEMBER: Every UK council formats their bill differently. Don't assume any particular layout. Read the entire document carefully and extract the data based on meaning, not position."""


def image_to_base64(pil_image):
    """Convert PIL Image to base64 string for Claude API."""
    buf = io.BytesIO()
    pil_image.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def extract_council_tax(images):
    """
    Extract council tax fields from document images using Claude Vision.

    Args:
        images: List of PIL Images (pages of the document)

    Returns:
        dict with all extracted fields, or None if extraction failed
    """
    # Build message content: images + prompt
    content = []

    for i, img in enumerate(images):
        img_b64 = image_to_base64(img)
        content.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/png",
                "data": img_b64,
            },
        })

    content.append({
        "type": "text",
        "text": COUNCIL_TAX_PROMPT,
    })

    try:
        logger.info(f"Sending {len(images)} image(s) to Claude for extraction...")
        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=2000,
            messages=[{"role": "user", "content": content}],
        )

        # Parse response
        response_text = message.content[0].text.strip()

        # Clean markdown code fences if present
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            # Remove first line (```json) and last line (```)
            response_text = "\n".join(lines[1:-1])

        extracted = json.loads(response_text)

        logger.info(f"Extraction successful. Confidence: {extracted.get('confidence', 'N/A')}")
        logger.info(f"  Council: {extracted.get('council_name', 'Unknown')}")
        logger.info(f"  Names: {extracted.get('account_holder_names', [])}")
        logger.info(f"  Band: {extracted.get('council_tax_band', 'Unknown')}")
        logger.info(f"  Net annual: £{extracted.get('net_annual_charge', 'N/A')}")

        return extracted

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Claude response as JSON: {e}")
        logger.error(f"Raw response: {response_text[:500]}")
        return None

    except anthropic.APIError as e:
        logger.error(f"Claude API error: {e}")
        return None

    except Exception as e:
        logger.error(f"Unexpected extraction error: {e}", exc_info=True)
        return None


def extract_document(images, document_type="council_tax"):
    """
    Main entry point for document extraction.
    Routes to the correct extraction function based on document type.

    Args:
        images: List of PIL Images
        document_type: String identifying the doc type

    Returns:
        dict with extracted fields, or None
    """
    extractors = {
        "council_tax": extract_council_tax,
        # Future document types:
        # "payslip": extract_payslip,
        # "bank_statement": extract_bank_statement,
        # "p60": extract_p60,
        # "utility_bill": extract_utility_bill,
    }

    extractor = extractors.get(document_type)
    if not extractor:
        logger.error(f"Unknown document type: {document_type}")
        return None

    return extractor(images)
