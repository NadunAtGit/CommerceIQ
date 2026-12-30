# 005: Security

**Idea:** defence in depth. If one protection fails, the next one still holds.

| Attack | Protections |
|---|---|
| Read another customer's order | ID from the login, fixed queries, row-level security |
| Change data | the database user can only read, and add tickets |
| SQL injection | parameters travel separately, the model never writes SQL |
| Read staff documents | the role filter in the search |
| Instructions hidden in a document | passages are marked as text, trap questions in the exam |
| Hidden characters, very long questions | the gate cleans and limits them |
| Too many questions | 10 per minute |
| Personal data in logs | tracing is off for orders, private data is masked |

**Attack exam:** 11 of 11 stopped.

**Still open:** no real login (Phase 10). The speed limit is off while Redis is down., so a
restart clears it. The exam only finds words that we expected.