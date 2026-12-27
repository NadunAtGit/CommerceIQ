"""Give every chunk its context, metadata and token count."""

from collections.abc import Callable

from tokenizers import Tokenizer

from commerceiq.ingestion.chunking.table_aware import chunk_table_aware
from commerceiq.ingestion.models import (
    Chunk,
    DocumentMetadata,
    IngestedDocument,
    SearchChunk,
)

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
MAX_TOKENS = 512  # the model ignores everything after this


def load_token_counter() -> Callable[[str], int]:
    """Return a function that counts tokens the way the embedding model does."""
    tokenizer = Tokenizer.from_pretrained(EMBEDDING_MODEL)
    tokenizer.no_truncation()  # count every token, even above the limit
    tokenizer.no_padding()
    return lambda text: len(tokenizer.encode(text).ids)


def build_context(metadata: DocumentMetadata, chunk: Chunk) -> str:
    """Describe where a chunk comes from, such as 'Policy (version 2.0) > 1. Fees'."""
    document = (
        f"{metadata.document_name} (version {metadata.version}, {metadata.status})"
    )
    return " > ".join([document, *chunk.heading_path[1:]])


def make_search_chunks(
    document: IngestedDocument, count_tokens: Callable[[str], int]
) -> list[SearchChunk]:
    """Chunk a document and add what each chunk needs to make sense alone."""
    search_chunks = []
    for chunk in chunk_table_aware(document):
        search_text = f"{build_context(document.metadata, chunk)}\n{chunk.text}"
        token_count = count_tokens(search_text)
        if token_count > MAX_TOKENS:
            raise ValueError(f"{chunk.chunk_id} has {token_count} tokens")
        search_chunks.append(
            SearchChunk(
                **chunk.model_dump(),
                search_text=search_text,
                token_count=token_count,
                metadata=document.metadata,
            )
        )
    return search_chunks
