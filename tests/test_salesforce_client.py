"""
Tests for Salesforce connection manager — session expiry and reconnection.
"""
import time
from unittest.mock import patch, MagicMock

import pytest
from simple_salesforce.exceptions import SalesforceExpiredSession

import salesforce.client as client_mod
from salesforce.client import get_salesforce_connection, with_reconnect, SESSION_MAX_AGE


@pytest.fixture(autouse=True)
def reset_connection():
    """Reset the module-level connection state before each test."""
    client_mod._connection = None
    client_mod._connected_at = 0.0
    yield
    client_mod._connection = None
    client_mod._connected_at = 0.0


@patch("salesforce.client.Salesforce")
class TestGetSalesforceConnection:
    def test_creates_connection_on_first_call(self, mock_sf_cls):
        mock_sf_cls.return_value = MagicMock(sf_instance="test.salesforce.com")
        conn = get_salesforce_connection()
        assert conn.sf_instance == "test.salesforce.com"
        mock_sf_cls.assert_called_once()

    def test_reuses_existing_connection(self, mock_sf_cls):
        mock_sf_cls.return_value = MagicMock(sf_instance="test.salesforce.com")
        conn1 = get_salesforce_connection()
        conn2 = get_salesforce_connection()
        assert conn1 is conn2
        assert mock_sf_cls.call_count == 1

    def test_force_new_creates_fresh_connection(self, mock_sf_cls):
        mock_sf_cls.return_value = MagicMock(sf_instance="test.salesforce.com")
        get_salesforce_connection()
        get_salesforce_connection(force_new=True)
        assert mock_sf_cls.call_count == 2

    def test_stale_session_triggers_reconnect(self, mock_sf_cls):
        mock_sf_cls.return_value = MagicMock(sf_instance="test.salesforce.com")
        get_salesforce_connection()

        # Simulate session aging past max age
        client_mod._connected_at = time.time() - SESSION_MAX_AGE - 1
        get_salesforce_connection()
        assert mock_sf_cls.call_count == 2

    def test_fresh_session_not_reconnected(self, mock_sf_cls):
        mock_sf_cls.return_value = MagicMock(sf_instance="test.salesforce.com")
        get_salesforce_connection()

        # Session is recent — should reuse
        client_mod._connected_at = time.time() - 10
        get_salesforce_connection()
        assert mock_sf_cls.call_count == 1


class TestWithReconnect:
    def test_succeeds_without_retry(self):
        call_count = 0

        def good_fn():
            nonlocal call_count
            call_count += 1
            return "result"

        wrapped = with_reconnect(good_fn)
        assert wrapped() == "result"
        assert call_count == 1

    @patch("salesforce.client.get_salesforce_connection")
    def test_retries_on_expired_session(self, mock_get_conn):
        call_count = 0

        def flaky_fn():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise SalesforceExpiredSession("url", 401, "resource", "body")
            return "ok"

        wrapped = with_reconnect(flaky_fn)
        assert wrapped() == "ok"
        assert call_count == 2
        mock_get_conn.assert_called_once_with(force_new=True)

    def test_preserves_function_name(self):
        def my_function():
            pass
        wrapped = with_reconnect(my_function)
        assert wrapped.__name__ == "my_function"
