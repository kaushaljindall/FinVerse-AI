"""
core/constants.py

Shared constants. Import from here — never scatter magic strings/numbers
across the codebase.
"""

from __future__ import annotations

# ── Logging ────────────────────────────────────────────────────────────────
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# ── Streaming event types (mirrors frontend expectations) ──────────────────
EVENT_ACTION = "action"
EVENT_RESULT = "result"
EVENT_ERROR = "error"
EVENT_THINKING = "thinking"
EVENT_COMPLETE = "complete"
EVENT_PING = "ping"

# ── Agent step labels ──────────────────────────────────────────────────────
STEP_ORCHESTRATING = "orchestrating"
STEP_PLANNING = "planning"
STEP_SEARCHING = "searching"
STEP_PROCESSING = "processing"
STEP_BUDGET = "budget"
STEP_FRAUD = "fraud"
STEP_COMPLIANCE = "compliance"
STEP_BEHAVIOR = "behavior"
STEP_EXPLANATION = "explanation"
STEP_FINAL = "final"

# ── Storage keys ──────────────────────────────────────────────────────────
DATA_KEY_USERS = "users"
DATA_KEY_TRANSACTIONS = "transactions"
DATA_KEY_LOGS = "logs"

# ── WebSocket close codes ──────────────────────────────────────────────────
WS_NORMAL_CLOSURE = 1000
WS_GOING_AWAY = 1001
WS_INTERNAL_ERROR = 1011
