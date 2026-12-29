# 004: How questions reach the right source

**Decision:** a small model (`gpt-oss-20b`) sorts each question into documents,
orders or both. A LangGraph workflow runs the steps.

**Combined questions:** the order and the rules are fetched at the same time.
Adding order details to the rule search was tried on 7 questions. For several of
them, catalogue pages pushed the rules down, so only the question is searched.

**Dates:** our code counts the days. The model only compares numbers.

**Alternative:** one agent with every tool. More flexible, but harder to test,
and it uses more model calls.

**Result:** first router exam 17 of 18.

**Second exam:** 21 of 23, with 5 new questions. Both mistakes sent a general
question to `both`, which still finds the rule. No order question was missed.