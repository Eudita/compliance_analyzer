# 🛡️ Compliance Analyzer — Multi-Agent System

A three-tier multi-agent compliance analysis system with Streamlit UI, specialized Gemini-powered agents, and MCP tool servers.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  Streamlit UI (app.py)                                          │
│  ┌──────────────┐ ┌───────────────┐ ┌───────────┐ ┌─────────┐  │
│  │ Upload Portal│ │Chat Assistant │ │ Dashboard │ │  Risk   │  │
│  │ Drag & drop  │ │ Q&A over docs │ │ Doc list  │ │Heatmap  │  │
│  └──────────────┘ └───────────────┘ └───────────┘ └─────────┘  │
└─────────────────────────────────┬───────────────────────────────┘
                                  │
                     ┌────────────▼────────────┐
                     │   OrchestratorAgent     │
                     │  Routes, coordinates    │
                     └────┬──────┬──────┬──────┘
                          │      │      │
          ┌───────────────┘      │      └──────────────────┐
          │              ┌───────┴───────┐                 │
          ▼              ▼   A2A Flow    ▼                  ▼
  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
  │PDFIngestion  │ │ Compliance   │→│    Risk      │→│   Report     │
  │parse+chunk   │ │ RAG Q&A      │ │ Gap analysis │ │ PDF compile  │
  │ +store       │ │MET/PARTIAL/  │ │  0-10 score  │ │              │
  └──────┬───────┘ │NOT_MET       │ └──────┬───────┘ └──────┬───────┘
         │         └──────┬───────┘        │                │
         ▼                ▼                ▼                ▼
  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
  │pdf_reader_mcp│ │vector_store_ │ │report_store_ │ │  combined_   │
  │pdfplumber    │ │mcp ChromaDB  │ │mcp ReportLab │ │  mcp (all)   │
  └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘
```

### A2A Communication Flow
```
ComplianceAnalysisAgent → assessments → RiskAssessmentAgent → gaps+score → ReportGenerationAgent
```

## Quick Start

### 1. Clone and install

```bash
cd compliance_system
pip install -r requirements.txt
```

### 2. Configure API key

```bash
cp .env.example .env
# Edit .env and set your GEMINI_API_KEY
```

Get a free Gemini API key at: https://aistudio.google.com/app/apikey

### 3. Launch

```bash
bash launch.sh
# or directly:
streamlit run app.py
```

Open http://localhost:8501 in your browser.

## Project Structure

```
compliance_system/
├── app.py                          # Streamlit UI (4 pages)
├── mcp_client.py                   # Subprocess MCP transport client
├── mcp_servers/
│   ├── pdf_reader_mcp.py           # PDF parsing tools (pdfplumber)
│   ├── vector_store_mcp.py         # ChromaDB embeddings & search
│   └── report_store_mcp.py         # ReportLab PDF generation
├── agents/
│   ├── orchestrator_agent.py       # Coordinates all agents
│   ├── pdf_ingestion_agent.py      # PDF → chunks → vector store
│   ├── compliance_analysis_agent.py# RAG-based requirement assessment
│   ├── risk_assessment_agent.py    # Gap analysis + risk scoring
│   └── report_generation_agent.py  # Compiles final PDF report
├── data/
│   ├── uploads/                    # Uploaded PDFs
│   └── chroma/                     # ChromaDB persistence
├── reports/                        # Generated compliance PDFs
├── .streamlit/config.toml          # Dark theme config
├── requirements.txt
├── .env.example
└── launch.sh
```

## UI Pages

| Page | Description |
|------|-------------|
| **Upload** | Drag-and-drop PDFs; trigger ingest-only or full analysis |
| **Chat** | RAG-powered Q&A scoped to one or all documents |
| **Dashboard** | Compliance matrix, KPIs, gaps, recommendations, PDF download |
| **Risk Visualizer** | Gauge, donut chart, per-requirement heatmap bar chart |

## MCP Servers

Each MCP server is a standalone Python process communicating via stdio JSON-RPC.

| Server | Tools |
|--------|-------|
| `pdf_reader_mcp` | `extract_pdf_text`, `extract_pdf_chunks`, `list_uploaded_pdfs`, `get_pdf_metadata` |
| `vector_store_mcp` | `add_chunks`, `query_similar`, `list_documents`, `delete_document`, `get_collection_stats` |
| `report_store_mcp` | `generate_report`, `list_reports`, `get_report_path` |

## Default Compliance Requirements

The system evaluates documents against 10 common security/compliance requirements:
- Data privacy and protection policy
- Access control and authentication
- Incident response plan
- Business continuity and disaster recovery
- Third-party vendor risk management
- Employee security training
- Audit logging and monitoring
- Encryption of data at rest and in transit
- Vulnerability management process
- Regulatory compliance documentation

You can pass a custom `requirements` list to `orchestrator.run_full_analysis()`.

## Risk Scoring

| Score | Level | Color |
|-------|-------|-------|
| 0–3 | Low | 🟢 Green |
| 4–6 | Medium | 🟡 Amber |
| 7–10 | High | 🔴 Red |

Scores are weighted by requirement criticality (e.g. encryption and access control carry higher weight than training).
