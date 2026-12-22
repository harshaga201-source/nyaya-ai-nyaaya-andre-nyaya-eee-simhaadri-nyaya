"""Ingest the statutory corpus in data/laws into SQLite.

The corpus is authoritative Act text downloaded from India Code by
``backend.scripts.import_indiacode``. Each file carries an ``[ACT: ...]`` and
``[CATEGORY: ...]`` header followed by ``[SECTION: ...]`` blocks:

    [ACT: The Motor Vehicles Act, 1988]
    [CATEGORY: traffic]

    [SECTION: 129]
    Title: Duty to wear protective headgear.
    <section text>

Ingestion is idempotent: a SHA-256 fingerprint of the directory is stored in
``corpus_meta`` and the corpus is only rebuilt when the files actually change
(or when ``force_reingest`` is passed). Embeddings are the fast deterministic
local vectors, so a full rebuild takes seconds rather than making thousands of
API calls.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from backend.config import DATA_LAWS_DIR
from backend.models.database import ensure_legal_fts, get_db, init_db
from backend.services.gemini_service import gemini_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ingest")

SUPPORTED_SUFFIXES = {".txt", ".pdf"}

# Keep embedding input bounded. A few sections (company definitions) run to
# thousands of words; hashed projections of the opening paragraphs are enough
# for the semantic component because BM25 handles exact term matching.
EMBEDDING_CHARS = 1200


def law_files() -> List[Path]:
    if not DATA_LAWS_DIR.exists():
        return []
    return sorted(
        path for path in DATA_LAWS_DIR.glob("*") if path.suffix.lower() in SUPPORTED_SUFFIXES
    )


def corpus_fingerprint() -> str:
    """SHA-256 over every corpus file's name and bytes."""
    digest = hashlib.sha256()
    for path in law_files():
        digest.update(path.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _get_meta(conn, key: str) -> Optional[str]:
    row = conn.execute("SELECT value FROM corpus_meta WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


def _set_meta(conn, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO corpus_meta (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP",
        (key, value),
    )


def _category_for(header: str, file_path: Path) -> str:
    match = re.search(r"\[CATEGORY:\s*(.*?)\]", header)
    if match:
        return match.group(1).strip().lower() or "general"
    # Older summaries have no category; infer a coarse one from the file name.
    name = file_path.stem.lower()
    for key, words in (
        ("traffic", ("motor", "traffic")),
        ("consumer", ("consumer", "sale_of_goods")),
        ("rti", ("rti", "information")),
        ("criminal", ("penal", "criminal", "evidence")),
    ):
        if any(word in name for word in words):
            return key
    return "general"


def parse_txt_sections(file_path: Path) -> List[Dict[str, Any]]:
    """Parse structured sections from a text file in data/laws."""
    text = file_path.read_text(encoding="utf-8")
    chunks: List[Dict[str, Any]] = []

    # Check if structured with [SECTION: ...] tags
    section_blocks = re.split(r"\[SECTION:\s*(.*?)\]", text)

    if len(section_blocks) > 1:
        # First element might be header
        header = section_blocks[0].strip()
        category = _category_for(header, file_path)
        act_match = re.search(r"\[ACT:\s*(.*?)\]", header)
        default_act = act_match.group(1).strip() if act_match else file_path.stem.replace("_", " ").title()

        for i in range(1, len(section_blocks), 2):
            sec_header = section_blocks[i].strip()
            sec_content = section_blocks[i + 1].strip() if i + 1 < len(section_blocks) else ""

            # Extract Act, Section, Title, Text
            act_name = default_act
            section_number = sec_header
            title = ""

            act_line = re.search(r"^Act:\s*(.*?)$", sec_content, re.MULTILINE)
            if act_line:
                act_name = act_line.group(1).strip()
            sec_line = re.search(r"^Section:\s*(.*?)$", sec_content, re.MULTILINE)
            if sec_line:
                section_number = sec_line.group(1).strip()
            title_line = re.search(r"^Title:\s*(.*?)$", sec_content, re.MULTILINE)
            if title_line:
                title = title_line.group(1).strip()

            clean_content = f"Act: {act_name}\nSection: {section_number}\nTitle: {title}\n{sec_content}"
            chunks.append({
                "doc_name": file_path.name,
                "act_name": act_name,
                "section_number": section_number,
                "title": title,
                "content": clean_content.strip(),
                "category": category,
            })
    else:
        # Fallback split by double newlines or paragraph blocks
        paragraphs = [p.strip() for p in text.split("\n\n") if len(p.strip()) > 50]
        for idx, p in enumerate(paragraphs):
            chunks.append({
                "doc_name": file_path.name,
                "act_name": file_path.stem.replace("_", " ").title(),
                "section_number": f"Item {idx + 1}",
                "title": f"Clause {idx + 1}",
                "content": p,
                "category": _category_for("", file_path),
            })

    return chunks


def parse_pdf_sections(file_path: Path) -> List[Dict[str, Any]]:
    """Parse text from PDF and chunk by section."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(file_path))
        full_text = ""
        for page in reader.pages:
            full_text += page.extract_text() or ""

        # Split into ~500 token segments with overlap
        chunks = []
        words = full_text.split()
        chunk_size = 300
        step = 250
        for i in range(0, len(words), step):
            segment = " ".join(words[i:i + chunk_size])
            if len(segment) > 100:
                chunks.append({
                    "doc_name": file_path.name,
                    "act_name": file_path.stem.replace("_", " ").title(),
                    "section_number": f"Page {i // step + 1}",
                    "title": f"Excerpt {i // step + 1}",
                    "content": segment,
                    "category": _category_for("", file_path),
                })
        return chunks
    except Exception as e:
        logger.error(f"Error parsing PDF {file_path}: {e}")
        return []


def _embedding_text(chunk: Dict[str, Any]) -> str:
    text = (
        f"{chunk['act_name']} {chunk['section_number']} {chunk['title']}\n"
        f"{chunk['content']}"
    )
    return text[:EMBEDDING_CHARS]


def ingest_laws(force_reingest: bool = False) -> int:
    """Ingest all law documents from /data/laws into SQLite database."""
    init_db()
    fingerprint = corpus_fingerprint()

    with get_db() as conn:
        cursor = conn.cursor()
        existing_count = cursor.execute("SELECT COUNT(*) FROM legal_chunks").fetchone()[0]
        stored_fingerprint = _get_meta(conn, "corpus_fingerprint")

        if existing_count > 0 and stored_fingerprint == fingerprint and not force_reingest:
            logger.info(
                "Corpus unchanged (%s chunks, fingerprint %s). Skipping ingestion.",
                existing_count, fingerprint[:12],
            )
            return existing_count

        if existing_count > 0:
            logger.info(
                "Corpus changed or fingerprint missing (stored=%s current=%s). Reingesting.",
                (stored_fingerprint or "none")[:12], fingerprint[:12],
            )

        all_chunks: List[Dict[str, Any]] = []
        for file_path in law_files():
            if file_path.suffix.lower() == ".txt":
                logger.info(f"Processing text law file: {file_path.name}")
                all_chunks.extend(parse_txt_sections(file_path))
            elif file_path.suffix.lower() == ".pdf":
                logger.info(f"Processing PDF law file: {file_path.name}")
                all_chunks.extend(parse_pdf_sections(file_path))

        if not all_chunks:
            logger.warning(f"No legal text found in {DATA_LAWS_DIR}. Keeping existing corpus.")
            return existing_count

        logger.info(f"Total extracted chunks: {len(all_chunks)}. Computing local embeddings...")
        rows: List[Tuple[Any, ...]] = []
        for idx, chunk in enumerate(all_chunks):
            embedding = gemini_service.get_local_embedding(_embedding_text(chunk))
            rows.append((
                chunk["doc_name"],
                chunk["act_name"],
                chunk["section_number"],
                chunk["title"],
                chunk["content"],
                json.dumps(embedding),
                chunk.get("category", "general"),
            ))
            if (idx + 1) % 250 == 0 or idx == len(all_chunks) - 1:
                logger.info(f"Embedded and stored {idx + 1}/{len(all_chunks)} chunks.")

        logger.info("Replacing legal_chunks and rebuilding the full-text index...")
        # Dropping the triggers and index first avoids per-row FTS maintenance
        # during a bulk replacement and repairs an index left inconsistent by an
        # older database. Everything is rebuilt once at the end.
        cursor.execute("DROP TRIGGER IF EXISTS legal_chunks_ai")
        cursor.execute("DROP TRIGGER IF EXISTS legal_chunks_ad")
        cursor.execute("DROP TRIGGER IF EXISTS legal_chunks_au")
        cursor.execute("DROP TABLE IF EXISTS legal_fts")
        cursor.execute("DELETE FROM legal_chunks")
        cursor.executemany(
            """
            INSERT INTO legal_chunks
                (doc_name, act_name, section_number, title, content, embedding, category)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        ensure_legal_fts(cursor)
        cursor.execute("INSERT INTO legal_fts(legal_fts) VALUES('rebuild')")
        _set_meta(conn, "corpus_fingerprint", fingerprint)
        _set_meta(conn, "corpus_chunks", str(len(rows)))
        _set_meta(conn, "corpus_files", str(len(law_files())))
        conn.commit()
        logger.info("Ingestion completed successfully: %s chunks.", len(rows))
        return len(rows)


if __name__ == "__main__":
    count = ingest_laws(force_reingest=True)
    print(f"Ingested {count} legal chunks into SQLite.")
