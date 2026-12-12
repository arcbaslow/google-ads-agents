---
name: gads-conversions
description: Conversion action audit - primary-for-goal, attribution, lookback, double-count.
user-invokable: true
argument-hint: "<customer-id>"
license: MIT
metadata:
  version: "0.1.0"
---

Routes to the `gads-conversions` subagent. The agent runs:

```
python scripts/gads_conversions.py --customer <id> --health --json
```

The health summary reports inventory counts and marks campaign bidding eligibility
unverified because the query reads no campaign goal settings.

`gads_conversions.py --customer <id> --diagnostics --json` returns recent offline
import status, alerts and counts by uploading client. Empty results are unknown,
not healthy. This does not verify browser or enhanced-conversions-for-leads delivery.
