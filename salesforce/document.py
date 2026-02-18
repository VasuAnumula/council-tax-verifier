"""
Download documents from Salesforce ContentDocument system.
"""
import os
import re
import requests
import logging

logger = logging.getLogger(__name__)

_SF_ID_PATTERN = re.compile(r"^[a-zA-Z0-9]{15}([a-zA-Z0-9]{3})?$")


def validate_salesforce_id(record_id):
    """Validate that a record ID is a safe Salesforce ID (15 or 18 alphanumeric chars)."""
    if not record_id or not _SF_ID_PATTERN.match(record_id):
        raise ValueError(f"Invalid Salesforce record ID: {record_id!r}")


def download_document(sf, record_id, save_dir="downloads"):
    """
    Download the latest document attached to a Shopping List record.

    Args:
        sf: Salesforce connection object
        record_id: Shopping List record ID
        save_dir: folder to save downloaded file

    Returns:
        dict with 'filepath' and 'file_type', or None if no document found
    """
    validate_salesforce_id(record_id)
    os.makedirs(save_dir, exist_ok=True)

    # Step 1: Find linked ContentDocuments
    links = sf.query(f"""
        SELECT ContentDocumentId
        FROM ContentDocumentLink
        WHERE LinkedEntityId = '{record_id}'
        ORDER BY ContentDocument.CreatedDate DESC
        LIMIT 1
    """)

    if links["totalSize"] == 0:
        logger.warning(f"No documents found for record {record_id}")
        return None

    doc_id = links["records"][0]["ContentDocumentId"]
    validate_salesforce_id(doc_id)

    # Step 2: Get the latest ContentVersion
    versions = sf.query(f"""
        SELECT Id, Title, FileExtension, VersionData, ContentSize
        FROM ContentVersion
        WHERE ContentDocumentId = '{doc_id}'
          AND IsLatest = true
    """)

    if versions["totalSize"] == 0:
        logger.warning(f"No content versions for doc {doc_id}")
        return None

    version = versions["records"][0]
    ext = (version["FileExtension"] or "pdf").lower()
    title = version["Title"] or "document"
    filename = f"{record_id}_{title}.{ext}"
    filepath = os.path.join(save_dir, filename)

    # Step 3: Download the actual binary
    version_data_url = f"https://{sf.sf_instance}{version['VersionData']}"
    response = requests.get(
        version_data_url,
        headers={"Authorization": f"Bearer {sf.session_id}"},
        timeout=30,
    )

    if response.status_code == 200:
        with open(filepath, "wb") as f:
            f.write(response.content)
        logger.info(f"Downloaded {filepath} ({len(response.content)} bytes)")
        return {"filepath": filepath, "file_type": ext, "raw_bytes": response.content}
    else:
        logger.error(f"Download failed: HTTP {response.status_code}")
        return None


def get_document_bytes(sf, record_id):
    """
    Download document and return raw bytes + file type.
    Used by the API endpoint when Salesforce sends the doc directly.
    """
    validate_salesforce_id(record_id)
    result = download_document(sf, record_id)
    if result:
        return result["raw_bytes"], result["file_type"]
    return None, None
