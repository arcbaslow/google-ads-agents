# Roadmap

Reviewed on 2026-09-30 against v0.6.1, baseline commit `1aa6db6`.
Implementation status updated on 2026-10-01; release notes were rechecked.
The owner explicitly authorised this maintenance and feature pass. The session
cap, session hook and requirement to review every write remain in force.
Effort estimates are engineering days, including mocked tests and documentation.
Code references below describe the baseline unless stated otherwise.

## Baseline and evidence limits

- Ruff: `ruff check scripts/ hooks/ webapp/` passed.
- Adapters: `pytest scripts/ -q` passed, 174 tests.
- Hosted service: `pytest webapp/tests/ -q` passed, 55 tests, with a Starlette
  warning about its deprecated httpx integration.
- Tests ran in a Python 3.12 virtual environment installed according to
  CONTRIBUTING.md. A test-only wrapper disabled dotenv loading, redirected
  temporary credential/session fixture paths to neutral filenames and blocked
  external socket connections. Windows loopback connections remained available
  for the ASGI test runner. No live Google Ads requests were made.
- A coverage run found no executed production lines in `gads_apply`, `gads_audit`,
  `gads_brands`, `gads_competitors`, `gads_conversions`, `gads_display`, `gads_geos`,
  `gads_gtag`, `gads_keywords`, `gads_pmax`, `gads_shopping`, `gads_uac` or
  `gads_youtube`. Passing the existing tests did not establish these adapters work.
- Queries were inspected against official v25 references and installed client
  protobuf descriptors. This verifies field names, not server-side GAQL field
  combinations, account eligibility, permissions or actual responses.

## API and product review

