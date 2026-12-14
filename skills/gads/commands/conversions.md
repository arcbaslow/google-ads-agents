# /gads conversions

**Usage:** `/gads conversions <customer-id>`

Routes to the `gads-conversions` subagent. The agent runs:

```
python scripts/gads_conversions.py --customer <id> --health --json
```

The health summary reports inventory counts and marks campaign bidding eligibility
unverified because the query reads no campaign goal settings.

`gads_conversions.py --customer <id> --diagnostics --json` returns recent offline
import status, alerts and counts by uploading client. Empty results are unknown,
not healthy. This does not verify browser or enhanced-conversions-for-leads delivery.
