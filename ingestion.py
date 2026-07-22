import os
from typing import List, Dict, Any

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

try:
    from docx import Document
except ImportError:
    Document = None

def _extract_text_from_pdf(file_path: str) -> str:
    if PdfReader is None: return ""
    text_content = []
    try:
        reader = PdfReader(file_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text: text_content.append(page_text)
    except Exception as e:
        print(f"Error parsing PDF '{os.path.basename(file_path)}': {e}")
    return "\n\n".join(text_content)

def _extract_text_from_docx(file_path: str) -> str:
    if Document is None: return ""
    text_content = []
    try:
        doc = Document(file_path)
        for paragraph in doc.paragraphs:
            if paragraph.text.strip(): text_content.append(paragraph.text.strip())
    except Exception as e:
        print(f"Error parsing DOCX '{os.path.basename(file_path)}': {e}")
    return "\n\n".join(text_content)

def load_and_chunk_documents(folder_path: str, chunk_size: int = 400, chunk_overlap: int = 100) -> List[Dict[str, Any]]:
    """
    Scans the directory and returns a structured list of dictionaries 
    containing both the text chunk and its source metadata.
    """
    processed_chunks = []
    if not os.path.exists(folder_path):
        return processed_chunks

    supported_extensions = (".txt", ".md", ".pdf", ".docx", ".log")

    for filename in os.listdir(folder_path):
        if filename.lower().endswith(supported_extensions):
            file_path = os.path.join(folder_path, filename)
            ext = os.path.splitext(filename)[1].lower()
            raw_text = ""

            if ext in (".txt", ".md", ".log"):
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        raw_text = f.read()
                except Exception as e:
                    print(f"Error reading {filename}: {e}")
            elif ext == ".pdf":
                raw_text = _extract_text_from_pdf(file_path)
            elif ext == ".docx":
                raw_text = _extract_text_from_docx(file_path)

            if not raw_text.strip():
                continue

            paragraphs = [p.strip() for p in raw_text.split("\n\n") if p.strip()]
            
            for p in paragraphs:
                if len(p) <= chunk_size:
                    processed_chunks.append({"text": p, "source": filename})
                else:
                    start = 0
                    while start < len(p):
                        end = start + chunk_size
                        chunk = p[start:end]
                        processed_chunks.append({"text": chunk, "source": filename})
                        start += (chunk_size - chunk_overlap)
                        
    return processed_chunks