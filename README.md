# ho-radar

The observation layer of Headless Oracle's monitoring loop. A GitHub Actions
workflow runs once a day with no model credit, looks at a fixed list of public
sources, writes a dated and deterministic snapshot, and gives each monitor a
mechanical verdict. The results are committed to this repository under
`data/`. Judgments about what a movement means are made elsewhere, by readers
of the verdict file; this tool only observes and compares.

## What it watches

| id | kind | monitor | URL |
|---|---|---|---|
| x402-issue-2291 | issue | x402-issues | https://api.github.com/repos/x402-foundation/x402/issues/2291 |
| x402-issue-2332 | issue | x402-issues | https://api.github.com/repos/x402-foundation/x402/issues/2332 |
| x402-issue-2357 | issue | x402-issues | https://api.github.com/repos/x402-foundation/x402/issues/2357 |
| argentum-core-commits | commits | x402-issues | https://api.github.com/repos/giskard09/argentum-core/commits?per_page=30 |
| argentum-core-releases | releases | x402-issues | https://api.github.com/repos/giskard09/argentum-core/releases?per_page=5 |
| mcp-pr-2133 | pull request | mcp-registry | https://api.github.com/repos/modelcontextprotocol/modelcontextprotocol/pulls/2133 |
| mcp-commits | commits | mcp-registry | https://api.github.com/repos/modelcontextprotocol/modelcontextprotocol/commits?per_page=30 |
| mcp-pulls-updated | pull request list | mcp-registry | https://api.github.com/repos/modelcontextprotocol/modelcontextprotocol/pulls?state=all&sort=updated&direction=desc&per_page=30 |
| agt-releases | releases | kill-trigger | https://api.github.com/repos/microsoft/agent-governance-toolkit/releases?per_page=5 |
| agt-commits | commits | kill-trigger | https://api.github.com/repos/microsoft/agent-governance-toolkit/commits?per_page=30 |
| cf-blog | RSS | kill-trigger | https://blog.cloudflare.com/rss/ |
| cf-changelog | RSS | kill-trigger | https://developers.cloudflare.com/changelog/rss/index.xml |
| ho-record | JSON | record | https://api.headlessoracle.com/record |

Pages watched whole (kind `page`), for the monitors `exchange-notices`
(L-01, rule R417) and `issuer-specs` (L-02, rule R435):

