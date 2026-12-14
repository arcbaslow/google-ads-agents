# /gads geos

**Usage:** `/gads geos <customer-id> --query NAME [NAME ...] [--country US] [--locale en]`

Runs:

```
python scripts/gads_geos.py --customer <id> --query "California" "New York City" --json
```

Useful when building the creation wizard context - users say "US" or
"California," the wizard needs IDs like `2840` or `21137`.

Treat redacted failures as unavailable evidence, not an empty or healthy result.
See docs/REPORTING.md for error categories. Never retry a write automatically.
