"""Keyword research via KeywordPlanIdeaService."""

from __future__ import annotations

import argparse
import sys

import gads_client
import gads_errors
import gads_utils

LANGUAGE_IDS = {"en": "1000", "es": "1003", "de": "1001", "fr": "1002", "ru": "1031"}
# Google geotargets 2026-10-06: Almaty,Kazakhstan (not Almaty,Almaty Region,Kazakhstan).
GEO_IDS = {
    "US": "2840", "GB": "2826", "CA": "2124", "AU": "2036",
    "KZ": "2398", "KZ-ALMATY-CITY": "9235214",
}


def keyword_ideas(customer_id: str, seeds: list[str], language: str = "en", geo: str = "US") -> dict:
    language = language.strip().lower()
    geo = geo.strip().upper()
    if language not in LANGUAGE_IDS:
        raise ValueError(f"Unsupported language {language!r}; choose {', '.join(LANGUAGE_IDS)}")
    if geo not in GEO_IDS:
        raise ValueError(f"Unsupported geo {geo!r}; choose {', '.join(GEO_IDS)}")

    client = gads_client.build_client()
    svc = client.get_service("KeywordPlanIdeaService")
    constants = client.get_service("GoogleAdsService")

    req = client.get_type("GenerateKeywordIdeasRequest")
    req.customer_id = customer_id
    req.language = constants.language_constant_path(LANGUAGE_IDS[language])
    req.geo_target_constants.append(constants.geo_target_constant_path(GEO_IDS[geo]))
    req.keyword_seed.keywords.extend(seeds)
    req.include_adult_keywords = False

    response = svc.generate_keyword_ideas(request=req)
    ideas = []
    for idea in response:
        ideas.append({
            "text": idea.text,
            "avg_monthly_searches": idea.keyword_idea_metrics.avg_monthly_searches,
            "competition": idea.keyword_idea_metrics.competition.name,
            "low_top_of_page_bid": gads_utils.micros_to_currency(
                idea.keyword_idea_metrics.low_top_of_page_bid_micros
            ),
            "high_top_of_page_bid": gads_utils.micros_to_currency(
                idea.keyword_idea_metrics.high_top_of_page_bid_micros
            ),
        })
    ideas.sort(key=lambda x: x["avg_monthly_searches"] or 0, reverse=True)
    return {"seeds": seeds, "language": language, "geo": geo, "ideas": ideas}


@gads_errors.cli
def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--customer", required=True)
    p.add_argument("--seeds", nargs="+", required=True)
    p.add_argument("--language", action="append", type=lambda v: v.strip().lower(),
                   choices=LANGUAGE_IDS)
    p.add_argument("--geo", action="append", type=lambda v: v.strip().upper(), choices=GEO_IDS)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    if len(args.language or []) > 1 or len(args.geo or []) > 1:
        p.error("specify at most one --language and one --geo")
    language = args.language[0] if args.language else "en"
    geo = args.geo[0] if args.geo else "US"
    cid = gads_utils.normalize_customer_id(args.customer)
    gads_utils.emit(keyword_ideas(cid, args.seeds, language, geo), args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
