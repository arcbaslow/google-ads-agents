# /gads pacing

**Usage:** `/gads pacing <customer-id>`

Routes to the `gads-pacing` subagent. Runs:

```
python scripts/gads_pacing.py --customer <id> --json
```

Campaign rows carry `brand`, `brand_share` and `brand_reason` (name pattern
or brand share of search-term clicks, per `scripts/brand_rules.json`).
Brand underpacing is reported as `brand_underpacing` and is not a scale
candidate unless the user asks for it explicitly.
