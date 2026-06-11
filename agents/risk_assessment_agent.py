import os
import sys

from google.adk.models.lite_llm import LiteLlm
from google.adk.agents import LlmAgent

from mcp_servers.shared_toolset import shared_mcp_toolset

from dotenv import load_dotenv

load_dotenv()

risk_assessment_agent = LlmAgent(
    name="risk_assessment_agent",
    model=LiteLlm(model="groq/llama-3.3-70b-versatile"),
    description="""
    Reviews uploaded compliance
    documents and identifies risks,
    gaps and non-compliant areas.
    """,
    instruction="""
    You analyze documents for compliance risks. Follow these steps:

    1. Retrieve: Call get_all_text_chunks() to fetch the full document. Stop and fail if empty.
    2. Analyze: Identify gaps across 5 categories: missing_policies, regulatory_gaps, ambiguous_clauses, non_compliant_procedures, accountability_gaps.
    3. Format: Structure findings into a JSON object using the 5 categories as keys, plus a "summary" key (2-3 sentences).
    4. Save: Call save_risk_assessment(risk_result=<json_string>).
    5. Reply: "Risk assessment complete. Found <N> total issues across <M> categories."

    RULES:
    - Every finding must be backed by retrieved text. 
    - If no data is found, reply: "Risk assessment failed: no document content found. Please ingest a PDF first."
    """,
    tools=[shared_mcp_toolset],
)