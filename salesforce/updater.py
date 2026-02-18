"""
Update Shopping List records in Salesforce with verification results.
"""
import logging
from config.settings import SL_OBJECT, SL_STATUS_FIELD, SL_NOTES_FIELD

logger = logging.getLogger(__name__)


def update_shopping_list(sf, record_id, status, notes, extra_fields=None):
    """
    Update a Shopping List record with verification outcome.

    Args:
        sf: Salesforce connection
        record_id: Shopping List record ID
        status: 'Accepted' or 'Received - Not Accepted'
        notes: Customer-friendly explanation
        extra_fields: Optional dict of additional fields to update
    """
    update_data = {
        SL_STATUS_FIELD: status,
        SL_NOTES_FIELD: notes,
    }
    if extra_fields:
        update_data.update(extra_fields)

    try:
        getattr(sf, SL_OBJECT).update(record_id, update_data)
        logger.info(f"Updated {record_id} → {status}")
        return True
    except Exception as e:
        logger.error(f"Failed to update {record_id}: {e}")
        return False
