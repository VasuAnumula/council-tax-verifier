"""
Salesforce Schema Discovery Tool.

Run this FIRST after getting sandbox access. It discovers:
  - All custom objects (find the Shopping List object)
  - All fields on an object (find Status, Notes, etc.)
  - Relationship fields (find the link to Deal object)
  - Sample data (see real records)

Usage:
    python -m scripts.discover
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from salesforce.client import get_salesforce_connection


def discover_custom_objects(sf):
    """List all custom objects in the org."""
    print("\n" + "=" * 80)
    print("STEP 1: ALL CUSTOM OBJECTS")
    print("=" * 80)
    describe = sf.describe()
    custom = [o for o in describe["sobjects"] if o["custom"] and o["queryable"]]
    for obj in sorted(custom, key=lambda x: x["label"]):
        print(f"  {obj['name']:45} | {obj['label']}")
    print(f"\nTotal custom objects: {len(custom)}")

    # Highlight likely Shopping List candidates
    print("\n  LIKELY SHOPPING LIST OBJECTS:")
    for obj in custom:
        name = obj["name"].lower()
        label = obj["label"].lower()
        if any(kw in name or kw in label for kw in ["shop", "list", "sl_", "sl ", "item"]):
            print(f"  >>> FOUND: {obj['name']} ({obj['label']})")
    return custom


def discover_fields(sf, object_name):
    """List all fields on an object with types and picklist values."""
    print(f"\n{'=' * 80}")
    print(f"STEP 2: FIELDS ON {object_name}")
    print("=" * 80)
    describe = getattr(sf, object_name).describe()

    print(f"{'API Name':45} | {'Label':30} | {'Type':15} | Picklist / Lookup")
    print("-" * 130)

    for field in describe["fields"]:
        name = field["name"]
        label = field["label"]
        ftype = field["type"]
        extra = ""

        if ftype == "picklist":
            vals = [v["value"] for v in field.get("picklistValues", [])]
            extra = " | ".join(vals)
        elif ftype == "reference":
            refs = field.get("referenceTo", [])
            extra = f"→ {', '.join(refs)}"

        print(f"  {name:45} | {label:30} | {ftype:15} | {extra}")

    # Highlight key fields
    print("\n  KEY FIELDS TO NOTE:")
    for field in describe["fields"]:
        name_lower = field["name"].lower()
        label_lower = field["label"].lower()
        if any(kw in name_lower or kw in label_lower
               for kw in ["status", "note", "item", "indicator"]):
            print(f"  >>> {field['name']} ({field['label']}) - type: {field['type']}")
        if field["type"] == "reference":
            refs = field.get("referenceTo", [])
            print(f"  >>> LOOKUP: {field['name']} → {refs}")


def discover_data(sf, object_name, limit=5):
    """Show sample records."""
    print(f"\n{'=' * 80}")
    print(f"STEP 3: SAMPLE DATA FROM {object_name}")
    print("=" * 80)

    # Get all field names
    describe = getattr(sf, object_name).describe()
    field_names = [f["name"] for f in describe["fields"]
                   if f["type"] not in ("address", "location")]

    # Query a few records
    fields_str = ", ".join(field_names[:20])  # Limit to first 20 fields
    query = f"SELECT {fields_str} FROM {object_name} ORDER BY CreatedDate DESC LIMIT {limit}"

    try:
        result = sf.query(query)
        print(f"Found {result['totalSize']} records (showing up to {limit})")
        for i, record in enumerate(result["records"]):
            print(f"\n  Record {i + 1}:")
            for key, value in record.items():
                if key != "attributes" and value is not None:
                    print(f"    {key}: {value}")
    except Exception as e:
        print(f"  Query failed: {e}")
        print(f"  Try with fewer fields or check the object name")


def discover_documents(sf, record_id):
    """Check how documents are linked to a record."""
    print(f"\n{'=' * 80}")
    print(f"STEP 4: DOCUMENTS LINKED TO {record_id}")
    print("=" * 80)

    result = sf.query(f"""
        SELECT ContentDocumentId,
               ContentDocument.Title,
               ContentDocument.FileType,
               ContentDocument.ContentSize
        FROM ContentDocumentLink
        WHERE LinkedEntityId = '{record_id}'
    """)

    print(f"Found {result['totalSize']} linked documents")
    for doc in result["records"]:
        d = doc["ContentDocument"]
        print(f"  Doc ID: {doc['ContentDocumentId']}")
        print(f"  Title: {d['Title']}")
        print(f"  Type: {d['FileType']}")
        print(f"  Size: {d['ContentSize']} bytes")
        print()


if __name__ == "__main__":
    sf = get_salesforce_connection()

    # Step 1: Find all custom objects
    objects = discover_custom_objects(sf)

    # Step 2: Once you identify the Shopping List object, uncomment and run:
    # discover_fields(sf, "Shopping_List__c")  # Replace with actual name

    # Step 3: See sample data
    # discover_data(sf, "Shopping_List__c")

    # Step 4: Check document linking (use a real record ID)
    # discover_documents(sf, "aXXXXXXXXXXXXXXXX")

    print("\n" + "=" * 80)
    print("NEXT STEPS:")
    print("1. Find the Shopping List object name from Step 1 output")
    print("2. Uncomment discover_fields() with the correct name and re-run")
    print("3. Update config/settings.py with the actual API names")
    print("=" * 80)
