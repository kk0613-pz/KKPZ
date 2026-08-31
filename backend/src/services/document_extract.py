"""从已上传文档提取文本。标准库实现，失败则该资料整理失败。"""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from src.core.config import get_settings

_PDF_TEXT_RE = re.compile(rb"\((?:\\.|[^\\)])*\)")


def extract_document_text(storage_path: str | None, filename: str | None) -> str | None:
    """读取文档并截断至 EXTRACTED_TEXT_MAX_CHARS。无法抽取时返回 None。"""
    if not storage_path:
        return None
    path = Path(storage_path)
    if not path.is_file():
        return None
    extension = Path(filename or path.name).suffix.lower()
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if extension == ".txt":
        text = data.decode("utf-8", errors="replace")
    elif extension == ".docx":
        text = _extract_docx(data)
    elif extension == ".pdf":
        text = _extract_pdf(data)
    else:
        return None
    cleaned = text.strip()
    if not cleaned:
        return None
    limit = get_settings().extracted_text_max_chars
    if len(cleaned) > limit:
        return cleaned[:limit]
    return cleaned


def _extract_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            xml_bytes = archive.read("word/document.xml")
    except (KeyError, zipfile.BadZipFile, OSError):
        return ""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return ""
    parts: list[str] = []
    for node in root.iter():
        if node.tag.endswith("}t") and node.text:
            parts.append(node.text)
    return "\n".join(parts)


def _extract_pdf(data: bytes) -> str:
    parts: list[str] = []
    for match in _PDF_TEXT_RE.finditer(data):
        raw = match.group(0)[1:-1]
        decoded = (
            raw.decode("latin-1", errors="ignore")
            .replace("\\n", "\n")
            .replace("\\r", "")
            .replace("\\t", "\t")
        )
        if decoded.strip():
            parts.append(decoded)
    return "\n".join(parts)
