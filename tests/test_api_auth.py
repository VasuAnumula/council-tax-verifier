"""
Tests for API authentication via X-API-Key header.
"""
import base64
import sys
from unittest.mock import patch, MagicMock

import pytest

# Mock heavy dependencies that aren't needed for auth tests
for mod in [
    "cv2", "numpy", "PIL", "PIL.Image", "PIL.ImageEnhance",
    "pdf2image", "pdf2image.convert_from_bytes", "pdf2image.convert_from_path",
    "pytesseract", "anthropic",
]:
    sys.modules.setdefault(mod, MagicMock())

from fastapi.testclient import TestClient


def _dummy_b64():
    return base64.b64encode(b"fake-pdf-bytes").decode()


@pytest.fixture
def client_with_key():
    """TestClient with API_SECRET_KEY configured."""
    with patch("main.API_SECRET_KEY", "test-secret-key"):
        from main import app
        yield TestClient(app)


@pytest.fixture
def client_no_key():
    """TestClient with no API_SECRET_KEY (dev mode)."""
    with patch("main.API_SECRET_KEY", None):
        from main import app
        yield TestClient(app)


class TestAuthEnabled:
    def test_valid_key_accepted(self, client_with_key):
        with patch("main.process_document", return_value={"status": "ok"}):
            resp = client_with_key.post(
                "/api/verify",
                json={"document_base64": _dummy_b64(), "file_type": "pdf"},
                headers={"X-API-Key": "test-secret-key"},
            )
        assert resp.status_code == 200

    def test_invalid_key_rejected(self, client_with_key):
        resp = client_with_key.post(
            "/api/verify",
            json={"document_base64": _dummy_b64(), "file_type": "pdf"},
            headers={"X-API-Key": "wrong-key"},
        )
        assert resp.status_code == 401

    def test_missing_key_rejected(self, client_with_key):
        resp = client_with_key.post(
            "/api/verify",
            json={"document_base64": _dummy_b64(), "file_type": "pdf"},
        )
        assert resp.status_code == 401


class TestAuthDisabled:
    def test_no_key_configured_skips_auth(self, client_no_key):
        with patch("main.process_document", return_value={"status": "ok"}):
            resp = client_no_key.post(
                "/api/verify",
                json={"document_base64": _dummy_b64(), "file_type": "pdf"},
            )
        assert resp.status_code == 200


class TestPayloadSizeLimit:
    def test_oversized_document_rejected(self, client_with_key):
        """Documents larger than 50 MB should be rejected with 413."""
        # 50 MB + 1 byte in base64
        huge_b64 = base64.b64encode(b"\x00" * (50 * 1024 * 1024 + 1)).decode()
        resp = client_with_key.post(
            "/api/verify",
            json={"document_base64": huge_b64, "file_type": "pdf"},
            headers={"X-API-Key": "test-secret-key"},
        )
        assert resp.status_code == 413

    def test_normal_sized_document_accepted(self, client_with_key):
        """A small document should pass the size check."""
        with patch("main.process_document", return_value={"status": "ok"}):
            resp = client_with_key.post(
                "/api/verify",
                json={"document_base64": _dummy_b64(), "file_type": "pdf"},
                headers={"X-API-Key": "test-secret-key"},
            )
        assert resp.status_code == 200
