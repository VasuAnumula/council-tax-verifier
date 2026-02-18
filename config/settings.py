"""
Central configuration - loads all settings from .env file.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── Salesforce ──
SF_USERNAME = os.getenv("SF_USERNAME")
SF_PASSWORD = os.getenv("SF_PASSWORD")
SF_SECURITY_TOKEN = os.getenv("SF_SECURITY_TOKEN")
SF_DOMAIN = os.getenv("SF_DOMAIN", "test")  # 'test' = sandbox, 'login' = production

# ── Salesforce Object/Field API Names ──
# IMPORTANT: Replace these with actual API names after running Phase 3 discovery!
SL_OBJECT = os.getenv("SL_OBJECT", "Shopping_List__c")
SL_STATUS_FIELD = os.getenv("SL_STATUS_FIELD", "Status__c")
SL_NOTES_FIELD = os.getenv("SL_NOTES_FIELD", "Notes__c")
SL_ITEM_NAME_FIELD = os.getenv("SL_ITEM_NAME_FIELD", "Item_Name__c")

# Status picklist values (confirmed from BD's screenshot)
STATUS_OUTSTANDING = "Outstanding"
STATUS_PENDING = "Received - Pending Review"
STATUS_ACCEPTED = "Accepted"
STATUS_NOT_ACCEPTED = "Received - Not Accepted"

# ── Anthropic (Claude) ──
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")

# ── API Server ──
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
API_SECRET_KEY = os.getenv("API_SECRET_KEY")

# ── Logging ──
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
