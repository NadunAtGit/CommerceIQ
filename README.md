# CommerceIQ

A learning project: a customer-support assistant for the fictional shop ShopSphere.
It will answer questions from company documents and order data.

## Status
- [x] Phase 0: planning and setup
- [x] Phase 1: document ingestion (PDF, DOCX, Markdown, tables, OCR)
- [x] Phase 2: chunking and metadata
- [x] Phase 3: Qdrant search and answers with sources
- [x] Phase 4: hybrid search, reranking and expired documents
- [x] Phase 5: customers and orders in PostgreSQL
- [x] Phase 6: one front desk for policies and orders
- [x] Phase 7: security and attack testing
- [x] Phase 8: sessions and memory
- [ ] Phase 9: evaluation with RAGAS

## Setup (Windows)
1. Install Python 3.13 and Tesseract (`winget install -e --id UB-Mannheim.TesseractOCR`).
2. Copy `.env.example` to `.env` and set `TESSERACT_CMD`.
3. Run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
python scripts\ingest.py
python -m pytest
```