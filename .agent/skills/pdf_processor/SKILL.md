---
name: pdf_processor
description: Workflow for extracting and summarizing information from PDF documents, including OCR for handwritten text.
---

# PDF Processing Skill

Use this skill when the user provides PDF documents for text extraction, OCR, or summarization.

## Capabilities

*   **OCR Handwritten Text**: Extract text from scanned/handwritten PDFs.
*   **Summarization**: Summarize content page-by-page or by section.

## Workflow

### 1. Text Extraction / OCR

*   **Standard Text**: Use libraries like `pypdf` or `pdfplumber` for digital PDFs.
*   **Handwritten/Scanned**:
    *   Use OCR tools (e.g., `pytesseract` or cloud vision APIs if available) to convert images to text.
    *   Ensure to handle noisy data and correct common OCR errors if possible.
    *   Output raw text to a file (e.g., `pdf_content.txt`) for verification.

### 2. Summarization

*   **Page-by-Page**: Loop through pages and extract the core message.
*   **Format**: Unless specified otherwise, aim for concise summaries (e.g., "5-word sentence per page").
*   **Context**: Maintain context across pages if the document is continuous (e.g., a narrative or legal brief).

## Common User Requests

*   "OCR this handwritten PDF" -> Extract text to `.txt`.
*   "Summarize this PDF" -> Provide a structured summary (bullet points or short sentences) per page.
