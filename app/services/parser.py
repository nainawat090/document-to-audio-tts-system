import os
import re
from typing import Iterator, List

from pypdf import PdfReader

def _chunk_text(text: str, max_chars: int) -> List[str]:
    """
    Split large text into chunks <= max_chars, trying to split on sentence boundaries.
    """
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    if len(text) <= max_chars:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            # try split at last period / question / exclamation near the end
            cut = max(text.rfind(". ", start, end), text.rfind("? ", start, end), text.rfind("! ", start, end))
            if cut != -1 and cut > start + int(max_chars * 0.6):
                end = cut + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
    return chunks

def iter_paragraphs_from_txt(file_path: str, max_chars: int) -> Iterator[str]:
    """
    Yields cleaned paragraphs from a .txt file without loading whole file into memory.
    Paragraph = separated by blank lines.
    """
    buf = []
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.strip() == "":
                para = " ".join([x.strip() for x in buf]).strip()
                buf.clear()
                for chunk in _chunk_text(para, max_chars):
                    yield chunk
            else:
                buf.append(line)

        # flush last paragraph
        para = " ".join([x.strip() for x in buf]).strip()
        for chunk in _chunk_text(para, max_chars):
            yield chunk

def iter_paragraphs_from_pdf(file_path: str, max_chars: int) -> Iterator[str]:
    """
    Extracts text page-by-page (still not perfect for scanned PDFs).
    Then yields paragraphs split by blank lines or newline clusters.
    """
    reader = PdfReader(file_path)

    # We'll accumulate per page and yield paragraphs from that page,
    # so we don't need the full PDF text in memory.
    for page in reader.pages:
        page_text = page.extract_text() or ""
        # Normalize
        page_text = page_text.replace("\r", "\n")
        # Split into paragraphs using 2+ newlines
        raw_paras = re.split(r"\n\s*\n+", page_text)
        for para in raw_paras:
            para = re.sub(r"\s+", " ", para).strip()
            if not para:
                continue
            for chunk in _chunk_text(para, max_chars):
                yield chunk

def iter_sections(file_path: str, max_chars: int) -> Iterator[str]:
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".txt":
        yield from iter_paragraphs_from_txt(file_path, max_chars)
    elif ext == ".pdf":
        yield from iter_paragraphs_from_pdf(file_path, max_chars)
    else:
        raise ValueError("Unsupported file type. Only .txt and .pdf allowed.")
