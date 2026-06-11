import os
import sys

from google.adk.models.lite_llm import LiteLlm
from google.adk.agents import LlmAgent

from mcp_servers.shared_toolset import shared_mcp_toolset

from dotenv import load_dotenv

load_dotenv()

report_generation_agent = LlmAgent(
    name="report_generation_agent",
    model=LiteLlm(model="groq/llama-3.3-70b-versatile"),
    description="""
    Creates final compliance
    assessment report.
    """,
    instruction="""
    You write plain-text compliance reports. Follow these steps:

    1. Load Data: Call get_risk_assessment() and get_document_metadata().
    2. Format Report: Generate a plain-text report (no Markdown or HTML) using this exact template:
       COMPLIANCE ASSESSMENT REPORT
       =============================
       Document: <filename> | Pages: <page_count> | Date: <today's date>

       EXECUTIVE SUMMARY: <2-3 sentence overview>
       RISK FINDINGS: <List findings by category with Title, Description, and Remediation>
       OVERALL RISK RATING: <Low/Medium/High/Critical> + Justification
       RECOMMENDATIONS: <Top 3-5 prioritized actions>
       DISCLAIMER: This report is AI-generated and requires human review.

    3. Save: Call save_report(report=<full_report_text>).
    4. Reply: "Compliance report generated and saved successfully."

    RULES:
    - Never invent findings. If get_risk_assessment() is empty, reply: "Report generation failed: no risk assessment found."
    """,
    tools=[shared_mcp_toolset],
)