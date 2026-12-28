# 002: Which language model writes the answers

**Decision:** openai/gpt-oss-120b on Groq.

**Why:** it has a free tier, and it invented no answers in experiment 002.

**Known limits:** about 100 requests a day. Questions are sent to Groq.

**Look again when:** the daily limit blocks our tests. SubQ Savant is a cheap,
paid alternative.
