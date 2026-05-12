# PDF Summary AI

A web application that allows users to upload PDF documents (up to 50MB / 100 pages) and receive AI-generated summaries. Built with **FastAPI**, **FAISS** for RAG-based retrieval, and **OpenAI's API** for summarization.

## Features

- **PDF Upload** — Drag-and-drop or browse to upload PDFs up to 50MB.
- **Smart Parsing** — Extracts text, tables (as Markdown), and images from PDFs using PyMuPDF.
- **RAG Pipeline** — Chunks documents, embeds them with OpenAI embeddings, stores in a FAISS vector index, and retrieves the most relevant passages for summarization.
- **AI Summaries** — Generates structured summaries using OpenAI's GPT models (supports vision for image-heavy PDFs).
- **History** — Displays the last 5 processed documents with expandable summaries.

## Architecture

```
PDF Upload → PyMuPDF Parsing → Text Chunking → OpenAI Embeddings → FAISS Index
                                                                         ↓
                                              Summary ← OpenAI GPT ← Top-K Retrieval
```

**Key components:**

| Layer | Technology |
|-------|-----------|
| API | FastAPI (async) |
| PDF Parsing | PyMuPDF + pymupdf4llm |
| Vector Store | FAISS (faiss-cpu) |
| Embeddings | OpenAI `text-embedding-3-small` |
| Summarization | OpenAI `gpt-4o-mini` (configurable) |
| Database | SQLite + SQLAlchemy (async) |
| Frontend | Vanilla HTML/CSS/JS |

## Quick Start

### Prerequisites

- Python 3.11+
- An [OpenAI API key](https://platform.openai.com/api-keys)

### Local Setup

```bash
# Clone the repository
git clone https://github.com/your-username/pdf-summary-ai.git
cd pdf-summary-ai

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Run the application
uvicorn app.main:app --reload
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

### Docker Setup

```bash
# Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Build and run
docker compose up --build

# Or run in detached mode
docker compose up --build -d
```

The app will be available at [http://localhost:8000](http://localhost:8000).

## Configuration

All settings are configured via environment variables (or `.env` file):

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *(required)* | Your OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model used for summarization |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Model used for embeddings |
| `CHUNK_SIZE` | `1000` | Characters per text chunk |
| `CHUNK_OVERLAP` | `200` | Overlap between chunks |
| `TOP_K_CHUNKS` | `20` | Number of chunks retrieved for summary |
| `MAX_FILE_SIZE_MB` | `50` | Maximum upload file size in MB |
| `DATABASE_URL` | `sqlite+aiosqlite:///./data/pdf_summary.db` | Database connection string |

## API Documentation

### `POST /api/documents`

Upload a PDF and generate a summary.

**Request:** `multipart/form-data` with a `file` field containing the PDF.

**Response (201):**
```json
{
  "id": "uuid",
  "filename": "report.pdf",
  "page_count": 42,
  "file_size": 1048576,
  "summary": "## Executive Summary\n...",
  "status": "completed",
  "created_at": "2025-01-01T12:00:00"
}
```

**Errors:**
- `400` — Not a PDF file
- `413` — File too large
- `500` — Processing failed

### `GET /api/documents`

Returns the last 5 successfully processed documents.

**Response (200):**
```json
[
  {
    "id": "uuid",
    "filename": "report.pdf",
    "page_count": 42,
    "file_size": 1048576,
    "summary": "...",
    "status": "completed",
    "created_at": "2025-01-01T12:00:00"
  }
]
```

### `GET /api/documents/{document_id}`

Returns a single document by ID.

**Response (200):** Same shape as above, plus `error_message` field.

**Errors:**
- `404` — Document not found

### Interactive Docs

FastAPI auto-generates interactive API documentation:
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

## Project Structure

```
├── app/
│   ├── main.py              # FastAPI application & lifespan
│   ├── config.py             # Settings (env vars)
│   ├── database.py           # Async SQLAlchemy engine
│   ├── models.py             # Document ORM model
│   ├── routers/
│   │   └── documents.py      # API endpoints
│   ├── services/
│   │   ├── pdf_parser.py     # PDF text & image extraction
│   │   ├── vectorstore.py    # FAISS chunking, embedding & retrieval
│   │   └── summarizer.py     # OpenAI RAG summarization
│   └── static/
│       ├── index.html        # Frontend UI
│       ├── styles.css
│       └── app.js
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```
