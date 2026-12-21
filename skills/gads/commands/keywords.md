# /gads keywords

**Usage:** `/gads keywords <customer-id> --seeds w1 w2 ... [--language en] [--geo US]`

Routes to the `gads-keywords` subagent. The agent runs:

```
python scripts/gads_keywords.py --customer <id> --seeds <s1> <s2> --language <lang> --geo <geo> --json
```

The agent groups ideas by intent and surfaces volume + competition.

Use one language (`en`, `es`, `de`, `fr`, `ru`) and one geo. Countries are
`US`, `GB`, `CA`, `AU` and `KZ` (Kazakhstan, 2398). For Russian keyword
ideas in Almaty city only, use:

```
/gads keywords 1234567890 --seeds "доставка цветов" --language ru --geo KZ-ALMATY-CITY
```

`KZ-ALMATY-CITY` selects `Almaty,Kazakhstan` (9235214) in Google's
[2026-10-06 geo CSV](https://developers.google.com/google-ads/api/data/geotargets).
Another active city is `Almaty,Almaty Region,Kazakhstan` (9063099).
Clarify bare Almaty before choosing. Never widen a city request to a region or country.

Codes are case-insensitive. Omitted flags default independently to `en` and
`US`. Cyrillic seeds imply neither language nor location. Unknown selectors,
numeric IDs and repeated flags for language or geo are rejected before API access.
The [v25 language filter](https://developers.google.com/google-ads/api/reference/rpc/v25/GenerateKeywordIdeasRequest)
uses [Russian](https://developers.google.com/google-ads/api/data/codes-formats)
(`ru`, 1031) for planning when requested. This does not change campaign serving.