The latest published API release is v25.2 (2026-09-23), using the v25 service
namespace. v26 is scheduled for October, not yet published. v22 is scheduled to
sunset in October 2026; v23 in February 2027; v24/v24.1 in May 2027; v24.2 in
June 2027; and v25/v25.1/v25.2 in August 2027. Future dates are tentative.
Sources: [release notes](https://developers.google.com/google-ads/api/docs/release-notes)
and [sunset schedule](https://developers.google.com/google-ads/api/docs/sunset-dates).

The repository did not pin a client or API version: `pyproject.toml:27` and
`scripts/requirements.txt:1` allowed `google-ads>=25.0.0`, and
`scripts/gads_client.py:27` used the library default. Client 25.0.0 added API
v17.1; current client 33.0.0 includes v25.2 and removes v21/v22. Fresh and older
installations could therefore use different schemas. The reviewed environment
resolved client 33.0.0.
Source: [Python client changelog](https://raw.githubusercontent.com/googleads/google-ads-python/main/ChangeLog).

The reference review covered these adapter families. Local schema tests now
check resources and selected field paths in all static query strings. No claim
of complete server-side GAQL compatibility is made.

| Adapter family | Current reference and finding |
| --- | --- |
| Campaign reads, pacing, bidding and anomalies | [Campaign](https://developers.google.com/google-ads/api/fields/v25/campaign): existing channel filters and performance fields; TrueView and feed-label repairs in N6. |
| PMax groups and creative inventory | [AssetGroup](https://developers.google.com/google-ads/api/fields/v25/asset_group) and [AssetGroupAsset](https://developers.google.com/google-ads/api/fields/v25/asset_group_asset): inventory fields exist; no asset-group performance_label. |
| RSA and keyword quality | [AdGroupAd](https://developers.google.com/google-ads/api/fields/v25/ad_group_ad?authuser=19) and [KeywordView](https://developers.google.com/google-ads/api/fields/v25/keyword_view?authuser=19): ad_strength, RSA text assets and quality-score fields are present. |
| Placements | [DetailPlacementView](https://developers.google.com/google-ads/api/fields/v25/detail_placement_view): placement URLs and type enums are present; this is not exhaustive cross-network visibility. |
| Conversion actions and tracking IDs | [ConversionAction](https://developers.google.com/google-ads/api/fields/v25/conversion_action?authuser=0) and [Customer](https://developers.google.com/google-ads/api/fields/v25/customer): these reads do not establish consent or conversion delivery. |
| Demographics | [AgeRangeView](https://developers.google.com/google-ads/api/fields/v25/age_range_view?authuser=19) and [UserLocationView](https://developers.google.com/google-ads/api/fields/v25/user_location_view): wrong age resource fixed in N9; enum serialization fixed in N10. |
| Recommendations and history | [Recommendation](https://developers.google.com/google-ads/api/fields/v25/recommendation) and [ChangeEvent](https://developers.google.com/google-ads/api/fields/v25/change_event): field names checked; recommendation classification fixed in N10. |
| Brand and image writes | BrandSuggestion, CampaignCriterion and CampaignAsset references in N3/N6 distinguish catalogue response types, brand-list criteria and AD_IMAGE. |

Relevant changes in the past year:

- Video reporting renamed views and view rate to TrueView metrics in v22. The
  YouTube adapter still requested the old fields.
  [v22 release notes](https://developers.google.com/google-ads/api/docs/release-notes#v22)
- PMax channel reporting became available in v23. Existing `gads_pmax.py`
  reports asset-group totals only; it cannot explain a shift between channels.
  [Google announcement](https://ads-developers.googleblog.com/2026/01/introducing-channel-level-reporting-for.html)
- v25.1 added AI Max migration dates; v25.2 added asset-group URL tracking
  settings. Both now have explicit read surfaces; see REPORTING.md.
  [release notes](https://developers.google.com/google-ads/api/docs/release-notes)
- Demand Gen has its own campaign reporting and channel controls. The existing
  Display and YouTube filters do not cover Demand Gen. Click reporting has a
  `CROSS_NETWORK` caveat that a new adapter must respect.
  [reporting](https://developers.google.com/google-ads/api/docs/demand-gen/reporting),
  [channel controls](https://developers.google.com/google-ads/api/docs/demand-gen/channel-controls)
- Customer Match and offline conversion uploads acquired historical-usage
  restrictions in April and June 2026; newer integrations should evaluate Data
  Manager. This repository reads conversion actions and does not upload events.
  New Smart campaign creation ended in September; manual Search language
  targeting is also being retired. These changes matter to any future writer.
  [deprecations](https://developers.google.com/google-ads/api/docs/deprecations)
- Developer tokens were retired in favour of Cloud project access on September
  9. Existing approved projects and requests carrying tokens can continue, but
  a new project's access cannot be obtained by borrowing an old token. Current
  baseline setup required a token. Optional legacy-token onboarding is now implemented.
  [access migration](https://developers.google.com/google-ads/api/docs/api-policy/developer-token)
- Consent checks must distinguish `ad_user_data` and `ad_personalization` from
  basic tag presence. Static HTML detection in `gads_gtag.py` cannot establish
  runtime consent or conversion delivery. This is a current limitation, not a
  claim that consent mode itself was introduced this year.
  [consent concepts](https://developers.google.com/tag-platform/security/concepts/consent-mode)

## Now

All Now items below are implemented on `roadmap-work`. The descriptions explain
the baseline problem and the chosen repair. Initial bugs and API compatibility
were committed before Demand Gen; N9 and N10 were discovered in final review
and fixed afterward. Estimates are rough planning effort, not elapsed time.
See VERIFICATION.md for checks and commit records.

### N1. Enforce write review in the Python boundary

- What: centralise operation JSON preview, explicit `y/N`, API validation and
  then application for negative keywords, placements and creative writes. Reject
  conflicting CLI mode flags. EOF or unavailable input cancels.
- Why: a command flag sufficed at baseline to change a spending account; relying
  on an agent's prose is not a safety boundary.
- Evidence: `scripts/gads_apply.py:62`, `scripts/gads_creative.py:197` and the
  other creative attachment functions call mutation services directly.
- Effort: 1–2 days. Risk: medium; scripted writes now require interactive input.
  Preview and prompt use stderr so stdout remains machine-readable JSON.

### N2. Block incomplete campaign creation

- What: keep campaign context planning, but reject both API validation and
  application before constructing a client. Mark the result as a planning
  draft, not executable operation JSON.
- Why: the writer ignores the proposed bidding strategy, geos and languages;
  it creates a budget separately and can leave it behind on campaign failure.
  Its dry run cannot obtain the budget resource needed by the campaign.
- Evidence: `scripts/gads_creation.py:78` through `send_mutate`; the proposed
  fields in `propose_mutate` never reach the campaign operation. The political
  advertising declaration is hard-coded rather than supplied by the owner.
- Effort: half a day. Risk: low; a broken write path becomes explicitly
  unsupported. The bounded replacement is now implemented under Next and creates PAUSED.

### N3. Repair brand suggestions and block invalid exclusions

- What: read `BrandSuggestion.state` instead of the nonexistent
  `entity_status`. Retain `id`, `name` and `urls`. Reject the
  existing direct-brand exclusion path before client construction.
- Why: catalogue lookup dropped the returned state, and the
  proposed campaign criterion does not exist. Operators need usable lookup and
  an honest explanation of unsupported writes.
- Evidence: `scripts/gads_brands.py:45` and `scripts/gads_brands.py:65`;
  [BrandSuggestion](https://developers.google.com/google-ads/api/reference/rpc/v25/BrandSuggestion),
  [CampaignCriterion](https://developers.google.com/google-ads/api/reference/rpc/v25/CampaignCriterion),
  [brand shared sets](https://developers.google.com/google-ads/api/docs/targeting/shared-sets).
- Effort: half a day. Risk: low. Bounded create/reuse/attach is now implemented under Next;
  edits and removal remain excluded.

### N4. Repair hosted credential construction and reconnect errors

- What: construct GoogleAdsClient with in-memory credentials for account
  discovery; translate revoked-refresh-token failures to the existing
  reconnect-required response without exposing provider exception text.
- Why: a successful OAuth connection could fail at baseline to list accounts;
  revocation can produce an unhandled server error instead of actionable status.
- Evidence: `webapp/app/routes/auth_routes.py:35` uses
  `load_from_dict` with a credentials object; CLI `gads_client.build_client`
  already documents why this is invalid. `webapp/app/providers.py:34` does not wrap refresh failures, while account routes catch
  `ConnectionAuthError` only.
- Effort: one day, separate changes for discovery and refresh handling.
  Risk: medium; authentication code requires mocked constructor and route tests.

### N5. Bind hosted sign-in state to its initiating browser

- What: require a short-lived HttpOnly SameSite cookie matching OAuth state
  before consuming state or exchanging a code. Clear it after successful login.
- Why: a valid server-stored state alone does not prove the callback arrived in
  the browser that started sign-in; a different browser can accept another
  person's initiated flow.
- Evidence: `webapp/app/routes/signin_routes.py:55` and `:73`;
  callback had no browser binding. Regression tests must use separate
  cookie jars. This is confirmed by handler inspection, not a production attack.
- Effort: one day. Risk: medium; concurrent sign-in tabs may invalidate the
  earlier flow. Database-level concurrent replay protection remains Next.

### N6. Select API v25 and repair removed query fields

- What: constrain the client to the reviewed 33.x series and select v25
  explicitly. Replace Shopping `sales_country` with `feed_label`, replace invalid Search
  attachment `IMAGE` with `AD_IMAGE`, rename video
  metrics, and make PMax asset reads an inventory by type/status. Remove
  unsupported performance-label and mandatory-coverage conclusions.
- Why: existing queries contain fields absent from the current schema. A logo
  absent from an asset group does not establish a campaign lacks branding.
- Evidence: `scripts/gads_assets.py:49`, `scripts/gads_query.py:110`,
  `scripts/gads_query.py:130`, `scripts/gads_creative.py:234`;
  [asset-group asset fields](https://developers.google.com/google-ads/api/fields/v25/asset_group_asset),
  [ShoppingSetting](https://developers.google.com/google-ads/api/reference/rpc/v25/Campaign.ShoppingSetting),
  [Metrics](https://developers.google.com/google-ads/api/reference/rpc/v25/Metrics),
  [campaign asset enum](https://developers.google.com/google-ads/api/fields/v25/campaign_asset).
- Effort: one day. Risk: medium; asset inventory and Shopping output fields
  change. Local descriptor checks cannot replace a later owner-run API check.
  This is a separate compatibility commit with the complete test suite.

### N7. Align operator instructions with implemented reads

- What: correct unsupported flags and claims about asset labels, competitor
  domains, consent verification and campaign creation. State read limitations.
- Why: an agent following an overstated skill can give an account owner a false
  assurance or issue a command the parser rejects.
- Evidence: `skills/gads-assets/SKILL.md:14` puts global `--json` after subcommands;
  `skills/gads-audit/SKILL.md:44` advertises PDF although `gads_report.py` supports
  Markdown/HTML; compare the gtag, competitors, Shopping and PMax agents with
  their adapters' SELECT clauses.
- Effort: one day. Risk: low; documentation only.

### N8. Add a small Demand Gen read adapter

- What: campaign performance rows with impressions, spend and conversions over a
  requested date range, with a skill, agent and audit-driver entry. No writes or optimisation claims.
  Omit clicks until their surface-specific semantics are modelled.
- Why: accounts running Demand Gen are missing from the current channel reads.
- Evidence: existing filters in `scripts/gads_query.py:98` and `:139`;
  [official Demand Gen reporting](https://developers.google.com/google-ads/api/docs/demand-gen/reporting).
- Effort: half to one day. Risk: low; mocked read tests and schema checks only.

### N9. Correct the age-demographics resource

- What: query `age_range_view` instead of the nonexistent `age_view`; extend
  the offline schema tests to SQL literals in every adapter.
- Why: an age report (and the combined demographics audit) otherwise fails
  before returning any age buckets.
- Evidence: `scripts/gads_demographics.py:33` and the final descriptor sweep;
  [official age-range view](https://developers.google.com/google-ads/api/fields/v25/age_range_view?authuser=19).
- Effort: less than half a day. Risk: low; no output-shape or heuristic change.
  Discovered during the final broader resource check and added to this pass.

### N10. Preserve API names when serializing response enums

- What: translate Python-reserved protobuf names such as `type_` to their API
  names while retaining snake_case elsewhere.
- Why: real age/gender and recommendation responses were silently classified
  as UNKNOWN; hand-written dictionary fixtures hid the mismatch.
- Evidence: baseline `scripts/gads_client.py:55` preserves protobuf names;
  `scripts/gads_demographics.py:158` and `scripts/gads_recommendations.py:47`
  expect `type`. Reproduced locally with real v25 GoogleAdsRow messages and
  anonymous credentials, without a service call.
- Effort: half a day. Risk: medium; consumers that used the unintended `type_`
  output must use `type`. Regression tests retain micros and fractional values.
  Discovered while testing real demographic messages during final review.

## Completed follow-up work

### Preserve audit worker credentials

- Completed the provider-context portion of the multi-account audit task.
  Both worker pools in `scripts/gads_audit.py` copy the caller's context per
  task, preventing unintended fallback to local credentials.
- Regression tests in `scripts/test_gads_audit.py` reproduced the failure
  before the fix and now cover simultaneous callers, accounts and adapters.
- Effort: small. Risk: medium; providers themselves still need thread-safe
  access. This initial follow-up added no hosted endpoint or hierarchy traversal;
  CLI hierarchy traversal was added in the continuation below.

### Clear unreadable credentials on disconnect

- Completed local cleanup in `webapp/app/routes/account_routes.py`
  (`disconnect`): corrupt ciphertext, unavailable key versions and invalid
  plaintext encoding no longer leave credentials stored after disconnect.
  Remote revocation remains unconfirmed when the token cannot be read.
- Regression tests in `webapp/tests/test_api.py` reproduce all three failures
  and verify repeated disconnect does not attempt revocation without a token.
- Effort: small. Risk: low; tenant ownership checks and database failure
  handling are unchanged. Atomic OAuth state consumption is completed below.

### Reject unsupported keyword locales

- Completed `scripts/gads_keywords.py` locale validation before client
  construction. The existing four languages and four countries remain
  supported, case-insensitively; unsupported codes now raise a clear error
  instead of silently requesting US/English data for a different market.
- Evidence: `scripts/test_gads_keywords.py` reproduces the fallback and checks
  CLI rejection, normalized output, empty results and real v25 message shapes.
  Request fields were checked against the official
  [v25 request reference](https://developers.google.com/google-ads/api/reference/rpc/v25/GenerateKeywordIdeasRequest);
  language IDs match the [language table](https://developers.google.com/google-ads/api/data/codes-formats#languages).
- Effort: small. Risk: low; callers relying on undocumented fallback now fail
  explicitly. Numeric IDs and regional language codes remain unsupported.
  General constant discovery was considered and deferred: it needs a separate
  input contract and targetability checks against
  [geo target data](https://developers.google.com/google-ads/api/data/geotargets).

## Implementation continuation (2026-10-01)

The owner authorised bounded versions of the campaign writer and brand-list
lifecycle. All Now, Next and Later rows have an implemented result within
the bounded scope below. Later items use local exports, offline fixtures and
interoperability instructions where a service would change project architecture.
Rejected directions remain rejected; the original open questions remain open.

- Completed: nested findings collection and entity-aware history. Evidence:
  `gads_findings.py`, `test_gads_findings.py`; legacy message-only findings can
  show churn when text changes. No notification was sent during verification.

- Completed: atomic hosted OAuth state consumption (`app/oauth_state.py`).
  Concurrent independent SQLite sessions return a verifier to only one caller.
  Both callbacks use this boundary. PostgreSQL behavior is not live-tested;
  the statement uses [SQLAlchemy DELETE RETURNING](https://docs.sqlalchemy.org/en/20/core/dml.html#sqlalchemy.sql.expression.Delete.returning).

- Completed: redacted structured audit and write-command errors (`gads_errors.py`).
  Mocked permission, refresh, transient, unexpected and Ads errors retain no raw
  provider messages. No retries were added to writes.

- Completed: optional legacy tokens in local profiles and hosted settings, with
  Cloud-project onboarding. Tokenless client construction is tested offline;
  Cloud approval and account access remain external checks. The session cap is unchanged.

- Completed: PMax channels, placement impressions, asset metrics and branding
  reads. See REPORTING.md for sources and aggregation limits; no account writes.

- Completed: Demand Gen channel-control and Search AI Max settings reads.
  The bounded scope is current configuration and API-reported migration dates;
  impact forecasts and channel attribution remain outside these commands. Sources and limits: REPORTING.md.

- Completed: offline upload diagnostics and static consent-signal evidence.
  REPORTING.md distinguishes these from runtime consent and browser delivery.

- Completed: explicit CLI manager-tree discovery and per-root login routing,
  with nested-manager, duplicate, inaccessible-root and account-worker tests.
  Hosted audit remains unexposed, so database-backed providers are not shared
  across audit workers. Reference and limits: REPORTING.md.

- Completed: bounded atomic PAUSED Search shell creation. Legacy plans remain
  non-executable; owner assertions, supported settings and retry limits are
  documented in WRITES.md. Other campaign types remain outside this writer.

- Completed: bounded PMax brand-list creation, reuse and attachment, with no
  edits to shared content. WRITES.md records ownership, retry and scope limits.

- Completed: remaining baseline read adapters have mocked row, empty and
  failure coverage. CLI and network errors are redacted; see REPORTING.md.

- Completed: local multi-account exports, bounded GAQL export and saved-audit
  monitoring text. REPORTING.md documents truncation, failures and snapshot
  freshness limits. No reporting service or background account access was added.

- Completed: final error review also removed provider text from local auth
  diagnostics and protected the history-query CLI with the common error boundary.

- Completed: five offline agent task fixtures and executable adapter contracts.
  EVALUATION.md separates those checks from unperformed model-runtime evaluation.

## Next

Completed within the stated scope. Original effort estimates are retained.

| Item | Account benefit and evidence | Effort | Risk / remaining limit | Result |
| --- | --- | --- | --- | --- |
| Expand adapter tests and structured read errors | Prevent silent audit omissions. Follow-up tests cover provider propagation, locale behavior and the baseline adapter gaps, including permissions, missing resources and malformed transport. | 3–5 days | Medium; mocked schema and transport coverage cannot prove account eligibility. | Completed: `test_gads_read_boundaries.py`, per-adapter tests and `gads_errors.py`; [errors](REPORTING.md#read-failures). |
| Review Cloud project access and onboarding | Let newly approved projects connect without an obsolete token requirement. Baseline `gads_auth.py`, `gads_provider.py`, web settings and SETUP assumed a token. [Migration guide](https://developers.google.com/google-ads/api/docs/api-policy/developer-token). | 2–4 days | High; production project approval remains an external prerequisite. | Completed: optional legacy token in CLI/provider/hosted settings; [setup](SETUP.md). |
| Build an atomic, channel-specific campaign writer | Apply exactly the reviewed budget, bidding, targeting and declaration with temporary resource names in one validated batch. [Mutating resources](https://developers.google.com/google-ads/api/docs/mutating/overview), N2. | 5–10 days | High; Search shell only, no ads or activation; uncertain applies need account review. | Completed bounded writer: `gads_creation.py`; [contract](WRITES.md#search-campaign-shells). |
| Implement brand shared-list lifecycle | Exclude the intended brands without duplicate lists or unintended campaign scope. [Shared sets](https://developers.google.com/google-ads/api/docs/targeting/shared-sets), N3. | 2–4 days | High; no list editing/removal, Search restrictions or concurrency lock. | Completed bounded PMax create/reuse/attach: `gads_brands.py`; [contract](WRITES.md#pmax-brand-exclusions). |
| Add PMax channel, placement and asset metrics | Explain where spend moved and distinguish campaign branding from group assets. [Channel reporting announcement](https://ads-developers.googleblog.com/2026/01/introducing-channel-level-reporting-for.html), [asset fields](https://developers.google.com/google-ads/api/fields/v25/asset_group_asset). | 3–5 days | Medium; incompatible segments must not be summed. | Completed: `gads_pmax.py` channels, placements, assets, branding and tracking; [reads](REPORTING.md). |
| Add conversion diagnostics and consent evidence | Show primary goals and delivery diagnostics separately from detected HTML tags. `gads_conversions.py`, `gads_gtag.py`; [consent concepts](https://developers.google.com/tag-platform/security/concepts/consent-mode), [upload deprecations](https://developers.google.com/google-ads/api/docs/deprecations). | 3–5 days | High; no event upload, runtime consent verification or compliance guarantee. | Completed bounded reads: `gads_conversions.py`, `gads_gtag.py`; [limits](REPORTING.md). |
| Add Demand Gen channel and AI Max settings reads | Explain surface allocation and migrations; begin from the small Now campaign read. [Channel controls](https://developers.google.com/google-ads/api/docs/demand-gen/channel-controls), [release notes](https://developers.google.com/google-ads/api/docs/release-notes). | 2–4 days | Medium; configuration is not attribution or a rollout-impact forecast. | Completed: `gads_demandgen.py`, `gads_search.py`, including API migration dates; [reads](REPORTING.md). |
| Complete multi-account audit boundaries | Provider context propagation is fixed and tested above. `scripts/gads_audit.py` defaults to direct access; explicit hierarchy discovery is now available. Hosted audit is not exposed. | 2–3 days | High; hosted audit remains unexposed; database provider thread lifetimes would need separate work. | Completed CLI scope: `gads_accounts.py` traversal and `gads_audit.py` login routing/context tests. |
| Preserve nested and per-entity findings | `scripts/gads_demographics.py:180` nests findings, while `scripts/gads_report.py:76` inspects top-level findings; `scripts/gads_history.py:127` keys diffs by agent/code, collapsing distinct entities. | 1–2 days | Medium; legacy findings without entities use their message as identity. | Completed: `gads_findings.py`, report/history/notification integration and regression tests. |
| Consume hosted OAuth state atomically | Baseline state consumption was read-then-delete; concurrent callbacks need atomic database handling. `webapp/app/routes/signin_routes.py:80`, `webapp/app/routes/auth_routes.py:75`. Disconnect cleanup is completed above. | 1–2 days | High; independent SQLite concurrency tested, production PostgreSQL not exercised. | Completed: `webapp/app/oauth_state.py` and both OAuth callbacks. |
| Sanitise broader error output | Baseline `scripts/gads_audit.py:99` returned raw exception text and a traceback. Provider details may enter reports; no secret disclosure was observed. | 1–2 days | Medium; fixed error categories intentionally omit detailed provider diagnostics. | Completed: audit, read CLIs, writers and network error redaction in `gads_errors.py` and callers. |

## Later

Completed through local adapters, fixtures and a guide, without new services.

| Proposal | Evidence and value | Effort | Risk / decision | Result |
| --- | --- | --- | --- | --- |
| Optional read-only MCP interface or interoperability guide | Google's [Google Ads MCP](https://github.com/googleads/google-ads-mcp) provides query and resource-metadata tools. Schema discovery is useful for validating agent-generated GAQL. | 3–5 days | Medium; independent upstream authentication does not inherit this session gate. | Completed guide: [INTEROPERABILITY.md](INTEROPERABILITY.md). A new server remains rejected. |
| Reusable multi-account report exports | Google's [Ads API Report Fetcher](https://github.com/google/ads-api-report-fetcher) offers configurable reports and output integrations. The baseline reports were local Markdown/HTML. | 3–5 days | Medium; no warehouse connectors or reporting service. | Completed local JSON/CSV export in `gads_export.py`; failures and entities are retained. |
| Read-only query export | [cohnen/mcp-google-ads](https://github.com/cohnen/mcp-google-ads) documents general GAQL tools with table, JSON and CSV output. A reviewed query/export command could cover occasional reporting gaps. | 2–3 days | Medium; server field compatibility remains unverified, results are bounded. | Completed SELECT-only single-account JSON/CSV export with session enforcement and truncation reporting. |
| Agent evaluation fixtures | [google-ads-api-agent](https://github.com/itallstartedwithaidea/google-ads-api-agent) documents campaign creation, experiments and ad-schedule managers, beyond this toolkit's reads. Compare those workflows using mocked tasks, especially confirmation and unsupported requests. Its advertised capabilities have not been executed or safety-audited here. | 3–5 days | Low for offline evaluation; no language-model runtime was scored. | Completed [fixtures and rubric](EVALUATION.md) plus executable mocked adapter contracts. |
| Monitoring integrations | [Ads Monitor](https://github.com/google-marketing-solutions/ads-monitor) uses monitoring infrastructure for account signals. Exporting findings could help existing operations teams. | 3–5 days | Medium; snapshot freshness must be checked by the consuming monitor. | Completed local Prometheus text export of saved audit counts/failures; no scheduler, token renewal or push service. |

## Demand Gen, App, Display and Video (2026-10-12)

The owner approved all six items on 2026-10-12, and they are implemented within
the bounds below. Items are ranked by the gap between what API v25 supports and
what this repository reads or writes. API facts were checked against official
documentation and the installed v25 descriptors on 2026-10-12. Tests use real
v25 protobufs with mocked services; no live account was used. The table and
line references describe the baseline `d052b4b`, before this work.

| Type | API v25 | Reads here | Writes here |
| --- | --- | --- | --- |
| Demand Gen | Full creation and management: campaign, ad group, multi-asset, carousel, video responsive and product ads, ad-group channel controls. [Creation](https://developers.google.com/google-ads/api/docs/demand-gen/create-campaign) | Campaign totals and channel-control configuration: `scripts/gads_query.py:104`, `scripts/gads_demandgen.py:13` | None |
| App | Creation of `MULTI_CHANNEL` campaigns in three sub-types, goal-specific bidding, App ads; asset links in `ad_group_ad_asset_view`. [Creation](https://developers.google.com/google-ads/api/docs/app-campaigns/create-campaign) | Campaign totals and app settings, no status or sub-type: `scripts/gads_query.py:69` | None |
| Display | Standard Display creation with responsive display ads; Smart Display creation is blocked. Google is moving Display into Demand Gen and will later allow new Display campaigns only there; the migration tool started in June 2026, later steps are undated. [Responsive display ads](https://developers.google.com/google-ads/api/docs/responsive-display-ads/create-responsive-display-ads), [migration](https://support.google.com/google-ads/answer/17051545) | Campaign totals: `scripts/gads_query.py:88` | Image upload and campaign `AD_IMAGE` attachment without a channel check (`scripts/gads_creative.py:272`); account-level placement exclusions (`scripts/gads_apply.py:92`) |
| Video | Campaigns cannot be created or mutated. Exceptions: `VideoResponsiveAdInfo` edits, video experiments and account-level brand suitability. Videos can be uploaded to YouTube from v23. [Video](https://developers.google.com/google-ads/api/docs/video/overview), [upload](https://developers.google.com/google-ads/api/docs/assets/upload-videos) | Campaign TrueView and quartile metrics: `scripts/gads_query.py:140` | None |

At baseline the four adapters returned rows without `findings`, so audits listed
them with no findings (`scripts/gads_audit.py:51`, `scripts/gads_findings.py:14`).

Every write item keeps reviewed operation JSON and `y/N`. Google Ads
operations also keep validation before application, one
`GoogleAdsService.Mutate` with temporary resource names and partial failure
off (`scripts/gads_mutate.py:48`), PAUSED creation and no activation. The
YouTube upload in P4 is the exception described there. The owner supplies the EU political advertising
declaration in each spec. Since 2026-04-01 a single undeclared campaign makes
the API reject every campaign-management mutate in that account with
`MutateError.EU_POLITICAL_ADVERTISING_DECLARATION_REQUIRED`; writers should
report that error as its own category with the fix.
[EU declaration](https://developers.google.com/google-ads/api/docs/api-policy/eu-par)

### P1. Read depth for the four types

- What: add status, sub-type, budget and bidding fields to the four campaign
  queries; ad rows with ad type and policy summary; App and Demand Gen asset
  rows from `ad_group_ad_asset_view` with `performance_label`; channel controls
  in the audit; findings for disapproved or limited ads and for LOW App assets.
  Split App rows by sub-type, since install, engagement and pre-registration
  conversions are not comparable.
- Why: every writer below needs a read-back check, and audits currently show
  no findings for these channels.
- Evidence: the table above; `skills/gads-uac/SKILL.md:16` and
  `agents/gads-uac.md:12` document `campaigns`, while `scripts/gads_uac.py:20`
  emits `app_campaigns`. The v25 `AdGroupAdAssetView` supports App ads, Demand
  Gen and responsive search ads, not responsive display ads.
- Effort: 3–4 days. Risk: low; mocked rows cannot prove field combinations.

### P2. Demand Gen PAUSED campaign writer

- What: a strict spec beside the Search shell in `scripts/gads_creation.py`:
  an unshared daily or campaign-total budget; Maximize Clicks, Maximize
  Conversions, Target CPA or Target ROAS; one ad group with locations,
  languages and channel controls; one multi-asset or video responsive ad built
  from existing asset resource names. Request order follows the guide: budget,
  campaign, ad group, assets, ad.
- Why: Demand Gen is the largest gap, and the Video guide names it as the API
  route for YouTube campaigns. Video action campaigns were upgraded to Demand
  Gen, and Display is moving there. [Upgrade](https://support.google.com/google-ads/answer/15110871)
- Evidence: the guide requires an unshared budget and no sub-type. Video
  responsive ads require `videos`, `logo_images` and `business_name` from v24.
  `upgraded_targeting` (ad-group locations and languages) can only be set at
  creation. Demand Gen asset automation defaults to opted in for new ads
  (landing-page text from v24.2, animated images for multi-asset ads from v25),
  so the spec must state each automation setting rather than inherit defaults.
  [Release notes](https://developers.google.com/google-ads/api/docs/release-notes)
- Not included: product and carousel ads, audience or lookalike creation,
  edits after creation, activation.
- Effort: 5–8 days. Risk: high; policy review runs after application, so a
  validated request can still produce a disapproved ad.

### P3. App campaign PAUSED writer and target edits

- What: a strict spec for `APP_CAMPAIGN` and `APP_CAMPAIGN_FOR_ENGAGEMENT`:
  app ID, store, goal type and the one bidding strategy that goal requires,
  unshared budget, locations, languages, selected conversion actions where the
  goal requires them, one ad group and one App ad from existing assets.
  Engagement also takes one existing user list as the required ad-group
  audience (the Firebase all-users list qualifies) and no deep link, so ads
  open the app's main screen. A separate reviewed edit changes
  target CPA or target ROAS on an existing App campaign and rejects a goal or
  current bidding strategy that does not match.
- Why: second-largest gap. App bidding is fixed by the goal type; an edit that
  does not read the goal first can send an invalid or unintended change.
- Evidence: the creation guide maps each `bidding_strategy_goal_type` to one
  strategy, forbids shared budgets and portfolio strategies, requires the
  strategy at creation and requires selected conversion actions for
  engagement, in-app and ROAS goals.
- Not included: deep links for engagement ads, audience creation,
  pre-registration campaigns, sub-type or app changes.
  [App ad groups](https://developers.google.com/google-ads/api/docs/app-campaigns/create-ad-group),
  [engagement ads](https://support.google.com/google-ads/answer/6310747)
- Effort: 5–7 days. Risk: high; a target edit changes live delivery as soon as
  it is applied.

### P4. YouTube video upload and video assets

- What: a reviewed `YouTubeVideoUploadService` upload of a local file to the
  Google-managed channel (unlisted) or an owned brand channel, then a
  `YoutubeVideoAsset` from the processed `video_id`; also asset creation from an
  existing video ID.
- Why: the only API route for new video into Demand Gen, App and PMax ads, and
  a prerequisite for video ads in P2 and P3. The owner still supplies the file.
- Evidence: available from v23 in Python and REST; brand channels need user
  authentication, not service accounts; PUBLIC is allowed only on brand
  channels. `scripts/gads_creative.py:210` creates image assets only.
- Effort: 2–3 days. Risk: medium; an upload publishes the file on YouTube, and
  an unlisted video is viewable by anyone with the link. The upload request has
  no `validate_only`, processing is asynchronous and asset creation is a
  separate mutate, so the upload is reviewed on its own and a failed asset step
  leaves the video uploaded. The command reports the upload resource name so
  the owner can retry asset creation from the video ID or remove the upload
  with `RemoveYouTubeVideoUpload`.
  [Request](https://developers.google.com/google-ads/api/reference/rpc/v25/CreateYouTubeVideoUploadRequest)

### P5. Video ad edits and channel guards

- What: limit Video writes to reviewed `VideoResponsiveAdInfo` edits. Make
  existing writers check the campaign channel before building operations:
  `attach_to_search_campaign` accepts any campaign, and negative keywords take
  any campaign ID (`scripts/gads_apply.py:56`). Route Video creation requests
  to P2.
- Why: the API rejects Video campaign mutations, and an unchecked writer
  reports a provider error instead of the supported route.
- Evidence: the Video guide; `scripts/gads_creative.py:272`.
- Effort: 1–2 days. Risk: low.

### P6. Display edits without a Display creation writer

- What: reviewed responsive display ad asset edits, the ad-group
  `optimized_targeting_enabled` setting and campaign-level placement
  exclusions. New Display requests go to P2.
- Why: owners who need manual CPC, viewable CPM, portfolio bidding or combined
  audiences, which Demand Gen does not support, keep existing Display
  campaigns. A Display creation writer would stop being usable once new Display
  campaigns move into Demand Gen.
- Evidence: the migration page; placement exclusions are account-level only
  (`scripts/gads_apply.py:92`).
- Effort: 3–4 days. Risk: medium; an undated migration may strand this work.

Results: P1 in `gads_uac.py`, `gads_display.py`, `gads_demandgen.py`,
`gads_youtube.py` (`--report`, `audit`) and `gads_findings.ad_policy_findings`;
P2 and P3 in `gads_creation.py` (`--demand-gen-spec`, `--app-spec`,
`--app-target`); P4 and P5 in `gads_creative.py` (`upload-video`,
`create-video-asset`, `edit-ad`) with guards in `gads_creative.py` and
`gads_apply.py`; P6 in `gads_apply.py` (`optimized-targeting`,
`placements --campaign-id`) and `edit-ad`. The EU declaration error is
reported as `eu_political_declaration_required` by `gads_errors.py`.
Contracts: [WRITES.md](WRITES.md) and [REPORTING.md](REPORTING.md).

Not proposed: Video campaign creation (unsupported by the API; Google Ads
scripts are the documented route), a Display creation writer (P6), paid
creative generation (rejected below) and activation from any new writer.

## Open questions and rejected directions

- Leave session behavior unchanged. `scripts/gads_auth.py:432` (`cmd_use_profile`) writes a new
  session timestamp when selecting a profile. Does switching an existing
  profile intentionally begin a new 24-hour window? Resolve with the owner;
  do not change `enforce_session` or the session hook in this pass.
- Pacing now reports closed-day spend. Scoring remains deferred until
  historical amounts, membership and all relevant costs are covered.
  [Change events](https://developers.google.com/google-ads/api/docs/change-event)
  have a 30-day window and 10,000-row limit. Missing events cannot prove
  stability. Other adapters still need currency review (`scripts/gads_demographics.py`).
- Website regex checks cannot verify GA4 linking, tag firing, enhanced
  conversions or consent. Reject any "tracking is healthy" guarantee based
  solely on `gads_gtag.py` output.
- Reject unattended optimisation, an auto-apply flag, a session bypass, live
  account tests and scheduled credential renewal. These conflict with this
  repository's safety model, even if a comparable tool permits them.
- Reject paid creative-generation dependencies. Retain bring-your-own images;
  an API or beta elsewhere is not evidence that all users can access it.
- Reject building a full dashboard, agent framework rewrite or new hosted MCP
  service during this pass. Existing upstream tools are comparison points,
  not a reason to expand the architecture before repairing its boundaries.
- GAQL combinations, new-project access, account eligibility, token revocation
  responses and real browser OAuth deployment remain unverified against live
  services. The owner should validate them in a separate controlled review.

## Completion record

N1: `5d3ee11`; N2: `9eda92c`; N3: `aa4faa7`; N4: `ca03248` and
`3649efa`; N5: `e8e44fe`; N6: `73aa769`; N7: `b4fda27`; N8: `54eb00b`;
N9: `f65ad48`; N10: `5947a0e`.
Continuation commit hashes and per-commit checks are recorded in
[VERIFICATION.md](VERIFICATION.md#bounded-roadmap-continuation-2026-10-01).
All code changes have an Unreleased changelog entry. No live service or account
was used to validate these changes. The session cap and hook are unchanged.
