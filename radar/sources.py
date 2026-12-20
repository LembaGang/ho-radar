"""The fixed list of sources ho-radar observes, as plain data."""

GH = "https://api.github.com/repos/"

MONITORS = ("kill-trigger", "x402-issues", "mcp-registry", "record",
            "exchange-notices", "issuer-specs")

# Keyword regexes (matched case-insensitively with re.search). None means that
# any change in the monitor's sources counts.
KEYWORDS = {
    "kill-trigger": (
        "receipt|attest|recomput|signed|signature|verifiab|provenance|"
        "tamper|audit log|transparency log"
    ),
    "mcp-registry": "extension|registry|SEP-?2133",
    "x402-issues": None,
    "record": None,
    "exchange-notices": None,
    "issuer-specs": None,
}

# Pages watched whole (kind "page"): the normalised text of each is hashed,
# and a changed hash is MOVED with the new lines shown. See radar/collect.py.
#
# exchange-notices (L-01, rule R417): every distinct official page that
# headless-oracle-v5 data/calendar-sources.json (B-498 (1), 21 Nov 2026, and
# B-499) cites for an exchange calendar date, weekend or session value, plus
# the DFM pages its open items name. "mics" lists the venues whose dates cite
# the page. Left out, because they are secondary sources and not the
# exchange's or a government's own: syfe.com (XSES), english.mubasher.info
# (XSAU), the rhnvrm.github.io mirror of the BSE circular (XBOM), and the
# Shanghai English schedule page, whose address the checks did not record.
#
# issuer-specs (L-02, rule R435): every spec or docs page that the chirindo
# purchase mappers cite (src/purchase/mappers.ts and the citations it points
# to in test/purchase-mappers.test.ts, at chirindo main 00d3052), plus the
# IETF datatracker page of draft-skyfire-oauth-kyapay-token, where a new
# revision (-05) shows as a change.
NOTICE_PAGES = [
    ("notice-nyse-hours-calendars", ["XNYS", "XNAS"],
     "https://www.nyse.com/markets/hours-calendars"),
    ("notice-lse-business-days", ["XLON"],
     "https://www.londonstockexchange.com/equities-trading/business-days"),
    ("notice-jpx-calendar", ["XJPX"],
     "https://www.jpx.co.jp/english/corporate/about-jpx/calendar/index.html"),
    ("notice-jpx-trading-hours", ["XJPX"],
     "https://www.jpx.co.jp/english/equities/trading/domestic/01.html"),
    ("notice-euronext-hours-holidays", ["XPAR", "XMIL"],
     "https://www.euronext.com/en/trading/trading-hours-holidays"),
    ("notice-govhk-holidays-2026", ["XHKG"],
     "https://www.gov.hk/en/about/abouthk/holiday/2026.htm"),
    ("notice-govhk-holidays-2027", ["XHKG"],
     "https://www.gov.hk/en/about/abouthk/holiday/2027.htm"),
    ("notice-hkex-trading-hours", ["XHKG"],
     "https://www.hkex.com.hk/Services/Trading-hours-and-Severe-Weather-Arrangements/"
     "Trading-Hours/Securities-Market?sc_lang=en"),
    ("notice-sgx-rulebook-pn-8-2-1", ["XSES"],
     "https://rulebook.sgx.com/rulebook/practice-note-821-application-market-phases-and-algorithm"),
    ("notice-mom-sg-public-holidays", ["XSES"],
     "https://www.mom.gov.sg/employment-practices/public-holidays"),
    ("notice-asx-trading-calendar", ["XASX"],
     "https://www.asx.com.au/markets/market-resources/trading-hours-calendar/"
     "cash-market-trading-hours/trading-calendar"),
    ("notice-xinhua-state-council-2027", ["XSHG", "XSHE"],
     "https://www.news.cn/politics/20261105/f90cd6ad4df94ab4833b141e52ccfc13/c.html"),
    ("notice-sse-closed", ["XSHG"],
     "https://www.sse.com.cn/disclosure/dealinstruc/closed/"),
    ("notice-kasi-2026", ["XKRX"],
     "https://astro.kasi.re.kr/kor/life/post/calendarData?search_year=2026"),
    ("notice-kasi-2027", ["XKRX"],
     "https://astro.kasi.re.kr/kor/life/post/calendarData?search_year=2027"),
    ("notice-govza-public-holidays", ["XJSE"],
     "https://www.gov.za/about-sa/public-holidays"),
    ("notice-b3-holidays", ["XBSP"],
     "https://www.b3.com.br/en_us/solutions/platforms/puma-trading-system/"
     "for-members-and-traders/trading-calendar/holidays/"),
    ("notice-six-calendar-2026", ["XSWX"],
     "https://www.six-group.com/dam/download/the-swiss-stock-exchange/trading/"
     "trading-provisions/regulation/trading-guides/trading-calendar-2026.pdf"),
    ("notice-six-calendar-2027", ["XSWX"],
     "https://www.six-group.com/dam/download/the-swiss-stock-exchange/trading/"
     "trading-provisions/regulation/trading-guides/trading-calendar-2027.pdf"),
    ("notice-borsaitaliana-calendar", ["XMIL"],
     "https://www.borsaitaliana.it/borsaitaliana/calendario-e-orari-di-negoziazione/"
     "calendario-borsa-orari-di-negoziazione.en.htm"),
    ("notice-borsaistanbul-holidays", ["XIST"],
     "https://www.borsaistanbul.com/en/official-holidays"),
    ("notice-dfm-circular-12-2025", ["XDFM"],
     "https://assets.dfm.ae/docs/default-source/circulars/circular-12-2025-trading-and-"
     "settlementholidays-for-the-calendar-year-2026-for-securities-market-excluding-"
     "derivatives-contracts-english.pdf"),
    ("notice-dfm-circular-03-2026", ["XDFM"],
     "https://assets.dfm.ae/docs/default-source/circulars/dfm/03-2026-market-closure-final-e.pdf"),
    ("notice-dfm-circular-05-2026", ["XDFM"],
     "https://assets.dfm.ae/docs/default-source/circulars/05-2026-resumption-of-trading-english.pdf"),
    ("notice-dfm-circular-06-2026", ["XDFM"],
     "https://assets.dfm.ae/docs/default-source/circulars/"
     "06-2026-trading-holiday-due-to-eid-al-fitr-2026-english.pdf"),
    ("notice-dfm-circular-08-2026", ["XDFM"],
     "https://assets.dfm.ae/docs/default-source/circulars/"
     "08-2026-trading-holiday-due-to-eid-al-adha-2026-english.pdf"),
    ("notice-dfm-circular-09-2026", ["XDFM"],
     "https://assets.dfm.ae/docs/default-source/circulars/"
     "09_2026_trading-holiday-due-to-to-new-hijri-year-1448_final_e.pdf"),
    # the apostrophe of "prophet's" is sent percent-encoded, as %27
    ("notice-dfm-circular-11-2026", ["XDFM"],
     "https://assets.dfm.ae/docs/default-source/dubai-clear/circulars/"
     "11_08-2026_trading-holiday-due-to-prophet%27s-birthday_final_e.pdf"),
    ("notice-nzx-holidays-2025-2027", ["XNZE"],
     "https://api.nzx.com/public/announcement/463713/attachment/458063/463713-458063.pdf"),
    ("notice-employment-nz-holidays", ["XNZE"],
     "https://www.employment.govt.nz/leave-and-holidays/public-holidays/"
     "public-holidays-and-anniversary-dates"),
    ("notice-cboe-options-hours", ["XCBO"],
     "https://www.cboe.com/about/hours/us-options/"),
    ("notice-cboe-holidays-csv", ["XCBO"],
     "https://www.cboe.com/us/options/holidays/csv/"),
]

