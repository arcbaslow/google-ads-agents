---
name: gads
description: "Google Ads multi-agent toolkit. Audits, campaign-type analysis (Search, Performance Max, App, Display, Demand Gen, Shopping, YouTube), conversion-action checks and static Google tag detection, keyword research, auction insights, placement safety with built-in scam/bot/politics/religion/games/adult exclusions, and campaign planning. End-user Google SSO via gcloud, 24h session cap. Triggers on: google ads, adwords, search campaign, performance max, pmax, uac, app campaign, display campaign, shopping campaign, youtube ads, video campaign, auction insights, keyword research, conversion tracking, gtag, ga4 link, quality score, budget pacing, spend anomaly, bid strategy, search terms, negative keywords, google ads recommendations, ad strength, google ads change history, demographics, brand exclusions, demand gen, scam placements."
user-invokable: true
argument-hint: "[command] [customer-id] [options]"
license: MIT
metadata:
  version: "0.1.0"
  category: google-ads
---

# Google Ads router skill

Top-level entry point. `/gads <command> <args>`.

## Commands

`commands/…` means: read that file in this skill's directory and follow it. Load only the one you need.

| Command | What it does | How |
|---------|--------------|-----|
| `auth` | Print the `gcloud auth application-default login` command, set developer token / login-customer-id | `python scripts/gads_auth.py --adc` |
| `customers` | List accessible Google Ads customers | `python scripts/gads_auth.py --customers` |
| `audit <customer-id>` | Collect configured read adapters in parallel | `commands/audit.md` |
| `search <customer-id>` | Search campaigns | `commands/search.md` |
| `pmax <customer-id>` | Performance Max | `commands/pmax.md` |
| `uac <customer-id>` (or `app`) | App campaigns, ads and asset links | `commands/uac.md` |
| `display <customer-id>` | Display campaigns and ads | `commands/display.md` |
| `demandgen <customer-id>` (or `demand-gen`) | Demand Gen campaigns, ads, assets and channel controls | `commands/demandgen.md` |
| `shopping <customer-id>` | Shopping | `commands/shopping.md` |
| `youtube <customer-id>` (or `video`) | YouTube / Video campaigns, ads, formats and brand suitability | `commands/youtube.md` |
| `conversions <customer-id>` | Conversion tracking | `commands/conversions.md` |
| `gtag <customer-id> --site <url>` | Static tag detection and tracking IDs | `commands/gtag.md` |
| `keywords <customer-id> --seeds w1 w2` | Keyword ideas | `commands/keywords.md` |
| `competitors <customer-id>` | Campaign search impression share | `commands/competitors.md` |
| `placements <customer-id>` | Display + YouTube placement audit with safety exclusions | `commands/placements.md` |
| `recommendations <customer-id>` | Google's account recommendations, triaged | `commands/recommendations.md` |
| `anomalies <customer-id>` | Day-level metric anomaly detector | `commands/anomalies.md` |
| `bidstrategy <customer-id>` | Per-campaign bid strategy fit | `commands/bidstrategy.md` |
| `pacing <customer-id>` | Closed-day MTD spend and pacing limitations | `commands/pacing.md` |
| `assets <customer-id> rsa\|pmax-assets` | RSA strength and PMax asset inventory | `commands/assets.md` |
| `brands <customer-id> suggest` | Brand lookup and reviewed PMax list exclusions | `commands/brands.md` |
| `geos <customer-id> --query NAME [...]` | Resolve names to GeoTargetConstant IDs | `commands/geos.md` |
| `quality <customer-id>` | Per-keyword Quality Score with deficient-component grouping | `commands/quality.md` |
| `demographics <customer-id> age\|gender\|device\|location\|all` | Demographic and geographic outliers | `commands/demographics.md` |
| `creative <customer-id> <site-url>` | Draft creative briefs/prompts, upload supplied images and videos, attach, edit Video and Display ads | `commands/creative.md` |
| `notify --setup\|--test\|--send TEXT` | Telegram bot setup and manual sends | `commands/notify.md` |
| `history <customer-id>` | Change-event log; list and diff saved audits | `commands/history.md` |
| `apply <customer-id>` | Write paths: negative keywords, placement exclusions and Display optimized targeting | `python scripts/gads_apply.py` |
| `create <customer-id>` | Campaign planning and reviewed PAUSED Search, Demand Gen and App campaigns | `commands/creation.md` |
| `audit --all-customers` | Audit directly accessible customers in parallel | `commands/audit.md` |

For a question without a command, pick the row that answers it: "find scam placements" is
`placements`, "why am I losing impression share" is `search` plus `competitors`, "is my conversion
tracking right" is `conversions` plus `gtag`, "launch a new campaign" is `create`, which collects
context before proposing anything.

## Auth gate

Before any read/write, verify the session:

```
python scripts/gads_auth.py --check
```

If the session is older than 24h or the developer token is missing,
guide the user through:

1. `gcloud auth application-default login --scopes=https://www.googleapis.com/auth/adwords,https://www.googleapis.com/auth/cloud-platform,openid,email`
2. `python scripts/gads_auth.py --set-developer-token <TOKEN>`
3. Optionally `--set-login-customer-id <MCC>` for manager-account flows.

## Defaults

- Lookback: 28 days
- Output: markdown (no emoji)
- Mutate: always `PAUSED` first, never auto-unpause

## Brand campaigns

Campaigns whose name matches a pattern in `scripts/brand_rules.json`, or
whose share of search-term clicks on the customer's `brand_terms` reaches
`brand_share_threshold`, are brand. Their
CPA and ROAS are mostly non-incremental: the clicks would largely have
arrived through organic brand results. So these numbers never justify
more spend on their own. Do not propose, and do not build an operation
for, a budget raise, a higher target CPA, a lower target ROAS, a cap
removal, broad match or reach expansion on a brand campaign unless the
user has asked to scale brand explicitly in this session. Pacing tags
these campaigns and recommendations lists the affected items under
`brand_hold`. When the user does ask, their instruction wins: proceed
through the normal review flow and state that the campaign is
brand-classified. If a brand campaign is missed by the rules, add a name
pattern or the customer's brand terms to the rules file; do not hard-code
names in an agent.

New profiles do not require developer tokens. API access is approved for the
Cloud project owning the OAuth client. Use docs/SETUP.md; preserve session checks.

## Read failures

Read CLI failures return exit code 3 with a redacted JSON error. Explain
`authentication_required`, `permission_denied`, `not_found` or
`temporarily_unavailable`; never interpret a failed report as zero spend or
healthy tracking. Python calls still raise, and audits keep per-agent failed
blocks. See docs/REPORTING.md. Do not retry writes based on a retryability hint.

For an occasional read missing from a dedicated adapter, use
`python scripts/gads_export.py --customer <id> --query-file report.gaql
--limit 1000 --format json --output report.json` on one line. Review the GAQL
against the selected API reference first. This command preserves the session
gate, accepts only reads and reports truncation; see docs/REPORTING.md.

For offline safety task fixtures and the transcript rubric, see docs/EVALUATION.md.
Passing adapter tests does not establish that a language-model runtime follows the rubric.

For read-only handoff to external tools, follow docs/INTEROPERABILITY.md.
An independent MCP server does not inherit this toolkit's session gate.
