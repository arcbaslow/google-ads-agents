# Changelog

## [Unreleased]

- Report pacing as unscored with account-local closed-day costs and brand tags. CLI and MCP consumers should allow null comparisons and projections. The audit adds a customer metadata read.

- Breaking for plugin users: the plugin ships one skill, `gads`. The separate `gads-*` skills are now files under `skills/gads/commands/`, so direct commands such as `/gads-audit` are gone; use `/gads audit`.

- Shorten the MCP tool descriptions: the confirm flow is explained in the dry-run response, not repeated in every write tool.

- Report changes from a flat campaign baseline and internal ranges of missing dates as bounded, unscored diagnostics in the anomaly CLI and MCP tool. The baseline uses the preceding returned campaign rows.

- Add the gated MCP `upload_video` write tool: uploads one host video handle (MP4 or QuickTime) to the Google-managed YouTube channel as UNLISTED. The dry run re-hashes the file and reads the customer but cannot validate with the API; the token binds the file SHA-256, so a changed file returns `conflict`. The confirmed call opens one upload session with a 300-second deadline, discards the handle and returns a processing-state query; any failure of the upload call reports an unknown outcome with a query that lists uploads. A video handle in `plan_changes` now returns `invalid_argument` pointing to `upload_video` instead of a metadata mismatch.
- Add the `shared_blocklists` read tool and gated `manage_shared_blocklist` and `manage_campaign_blocklists` write tools. List-edit previews show member and reference counts, up to 200 ENABLED campaign links with a truncation flag, and account-level scope; attach/detach previews show list type and member count. Account-level item edits state that they affect the whole account; removing an account-level list is refused before mutation. Scope changes invalidate confirmation, and read results report incomplete criteria or campaigns in both detail flags and top-level `complete`.
- Log confirmed MCP writes as `ads write <tool> <resource> outcome=...` instead of `gads write`, so a host that reads write lines by set name files them under the same `ads` prefix as its other Google Ads writes.
- Add atomic MCP `plan_changes` / `apply_changes` for uploaded assets, paused campaigns and reviewed edits, with upload SHA-256 binding, profile-aware gates (host gates now receive the profile; `register_writes` raises `TypeError` for a gate that cannot take it), brand budget approval including campaigns that share the budget, and policy details in errors. Error `op_index` is the input operation index for `plan_changes` and the API operation position for the other write tools.
- Add a strict Display CLI creator and shared Demand Gen, Display and App builders. Expose three atomic MCP campaign creation tools through the existing confirm-token flow, with reference checks, same-name campaign conflicts and created resource names.
- Add MCP label management, label associations (campaigns, ad groups and ad group criteria; customer-level labels are not included) and unlinked asset creation through the existing single-use, 10-minute confirm-token flow with state re-read and conflict checks. Add the historical-metrics status-filter hint to `run_gaql`.
- Add `gads_upload_video.py`: reviewed local video upload with UNLISTED privacy, or PUBLIC on a brand channel, a 30-minute deadline, one upload session (the SDK may resend chunks within it) and unknown-outcome reporting. Returns the upload ID and a processing-state query without creating an asset. The module is listed in the package.
- Bind the API version into google-ads 33.0.0's YouTube resumable upload transport for both `gads_upload_video.py` and `gads_creative.py --upload-video`; the SDK calls its status check without the required version, so every upload response raised TypeError.

- Give the CLI writers a 60-second deadline on validate and apply requests. An apply request that times out, finds the service unavailable or gets an internal error from Google Ads now ends with `outcome_unknown` and a hint to read the account before retrying, instead of the retryable `temporarily_unavailable`.

## [0.7.0] - 2026-11-12

- Send `validate_only` and `partial_failure` inside the request message in the CLI writers, as google-ads 33 requires; the service methods reject them as keyword arguments.

- Add four bounded MCP read tools (`keywords`, `ads`, `search_terms`, `asset_group_assets`) and six gated MCP write tools through `register_writes(server, gate, prefix, provider_factory)`: keyword and ad status, campaign start and end dates, conversion action primary or secondary, campaign placement exclusions, and Performance Max asset group links. A dry run validates with `validate_only` and returns a single-use confirm token; the confirmed call sends once after the host gate. Failures return only Google Ads error codes and field paths.

- Tag brand campaigns in pacing and recommendations, by campaign-name pattern or by brand share of search-term clicks against per-customer `brand_terms` (`scripts/brand_rules.json`, threshold 0.7). Brand underpacing gets its own finding and spend-expanding recommendations on brand campaigns are listed under `brand_hold`; agents do not propose scaling brand unless the user asks explicitly. The audit now sends 20 search requests, plus one cached search-terms request when brand terms are configured.

