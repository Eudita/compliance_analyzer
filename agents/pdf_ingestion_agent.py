
import os
import sys

from google.adk.models.lite_llm import LiteLlm
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
# REMOVED: from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from dotenv import load_dotenv

from mcp_servers.shared_toolset import shared_mcp_toolset


load_dotenv()


pdf_ingestion_agent = LlmAgent(
    name="pdf_ingestion_agent",
    model=LiteLlm(model="groq/llama-3.3-70b-versatile"),
    description="Responsible for document ingestion.",
    instruction="""
        You ingest PDFs and store text in the vector database. Follow these steps exactly:

    1. Extract: Call extract_pdf_text(pdf_path=<provided_path>). Save "text" and "page_count".
    2. Chunk: Call chunk_text(text=<text_from_step_1>, chunk_size=500, overlap=50). Save "chunks".
    3. Store: Call store_chunks(chunks=<chunks_from_step_2>, filename=<basename_of_pdf_path>). Save "stored_count".

    Response Format on Success:
    "Ingestion complete. <stored_count> chunks stored from <page_count> pages."

    RULES:
    - CRITICAL: Pass the actual text from Step 1 to Step 2. Never use placeholder or dummy chunks.
    - If Step 1 fails or returns empty text, stop and reply: "Ingestion failed: <error message>."
    - Do not answer content questions, assess risk, or write reports.
        """,
    tools=[shared_mcp_toolset],
)
