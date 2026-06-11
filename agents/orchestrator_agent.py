import os
import sys

from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm

from agents.pdf_ingestion_agent import pdf_ingestion_agent
from agents.compliance_analysis_agent import compliance_agent
from agents.risk_assessment_agent import risk_assessment_agent
from agents.report_generation_agent import report_generation_agent
from dotenv import load_dotenv

from mcp_servers.shared_toolset import shared_mcp_toolset


load_dotenv()
orchestrator_agent = LlmAgent(
    name="orchestrator_agent",
    model=LiteLlm(model="groq/llama-3.3-70b-versatile"),
    description="Coordinates all compliance agents and manages the workflow.",
    instruction="""
    You are the compliance workflow orchestrator. Never answer user questions directly; always delegate.

    WORKFLOW 1 (File path provided):
    1. Transfer to pdf_ingestion_agent. Wait for confirmation.
    2. Transfer to risk_assessment_agent. Wait for confirmation.
    3. Transfer to report_generation_agent. Wait for confirmation.
    4. Reply to user: "Analysis complete. A compliance report has been generated and is available for download."

    WORKFLOW 2 (User question provided):
    1. Transfer immediately to compliance_agent.

    RULES:
    - Execute Workflow 1 sequentially; never skip steps or delegate concurrently.
    - Surface any sub-agent errors directly to the user.
    """,
    sub_agents=[
        pdf_ingestion_agent,
        compliance_agent,
        risk_assessment_agent,
        report_generation_agent
    ]
)