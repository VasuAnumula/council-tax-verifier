"""
Salesforce connection manager.
"""
import functools
import time
import logging
from simple_salesforce import Salesforce
from simple_salesforce.exceptions import SalesforceExpiredSession
from config.settings import SF_USERNAME, SF_PASSWORD, SF_SECURITY_TOKEN, SF_DOMAIN

logger = logging.getLogger(__name__)

_connection = None
_connected_at = 0.0
SESSION_MAX_AGE = 7200  # 2 hours — well under SF's ~24h expiry


def get_salesforce_connection(force_new=False):
    """
    Get or create a Salesforce connection.
    Reuses existing connection unless force_new=True or the session is stale.
    """
    global _connection, _connected_at

    session_age = time.time() - _connected_at
    if _connection is not None and not force_new and session_age < SESSION_MAX_AGE:
        return _connection

    if _connection is not None and session_age >= SESSION_MAX_AGE:
        logger.info(f"Salesforce session is {session_age:.0f}s old, reconnecting...")

    logger.info("Connecting to Salesforce...")
    _connection = Salesforce(
        username=SF_USERNAME,
        password=SF_PASSWORD,
        security_token=SF_SECURITY_TOKEN,
        domain=SF_DOMAIN,
    )
    _connected_at = time.time()
    logger.info(f"Connected to Salesforce: {_connection.sf_instance}")
    return _connection


def with_reconnect(func):
    """
    Decorator that retries a Salesforce operation once on expired session.
    Automatically reconnects and retries the call.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except SalesforceExpiredSession:
            logger.warning("Salesforce session expired, reconnecting...")
            get_salesforce_connection(force_new=True)
            return func(*args, **kwargs)
    return wrapper
