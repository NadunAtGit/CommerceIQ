# 003: How the assistant reads orders

**Decision:** fixed, parameterised queries in `database/orders.py`.
The model never writes SQL.

**Why:** generated SQL could read other customers' data or change it.
A prompt cannot guarantee that it will not.

**Alternative:** text-to-SQL. More flexible, but too risky for customer data.

**Rules**
- `customer_id` comes from the login, never from the message or the model.
- "Not found" and "not yours" give the same answer.
- Names, emails and phone numbers are never returned.
- The assistant connects as `commerceiq_reader`. It can read `orders`,
  `order_items`, `products`, `payments` and `refunds`, and nothing else.

  
**Cost:** each new kind of question needs a new function.