# Official notice pages that refuse or time out for GitHub's runner (dry run of
# 20 Dec 2026, run 50601902390: CME, Nasdaq and NSE time out; DFM answers 429;
# Tadawul answers 403). They are not watched daily, because a source that always
# ERRORs would fail every radar run. They stay listed so a person or a session with
# a browser can check them by hand; the bot checks are the sites' choice, not a fault.
# The SZSE month list fetched in that run but was "Network is unreachable" on all six
# tries in the next one (run 50605181608), so it is checked by hand too.
UNWATCHABLE_NOTICE_PAGES = [
    ("notice-szse-month-list", ["XSHE"],
     "http://www.szse.cn/api/report/exchange/onepersistenthour/monthList"),
    ("notice-nasdaq-holiday-schedule", ["XNAS"],
     "https://www.nasdaq.com/market-activity/stock-market-holiday-schedule"),
    ("notice-nse-circular-394-2025", ["XBOM", "XNSE"],
     "https://nsearchives.nseindia.com/content/circulars/CMPT71904.pdf"),
    ("notice-nse-holiday-master", ["XNSE"],
     "https://www.nseindia.com/api/holiday-master?type=trading"),
    ("notice-tadawul-20260902annh", ["XSAU"],
     "https://www.saudiexchange.sa/wps/wcm/connect/tadawul_en/sa-tadawul/"
     "sa-pricesandindeces/sa-news/sa-marketnews/ct-marketnews-20260902annh"),
    ("notice-tadawul-2026feb09ramadan", ["XSAU"],
     "https://www.saudiexchange.sa/wps/wcm/connect/tadawul_en/sa-tadawul/"
     "sa-pricesandindeces/sa-news/sa-marketnews/ct-marketnews-2026feb09ramadan"),
    ("notice-dfm-circulars-list", ["XDFM"],
     "https://www.dfm.ae/the-exchange/regulation/circulars"),
    ("notice-dfm-how-to-trade", ["XDFM"],
     "https://www.dfm.ae/en/investing/services/how-to-trade"),
    ("notice-nasdaq-nordic-hours", ["XHEL", "XSTO"],
     "https://www.nasdaq.com/european-market-activity/trading-hours"),
    ("notice-cme-trading-hours", ["XCBT", "XNYM"],
     "https://www.cmegroup.com/trading-hours.html"),
    ("notice-cme-thanksgiving-2026", ["XCBT", "XNYM"],
     "https://www.cmegroup.com/tools-information/holiday-calendar/files/2026/"
     "thanksgiving-holiday-settlement-times-2026.pdf"),
    ("notice-cme-christmas-2026", ["XCBT", "XNYM"],
     "https://www.cmegroup.com/tools-information/holiday-calendar/files/2026/"
     "christmas-holiday-settlement-times-2026.pdf"),
]

