"""
Tests for SOQL injection prevention in Salesforce document module.
"""
from unittest.mock import MagicMock

import pytest
from salesforce.document import validate_salesforce_id, download_document


class TestValidSalesforceIds:
    def test_15_char_id(self):
        """Standard 15-char Salesforce ID should pass."""
        validate_salesforce_id("001000000000001")  # 15 numeric/alpha

    def test_18_char_id(self):
        """Case-safe 18-char Salesforce ID should pass."""
        validate_salesforce_id("001000000000001AAA")  # 18 chars

    def test_mixed_case_15(self):
        sid = "a0B5f0000AbCdE1"  # 15 alphanumeric chars
        assert len(sid) == 15
        validate_salesforce_id(sid)

    def test_mixed_case_18(self):
        sid = "a0B5f0000AbCdE1xYz"  # 18 alphanumeric chars
        assert len(sid) == 18
        validate_salesforce_id(sid)

    def test_all_alpha_18(self):
        sid = "aAbBcCdDeEfFgGhHiI"  # 18 alpha chars
        assert len(sid) == 18
        validate_salesforce_id(sid)


class TestInvalidSalesforceIds:
    def test_soql_injection_attempt(self):
        with pytest.raises(ValueError):
            validate_salesforce_id("001' OR '1'='1")

    def test_semicolon_injection(self):
        with pytest.raises(ValueError):
            validate_salesforce_id("001; DELETE FROM Account")

    def test_too_short(self):
        with pytest.raises(ValueError):
            validate_salesforce_id("abc123")

    def test_too_long(self):
        with pytest.raises(ValueError):
            validate_salesforce_id("a" * 19)

    def test_special_characters(self):
        with pytest.raises(ValueError):
            validate_salesforce_id("001_000_000_000!")

    def test_empty_string(self):
        with pytest.raises(ValueError):
            validate_salesforce_id("")

    def test_none(self):
        with pytest.raises(ValueError):
            validate_salesforce_id(None)

    def test_16_chars_invalid_length(self):
        """16 chars is neither 15 nor 18, should fail."""
        with pytest.raises(ValueError):
            validate_salesforce_id("a" * 16)

    def test_17_chars_invalid_length(self):
        with pytest.raises(ValueError):
            validate_salesforce_id("a" * 17)


class TestDocIdValidation:
    """Ensure doc_id from first query is validated before the second SOQL query."""

    def test_malicious_doc_id_rejected(self, tmp_path):
        """If Salesforce returns a malicious ContentDocumentId, it should be caught."""
        sf = MagicMock()
        sf.query.return_value = {
            "totalSize": 1,
            "records": [{"ContentDocumentId": "'; DROP TABLE --"}],
        }
        with pytest.raises(ValueError, match="Invalid Salesforce record ID"):
            download_document(sf, "001000000000001", save_dir=str(tmp_path))
