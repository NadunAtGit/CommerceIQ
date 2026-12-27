# 001: How we cut documents into chunks

**Decision:** cut at headings, then every 150 words with an overlap of 30.
Cut tables only between rows, and repeat the column names in every row.

**Why:**
- Cutting by word count alone kept 102 of 107 facts. This method keeps 107.
- At 200 words, one chunk had 531 tokens. The embedding model reads only 512.

**Known limits:** the heading rule depends on the fonts in ShopSphere's PDFs.
Scanned pages have no headings.

**Look again when:** Phase 3 can measure how well search finds these chunks.