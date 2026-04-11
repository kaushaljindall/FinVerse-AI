"""
agents/nodes/compliance_node.py

Compliance & Knowledge Agent — Phase 3 (RAG).

Responsibilities:
  1. Retrieves top-k relevant policy/regulatory document chunks.
  2. Validates proposed actions & findings via LLM evaluated against chunk context.
  3. Returns strict JSON containing compliance status, violations, and real citations.
"""

from __future__ import annotations

import json
from typing import Any

from agents.state import AgentState
from core.llm_router import llm_router
from core.logger import get_logger
from streaming.emitter import StreamEmitter
from rag.vector_store import vector_store

logger = get_logger(__name__)


_COMPLIANCE_SYSTEM = """\
You are a strict Financial Compliance & Risk Officer AI. You are given a user query, \
a list of proposed product options/analysis, and retrieved internal compliance documents. \
Your job is to validate if the proposed analysis violates any rules from the provided documents.

Rules:
- Base all violations SOLELY on the provided retrieved documents. Do not hallucinate policies.
- If the retrieved context contains no relevant policies, assume allowed but state no specific policies applied.
- Extract concrete quotes ("excerpts") for any rule you invoke, and include the source.
- Output ONLY valid JSON.

Output schema:
{
  "is_allowed": <true|false>,
  "violations": ["<Violation 1 description>", "<Violation 2 description>"],
  "references": [
    {
      "source": "<Document Name / Source>",
      "excerpt": "<Exact snippet from the text proving the rule>"
    }
  ]
}
"""

async def run_compliance_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    query = state.get("query", "")
    processed_data = state.get("processed_data") or {}
    steps_taken = state.get("steps_taken", [])
    
    logger.info(f"[ComplianceNode] Checking query: {query}")
    
    try:
        # Step 1: Retrieval
        await emitter.thinking("📚 Retrieving relevant compliance and policy documents...", step="compliance")
        
        # We retrieve context mainly on the user's intent to find rules
        docs = await vector_store.retrieve(query, top_k=4)
        
        if docs:
            await emitter.action(f"📑 Found {len(docs)} matching policy chunks in vector DB.", step="compliance")
        else:
            await emitter.action("📭 No specific regulatory documents found. Defaulting to general safety.", step="compliance")

        context_string = ""
        for i, doc in enumerate(docs):
            context_string += f"--- Document {i+1} [Source: {doc['source']}] ---\n{doc['text']}\n\n"

        # Step 2: Validation via LLM
        await emitter.thinking("🛡️ Validating decisions against extracted policies...", step="compliance")
        
        proposal_text = json.dumps(processed_data.get("options", []), indent=2)
        
        messages = [
            {"role": "system", "content": _COMPLIANCE_SYSTEM},
            {"role": "user", "content": f"User Query: {query}\n\nProposed Options/Analysis: {proposal_text}\n\nRetrieved Policy Documents:\n{context_string}"}
        ]
        
        result = await llm_router.complete(messages=messages, json_mode=True, temperature=0.1)
        compliance_data = result.as_json()
        
        # Ensure schema structure
        compliance_data.setdefault("is_allowed", True)
        compliance_data.setdefault("violations", [])
        compliance_data.setdefault("references", [])
        
        status = "✅ Allowed" if compliance_data["is_allowed"] else "❌ Violations Found"
        await emitter.result(f"Compliance Check Complete: {status}. Evaluated {len(docs)} documents.", step="compliance")
        
        steps_taken.append("compliance_validation")
        
        return {
            **state,
            "compliance": compliance_data,
            "steps_taken": steps_taken
        }
        
    except Exception as exc:
        logger.exception(f"[ComplianceNode] Failed: {exc}")
        await emitter.error(f"Compliance evaluation failed: {exc}", step="compliance")
        
        return {
            **state,
            "compliance": {
                "is_allowed": True, 
                "violations": [],
                "references": [],
                "error": str(exc)
            }
        }
