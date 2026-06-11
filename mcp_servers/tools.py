from mcp.server.fastmcp import FastMCP
import json, os, pdfplumber
from datetime import datetime
import chromadb
from dotenv import load_dotenv

load_dotenv()
mcp = FastMCP("Tools")

CHROMA_PATH = "./chroma"
COLLECTION_NAME = "compliance_docs"
RISK_PATH = "risk_assessment.json"
REPORT_PATH = "compliance_report.txt"


def get_collection():
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    return client.get_or_create_collection(COLLECTION_NAME)


# ── PDF Extraction ────────────────────────────────────────────────────────────

@mcp.tool()
def extract_pdf_text(pdf_path: str) -> dict:
    """
    Extracts text from a PDF file and stores document metadata
    directly in ChromaDB as a special metadata document.
    No more doc_metadata.json file.
    """
    result = {
        "success": False,
        "text": "",
        "pages": [],
        "page_count": 0,
        "metadata": {},
        "error": None
    }
    try:
        with pdfplumber.open(pdf_path) as pdf:
            result["page_count"] = len(pdf.pages)
            result["metadata"] = pdf.metadata or {}
            all_text = []
            for i, page in enumerate(pdf.pages):
                page_text = page.extract_text() or ""
                result["pages"].append({"page_num": i + 1, "text": page_text})
                all_text.append(page_text)

            result["text"] = "\n\n".join(all_text).strip()
            result["success"] = bool(result["text"])

            if not result["text"]:
                result["error"] = "No text extracted. PDF may be image-based."
                return result

            # ── Store document metadata as a special entry in ChromaDB ────────
            # This replaces doc_metadata.json entirely.
            # We use a fixed ID "__doc_meta__" so it can be retrieved anytime
            # and overwritten cleanly on each new PDF upload.
            collection = get_collection()
            collection.upsert(
                ids=["__doc_meta__"],
                documents=[f"DOCUMENT METADATA: {os.path.basename(pdf_path)}"],
                metadatas=[{
                    "type": "doc_metadata",
                    "filename": os.path.basename(pdf_path),
                    "page_count": result["page_count"],
                    "pdf_author": str(result["metadata"].get("Author", "")),
                    "pdf_title": str(result["metadata"].get("Title", "")),
                    "pdf_subject": str(result["metadata"].get("Subject", "")),
                    "pdf_creator": str(result["metadata"].get("Creator", "")),
                    "ingested_at": datetime.now().isoformat(),
                }]
            )

    except FileNotFoundError:
        result["error"] = f"File not found: {pdf_path}"
    except Exception as e:
        result["error"] = str(e)
    return result


# ── Chunking ──────────────────────────────────────────────────────────────────

@mcp.tool()
def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> dict:
    """Splits text into overlapping word-based chunks."""
    result = {"success": False, "chunks": [], "total_chunks": 0, "error": None}
    try:
        words = text.split()
        chunks = []
        start = 0
        while start < len(words):
            chunk = " ".join(words[start:start + chunk_size])
            chunks.append(chunk)
            start += chunk_size - overlap
        result["chunks"] = chunks
        result["total_chunks"] = len(chunks)
        result["success"] = True
    except Exception as e:
        result["error"] = str(e)
    return result


# ── ChromaDB Storage ──────────────────────────────────────────────────────────

@mcp.tool()
def store_chunks(chunks: list[str], filename: str = "unknown") -> dict:
    """
    Stores text chunks in ChromaDB with metadata (source filename, chunk index,
    ingestion timestamp). Each chunk carries metadata so you can later filter
    by document or chunk position.
    Clears previous chunks for the same filename before storing new ones,
    preventing duplicates on re-upload.
    """
    result = {"success": False, "stored_count": 0, "error": None}
    try:
        collection = get_collection()

        # ── Remove old chunks for this file to avoid duplicates ───────────────
        try:
            existing = collection.get(where={"filename": filename})
            if existing["ids"]:
                collection.delete(ids=existing["ids"])
        except Exception:
            pass  # no existing chunks for this file, that's fine

        # ── Build IDs, metadatas, and store ───────────────────────────────────
        timestamp = datetime.now().isoformat()
        ids = [f"{filename}__chunk__{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "type": "chunk",
                "filename": filename,
                "chunk_index": i,
                "ingested_at": timestamp,
            }
            for i in range(len(chunks))
        ]

        collection.add(documents=chunks, ids=ids, metadatas=metadatas)
        result["stored_count"] = len(chunks)
        result["success"] = True
    except Exception as e:
        result["error"] = str(e)
    return result


