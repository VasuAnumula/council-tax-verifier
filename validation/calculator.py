"""
Y3S Council Tax Calculation Engine.

Implements BD's business logic for calculating monthly expenditure from
council tax data extracted by the AI. Handles all 4 scenarios:
  A: Full-year bill (simple divide by 12)
  B: Partial-year bill (annualise then divide by 12)
  C: Discounts present (use the discounted figure)
  D: Payments already made (add back to get true annual)

These scenarios can combine (e.g. partial year + discount + payments made).
"""
import logging

logger = logging.getLogger(__name__)


def calculate_monthly_expenditure(extracted_fields):
    """
    Calculate the true monthly council tax expenditure from extracted data.

    The AI extracts raw data from the bill. This function applies BD's
    business rules to compute the figures the mortgage application needs.

    Args:
        extracted_fields: dict from Claude AI extraction

    Returns:
        dict with all calculated values
    """
    if not extracted_fields:
        return None

    # ── Gather inputs from extraction ──
    net_annual = extracted_fields.get("net_annual_charge") or 0
    gross_annual = extracted_fields.get("gross_annual_charge") or net_annual
    total_payable = extracted_fields.get("total_amount_payable") or net_annual
    payments_made = extracted_fields.get("payments_already_made") or 0
    billing_months = extracted_fields.get("billing_months") or 12
    discount_pct = extracted_fields.get("discount_percentage") or 0
    discount_type = extracted_fields.get("discount_type")
    includes_water = extracted_fields.get("includes_water_charges", False)
    water_amount = extracted_fields.get("water_charges_amount") or 0
    ct_only = extracted_fields.get("council_tax_only_amount") or 0

    # ── Determine the base figure to work with ──
    # Use the NET annual charge (after discounts) as the starting point.
    # If not available, use total_amount_payable.
    base_amount = net_annual if net_annual > 0 else total_payable

    # ── Scenario D: Add back payments already made ──
    # If the bill shows a remaining balance, add back what's been paid
    # to reconstruct the full annual charge for the period.
    if payments_made > 0:
        total_for_period = base_amount + payments_made
        logger.info(f"  Adding back payments: {base_amount} + {payments_made} = {total_for_period}")
    else:
        total_for_period = base_amount

    # ── Scenario B: Annualise partial-year bills ──
    # If the bill covers less than 12 months, scale up to a full year.
    if 0 < billing_months < 12:
        annual_charge = (total_for_period / billing_months) * 12
        logger.info(f"  Annualising: ({total_for_period} / {billing_months}) * 12 = {annual_charge:.2f}")
    else:
        annual_charge = total_for_period

    # ── Calculate monthly expenditure ──
    monthly = round(annual_charge / 12, 2)

    # ── Handle Scottish water charges ──
    # If the bill includes water charges, also calculate council-tax-only monthly
    ct_only_monthly = None
    ct_only_annual = None
    if includes_water and water_amount > 0:
        ct_only_annual = annual_charge - water_amount
        ct_only_monthly = round(ct_only_annual / 12, 2)
        logger.info(f"  Scottish bill: total monthly £{monthly}, CT-only monthly £{ct_only_monthly}")

    result = {
        # Core outputs
        "annual_charge": round(annual_charge, 2),
        "monthly_expenditure": monthly,

        # Working data
        "base_amount_used": round(base_amount, 2),
        "payments_added_back": round(payments_made, 2),
        "total_for_period": round(total_for_period, 2),
        "billing_months": billing_months,
        "is_partial_year": billing_months < 12,
        "is_annualised": billing_months < 12,

        # Discount info
        "gross_annual": round(gross_annual, 2),
        "discount_applied": discount_type if discount_pct > 0 else None,
        "discount_percentage": discount_pct,

        # Scottish water breakdown
        "includes_water_charges": includes_water,
        "water_charges_amount": round(water_amount, 2) if includes_water else None,
        "council_tax_only_annual": round(ct_only_annual, 2) if ct_only_annual else None,
        "council_tax_only_monthly": ct_only_monthly,

        # Which scenario was applied
        "scenario": _determine_scenario(billing_months, discount_pct, payments_made),
    }

    logger.info(f"  Final: annual=£{result['annual_charge']}, monthly=£{result['monthly_expenditure']}")
    return result


def _determine_scenario(billing_months, discount_pct, payments_made):
    """Identify which Y3S scenario(s) apply."""
    scenarios = []
    if billing_months >= 12:
        scenarios.append("A (Full Year)")
    else:
        scenarios.append("B (Partial Year - Annualised)")
    if discount_pct > 0:
        scenarios.append("C (Discount Applied)")
    if payments_made > 0:
        scenarios.append("D (Payments Added Back)")
    return " + ".join(scenarios)