| id | venues (MIC) or issuer | URL |
|---|---|---|
| notice-nyse-hours-calendars | XNYS, XNAS | https://www.nyse.com/markets/hours-calendars |
| notice-lse-business-days | XLON | https://www.londonstockexchange.com/equities-trading/business-days |
| notice-jpx-calendar | XJPX | https://www.jpx.co.jp/english/corporate/about-jpx/calendar/index.html |
| notice-jpx-trading-hours | XJPX | https://www.jpx.co.jp/english/equities/trading/domestic/01.html |
| notice-euronext-hours-holidays | XPAR, XMIL | https://www.euronext.com/en/trading/trading-hours-holidays |
| notice-govhk-holidays-2026 | XHKG | https://www.gov.hk/en/about/abouthk/holiday/2026.htm |
| notice-govhk-holidays-2027 | XHKG | https://www.gov.hk/en/about/abouthk/holiday/2027.htm |
| notice-hkex-trading-hours | XHKG | https://www.hkex.com.hk/Services/Trading-hours-and-Severe-Weather-Arrangements/Trading-Hours/Securities-Market?sc_lang=en |
| notice-sgx-rulebook-pn-8-2-1 | XSES | https://rulebook.sgx.com/rulebook/practice-note-821-application-market-phases-and-algorithm |
| notice-mom-sg-public-holidays | XSES | https://www.mom.gov.sg/employment-practices/public-holidays |
| notice-asx-trading-calendar | XASX | https://www.asx.com.au/markets/market-resources/trading-hours-calendar/cash-market-trading-hours/trading-calendar |
| notice-xinhua-state-council-2027 | XSHG, XSHE | https://www.news.cn/politics/20261105/f90cd6ad4df94ab4833b141e52ccfc13/c.html |
| notice-sse-closed | XSHG | https://www.sse.com.cn/disclosure/dealinstruc/closed/ |
| notice-kasi-2026 | XKRX | https://astro.kasi.re.kr/kor/life/post/calendarData?search_year=2026 |
| notice-kasi-2027 | XKRX | https://astro.kasi.re.kr/kor/life/post/calendarData?search_year=2027 |
| notice-govza-public-holidays | XJSE | https://www.gov.za/about-sa/public-holidays |
| notice-b3-holidays | XBSP | https://www.b3.com.br/en_us/solutions/platforms/puma-trading-system/for-members-and-traders/trading-calendar/holidays/ |
| notice-six-calendar-2026 | XSWX | https://www.six-group.com/dam/download/the-swiss-stock-exchange/trading/trading-provisions/regulation/trading-guides/trading-calendar-2026.pdf |
| notice-six-calendar-2027 | XSWX | https://www.six-group.com/dam/download/the-swiss-stock-exchange/trading/trading-provisions/regulation/trading-guides/trading-calendar-2027.pdf |
| notice-borsaitaliana-calendar | XMIL | https://www.borsaitaliana.it/borsaitaliana/calendario-e-orari-di-negoziazione/calendario-borsa-orari-di-negoziazione.en.htm |
| notice-borsaistanbul-holidays | XIST | https://www.borsaistanbul.com/en/official-holidays |
| notice-dfm-circular-12-2025 | XDFM | https://assets.dfm.ae/docs/default-source/circulars/circular-12-2025-trading-and-settlementholidays-for-the-calendar-year-2026-for-securities-market-excluding-derivatives-contracts-english.pdf |
| notice-dfm-circular-03-2026 | XDFM | https://assets.dfm.ae/docs/default-source/circulars/dfm/03-2026-market-closure-final-e.pdf |
| notice-dfm-circular-05-2026 | XDFM | https://assets.dfm.ae/docs/default-source/circulars/05-2026-resumption-of-trading-english.pdf |
| notice-dfm-circular-06-2026 | XDFM | https://assets.dfm.ae/docs/default-source/circulars/06-2026-trading-holiday-due-to-eid-al-fitr-2026-english.pdf |
| notice-dfm-circular-08-2026 | XDFM | https://assets.dfm.ae/docs/default-source/circulars/08-2026-trading-holiday-due-to-eid-al-adha-2026-english.pdf |
| notice-dfm-circular-09-2026 | XDFM | https://assets.dfm.ae/docs/default-source/circulars/09_2026_trading-holiday-due-to-to-new-hijri-year-1448_final_e.pdf |
| notice-dfm-circular-11-2026 | XDFM | https://assets.dfm.ae/docs/default-source/dubai-clear/circulars/11_08-2026_trading-holiday-due-to-prophet%27s-birthday_final_e.pdf |
| notice-nzx-holidays-2025-2027 | XNZE | https://api.nzx.com/public/announcement/463713/attachment/458063/463713-458063.pdf |
| notice-employment-nz-holidays | XNZE | https://www.employment.govt.nz/leave-and-holidays/public-holidays/public-holidays-and-anniversary-dates |
| notice-cboe-options-hours | XCBO | https://www.cboe.com/about/hours/us-options/ |
| notice-cboe-holidays-csv | XCBO | https://www.cboe.com/us/options/holidays/csv/ |

