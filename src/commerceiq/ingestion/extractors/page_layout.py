"""Read a PDF page in the order a person would, including two columns."""

from pdfplumber.page import Page

from commerceiq.ingestion.extractors.headings import mark_headings

MAX_FONT_SIZE = 40  # bigger letters are watermarks
GUTTER = 5  # the empty strip reaches this far on each side of the middle
START_ZONE = 45  # right-column lines start within this distance of the middle
LINE_GAP = 8  # text closer than this belongs to the same block
BLOCK_GAP = 40  # right-column lines further apart are separate blocks
MIN_LINES = 3  # fewer lines than this are not a column


def remove_watermark(page: Page) -> Page:
    """Drop the huge letters printed behind the text."""
    return page.filter(
        lambda item: item["object_type"] != "char" or item["size"] <= MAX_FONT_SIZE
    )


def remove_tables(page: Page) -> Page:
    """Drop the text inside real tables. A single row is a drawing or a note box."""
    boxes = [table.bbox for table in page.find_tables() if len(table.rows) > 1]
    return page.filter(lambda item: not any(_is_inside(item, box) for box in boxes))


def find_column_blocks(page: Page) -> list[tuple[float, float]]:
    """Return the (top, bottom) of each part of the page that has two columns."""
    middle = page.width / 2
    words = page.extract_words()
    tables = [table.bbox for table in page.find_tables()]
    crossing = [
        word
        for word in words
        if word["x0"] < middle + GUTTER and word["x1"] > middle - GUTTER
    ]

    def is_column_line(line: dict) -> bool:
        starts_right = GUTTER <= line["x0"] - middle <= START_ZONE
        in_table = any(top <= line["top"] <= bottom for _, top, _, bottom in tables)
        crossed = any(_same_height(line, word) for word in crossing)
        return starts_right and not in_table and not crossed

    right_half = page.crop((middle, 0, page.width, page.height))
    column_lines = [
        line for line in right_half.extract_text_lines() if is_column_line(line)
    ]

    groups = []
    for line in column_lines:
        if groups and line["top"] - groups[-1][-1]["bottom"] < BLOCK_GAP:
            groups[-1].append(line)
        else:
            groups.append([line])

    return [_block_edges(g, words) for g in groups if len(g) >= MIN_LINES]


def _same_height(a: dict, b: dict) -> bool:
    return a["top"] < b["bottom"] and a["bottom"] > b["top"]


def _block_edges(lines: list[dict], words: list[dict]) -> tuple[float, float]:
    """Stretch the block so it also covers the left column."""
    top = min(word["top"] for word in words if _same_height(word, lines[0]))
    bottom = lines[-1]["bottom"]
    for word in sorted(words, key=lambda word: word["top"]):
        if lines[-1]["top"] <= word["top"] < bottom + LINE_GAP:
            bottom = max(bottom, word["bottom"])
    return top, bottom


def _is_inside(item: dict, box: tuple[float, float, float, float]) -> bool:
    """Return True if the centre of the item is inside the box."""
    left, top, right, bottom = box
    x = (item["x0"] + item["x1"]) / 2
    y = (item["top"] + item["bottom"]) / 2
    return left <= x < right and top <= y < bottom


def _text_inside(page: Page, box: tuple[float, float, float, float]) -> str:
    return page.filter(lambda item: _is_inside(item, box)).extract_text()


def _lines_inside(page: Page, box: tuple[float, float, float, float]) -> list[dict]:
    return page.filter(lambda item: _is_inside(item, box)).extract_text_lines()


def extract_page_text(page: Page, for_chunks: bool = False) -> str:
    """Return the page text, reading the left column before the right one.

    Set for_chunks to True to leave out tables and mark headings with '#'.
    """
    page = remove_watermark(page)
    middle, width = page.width / 2, page.width
    boxes = []
    position = 0

    for top, bottom in find_column_blocks(page):
        boxes.append((0, position, width, top))
        boxes.append((0, top, middle, bottom))
        boxes.append((middle, top, width, bottom))
        position = bottom
    boxes.append((0, position, width, page.height))

    if for_chunks:
        page = remove_tables(page)
    lines = [line for box in boxes for line in _lines_inside(page, box)]
    if for_chunks:
        return "\n".join(mark_headings(lines))
    return "\n".join(line["text"] for line in lines)
