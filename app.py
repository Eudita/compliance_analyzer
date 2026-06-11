import asyncio
import sys
import os

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    os.environ["ANYIO_BACKEND"] = "asyncio"

import nest_asyncio
nest_asyncio.apply()

import time
import shutil
import streamlit as st
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from agents.orchestrator_agent import orchestrator_agent
from google.genai.types import Content, Part

st.set_page_config(page_title="Compliance Analyzer", layout="wide")
st.title("Compliance Analyzer")

# ── Setup ─────────────────────────────────────────────────────────
if "session_ready" not in st.session_state:
    session_service = InMemorySessionService()
    loop = asyncio.get_event_loop()
    loop.run_until_complete(session_service.create_session(
        app_name="compliance_analyzer",
        user_id="user",
        session_id="main"
    ))
    st.session_state.session_service = session_service
    st.session_state.runner = Runner(
        agent=orchestrator_agent,
        session_service=session_service,
        app_name="compliance_analyzer"
    )
    st.session_state.session_ready = True
    st.session_state.pdf_processed = False

runner = st.session_state.runner

# ── PDF Upload ────────────────────────────────────────────────────
st.header("Upload Document")
uploaded_file = st.file_uploader("Upload a PDF", type="pdf")

if uploaded_file and not st.session_state.pdf_processed:
    os.makedirs("uploads", exist_ok=True)
    pdf_path = f"uploads/{uploaded_file.name}"

    with open(pdf_path, "wb") as f:
        shutil.copyfileobj(uploaded_file, f)

    with st.spinner("Analyzing document..."):
        max_retries = 3
        answer = ""
        for attempt in range(max_retries):
            try:
                response = runner.run(
                    user_id="user",
                    session_id="main",
                    new_message=Content(role="user", parts=[Part(text=f"A PDF has been uploaded at {pdf_path}. Run the full pipeline: ingest the PDF, perform risk assessment, and generate the compliance report.")])
                )
                for event in response:
                    if event.content and event.content.parts:
                        for part in event.content.parts:
                            if part.text:
                                answer += part.text
                break
            except Exception as e:
                if "rate_limit" in str(e).lower() and attempt < max_retries - 1:
                    wait = 30 * (attempt + 1)
                    st.warning(f"Rate limit hit, waiting {wait}s before retry...")
                    time.sleep(wait)
                else:
                    st.error(f"Error: {e}")
                    break

    st.session_state.pdf_processed = True
    st.success("Analysis complete!")
    st.write(answer)

# ── Report ────────────────────────────────────────────────────────
st.header("Compliance Report")
if os.path.exists("compliance_report.txt"):
    with open("compliance_report.txt", "r") as f:
        st.text_area("Report", f.read(), height=300)
    with open("compliance_report.txt", "rb") as f:
        st.download_button("Download Report", f, file_name="compliance_report.txt")
else:
    st.info("No report yet. Upload a PDF to generate one.")

# ── Chatbot ───────────────────────────────────────────────────────
st.header("Ask a Question")
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["content"])

if question := st.chat_input("Ask about the document..."):
    st.session_state.messages.append({"role": "user", "content": question})
    st.chat_message("user").write(question)

    with st.spinner("Thinking..."):
        response = runner.run(
            user_id="user",
            session_id="main",
            new_message=Content(role="user", parts=[Part(text=question)])
        )
        answer = ""
        for event in response:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        answer += part.text

    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.chat_message("assistant").write(answer)