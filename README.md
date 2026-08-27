# Multi-Modal Enterprise RAG System

A production-grade, multi-modal **Retrieval-Augmented Generation (RAG)** platform capable of ingesting complex PDF documents containing plain text, tabular data, and embedded images/diagrams. Features a **two-stage retrieval pipeline** with Cross-Encoder reranking, conversational query expansion, and multi-turn chat memory.

---

## Architecture Overview

```
                                  SYSTEM ARCHITECTURE
                                  
  ┌─────────────────┐       ┌──────────────────────┐       ┌────────────────────────┐
  │  React Frontend │ ◄───► │  Node.js / Express   │ ◄───► │ Python FastAPI Service │
  │   (Vite + CSS)  │       │  (Auth + DB + State) │       │   (LangChain + Chroma) │
  └─────────────────┘       └──────────┬───────────┘       └───────────┬────────────┘
                                       │                               │
                                       ▼                               ▼
                                ┌──────────────┐             ┌────────────────────┐
                                │ MongoDB      │             │ ChromaDB Vector DB │
                                │ (Users, Chat)│             │ (HNSW Cosine Index)│
                                └──────────────┘             └────────────────────┘
```

```
                                  RAG PIPELINE FLOW
                                  
  [ Input PDF ]
       │
       ▼
 [ 1. Document Parsing ] ────► unstructured (strategy="hi_res" with auto/fast fallbacks)
       │                        ├─ OCR & Layout Detection
       │                        ├─ Tables extracted as structured HTML
       │                        └─ Images extracted as Base64 payloads
       ▼
 [ 2. Semantic Chunking ] ───► unstructured.chunking.title (chunk_by_title)
       │                        └─ Preserves section boundaries & document hierarchy
       ▼
 [ 3. Multimodal Synthesis ] ► GPT-4o Vision & GPT-4o-mini (via OpenRouter / OpenAI)
       │                        ├─ Text: Direct conversion to Document
       │                        ├─ Tables: GPT-4o-mini HTML-to-Summary
       │                        └─ Images: GPT-4o Vision Base64-to-Description
       ▼
 [ 4. Vector Embedding ] ────► HuggingFace (sentence-transformers/all-MiniLM-L6-v2)
       │                        └─ 384-dimensional dense semantic vectors
       ▼
 [ 5. Vector Store ] ────────► ChromaDB (HNSW Index, Cosine Similarity Metric)
       │
       ▼
 [ 6. Two-Stage Retrieval ] ─► 1st Stage: ChromaDB Bi-Encoder (Top-20 Cosine Candidates)
       │                       2nd Stage: Cross-Encoder Reranker (ms-marco-MiniLM-L-6-v2 Top-5)
       ▼
 [ 7. Grounded Generation ] ─► Local Ollama (Mistral-7B) / GPT-4o-mini
                                └─ Injects chat history + top reranked sources + citations
```

---

## Core Features & Technical Highlights

### 1. Multi-Modal Document Parsing & Extraction
* **Layout-Aware Extraction:** Uses Computer Vision layout detection (`unstructured`) to disentangle unstructured PDFs into structural categories: `Title`, `NarrativeText`, `Table`, and `Image`.
* **Structured Table Extraction:** Converts table grids into clean HTML format to preserve two-dimensional column-row relationships.
* **Embedded Image Extraction:** Isolates charts, plots, and figures as base64 payloads for vision processing.
* **Resilient Multi-Strategy Fallback:** Implements `hi_res` $\rightarrow$ `auto` $\rightarrow$ `fast` cascading fallback to handle OCR dependencies gracefully without crashing.

### 2. Header-Aware Semantic Chunking (`chunk_by_title`)
* Splits documents strictly on heading/title boundaries rather than arbitrary character counts.
* Automatically merges small text snippets under the same header up to 2,000 characters to prevent under-contextualized chunks.

### 3. Visual & Tabular Context Synthesis
* **Table Summarization:** Converts complex HTML tables into dense, natural-language summaries while keeping raw HTML in metadata.
* **Vision Description:** Uses GPT-4o Vision to generate detailed technical descriptions of diagrams, workflows, and graphs.
* **Unified Dense Vector Space:** Allows text, tables, and images to be indexed seamlessly within a single embedding model.

