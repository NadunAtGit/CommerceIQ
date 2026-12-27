"""Chunk normal text by word count, and tables by whole rows."""

from commerceiq.ingestion.chunking.fixed_size import split_words
from commerceiq.ingestion.models import Chunk, ContentPart, IngestedDocument
from commerceiq.ingestion.table_processing.table_extractor import ExtractedTable


def split_table(table: ExtractedTable, size: int) -> list[str]:
    """Group whole rows into pieces of about `size` words, each with the title.

    A row is never cut, even when it is longer than `size` on its own.
    """
    groups: list[list[str]] = []
    words_used = 0
    for row in table.rows_as_text():
        words = len(row.split())
        if not groups or words_used + words > size:
            groups.append([])
            words_used = 0
        groups[-1].append(row)
        words_used += words
    return ["\n".join([table.title, *rows]).strip() for rows in groups]


def text_without_titles(part: ContentPart) -> str:
    """Leave out table titles, because the table chunks already carry them."""
    titles = {table.title for table in part.tables}
    return "\n".join(line for line in part.text.splitlines() if line not in titles)


def chunk_table_aware(
    document: IngestedDocument, size: int = 150, overlap: int = 30
) -> list[Chunk]:
    """Return the text chunks and table chunks of each part, in order."""
    document_id = document.metadata.document_id
    chunks = []
    for part in document.parts:
        pieces = [
            (text, False)
            for text in split_words(text_without_titles(part), size, overlap)
        ]
        for table in part.tables:
            pieces.extend((text, True) for text in split_table(table, size))

        for text, is_table in pieces:
            chunks.append(
                Chunk(
                    chunk_id=f"{document_id}-{len(chunks) + 1:03}",
                    document_id=document_id,
                    text=text,
                    is_table=is_table,
                    page_number=part.page_number,
                    heading_path=part.heading_path,
                )
            )
    return chunks
