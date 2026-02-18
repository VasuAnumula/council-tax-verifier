"""
Tests for the name matching module.
"""
from validation.name_matcher import match_names, normalise_name, split_joint_names


class TestNormaliseName:
    def test_strips_title(self):
        assert normalise_name("Mr John Smith") == "john smith"

    def test_strips_mrs(self):
        assert normalise_name("Mrs Jane Doe") == "jane doe"

    def test_multiple_spaces(self):
        assert normalise_name("  John   Smith  ") == "john smith"

    def test_empty(self):
        assert normalise_name("") == ""

    def test_none(self):
        assert normalise_name(None) == ""


class TestSplitJointNames:
    def test_and_separator(self):
        result = split_joint_names("Mr A Smith and Mrs B Smith")
        assert len(result) == 2

    def test_ampersand_separator(self):
        result = split_joint_names("Mr A Smith & Mrs B Smith")
        assert len(result) == 2

    def test_slash_separator(self):
        result = split_joint_names("Mr A Smith / Mrs B Smith")
        assert len(result) == 2

    def test_single_name(self):
        result = split_joint_names("John Smith")
        assert result == ["John Smith"]

    def test_empty(self):
        assert split_joint_names("") == []

    def test_none(self):
        assert split_joint_names(None) == []


class TestMatchNames:
    def test_exact_match(self):
        result = match_names(["John Smith"], "John Smith")
        assert result["match"] is True
        assert result["score"] >= 85

    def test_title_stripped(self):
        result = match_names(["Mr John Smith"], "John Smith")
        assert result["match"] is True

    def test_joint_applicants_one_matches(self):
        result = match_names(["Mr A Smith and Mrs B Smith"], "B Smith")
        assert result["match"] is True

    def test_fuzzy_partial_match(self):
        """Score between 70–84 should return match=False (manual review zone)."""
        result = match_names(["Jonathan Smith"], "Jon Smith")
        # This should score high enough to match or be in manual review
        assert result["score"] >= 70

    def test_no_match(self):
        result = match_names(["Alice Brown"], "Charlie Wilson")
        assert result["match"] is False
        assert result["score"] < 70

    def test_missing_sf_name_skipped(self):
        result = match_names(["John Smith"], None)
        assert result["match"] is True
        assert result["reason"] == "No Salesforce name to compare (skipped)"

    def test_empty_extracted_names(self):
        result = match_names([], "John Smith")
        assert result["match"] is False
        assert result["score"] == 0

    def test_list_with_empty_strings(self):
        result = match_names(["", ""], "John Smith")
        assert result["match"] is False
        assert result["score"] == 0

    def test_name_order_reversed(self):
        result = match_names(["Smith John"], "John Smith")
        assert result["match"] is True

    def test_string_input(self):
        """extracted_names can be a string instead of a list."""
        result = match_names("John Smith", "John Smith")
        assert result["match"] is True
