# CommerceIQ

A learning project: a customer-support assistant for the fictional shop ShopSphere.
It will answer questions from company documents and order data.

## Status
- [x] Phase 0: planning and setup
- [x] Phase 1: document ingestion (PDF, DOCX, Markdown, tables, OCR)
- [ ] Phase 2: chunking and metadata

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