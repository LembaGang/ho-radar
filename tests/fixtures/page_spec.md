# Example PAY token

The decoded payload of a PAY token.

| claim | meaning |
|---|---|
| amt | the amount, in currency units |
| cur | the currency |
| tps | the pricing scheme (Section 3.5) |
| tsi | the service id (Section 3.1) |

    {"amt": "15.00", "cur": "USD", "tps": "pay_per_use", "tsi": "svc-1"}