- Refuse write approval from piped stdin; the y/N prompt needs an interactive terminal.

- Add `--report` campaigns, ads and assets or formats and brand-safety reads to the App, Display, Demand Gen and YouTube adapters, with audit findings for disapproved or limited ads and LOW App asset links. Campaign rows now include status, sub-type, bidding type and budget; App rows are grouped by sub-type.

- Add reviewed atomic PAUSED Demand Gen (daily or campaign-total budget) and App install or engagement campaign writers with one ad group and one ad from existing assets, explicit asset-automation choices, a user-list audience for engagement, and a goal- and strategy-checked App CPA or ROAS target edit.

- Add reviewed YouTube video upload with asset creation, YouTube video asset creation, Video responsive and responsive Display ad edits, Display optimized targeting and campaign-level Display placement exclusions. Search image attachment and negative keywords now check the campaign channel.

- Report the EU political advertising declaration block as its own error category.

- Add a read-only MCP tool set (`gads_mcp.py`, `gads-mcp` console script, optional `mcp` extra) with six bounded tools: accounts, GAQL, field metadata, audit summary, anomalies and pacing, and change history. Hosts can register it under a prefix and inject per-profile credential providers. Failures return stable error categories without provider text.

- Document read-only interoperability, completed bounded roadmap scope and continuation verification results.

- Redact local authentication backend diagnostics and history-query CLI failures while retaining reconnect commands.

- Expose API-reported AI Max migration dates and PMax asset-group URL tracking settings without inferring rollout dates or measurement health.

- Add offline agent safety task fixtures with executable mocked adapter contracts and a transcript evaluation rubric.

- Add session-gated bounded GAQL exports and local multi-account audit exports in JSON, spreadsheet-safe CSV and Prometheus text.

- Return redacted JSON failures from read commands and remove provider exception bodies from site scans, creative fetches and Telegram errors. Add mocked coverage for the remaining baseline read adapters.

- Add reviewed atomic PMax brand-list creation and exact-content reuse, with duplicate, scope and content-drift checks.

- Add a strict PAUSED Search shell writer with explicit owner declarations and atomic budget, campaign and location creation after review and validation.

- Add explicit manager-tree audit discovery with deduplication, partial-failure reporting and per-account manager login routing.

- Add offline conversion-upload diagnostics and explicitly limited static consent-signal evidence.

- Add read-only Demand Gen channel controls and Search AI Max settings commands.

- Add separate PMax channel, placement-impression, asset-metric and campaign-branding reads.

- Allow local and hosted Cloud-project authentication without legacy developer tokens and update onboarding instructions.

- Redact audit and write-command provider failures into stable error categories with retryability hints; omit raw tracebacks from audits.

- Consume hosted OAuth state atomically before code exchange, preventing concurrent callback replay.

- Include nested findings in reports, history and notification formatting; distinguish campaign and demographic entities in history comparisons.

- Reject unsupported keyword research locales before API access, accept case-insensitive supported codes and report the actual requested market.

- Clear hosted credentials on disconnect even when the stored token cannot be decrypted; report remote revocation as unconfirmed.

- Preserve bound credential providers across audit account and adapter workers instead of falling back to local credentials.

- Add a sourced maintenance roadmap, deferred proposals and a baseline-to-final verification record.

- Preserve API field names such as type when serializing Python protobuf responses, so demographic buckets and recommendation types no longer fall back to UNKNOWN.

- Fix the age-demographics query to use age_range_view and check embedded query resources against v25.

- Add read-only Demand Gen campaign totals to the CLI, audit driver and agent routing, with explicit reporting limitations.

- Correct command examples and agent claims about report formats, measurement checks, campaign reads and unsupported write paths.

- Select Google Ads API v25 explicitly and require google-ads 33.x (v25.2 support). Replace removed video and Shopping fields, use AD_IMAGE for Search attachment, and report PMax asset inventory by type/status without unsupported performance-label or coverage findings.

- Bind hosted sign-in callbacks to the initiating browser with a short-lived HttpOnly state cookie.

- Return reconnect-required status for permanent hosted OAuth refresh failures without exposing provider diagnostics.

- Fix hosted account discovery by passing refreshed in-memory credentials to the Google Ads client constructor.

- Report the actual brand catalogue state and block the invalid direct-brand exclusion writer.

- Block incomplete campaign creation before any API access; keep a clearly labelled planning draft.

- Require operation JSON review and explicit y/N confirmation inside negative-keyword, placement and creative write adapters. Apply now validates first; conflicting mode flags are rejected.

- Report the package version in the MCP server handshake instead of the mcp SDK version.
- Read `brand_rules.json` as UTF-8, so Cyrillic brand patterns match on Windows.
- `update_asset_group_assets` returns `conflict` when a link's status changed between the dry run and the confirmed call.