Official notice pages not watched daily (they time out, answer 429 or 403 to GitHub's runner in the dry run of 20 Dec 2026, run 50601902390; the SZSE list was unreachable in run 50605181608; check these by hand or with a browser session; listed in `UNWATCHABLE_NOTICE_PAGES` in radar/sources.py):

| id | markets | page |
|---|---|---|
| notice-szse-month-list | XSHE | http://www.szse.cn/api/report/exchange/onepersistenthour/monthList |
| notice-nasdaq-holiday-schedule | XNAS | https://www.nasdaq.com/market-activity/stock-market-holiday-schedule |
| notice-nse-circular-394-2025 | XBOM, XNSE | https://nsearchives.nseindia.com/content/circulars/CMPT71904.pdf |
| notice-nse-holiday-master | XNSE | https://www.nseindia.com/api/holiday-master?type=trading |
| notice-tadawul-20260902annh | XSAU | https://www.saudiexchange.sa/wps/wcm/connect/tadawul_en/sa-tadawul/sa-pricesandindeces/sa-news/sa-marketnews/ct-marketnews-20260902annh |
| notice-tadawul-2026feb09ramadan | XSAU | https://www.saudiexchange.sa/wps/wcm/connect/tadawul_en/sa-tadawul/sa-pricesandindeces/sa-news/sa-marketnews/ct-marketnews-2026feb09ramadan |
| notice-dfm-circulars-list | XDFM | https://www.dfm.ae/the-exchange/regulation/circulars |
| notice-dfm-how-to-trade | XDFM | https://www.dfm.ae/en/investing/services/how-to-trade |
| notice-nasdaq-nordic-hours | XHEL, XSTO | https://www.nasdaq.com/european-market-activity/trading-hours |
| notice-cme-trading-hours | XCBT, XNYM | https://www.cmegroup.com/trading-hours.html |
| notice-cme-thanksgiving-2026 | XCBT, XNYM | https://www.cmegroup.com/tools-information/holiday-calendar/files/2026/thanksgiving-holiday-settlement-times-2026.pdf |
| notice-cme-christmas-2026 | XCBT, XNYM | https://www.cmegroup.com/tools-information/holiday-calendar/files/2026/christmas-holiday-settlement-times-2026.pdf |
| spec-crossmint-card-permissions | Crossmint | https://docs.crossmint.com/agents/payment-methods/cards/create-card-permissions |
| spec-basistheory-allowances | Basis Theory | https://developers.basistheory.com/docs/api/agentic-commerce/allowances |
| spec-prava-mandate-get | Prava | https://docs.prava.space/api-reference/mandate-get.md |
| spec-prava-create-session | Prava | https://docs.prava.space/api-reference/create-session.md |
| spec-reap-recurring-purchases | Reap | https://docs.reap.global/agentic-payments/recurring-purchases.md |
| spec-skyfire-example-pay-token | Skyfire | https://docs.skyfire.xyz/docs/example-pay-token.md |
| spec-skyfire-kyapay-draft-04 | Skyfire | https://www.ietf.org/archive/id/draft-skyfire-oauth-kyapay-token-04.txt |
| spec-skyfire-kyapay-datatracker | Skyfire | https://datatracker.ietf.org/doc/draft-skyfire-oauth-kyapay-token/ |
| spec-stripe-issued-token-object | Stripe | https://docs.stripe.com/api/shared-payment/issued-token/object.md |
| spec-stripe-currencies | Stripe | https://docs.stripe.com/currencies.md |
| spec-nevermined-mandates | Nevermined | https://nevermined.ai/docs/products/payments/mandates.md |

exchange-notices holds every distinct official page that
headless-oracle-v5 `data/calendar-sources.json` cites for a calendar date,
weekend or session value (B-498 (1) and B-499), plus the DFM pages its open
items name, so a changed holiday notice is seen before Headless Oracle signs a
wrong market state. Its secondary sources (syfe.com, english.mubasher.info,
the rhnvrm.github.io mirror of the BSE circular) and the Shanghai English page
whose address was not recorded are left out. issuer-specs holds every spec or
docs page the chirindo purchase mappers cite, plus the IETF datatracker page of
the Skyfire KYAPAY draft, where a new revision shows as a change. Both lists
are taken from those repositories by hand: a new citation there needs a new
row here.

The list lives in `radar/sources.py`. For issues with comments, a second
request fetches the newest comment's id and timestamp. For `ho-record`, a
second request fetches the newest record URL and keeps only its HTTP status.

Keyword filters (case-insensitive) decide which new commits (by the first
line of the message), releases, pull requests and feed items count:

- kill-trigger: `receipt|attest|recomput|signed|signature|verifiab|provenance|tamper|audit log|transparency log`
- mcp-registry: `extension|registry|SEP-?2133`
- x402-issues: no filter, any change counts
- exchange-notices and issuer-specs: no filter, a page counts when its
  normalised text changes

## What it stores, and what it never stores

This repository is public. What is stored, by kind of source:

- Commits: the sha, the commit date, the html_url and the keywords (from the
  monitor's filter, lower-cased) that matched the first line of the commit
  message. No part of the commit message is stored; it is read in memory and
  discarded.
- Issues, pull requests, releases and feed items: ids, numbers, states,
  counts, timestamps, labels, links, and the title as published by its
  source, with every at-sign handle (an @ followed by letters, digits or
  hyphens) replaced by `@[handle]`.
- The record: the fields listed in `radar/collect.py` (dates, sequence
  numbers, a record digest, counts, the HTTP status of the newest record URL).

Never stored: the login of any author, committer or commenter (the owner name of
each watched repository does appear, in its URLs), any user object, avatar URL, email address,
comment body, issue body, pull request body, commit author or committer block,
commit message text, or RSS author or creator element. The tests walk every
output file and every fixture and fail on those keys, on email-like strings,
on `from <owner>/` or `into <owner>/` text and on any unreplaced at-sign handle.

- Pages: the format (html, json, text or pdf), the byte size, the SHA-256
  of the normalised text (of the bytes, for a PDF), the line count and a
  12-hex-digit hash of each distinct line, in the snapshot. The page text is
  never stored in the snapshot. When a page moves, the summary stores its new
  lines (at most 40, each clipped to 300 characters), with every email
  address replaced by `[email]`, every at-sign handle by `@[handle]` and any
  other at-sign after a word character by `(at)`.

Limit: a title is written by a third party. The tool replaces at-sign handles
but cannot guarantee that a title written by someone else names no person.

Files written per run:

- `data/<date>/snapshot.json`: the normalised observation of every source,
  with `last_ok_date` and `last_ok_data` carried forward when a fetch fails.
- `data/<date>/summary.json`: the verdict per monitor and what moved.
- `data/<date>/SUMMARY.md`: the same, in plain text.
- `data/latest.json`: the newest date, the path of its summary, and the
  SHA-256 of that summary file.

Output is deterministic: the same fetched bytes with the same `--date` and
`--now` give byte-identical files.

## Verdicts and exit codes

For kill-trigger, x402-issues and mcp-registry:

- `BASELINE`: no earlier snapshot exists, or at least one source of the
  monitor has no earlier observation to compare with (no source is `ERROR`).
- `ERROR`: at least one of the monitor's sources could not be fetched or
  parsed, returned a list that is empty where the last good observation had
  items, had a feed item with neither guid nor link, or was not fetched before
  the 600 second total deadline. A failure is never reported as `QUIET`.
- `MOVED`: at least one source changed, or a new item matched the filter. For
  the pull request list, a match counts only when the pull request is new to
  the list or its state or merge time changed; a bare update time change is
  counted in `other_new_count`.
- `QUIET`: nothing changed against the last good observation.

For exchange-notices and issuer-specs, as above, where a page has moved when
the SHA-256 of its normalised text differs from the last good observation;
the hash alone decides. Normalised means: a PDF is compared by its bytes
(the standard library cannot read its text); JSON is re-serialised with
sorted keys, one member per line; HTML is reduced to its visible text, with
script, style, noscript, template, svg, iframe, object and canvas content,
comments, tags and every attribute dropped (that is where nonces, CSRF tokens,
build ids and analytics live), and one block element or one table row
(cells joined by ` | `) per line; then, for every format with text, the
whitespace of each line is collapsed and empty lines are dropped. A page that
answers but has no text left after that is `ERROR`. A moved page lists, in
`summary.json` and SUMMARY.md, the lines it did not have before
(`new_lines`, `new_line_count`) and how many distinct lines are gone
(`gone_line_count`; their text was never stored). Pages are fetched after
every other source, so a slow exchange or docs site cannot use up the 600
second deadline before the record is read; the output stays in id order.

For record (Headless Oracle's own daily record):

- `OK`: every check passed.
- `INCIDENT`: a check failed. The checks are `newest_is_expected`,
  `not_late`, `no_failed_steps`, `no_ots_failed`, `newest_is_yesterday` (the
  newest record is for the UTC day before the run date) and `newest_url_ok`.
  When an earlier good observation exists, three more apply and are otherwise
  absent: `sequence_not_regressed`, `record_not_rewritten` (only when the
  newest date is unchanged) and `advanced_since_previous` (only when the run
  date is later than the earlier observation's date).
- `ERROR`: the record could not be fetched or parsed.
- `BLOCKED_ON_BILLING` (L-04, rule R455): every check passed and the record
  lists, under `blocked_steps` with state `blocked_on_billing`, a producer
  whose newest GitHub Actions run carries GitHub's billing annotation ("The job
  was not started because recent account payments have failed or your
  spending limit needs to be increased. ..."). Headless Oracle's watchdog reads
  that annotation and moves the step out of `failed_steps`; this tool only reads
  the state. `summary.json` names the steps under `blocked_on_billing` and
  SUMMARY.md prints one line for them. Any failed check still makes the verdict
  `INCIDENT`. The watchdog mails the founder; the radar exits 0.

A monitor's verdict is `ERROR` whenever any of its sources errors, but one
source's first day in `ERROR` does not fail the run: each monitor in
`summary.json` lists such sources in `degraded`, and SUMMARY.md prints them.

`radar.collect` exits 1 when a source is `ERROR` today and was `ERROR` in the
previous snapshot, when every source of one monitor is `ERROR`, or when record
is `ERROR`; otherwise 2 when record is `INCIDENT`; otherwise 0 (record `BLOCKED_ON_BILLING`
included). The workflow
commits the data first and then fails the job on a non-zero code, so GitHub
notifies the repository owner.

## Schedule

`.github/workflows/radar.yml` runs daily at 09:37 UTC and on manual dispatch.
GitHub often starts the scheduled run hours late, sometimes after midnight. A
run that starts before 09:00 UTC therefore belongs to the previous day's slot
and is filed under the previous UTC day, so every day still gets its summary.
Such a run also judges the record as of that day: the record API's
`expected_newest_date` counts from the current UTC day, so it is moved back by
the same number of days before it is compared. A run started between 09:00
and about 09:05 UTC reports the record as INCIDENT by design, because the
newest record is then two days old.
The record of the previous UTC day is generated at about 09:01 UTC, so the run
is placed after that publication, and off the hour because GitHub delays
schedules that fire at the top of an hour. It runs the tests first, then the
collector, then commits `data/`.

## Run locally

    python3 -m unittest discover -s tests -v
    python3 -m radar.collect --data-dir data

To try the page monitors against the live pages without writing anything:

    python3 -m radar.dryrun --monitor exchange-notices --monitor issuer-specs

It fetches and normalises each source twice, five seconds apart, with the
collector's own code, and prints one line per source and round. Exit 0 means
every source was BASELINE and then QUIET; an ERROR or a MOVED (a page that
changes between two fetches seconds apart flaps) exits 1.

Options: `--date YYYY-MM-DD` (default: today, UTC, or the previous UTC day
before 09:00 UTC) and `--now
YYYY-MM-DDTHH:MM:SSZ` (default: the current UTC time). Re-running for the same
date overwrites that date's files and still compares with the previous earlier
date. Python 3.10 to 3.13, standard library only. If the environment variable
`GITHUB_TOKEN` is set, it is sent only to api.github.com and is never written
to any file.