SPEC_PAGES = [
    ("spec-crossmint-card-permissions", "Crossmint",
     "https://docs.crossmint.com/agents/payment-methods/cards/create-card-permissions"),
    ("spec-basistheory-allowances", "Basis Theory",
     "https://developers.basistheory.com/docs/api/agentic-commerce/allowances"),
    ("spec-prava-mandate-get", "Prava",
     "https://docs.prava.space/api-reference/mandate-get.md"),
    ("spec-prava-create-session", "Prava",
     "https://docs.prava.space/api-reference/create-session.md"),
    ("spec-reap-recurring-purchases", "Reap",
     "https://docs.reap.global/agentic-payments/recurring-purchases.md"),
    ("spec-skyfire-example-pay-token", "Skyfire",
     "https://docs.skyfire.xyz/docs/example-pay-token.md"),
    ("spec-skyfire-kyapay-draft-04", "Skyfire",
     "https://www.ietf.org/archive/id/draft-skyfire-oauth-kyapay-token-04.txt"),
    ("spec-skyfire-kyapay-datatracker", "Skyfire",
     "https://datatracker.ietf.org/doc/draft-skyfire-oauth-kyapay-token/"),
    ("spec-stripe-issued-token-object", "Stripe",
     "https://docs.stripe.com/api/shared-payment/issued-token/object.md"),
    ("spec-stripe-currencies", "Stripe",
     "https://docs.stripe.com/currencies.md"),
    ("spec-nevermined-mandates", "Nevermined",
     "https://nevermined.ai/docs/products/payments/mandates.md"),
]

PAGE_SOURCES = (
    [{"id": i, "kind": "page", "monitor": "exchange-notices", "mics": m, "url": u}
     for i, m, u in NOTICE_PAGES]
    + [{"id": i, "kind": "page", "monitor": "issuer-specs", "issuer": n, "url": u}
       for i, n, u in SPEC_PAGES]
)

SOURCES = [
    {
        "id": "x402-issue-2291",
        "kind": "gh_issue",
        "monitor": "x402-issues",
        "url": GH + "x402-foundation/x402/issues/2291",
    },
    {
        "id": "x402-issue-2332",
        "kind": "gh_issue",
        "monitor": "x402-issues",
        "url": GH + "x402-foundation/x402/issues/2332",
    },
    {
        "id": "x402-issue-2357",
        "kind": "gh_issue",
        "monitor": "x402-issues",
        "url": GH + "x402-foundation/x402/issues/2357",
    },
    {
        "id": "argentum-core-commits",
        "kind": "gh_commits",
        "monitor": "x402-issues",
        "url": GH + "giskard09/argentum-core/commits?per_page=30",
    },
    {
        "id": "argentum-core-releases",
        "kind": "gh_releases",
        "monitor": "x402-issues",
        "url": GH + "giskard09/argentum-core/releases?per_page=5",
    },
    {
        "id": "mcp-pr-2133",
        "kind": "gh_pull",
        "monitor": "mcp-registry",
        "url": GH + "modelcontextprotocol/modelcontextprotocol/pulls/2133",
    },
    {
        "id": "mcp-commits",
        "kind": "gh_commits",
        "monitor": "mcp-registry",
        "url": GH + "modelcontextprotocol/modelcontextprotocol/commits?per_page=30",
    },
    {
        "id": "mcp-pulls-updated",
        "kind": "gh_pulls_list",
        "monitor": "mcp-registry",
        "url": (
            GH + "modelcontextprotocol/modelcontextprotocol/pulls"
            "?state=all&sort=updated&direction=desc&per_page=30"
        ),
    },
    {
        "id": "agt-releases",
        "kind": "gh_releases",
        "monitor": "kill-trigger",
        "url": GH + "microsoft/agent-governance-toolkit/releases?per_page=5",
    },
    {
        "id": "agt-commits",
        "kind": "gh_commits",
        "monitor": "kill-trigger",
        "url": GH + "microsoft/agent-governance-toolkit/commits?per_page=30",
    },
    {
        "id": "cf-blog",
        "kind": "rss",
        "monitor": "kill-trigger",
        "url": "https://blog.cloudflare.com/rss/",
    },
    {
        "id": "cf-changelog",
        "kind": "rss",
        "monitor": "kill-trigger",
        "url": "https://developers.cloudflare.com/changelog/rss/index.xml",
    },
    {
        "id": "ho-record",
        "kind": "ho_record",
        "monitor": "record",
        "url": "https://api.headlessoracle.com/record",
    },
] + PAGE_SOURCES
