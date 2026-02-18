"""
Tests for the address matching module.
"""
from validation.address_matcher import (
    match_addresses,
    extract_postcode,
    normalise_address,
)


class TestExtractPostcode:
    def test_standard_postcode(self):
        assert extract_postcode("42 High Street, London SW1A 1AA") == "SW1A1AA"

    def test_no_space_postcode(self):
        assert extract_postcode("42 High Street, London SW1A1AA") == "SW1A1AA"

    def test_no_postcode(self):
        assert extract_postcode("42 High Street, London") is None

    def test_none(self):
        assert extract_postcode(None) is None


class TestNormaliseAddress:
    def test_abbreviation_replacement(self):
        result = normalise_address("42 High Street")
        assert "st" in result  # "street" → "st"

    def test_road_abbreviation(self):
        result = normalise_address("10 Oak Road")
        assert "rd" in result

    def test_removes_punctuation(self):
        result = normalise_address("Flat 2, 42 High St.")
        assert "," not in result
        assert "." not in result

    def test_empty(self):
        assert normalise_address("") == ""

    def test_none(self):
        assert normalise_address(None) == ""


class TestMatchAddresses:
    def test_exact_match(self):
        result = match_addresses(
            "42 High Street, Bromley BR1 1AA",
            "42 High Street, Bromley BR1 1AA",
        )
        assert result["match"] is True

    def test_postcode_mismatch(self):
        result = match_addresses(
            "42 High Street, Bromley BR1 1AA",
            "42 High Street, Bromley BR2 2BB",
        )
        assert result["match"] is False
        assert "Postcodes do not match" in result["reason"]

    def test_missing_extracted_postcode(self):
        result = match_addresses(
            "42 High Street, Bromley",
            "42 High Street, Bromley BR1 1AA",
        )
        assert result["match"] is False
        assert "Could not extract postcode" in result["reason"]

    def test_abbreviation_tolerance(self):
        result = match_addresses(
            "42 High Street, Bromley BR1 1AA",
            "42 High St, Bromley BR1 1AA",
        )
        assert result["match"] is True

    def test_fuzzy_street_match(self):
        result = match_addresses(
            "42 High Street, Bromley, Kent BR1 1AA",
            "42 High St Bromley BR1 1AA",
        )
        assert result["match"] is True

    def test_no_sf_address_skipped(self):
        result = match_addresses(
            "42 High Street, Bromley BR1 1AA",
            None,
        )
        assert result["match"] is True
        assert result["reason"] == "No Salesforce address to compare (skipped)"

    def test_no_extracted_address(self):
        result = match_addresses(None, "42 High Street, Bromley BR1 1AA")
        assert result["match"] is False

    def test_matching_postcodes_different_streets(self):
        result = match_addresses(
            "1 Completely Different Road, Bromley BR1 1AA",
            "99 Totally Other Avenue, Bromley BR1 1AA",
        )
        # Postcodes match, but fuzzy street score will be low
        assert result["match"] is False
