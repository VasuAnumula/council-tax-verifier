"""
Fuzzy name matching for comparing extracted names with Salesforce data.
Handles joint applicants, titles, name order variations, OCR errors.
"""
import re
import logging
from rapidfuzz import fuzz

logger = logging.getLogger(__name__)

TITLES = ["mr", "mrs", "ms", "miss", "dr", "prof", "sir", "dame", "rev"]


def normalise_name(name):
    """Strip titles, lowercase, remove extra spaces."""
    if not name:
        return ""
    name = " ".join(name.lower().split())
    for title in TITLES:
        # Remove title followed by space
        name = re.sub(rf"^{title}\s+", "", name)
        name = re.sub(rf"\s+{title}\s+", " ", name)
    return name.strip()


def split_joint_names(name_string):
    """
    Split joint applicant names into individual names.
    Handles: "Mr A Smith and Mrs B Smith", "Mr A Smith & Mrs B Smith",
             "Mr A Smith / Mrs B Smith"
    """
    if not name_string:
        return []
    # Split on 'and', '&', '/'
    parts = re.split(r"\s+(?:and|&|/)\s+", name_string, flags=re.IGNORECASE)
    return [p.strip() for p in parts if p.strip()]


def match_names(extracted_names, salesforce_name):
    """
    Compare extracted name(s) from the document against the Salesforce applicant name.

    The extracted_names can be a list (joint applicants) or a single string.
    Returns match if ANY extracted name matches the Salesforce name.

    Returns:
        dict with 'match', 'score', 'reason', 'details'
    """
    if not salesforce_name:
        return {
            "match": True,  # No SF data to compare against - pass
            "score": 100,
            "reason": "No Salesforce name to compare (skipped)",
            "details": None,
        }

    # Normalise SF name
    sf_normalised = normalise_name(salesforce_name)

    # Build list of extracted names to check
    names_to_check = []
    if isinstance(extracted_names, list):
        for name in extracted_names:
            names_to_check.append(name)
            # Also split each in case it's a combined string
            names_to_check.extend(split_joint_names(name))
    elif isinstance(extracted_names, str):
        names_to_check.append(extracted_names)
        names_to_check.extend(split_joint_names(extracted_names))

    # Deduplicate
    names_to_check = list(set(n for n in names_to_check if n))

    if not names_to_check:
        return {
            "match": False,
            "score": 0,
            "reason": "No names extracted from document",
            "details": None,
        }

    # Check each extracted name against SF name
    best_score = 0
    best_name = None
    for name in names_to_check:
        normalised = normalise_name(name)
        # Use token_sort_ratio: handles reordering ("Smith John" vs "John Smith")
        score = fuzz.token_sort_ratio(normalised, sf_normalised)
        if score > best_score:
            best_score = score
            best_name = name

    details = {
        "best_match_name": best_name,
        "best_score": best_score,
        "all_extracted_names": names_to_check,
        "salesforce_name": salesforce_name,
    }

    if best_score >= 85:
        return {"match": True, "score": best_score, "reason": "Name matches", "details": details}
    elif best_score >= 70:
        return {
            "match": False,
            "score": best_score,
            "reason": "Partial match - requires manual review",
            "details": details,
        }
    else:
        return {
            "match": False,
            "score": best_score,
            "reason": "Name does not match",
            "details": details,
        }