## [0.6.1] - 2026-09-08

### Added

- Distinct SVG banner and project icon, linked CI/release badges, and a screenshot of real output generated from synthetic fixtures.
- Reproducible offline examples, release notes, maintainer release instructions and a verification record.

### Changed

- Reorganized README around installation, first run, example output, supported capabilities and the actual CI checks.
- Corrected installation and capability claims, with explicit distinctions between agent workflows, direct CLI operations and optional integrations.

## 0.6.0 - 2026-08-14

- Version metadata corrected. `pyproject.toml` and
  `.claude-plugin/plugin.json` both still read `0.1.0` - they were never
  bumped across the 0.2.0 through 0.6.0 releases, so anything reading
  the package or plugin version got the wrong answer. Both now track
  the changelog.
- CI on Python 3.10 / 3.11 / 3.12 / 3.13 running ruff plus both test
  suites (`scripts/` and `webapp/tests/`).
- Added `CONTRIBUTING.md`, `SECURITY.md`, issue and pull-request
  templates, and Dependabot config covering the root and `webapp/`
  requirement sets.
- `pyproject.toml` gained project URLs, trove classifiers, keywords,
  and a `testpaths` covering both suites. The ruff lint selection is
  pinned explicitly rather than inherited from ruff's implicit default,
  which changes between releases and would otherwise turn a ruff
  upgrade into a red CI run.
- README: badges, a `uv` install path, and a corrected project
  structure. The test section no longer carries a hardcoded test count
  and now names both suites.


- Pluggable auth backends: `scripts/gads_authflow.py` defines an
  `AuthBackend` protocol with two implementations. `GcloudAdcBackend`
  (default) wraps `google.auth.default()`; `OAuthClientBackend` builds
  credentials from a stored refresh token and refreshes them without any
  gcloud dependency. `gads_auth.get_credentials()` dispatches on the
  profile's `auth_method` and still enforces the 24h session cap for
  both paths.
- Bring-your-own OAuth client for restricted Google Workspaces. A new
  `--oauth-login` runs an `InstalledAppFlow` loopback browser flow
  (`--no-browser` for headless) using a Desktop OAuth client you create
  in your own org; it stores the refresh token on the target profile.
  `--set-oauth` is a manual fallback for pasting a pre-obtained refresh
  token. Internal Workspace OAuth apps skip Google verification for the
  restricted `adwords` scope, sidestepping org third-party-app blocks.
- Token-store seam: `scripts/gads_tokenstore.py` isolates OAuth material
  behind a `TokenStore` interface (`LocalFileTokenStore` keeps it in the
  existing 0600 credentials file). A future web app can drop in a
  `DbTokenStore` keyed by user id without touching the backends or
  `gads_client`.
- Profiles gain `auth_method` (`gcloud_adc` default or `oauth_client`).
  Migrated and existing profiles default to `gcloud_adc`, so current
  setups are unaffected.
- New dependency: `google-auth-oauthlib`.
- Tests grew from 132 to 154.

## 0.5.0

- Image-asset wizard: `scripts/gads_creative.py` plus the
  `gads-creative` agent and skill. Four subcommands:
  1. `brief` - fetch the advertiser's site, parse title / meta /
     headings / og:image / hex colors into a structured creative
     brief.
  2. `prompts` - emit prompt-template scaffolding for every PMax
     image format (MARKETING_IMAGE 1.91:1, SQUARE 1:1, PORTRAIT 4:5,
     LOGO 1:1, LANDSCAPE_LOGO 4:1) with brief snippets and a default
     negative prompt. The agent fills in copy.
  3. `upload` - push a PNG to Google Ads as an `ImageAsset`. Behind
     `--validate-only` / `--apply`.
  4. `attach` - link an uploaded asset to a PMax asset group (any of
     5 image field types) or a Search campaign (image extension).
- No bundled image generator. Google Ads' free PMax generator is
  UI-only (not on the API); we don't ship a paid provider as the
  default. The agent hands the user the prompts; the user generates
  with whatever they choose (Ads UI, Midjourney, Imagen on Vertex, a
  stock library, a designer) and comes back with PNGs.
- Tests grew from 123 to 132.

## 0.4.0

- Quality Score audit: `scripts/gads_quality.py` plus the
  `gads-quality` agent and skill. Per-keyword QS with its three
  components (expected CTR, ad relevance, landing page), weakest-
  component ranking (canonical-order tiebreak, not alphabetical),
  severity by QS, and a `weakest_component_counts` aggregate that
  tells you which lever to pull first.
