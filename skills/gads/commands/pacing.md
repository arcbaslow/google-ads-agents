# /gads pacing

**Usage:** `/gads pacing <customer-id>`

Routes to the `gads-pacing` subagent. Runs:

```
python scripts/gads_pacing.py --customer <id> --json
```

Campaign rows carry `brand`, `brand_share` and `brand_reason` (name pattern
or brand share of search-term clicks, per `scripts/brand_rules.json`).
Report closed-day MTD spend with account currency and time zone. Explain
why pacing is unscored. Never use a conditional illustration as a target,
a bill or grounds for changing bids or budgets. Keep the brand hold.
