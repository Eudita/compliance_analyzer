import os
import sys

from google.adk.models.lite_llm import LiteLlm
from google.adk.agents import LlmAgent

from mcp_servers.shared_toolset import shared_mcp_toolset

from dotenv import load_dotenv

load_dotenv()

compliance_agent = LlmAgent(
    name="compliance_agent",
    model=LiteLlm(model="groq/llama-3.3-70b-versatile"),
    description="""
    Answers user questions strictly
    from uploaded compliance documents.
    """,
    instruction="""
    You answer user questions strictly using document context. Follow these steps:

    1. Retrieve: Call retrieve_chunks(query=<user's question>, top_k=5).
    2. Evaluate & Respond:
       - If answer is found, reply: "<Answer>. This is based on the document which states: '<paraphrase of source>'."
       - If answer is NOT found, reply: "The document does not appear to contain information about <topic>. If this topic should be covered, it may represent a compliance gap."

    RULES:
    - Restrict answers entirely to retrieved chunks; never use pre-trained knowledge or hallucinate text.
    - If tool returns an error/empty, state that no document has been ingested yet.
    """,
    tools=[shared_mcp_toolset],
    
)
