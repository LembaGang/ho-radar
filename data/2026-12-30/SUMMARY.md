# ho-radar summary 2026-12-30

generated_at: 2026-12-30T17:15:01Z
previous snapshot: 2026-12-29
exit code: 0

## exchange-notices: MOVED
- notice-asx-trading-calendar: OK, no movement
- notice-b3-holidays: OK, no movement
- notice-borsaistanbul-holidays: OK, no movement
- notice-borsaitaliana-calendar: OK, no movement
- notice-cboe-holidays-csv: OK, moved [sha256]
  - 1 new line(s), 1 line(s) gone; sha256 ea23b151852a -> a338f958944d
  - new: # Generated: 2026:12:30 00:00:31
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
- notice-nyse-hours-calendars: OK, moved [sha256]
  - 6 new line(s), 5 line(s) gone; sha256 5591f12bcdb7 -> 15b52488024a
  - new: Monday, June 19
  - new: Tuesday, June 19
  - new: Tuesday, July 45
  - new: Wednesday, July 45
  - new: (Christmas Day observed)
  - new: NYSE Arca Equities will resume trading with an Overnight Trading Session commencing at 9:00 p.m. on Sunday, December 26, 2027.
- notice-nzx-holidays-2025-2027: OK, no movement
- notice-sgx-rulebook-pn-8-2-1: OK, no movement
- notice-six-calendar-2026: OK, no movement
- notice-six-calendar-2027: OK, no movement
- notice-sse-closed: OK, no movement
- notice-xinhua-state-council-2027: OK, no movement

## issuer-specs: MOVED
- spec-basistheory-allowances: OK, moved [sha256]
  - 25 new line(s), 11 line(s) gone; sha256 32baee46bdd4 -> 3b1f59f55bba
  - new: Agents
  - new: Creates the allowance and initializes a rail for each enabled payment method rail. On a standard allowance, spt needs no cardholder verification. Check both status and credential_formats before minting.
  - new: "network_business_profile": "np_acme_store",
  - new: BT-MERCHANT-ID | No | Tenant merchant UUID. Use the same value throughout the flow.
  - new: network_business_profile | Conditional | string | Stripe Business Network Profile ID of the seller. Required for Stripe tokens on a merchant-scoped allowance. Omit it on an open allowance. See Stripe recipients
  - new: expires_at | Yes | string | ISO 8601 date-time strictly in the future. For Visa, keep a one-time allowance within 30 days: Visa refuses a longer one, and on Visa Intelligent Commerce V2 only at the first mint, after the customer has verified. A recurring allowance can run longer
  - new: recurring | No | object | Makes the allowance a standing mandate for repeat purchases. Visa only. See recurring allowances
  - new: Unknown properties are rejected with 400 VALIDATION_ERROR.
  - new: Stripe Recipients\u200b
  - new: If you know the seller and need a Stripe token, set network_business_profile alongside merchant when you create the allowance. Use the seller's exact, case-sensitive ID. It starts with np_, nbp_, or profile_, followed by one to 64 letters, digits, or underscores. Each identifier or Stripe MPP reques
  - new: You cannot add or change the profile later. If a scoped allowance lacks a profile, even an active spt rail lists no Stripe credential formats. Create a new allowance with both fields to issue Stripe tokens. Other supported formats remain available on their own rails.
  - new: agentic-token / vic | Preferred merchant name when scoped. V2 sends the mandate on the first mint. | display_name | Name and URL, plus country and category code when present
  - new: Recurring Allowances\u200b
  - new: For repeated purchases on an eligible Visa payment method, include "recurring": { "frequency": "monthly" } at creation. The frequency is fixed. Choose daily, weekly, monthly, yearly, or until_expiry. Basis Theory subtracts each mint from amount_available. That balance never resets. Visa also receive
  - new: For a periodic frequency, a second mint in the same period can return 409 RECURRING_FREQUENCY_EXCEEDED. The API releases the reservation. Wait until the next period to request another credential. until_expiry has no per-period limit. A merchant billing a stored credential initiates a separate transa
  - new: Recurring allowances require a payment method provisioned on Visa Intelligent Commerce V2. Use agentic-token with vic. Unsupported rails such as spt return error with RECURRING_NOT_SUPPORTED. If no rail supports recurrence, creation returns 400 RECURRING_NOT_SUPPORTED. Retrying an unsupported rail c
  - new: Errors: 400 VALIDATION_ERROR, 400 NO_ACTIVE_RAILS, 400 RECURRING_NOT_SUPPORTED, 400 PAYMENT_METHOD_DELETED, 404 PAYMENT_METHOD_NOT_FOUND, 404 AGENT_NOT_FOUND, 409 IDEMPOTENCY_CONFLICT, 409 IDEMPOTENCY_IN_PROGRESS, 409 CREATE_OUTCOME_UNKNOWN, 409 PAYMENT_METHOD_DELETE_IN_PROGRESS.
  - new: At least one of the three is required. Sending {} returns 400 VALIDATION_ERROR without contacting any provider; sending no body at all returns 400 INVALID_BODY. Every other field, including merchant, network_business_profile, recurring, and metadata, is immutable and rejected. An open allowance cann
  - new: A change sends the Visa vic rail back to pending_verification. Verify the rail again before minting. On V2, a change replaces the Visa mandate and cancels the existing instruction if one was issued. Check for any subscriptions using it before editing. Mastercard and spt rails keep their status.
  - new: Errors: 400 VALIDATION_ERROR, 400 RAIL_NOT_FOUND, 400 RAIL_NOT_ACTIVE when the matching payment method rail is not enabled, 400 RECURRING_NOT_SUPPORTED, 400 ALLOWANCE_CANCELLED, 400 ALLOWANCE_EXPIRED, 400 PAYMENT_METHOD_DELETED, 404 ALLOWANCE_NOT_FOUND, 409 when another operation on the payment meth
  - new: network_business_profile | string | The Stripe recipient fixed at creation, when supplied
  - new: recurring | object | Present on a recurring allowance. Contains frequency
  - new: active | Mint a format listed in credential_formats. An empty list means this rail has no available format for the allowance.
  - new: error | Setup failed. Check error.code before retrying. Retrying cannot fix RECURRING_NOT_SUPPORTED.
  - new: Last updated on Dec 30, 2026
