"""The simplest chunker: cut the text every so many words."""

from commerceiq.ingestion.models import Chunk, IngestedDocument


def split_words(text: str, size: int, overlap: int) -> list[str]:
    """Cut text into pieces of `size` words that share `overlap` words."""
    if not 0 <= overlap < size:
        raise ValueError("overlap must be 0 or more, and smaller than size")

    words = text.split()
    pieces = []
    for start in range(0, len(words), size - overlap):
        pieces.append(" ".join(words[start : start + size]))
        if start + size >= len(words):
            break  # this piece already reached the end
    return pieces


def chunk_fixed_size(
    document: IngestedDocument, size: int = 200, overlap: int = 40
) -> list[Chunk]:
    """Chunk each part on its own, so every chunk has one page or section."""
    document_id = document.metadata.document_id
    chunks = []
    for part in document.parts:
        for text in split_words(part.text, size, overlap):
            chunks.append(
                Chunk(
                    chunk_id=f"{document_id}-{len(chunks) + 1:03}",
                    document_id=document_id,
                    text=text,
                    page_number=part.page_number,
                    heading_path=part.heading_path,
                )
            )
    return chunks
