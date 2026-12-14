# /gads demographics

**Usage:** `/gads demographics <customer-id> age|gender|device|location|all [--days 28]`

Routes to the `gads-demographics` subagent. Runs:

```
python scripts/gads_demographics.py --customer <id> --days <N> --json age|gender|device|location|all
```

The age breakdown reads `age_range_view` and preserves the returned age-range
buckets. It reports observed performance, not a complete audience inventory.

Read results expose API field names such as `type`, not Python
protobuf attribute names such as `type_`. Preserve the returned enum labels.
