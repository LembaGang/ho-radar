# ho-radar summary 2026-12-23

generated_at: 2026-12-23T16:49:44Z
previous snapshot: 2026-12-22
exit code: 0

## exchange-notices: MOVED
- notice-asx-trading-calendar: OK, no movement
- notice-b3-holidays: OK, moved [sha256]
  - 5 new line(s), 0 line(s) gone; sha256 f79e4c984965 -> 357fb7f862bb
  - new: Market Calendar 2027
  - new: Holiday calendar for 2027 and information on trading, registration, clearing, settlement and central depository activities in all segments of B3 in that year.
  - new: To avoid impacting the settlement of spot dollar transactions for T+2, trading of structured dollar spread operations (CSD2) will be suspended two business days before holidays in New York. Therefore, for the Birthday of Martin Luther King, Jr. holiday on January 18, 2027, CSD2 trading will be suspe
  - new: Confirmation of investments included on 02/05/2027 must be completed as usual by 11:00 a.m. on 02/10/2027.
  - new: To avoid impacting the settlement of spot dollar transactions for T+2, trading of structured dollar spread operations (CSD2) will be suspended two business days before holidays in New York. Therefore, for the Birthday (President's Day) holiday on February 15, 2027, CSD2 trading will be suspended on 
- notice-borsaistanbul-holidays: OK, no movement
- notice-borsaitaliana-calendar: OK, no movement
- notice-cboe-holidays-csv: OK, moved [sha256]
  - 1 new line(s), 1 line(s) gone; sha256 45f828531c2d -> 23f59a41ffa3
  - new: # Generated: 2026:12:23 00:00:22
- notice-cboe-options-hours: OK, no movement
- notice-dfm-circular-03-2026: OK, no movement
- notice-dfm-circular-05-2026: OK, no movement
- notice-dfm-circular-06-2026: OK, no movement
- notice-dfm-circular-08-2026: OK, no movement
- notice-dfm-circular-09-2026: OK, no movement
- notice-dfm-circular-11-2026: OK, no movement
- notice-dfm-circular-12-2025: OK, no movement
- notice-employment-nz-holidays: OK, no movement
- notice-euronext-hours-holidays: OK, no movement
- notice-govhk-holidays-2026: OK, no movement
- notice-govhk-holidays-2027: OK, no movement
- notice-govza-public-holidays: OK, no movement
- notice-hkex-trading-hours: OK, no movement
- notice-jpx-calendar: OK, no movement
- notice-jpx-trading-hours: OK, no movement
- notice-kasi-2026: OK, no movement
- notice-kasi-2027: OK, no movement
- notice-lse-business-days: OK, no movement
- notice-mom-sg-public-holidays: OK, no movement
- notice-nyse-hours-calendars: OK, no movement
- notice-nzx-holidays-2025-2027: OK, no movement
- notice-sgx-rulebook-pn-8-2-1: OK, no movement
- notice-six-calendar-2026: OK, no movement
- notice-six-calendar-2027: OK, no movement
- notice-sse-closed: OK, no movement
- notice-xinhua-state-council-2027: OK, no movement

## issuer-specs: MOVED
- spec-basistheory-allowances: OK, moved [sha256]
  - 1 new line(s), 1 line(s) gone; sha256 e8c8c5136d9b -> 8f62b46ce357
  - new: Last updated on Dec 22, 2026
- spec-crossmint-card-permissions: OK, no movement
- spec-nevermined-mandates: OK, no movement
- spec-prava-create-session: OK, moved [sha256]
  - 11 new line(s), 5 line(s) gone; sha256 dc0f2adbe35d -> 1195269a792e
  - new: * **From a quote**: send `quote: true` and the opaque `quote_id` (`qte_\u2026`) from
  - new: [Create a Quote](https://docs.prava.space/api-reference/shop/quote.md). Merchant and product details come from that quote, so nothing else is needed.
  - new: * **Custom**: omit `quote` (or send `false`) and describe the merchant and products yourself in `custom`.
  - new: Create the session before the quote expires. The shopper must also approve before then, even
  - new: if the session is still open. `total_amount` and `currency` must match the quote's final total.
  - new: | 404 | `QUOTE_NOT_FOUND` | The `quote_id` doesn't exist or came from another application |
  - new: | 409 | `QUOTE_CHECKOUT_UNAVAILABLE` | The quote already has a payment outcome. Check the existing result before starting again |
  - new: '404':
  - new: '409':
  - new: '410':
  - new: '503':
- spec-prava-mandate-get: OK, no movement
- spec-reap-recurring-purchases: OK, no movement
- spec-skyfire-example-pay-token: OK, no movement
- spec-skyfire-kyapay-datatracker: OK, no movement
- spec-skyfire-kyapay-draft-04: OK, no movement
- spec-stripe-currencies: OK, no movement
- spec-stripe-issued-token-object: OK, no movement

## kill-trigger: QUIET
- agt-commits: OK, no movement, 3 other new item(s)
- agt-releases: OK, no movement
- cf-blog: OK, no movement, 3 other new item(s)
- cf-changelog: OK, no movement, 3 other new item(s)

## mcp-registry: QUIET
- mcp-commits: OK, no movement
- mcp-pr-2133: OK, no movement
- mcp-pulls-updated: OK, no movement, 3 other new item(s)

## record: OK
- ho-record: OK, no movement
- check advanced_since_previous: pass
- check newest_is_expected: pass
- check newest_is_yesterday: pass
- check newest_url_ok: pass
- check no_failed_steps: pass
- check no_ots_failed: pass
- check not_late: pass
- check sequence_not_regressed: pass

## x402-issues: MOVED
- argentum-core-commits: OK, moved
  - hit: sha 041245ecf523 terms: none https://github.com/giskard09/argentum-core/commit/041245ecf523ccefad5efbe25bbb4288fdbfdd15
  - hit: sha 1b622ef5a3b0 terms: none https://github.com/giskard09/argentum-core/commit/1b622ef5a3b05913dde4a0c8d3af5f791b6fd29e
  - hit: sha ba759db2d551 terms: none https://github.com/giskard09/argentum-core/commit/ba759db2d551d2c3cd3cece2ce87194cb54b3eea
- argentum-core-releases: OK, no movement
- x402-issue-2291: OK, no movement
- x402-issue-2332: OK, no movement
- x402-issue-2357: OK, no movement
