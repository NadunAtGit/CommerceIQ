# 006: Sessions and memory

**Decision:** Redis keeps the last 4 turns for 30 minutes. A small model
rewrites a follow-up into a complete question.

**Why not LangGraph's checkpointer:** it saves every step, with full order
details. We need only a few lines. Look at it again if a workflow must pause.

**Privacy:** personal details are masked, nothing is written to the disk, and the
customer is part of the key.

**If Redis is down:** the bot forgets and does not check the speed, but answers.

**Follow-up exam:** __ of 8.

**Limits:** one more model call for each follow-up. A wrong rewrite gives a
right answer to the wrong question, so the customer sees "understood as".


**Follow-up exam:** 4 of 8 at first. The model wrote product names without the
order number, and left short questions unfinished. With clearer rules and three
examples: 11 of 12, with 4 new questions.