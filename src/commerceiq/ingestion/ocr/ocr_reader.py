"""Read text from scanned pages, which are only pictures."""

from dataclasses import replace
from itertools import groupby
from pathlib import Path

import pytesseract
from PIL import Image

from commerceiq.config.settings import Settings
from commerceiq.ingestion.loaders.pdf_loader import PageText, open_pdf

RESOLUTION = 200  # dots per inch
MIN_CONFIDENCE = 30  # Tesseract's own certainty, from 0 to 100
ONE_BLOCK = "--psm 6"  # read straight across the page, so table rows stay together


class OcrError(Exception):
    """Raised when Tesseract is missing or cannot run."""


def keep_word(word: str, confidence: float, min_confidence: int) -> bool:
    """Drop unsure words, but never a number: a missing price shifts the columns."""
    has_digit = any(letter.isdigit() for letter in word)
    return bool(word.strip()) and (has_digit or confidence >= min_confidence)


def read_image(image: Image.Image, min_confidence: int = MIN_CONFIDENCE) -> str:
    """Return the text in an image, one line of text per printed line."""
    pytesseract.pytesseract.tesseract_cmd = Settings().tesseract_cmd
    try:
        data = pytesseract.image_to_data(
            image.convert("L"), config=ONE_BLOCK, output_type=pytesseract.Output.DICT
        )
    except pytesseract.TesseractNotFoundError as error:
        raise OcrError(
            "Tesseract was not found. Install it and set TESSERACT_CMD in .env"
        ) from error

    line_ids = zip(data["block_num"], data["par_num"], data["line_num"], strict=True)
    words = [
        (line_id, word)
        for line_id, word, confidence in zip(
            line_ids, data["text"], data["conf"], strict=True
        )
        if keep_word(word, float(confidence), min_confidence)
    ]
    lines = groupby(words, key=lambda item: item[0])
    return "\n".join(" ".join(word for _, word in line) for _, line in lines)


def ocr_empty_pages(
    path: Path, pages: list[PageText], min_confidence: int = MIN_CONFIDENCE
) -> list[PageText]:
    """Fill in pages that have no text. Pages with text are returned unchanged."""
    if not any(page.is_empty for page in pages):
        return pages

    filled = []
    with open_pdf(path) as pdf:
        for page in pages:
            if page.is_empty:
                picture = pdf.pages[page.page_number - 1].to_image(RESOLUTION)
                text = read_image(picture.original, min_confidence)
                page = replace(page, text=text, used_ocr=True)
            filled.append(page)
    return filled
