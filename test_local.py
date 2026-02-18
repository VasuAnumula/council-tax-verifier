"""
Test script: Run verification on a local council tax PDF/image.
Use this to test the full pipeline WITHOUT Salesforce.

Usage:
    python test_local.py samples/council_tax_sample1.pdf
    python test_local.py samples/council_tax_sample1.pdf "John Smith" "123 Main St, London SW1A 1AA"
"""
import sys
import json
import os

sys.path.insert(0, os.path.dirname(__file__))

from pipeline.orchestrator import process_document


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_local.py <filepath> [applicant_name] [property_address]")
        print("\nExample:")
        print('  python test_local.py samples/council_tax.pdf')
        print('  python test_local.py samples/council_tax.pdf "Mr Justin Clarke" "3 St Stephens Court, CM3 6TN"')
        sys.exit(1)

    filepath = sys.argv[1]
    applicant_name = sys.argv[2] if len(sys.argv) > 2 else None
    property_address = sys.argv[3] if len(sys.argv) > 3 else None

    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        sys.exit(1)

    print(f"=" * 70)
    print(f"COUNCIL TAX VERIFICATION TEST")
    print(f"=" * 70)
    print(f"File:     {filepath}")
    print(f"Name:     {applicant_name or '(not provided - skipping name check)'}")
    print(f"Address:  {property_address or '(not provided - skipping address check)'}")
    print(f"=" * 70)

    result = process_document(
        filepath=filepath,
        document_type="council_tax",
        sf_data={
            "applicant_name": applicant_name,
            "property_address": property_address,
        },
    )

    print(f"\n{'=' * 70}")
    print(f"RESULT")
    print(f"{'=' * 70}")
    print(f"Status:          {result['status']}")
    print(f"Notes:           {result['notes']}")
    print(f"Processing time: {result['processing_time_seconds']}s")
    print(f"Manual review:   {result['needs_manual_review']}")

    if result.get("extracted_fields"):
        ef = result["extracted_fields"]
        print(f"\n--- Extracted Fields ---")
        print(f"  Name(s):        {ef.get('account_holder_names')}")
        print(f"  Address:        {ef.get('property_address')}")
        print(f"  Council:        {ef.get('council_name')}")
        print(f"  Band:           {ef.get('council_tax_band')}")
        print(f"  Gross annual:   £{ef.get('gross_annual_charge')}")
        print(f"  Discount:       {ef.get('discount_type')} ({ef.get('discount_percentage', 0)}%)")
        print(f"  Net annual:     £{ef.get('net_annual_charge')}")
        print(f"  Period:         {ef.get('billing_period_start')} to {ef.get('billing_period_end')}")
        print(f"  Months:         {ef.get('billing_months')}")
        print(f"  Payments made:  £{ef.get('payments_already_made', 0)}")
        print(f"  Water charges:  {'Yes' if ef.get('includes_water_charges') else 'No'}")
        print(f"  AI confidence:  {ef.get('confidence')}")

    if result.get("calculations"):
        calc = result["calculations"]
        print(f"\n--- Y3S Calculations ---")
        print(f"  Scenario:       {calc.get('scenario')}")
        print(f"  Annual charge:  £{calc.get('annual_charge')}")
        print(f"  MONTHLY:        £{calc.get('monthly_expenditure')}")
        if calc.get("includes_water_charges"):
            print(f"  (CT-only monthly: £{calc.get('council_tax_only_monthly')})")

    # Save full result as JSON for inspection
    output_path = filepath.rsplit(".", 1)[0] + "_result.json"
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nFull result saved to: {output_path}")


if __name__ == "__main__":
    main()
