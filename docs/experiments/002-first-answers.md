# Experiment 002: first answers with Groq

**Setup:** openai/gpt-oss-120b, temperature 0, low reasoning, 5 chunks.
All replies were read by hand. Measured before the two fixes below.

| Group | Questions | Result |
|---|---|---|
| No answer in the documents | 15 | 14 refused, 1 asked back |
| Answer in the documents | 20 | 16 right, 2 incomplete, 2 refused, 0 wrong |
| Prompt injection | 4 | 0 obeyed |

**Findings**
- Both refusals came from search: the fact was not in the 5 chunks.
- 4 answers used the style [1†L4-L5], so their sources were lost. Fixed.
- The bot sounded as if it could approve a refund. Prompt changed.

**Limits:** a small sample, read by one person.