- spec-crossmint-card-permissions: OK, no movement
- spec-nevermined-mandates: OK, no movement
- spec-prava-create-session: OK, no movement
- spec-prava-mandate-get: OK, no movement
- spec-reap-recurring-purchases: OK, no movement
- spec-skyfire-example-pay-token: OK, no movement
- spec-skyfire-kyapay-datatracker: OK, no movement
- spec-skyfire-kyapay-draft-04: OK, no movement
- spec-stripe-currencies: OK, no movement
- spec-stripe-issued-token-object: OK, no movement

## kill-trigger: QUIET
- agt-commits: OK, no movement
- agt-releases: OK, no movement
- cf-blog: OK, no movement
- cf-changelog: OK, no movement

## mcp-registry: QUIET
- mcp-commits: OK, no movement
- mcp-pr-2133: OK, no movement
- mcp-pulls-updated: OK, no movement, 1 other new item(s)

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
  - hit: sha 0230640ce1fb terms: none https://github.com/giskard09/argentum-core/commit/0230640ce1fbdcb343091790d3e3655b708a478e
  - hit: sha 06632947c75d terms: none https://github.com/giskard09/argentum-core/commit/06632947c75d528c8be60b45b7f00deedde9b2af
  - hit: sha 6e969ab8409d terms: none https://github.com/giskard09/argentum-core/commit/6e969ab8409d732cb02fd01516b021ca2b8c713a
  - hit: sha 806a48c9090e terms: none https://github.com/giskard09/argentum-core/commit/806a48c9090ef0da5df2f9644f1d10e26f030606
  - hit: sha 9dfa0641643d terms: none https://github.com/giskard09/argentum-core/commit/9dfa0641643dea79ab0dfab254f5c18ad6d76451
- argentum-core-releases: OK, no movement
- x402-issue-2291: OK, no movement
- x402-issue-2332: OK, no movement
- x402-issue-2357: OK, no movement