@mcp.tool()
def retrieve_chunks(query: str, top_k: int = 5) -> dict:
    """
    Retrieves the most semantically relevant chunks from ChromaDB
    for a given query. Only returns actual content chunks (not metadata entries).
    """
    result = {"success": False, "chunks": [], "error": None}
    try:
        collection = get_collection()

        # Only retrieve real content chunks, not the metadata entry
        total = collection.count()
        if total == 0:
            result["error"] = "No chunks stored yet."
            return result

        query_result = collection.query(
            query_texts=[query],
            n_results=min(top_k, total),
            where={"type": "chunk"}   # exclude __doc_meta__ entry
        )
        result["chunks"] = query_result["documents"][0]
        result["success"] = True
    except Exception as e:
        result["error"] = str(e)
    return result


@mcp.tool()
def get_all_text_chunks(filename: str = None) -> dict:
    """
    Returns all stored content chunks from ChromaDB.
    Optionally filter by filename to get chunks from a specific document.
    """
    result = {"success": False, "chunks": [], "total_chunks": 0, "error": None}
    try:
        collection = get_collection()

        where_filter = {"type": "chunk"}
        if filename:
            where_filter = {"$and": [{"type": "chunk"}, {"filename": filename}]}

        all_data = collection.get(where=where_filter)
        result["chunks"] = all_data["documents"]
        result["total_chunks"] = len(all_data["documents"])
        result["success"] = True
    except Exception as e:
        result["error"] = str(e)
    return result


# ── Document Metadata (from ChromaDB) ────────────────────────────────────────

@mcp.tool()
def get_document_metadata() -> dict:
    """
    Retrieves document metadata stored in ChromaDB (replaces doc_metadata.json).
    Returns filename, page count, PDF properties, and ingestion timestamp.
    """
    result = {"success": False, "metadata": None, "error": None}
    try:
        collection = get_collection()
        data = collection.get(ids=["__doc_meta__"])
        if not data["ids"]:
            result["error"] = "No document metadata found. Please ingest a PDF first."
            return result
        result["metadata"] = data["metadatas"][0]
        result["success"] = True
    except Exception as e:
        result["error"] = str(e)
    return result


# ── Risk Assessment (JSON — final output, not retrieval data) ─────────────────

@mcp.tool()
def save_risk_assessment(risk_result: str) -> dict:
    """Saves risk assessment findings to JSON (final output file)."""
    output = {"success": False, "error": None}
    try:
        data = {"result": risk_result, "timestamp": datetime.now().isoformat()}
        with open(RISK_PATH, "w") as f:
            json.dump(data, f, indent=2)
        output["success"] = True
    except Exception as e:
        output["error"] = str(e)
    return output


@mcp.tool()
def get_risk_assessment() -> dict:
    """Loads the saved risk assessment from JSON."""
    result = {"success": False, "data": None, "error": None}
    try:
        if not os.path.exists(RISK_PATH):
            result["error"] = "No risk assessment saved yet."
            return result
        with open(RISK_PATH, "r") as f:
            result["data"] = json.load(f)
        result["success"] = True
    except Exception as e:
        result["error"] = str(e)
    return result


# ── Report (txt — final output, not retrieval data) ───────────────────────────

@mcp.tool()
def save_report(report: str) -> dict:
    """Saves the final compliance report to a text file."""
    result = {"success": False, "path": None, "error": None}
    try:
        with open(REPORT_PATH, "w") as f:
            f.write(f"Generated: {datetime.now().isoformat()}\n\n")
            f.write(report)
        result["success"] = True
        result["path"] = REPORT_PATH
    except Exception as e:
        result["error"] = str(e)
    return result


if __name__ == "__main__":
    mcp.run()