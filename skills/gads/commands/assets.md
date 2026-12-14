# /gads assets

**Usage:** `/gads assets <customer-id> rsa|pmax-assets [--days 28]`

Routes to the `gads-assets` subagent. Runs:

```
python scripts/gads_assets.py --customer <id> --days <N> --json rsa
python scripts/gads_assets.py --customer <id> --json pmax-assets
```

PMax returns counts by field type and link status, plus explicit limitations.
It does not score assets, infer serving, or assess required creative coverage.
