"""
Address matching for comparing extracted property address with Salesforce data.
Postcode must match exactly. Street address uses fuzzy matching.
"""
import re
import logging
from rapidfuzz import fuzz

logger = logging.getLogger(__name__)

# UK address abbreviation mappings
ABBREVIATIONS = {
    "street": "st", "road": "rd", "avenue": "ave", "drive": "dr",
    "lane": "ln", "court": "ct", "close": "cl", "crescent": "cres",
    "terrace": "terr", "gardens": "gdns", "place": "pl", "grove": "gr",
    "square": "sq", "way": "wy", "park": "pk", "hill": "hl",
    "north": "n", "south": "s", "east": "e", "west": "w",
}


def extract_postcode(address):
    """Extract UK postcode from address string. Returns normalised (no space) or None."""
    if not address:
        return None
    match = re.search(r"[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}", address.upper())
    return match.group(0).replace(" ", "") if match else None


def normalise_address(address):
    """Standardise an address for comparison."""
    if not address:
        return ""
    addr = address.lower()
    for full, abbr in ABBREVIATIONS.items():
        addr = re.sub(rf"\b{full}\b", abbr, addr)
    addr = re.sub(r"[^a-z0-9\s]", "", addr)
    return " ".join(addr.split())


def match_addresses(extracted_address, salesforce_address):
    """
    Compare extracted address from document with Salesforce property address.
    Postcode must match exactly; rest uses fuzzy matching.

    Returns:
        dict with 'match', 'score', 'reason', 'details'
    """
    if not salesforce_address:
        return {
            "match": True,
            "score": 100,
            "reason": "No Salesforce address to compare (skipped)",
            "details": None,
        }

    if not extracted_address:
        return {
            "match": False,
            "score": 0,
            "reason": "No address extracted from document",
            "details": None,
        }

    pc_extracted = extract_postcode(extracted_address)
    pc_salesforce = extract_postcode(salesforce_address)

    details = {
        "extracted_postcode": pc_extracted,
        "salesforce_postcode": pc_salesforce,
        "extracted_address": extracted_address,
        "salesforce_address": salesforce_address,
    }

    # Postcode check (mandatory)
    if pc_extracted and pc_salesforce:
        if pc_extracted != pc_salesforce:
            return {
                "match": False,
                "score": 0,
                "reason": f"Postcodes do not match: {pc_extracted} vs {pc_salesforce}",
                "details": details,
            }
    elif not pc_extracted:
        return {
            "match": False,
            "score": 0,
            "reason": "Could not extract postcode from document",
            "details": details,
        }

    # Fuzzy match the full normalised address
    n1 = normalise_address(extracted_address)
    n2 = normalise_address(salesforce_address)
    score = fuzz.token_sort_ratio(n1, n2)
    details["normalised_score"] = score

    if score >= 75:
        return {"match": True, "score": score, "reason": "Address matches", "details": details}
    else:
        return {
            "match": False,
            "score": score,
            "reason": "Address does not match application",
            "details": details,
        }
