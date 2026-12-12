from dataclasses import dataclass


@dataclass
class TextChunk:
    chunk_index: int
    section_title: str | None
    content: str


def chunk_text(
    text: str,
    *,
    max_chars: int = 900,
    overlap_chars: int = 150,
    min_chunk_chars: int = 20,
) -> list[TextChunk]:
    """Split text into section-aware overlapping chunks suitable for embedding models."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Cannot chunk empty document content")

    if max_chars <= overlap_chars:
        raise ValueError("max_chars must be greater than overlap_chars")

    sections: list[tuple[str | None, str]] = []
    current_heading: str | None = None
    buffer: list[str] = []

    for line in cleaned.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            if buffer:
                sections.append((current_heading, "\n".join(buffer).strip()))
                buffer = []
            current_heading = stripped.lstrip("#").strip() or None
        else:
            buffer.append(line)
    if buffer:
        sections.append((current_heading, "\n".join(buffer).strip()))

    chunks: list[TextChunk] = []
    idx = 0
    for heading, body in sections:
        if not body:
            continue
        if len(body) <= max_chars:
            if len(body) >= min_chunk_chars or len(sections) == 1:
                chunks.append(TextChunk(chunk_index=idx, section_title=heading, content=body))
                idx += 1
            continue

        start = 0
        while start < len(body):
            end = min(start + max_chars, len(body))
            piece = body[start:end].strip()
            if piece and (len(piece) >= min_chunk_chars or start == 0):
                chunks.append(TextChunk(chunk_index=idx, section_title=heading, content=piece))
                idx += 1
            if end >= len(body):
                break
            start = max(0, end - overlap_chars)

    if not chunks:
        chunks.append(TextChunk(chunk_index=0, section_title=None, content=cleaned[:max_chars]))

    return chunks
