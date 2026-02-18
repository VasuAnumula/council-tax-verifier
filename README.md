# Council Tax AI/OCR Verification System

AI-powered document verification for UK mortgage applications. Extracts data from council tax bills (any UK council format), applies Y3S business calculations, validates against Salesforce data, and returns structured results within 6-7 seconds.

## Architecture

```
Customer uploads doc → Salesforce → Apex callout → THIS API → Process → JSON response → Salesforce updates record
```

## Quick Start

### Step 1: Install Prerequisites

```bash
# Python 3.11+
python --version

# Tesseract OCR
brew install tesseract          # Mac
sudo apt install tesseract-ocr  # Linux

# Poppler (PDF to image)
brew install poppler             # Mac
sudo apt install poppler-utils   # Linux
```

### Step 2: Set Up Project

```bash
cd council-tax-verifier
python -m venv venv
source venv/bin/activate         # Mac/Linux
# venv\Scripts\activate          # Windows

pip install -r requirements.txt
```

### Step 3: Configure Credentials

```bash
cp .env.example .env
# Edit .env with your actual credentials
```

### Step 4: Test Locally (No Salesforce Needed)

```bash
# Put a council tax PDF in the samples/ folder, then:
python test_local.py samples/council_tax.pdf

# With name/address validation:
python test_local.py samples/council_tax.pdf "Mr Justin Clarke" "3 St Stephens Court, CM3 6TN"
```

### Step 5: Run the API Server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000

# Test with curl:
curl -X POST http://localhost:8000/api/verify \
  -H "Content-Type: application/json" \
  -d '{
    "document_base64": "'$(base64 samples/council_tax.pdf)'",
    "file_type": "pdf",
    "document_type": "council_tax",
    "applicant_name": "Mr Justin Clarke",
    "property_address": "3 St Stephens Court, Mayland, Essex CM3 6TN"
  }'
```

### Step 6: Salesforce Discovery (Once You Have Sandbox Access)

```bash
python -m scripts.discover
```

## Project Structure

```
council-tax-verifier/
├── config/settings.py           # Environment config & SF field names
├── salesforce/
│   ├── client.py                # SF connection manager
│   ├── document.py              # Download files from SF
│   └── updater.py               # Update SL records
├── ocr/
│   ├── preprocessor.py          # Image cleanup (PDF→image, enhance)
│   └── ai_parser.py             # Claude Vision extraction (THE CORE)
├── validation/
│   ├── calculator.py            # Y3S business logic (monthly expenditure)
│   ├── name_matcher.py          # Fuzzy name comparison
│   ├── address_matcher.py       # Address + postcode matching
│   ├── messages.py              # Customer-friendly rejection messages
│   └── rules.py                 # Main validation engine
├── pipeline/
│   └── orchestrator.py          # Full pipeline coordinator
├── scripts/
│   └── discover.py              # Salesforce schema discovery
├── main.py                      # FastAPI server (API endpoint)
├── test_local.py                # Test without Salesforce
├── requirements.txt
└── .env.example
```

## How It Handles 300+ Council Formats

The system does NOT use per-council templates or regex rules. Instead:

1. **Claude Vision** reads the document image directly
2. The prompt tells Claude WHAT to extract (names, amounts, bands, etc.)
3. Claude understands document structure regardless of layout
4. New council formats work automatically — no code changes needed

This is the key architectural decision that makes the system maintainable.

## Y3S Calculation Scenarios

| Scenario | Description | Logic |
|----------|-------------|-------|
| A | Full-year bill | Annual ÷ 12 = monthly |
| B | Partial-year | (Amount ÷ months) × 12 = annual, then ÷ 12 |
| C | Discount applied | Use NET (after discount) figure |
| D | Payments made | Add back payments first, then calculate |

Scenarios can combine (e.g., partial year + discount + payments made).

## API Response Format

```json
{
  "status": "Accepted",
  "notes": "Council tax bill verified successfully.",
  "processing_time_seconds": 5.2,
  "extracted_fields": { ... },
  "calculations": {
    "annual_charge": 1115.67,
    "monthly_expenditure": 92.97,
    "scenario": "A (Full Year) + C (Discount Applied)"
  },
  "needs_manual_review": false,
  "validation_details": { ... }
}
```

## Salesforce Status Values

| Status | Meaning |
|--------|---------|
| Outstanding | SL item created, no document yet |
| Received - Pending Review | Document uploaded, AI processing |
| Accepted | AI verified successfully |
| Received - Not Accepted | AI rejected with reason in Notes |

## Adding New Document Types

1. Create a new extraction prompt in `ocr/ai_parser.py`
2. Add calculation logic in `validation/calculator.py`
3. Add validation rules in `validation/rules.py`
4. Register the document type in the extractors dict

## Deployment

```bash
# On Azure VM or App Service:
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
```

## Estimated Costs (10-20 docs/month)

- Claude API: ~£0.50-2/month
- Azure hosting: ~£10-25/month
- Total: ~£15-30/month
