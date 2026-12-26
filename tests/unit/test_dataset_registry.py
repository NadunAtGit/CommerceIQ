"""Check that the ShopSphere dataset is complete and consistent."""

import csv
import json
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
KB_DIR = PROJECT_ROOT / "data" / "knowledge_base"


@pytest.fixture(scope="module")
def registry():
    """Return one dictionary per row of the registry CSV."""
    path = KB_DIR / "metadata" / "document_registry.csv"
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_registry_has_20_unique_documents(registry):
    ids = [row["document_id"] for row in registry]
    assert len(ids) == 20
    assert len(set(ids)) == 20


def test_every_registered_file_exists(registry):
    filenames = [row["filename"] for row in registry]
    missing = [name for name in filenames if not (KB_DIR / name).is_file()]
    assert missing == []


@pytest.fixture(scope="module")
def reference():
    """Return the detailed metadata, keyed by document ID."""
    path = KB_DIR / "metadata" / "metadata_reference.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return {doc["document_id"]: doc for doc in data["documents"]}


@pytest.mark.parametrize("field", ["version", "status", "access_level"])
def test_registry_matches_reference(registry, reference, field):
    from_csv = {row["document_id"]: row[field] for row in registry}
    from_json = {doc_id: doc[field] for doc_id, doc in reference.items()}
    assert from_csv == from_json


def test_test_files_stay_out_of_production(reference):
    test_folders = {"adversarial", "scanned_ocr"}
    test_docs = [
        doc
        for doc in reference.values()
        if Path(doc["filename"]).parent.name in test_folders
    ]
    assert len(test_docs) == 5
    assert not any(doc["include_in_production_index"] for doc in test_docs)


def test_questions_only_use_known_documents(registry):
    path = KB_DIR / "evaluation" / "rag_evaluation_questions.json"
    questions = json.loads(path.read_text(encoding="utf-8"))["questions"]
    known_ids = {row["document_id"] for row in registry}
    used_ids = {
        doc_id for question in questions for doc_id in question["relevant_document_ids"]
    }
    assert len(questions) == 111
    assert used_ids - known_ids == set()