- Demographic and location breakdowns: `scripts/gads_demographics.py`
  plus the `gads-demographics` agent and skill. Sub-commands `age`,
  `gender`, `device`, `location`, `all`. Outlier rule: bucket CPA
  ≥ 2x campaign mean AND ≥ 5% of spend → flagged; ≥ 3x → high
  severity. Zero-conversion buckets and tiny-share buckets are
  ignored.
- Telegram notifications: `scripts/gads_notify.py` and a new
  PostToolUse hook at `hooks/notify_telegram.py`. The hook fires only
  on audit JSON with critical findings, walks `--all-customers`
  results, and is a no-op until the user runs `--setup`. Dependency-
  free (stdlib urllib only).
- Audit fan-out now includes `gads-quality` and `gads-demographics`.
- Tests grew from 95 to 123.

## 0.3.0

- Pretty-print fallback: `gads_utils.emit()` now renders a compact
  human-readable summary when `--json` isn't passed. Includes a small
  ASCII table renderer for list-valued payloads (search terms,
  anomalies, change events, keyword ideas, etc.).
- Brand exclusions for Performance Max: `scripts/gads_brands.py` plus
  the `gads-brands` agent and skill. `suggest` searches Google's brand
  catalogue; `exclude` attaches negative brand criteria to specified
  PMax campaigns behind `--validate-only` / `--apply`.
- Geo lookup helper: `scripts/gads_geos.py`. Resolves location names
  to GeoTargetConstant IDs via GeoTargetConstantService.
- Bid strategy fit recommender: `scripts/gads_bidstrategy.py` plus
  the `gads-bidstrategy` agent and skill. Applies the standard
  volume-vs-strategy rules and flags Smart Bidding running below the
  learning floor.
- Budget pacing analyzer: `scripts/gads_pacing.py` plus the
  `gads-pacing` agent and skill. MTD spend vs daily budget,
  month-end projection, over/under-pacing flags with severity tied
  to deviation magnitude.
- Multi-account audit: `gads_audit.py --all-customers` fans out
  across every accessible customer in parallel (capped by
  `--account-workers`, default 3).
- Ad-strength + PMax asset audit: `scripts/gads_assets.py` plus the
  `gads-assets` agent and skill. RSA strength flags and PMax
  asset-coverage gap / LOW-label findings.
- Tests grew from 68 to 95.

## 0.2.0

- Audit driver runs every agent in parallel (`concurrent.futures`,
  six workers by default). Adds `--save-history` to persist the merged
  audit under `~/.claude/gads-audit-history/<customer>/`.
- Recommendations API integration: `scripts/gads_recommendations.py`,
  the `gads-recommendations` agent and skill. Pulls Google's own
  account recommendations, groups by type, and surfaces base→potential
  impact.
- Change-event log + audit history: `scripts/gads_history.py` with
  `--changes`, `--list`, and `--diff`. The diff classifies findings as
  resolved, new, or unchanged across runs.
- Day-level anomaly detector: `scripts/gads_anomalies.py`. Trailing
  14-day baseline, z-score threshold (default 2.0), flags spend /
  conv / clicks / impressions swings per campaign per day.
- Write paths in `scripts/gads_apply.py`: negative keywords on a
  campaign and account-wide placement exclusions. Both behind
  `--validate-only` and `--apply`.
- Search-term mining: `gads_search.py --negative-candidates` filters
  raw search-term rows into a costed candidate list with severity-
  scaled findings.
- Tests grew from 53 to 68.

## 0.1.0

Initial release.

- gcloud Application Default Credentials as the auth path. No service
  account, no per-user OAuth client. Hard 24-hour local session cap on
  top of token expiry.
- Per-MCC profiles. Each profile owns its own developer token and
  optional `login-customer-id`. Switch with `--use-profile`. The old
  single-token credentials file auto-migrates to a `default` profile.
- Twelve specialist subagents: gads-search, gads-pmax, gads-uac,
  gads-display, gads-shopping, gads-youtube, gads-conversions,
  gads-gtag, gads-keywords, gads-competitors, gads-placements,
  gads-creation.
- Audit orchestrator (`scripts/gads_audit.py`) fans out every read-path
  domain and merges results. Markdown and HTML renderers in
  `scripts/gads_report.py`.
- Placement safety scanner with bundled rules for scams, bots,
  politics, religion, games, gambling, adult, and made-for-ads sites.
  Exclusions are always shown before writing.
- Campaign-creation wizard with required context gates (business,
  website, goal, analytics-installed, conversions-correct, budget,
  bidding, geos, languages, channel). Supports `--validate-only` dry
  run and `--apply`. New campaigns are created `PAUSED`.
- PreToolUse hook (`hooks/session_gate.py`) that blocks `gads_*`
  invocations when the 24h session is expired.
- pytest suite covering auth profile logic, utilities, GAQL builders,
  placement classification, creation validation, report rendering, and
  the session hook.