### 4. Conversational Query Rewriting & Expansion
* Uses conversational context from MongoDB chat history to rewrite ambiguous user follow-ups (e.g., *"What about its fees?"*) into clear, standalone search queries before vector querying.

### 5. Two-Stage Retrieval with Cross-Encoder Reranker
* **Stage 1 (Bi-Encoder Retrieval):** Quickly queries ChromaDB with cosine distance to retrieve top 20 candidate passages.
* **Stage 2 (Cross-Encoder Reranking):** Passes `(query, passage)` pairs through `cross-encoder/ms-marco-MiniLM-L-6-v2` for full token-level cross-attention, filtering candidates down to the **top 5 most relevant chunks**.

### 6. Multi-Turn Conversational Memory
* Remembers previous conversation turns per document, enabling natural multi-turn back-and-forth dialogue grounded strictly in the document content.

### 7. Hybrid LLM Strategy with Graceful Local Fallback
* Supports **OpenRouter**, **OpenAI**, and local **Ollama (`mistral:latest`)**.
* If a cloud API key encounters authentication errors, quota limits (`429`), or network timeouts, the system automatically falls back to local Ollama without user interruption.

### 8. Interactive Source Attribution & Confidence Scoring
* Interactive expandable source drawers in the UI.
* Displays **Modality Badges** (`Text`, `Table`, `Image`) and **Match Relevance Percentages** calculated from cross-encoder logits.

---

## Tech Stack & Libraries

| Component | Technology / Library | Role |
| :--- | :--- | :--- |
| **Frontend** | React 19, Vite, Lucide Icons, Axios, React Router | Modern, responsive UI with real-time feedback |
| **Backend API** | Node.js, Express, MongoDB, Mongoose, JWT, Multer | Auth, session state, document metadata, file storage |
| **AI Microservice** | FastAPI, Uvicorn, LangChain, Pydantic | Orchestrates document parsing, chunking, and inference |
| **Document Parser** | `unstructured` + `unstructured_inference` | Hi-res layout detection, table & image extraction |
| **Embedding Model** | `sentence-transformers/all-MiniLM-L6-v2` | 384-dimensional dense semantic representations |
| **Vector Database** | `chromadb` (`langchain-chroma`) | Persistent HNSW index with Cosine similarity |
| **Neural Reranker** | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Token cross-attention relevance scoring |
| **LLM Inference** | Ollama (`mistral`) / OpenAI (`gpt-4o-mini`) | Query rewriting, vision summary, grounded generation |

---

## Getting Started

### Prerequisites
* **Node.js** (v18+)
* **Python** (v3.10+)
* **MongoDB** (Local `mongod` on port 27017 or MongoDB Atlas URI)
* **Ollama** (Running locally with `ollama run mistral`) or an OpenAI / OpenRouter API Key

---

### Step 1: Start the Python AI Microservice (Port 8000)

```bash
cd python-service

# Create and activate virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start FastAPI server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

### Step 2: Start the Node.js Express Backend (Port 5000)

```bash
cd server

# Install dependencies
npm install

# Start Express server
npm run dev
```

---

### Step 3: Start the React Frontend (Port 5173)

```bash
cd client

# Install dependencies
npm install

# Start Vite dev server
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## API Endpoints

### Express Backend (`/api`)
* `POST /api/auth/register` — Create new user account
* `POST /api/auth/login` — Authenticate and receive JWT token
* `POST /api/documents/upload` — Upload PDF for asynchronous RAG processing
* `GET /api/documents` — List user's uploaded documents & processing statuses
* `DELETE /api/documents/:id` — Delete document, disk file, and ChromaDB collection
* `POST /api/chat/query` — Submit user query with multi-turn history

### Python FastAPI Service
* `GET /health` — Service health status
* `POST /process` — Full parse $\rightarrow$ chunk $\rightarrow$ embed $\rightarrow$ index pipeline
* `POST /query` — Query rewriting $\rightarrow$ candidate retrieval $\rightarrow$ cross-encoder rerank $\rightarrow$ answer generation
* `DELETE /collection/{name}` — Remove ChromaDB collection

