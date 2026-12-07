"""Prototype: rank local businesses by unanswered negative Google reviews.

Input rows are expected from a business/review dataset export. This module does
not scrape Google Maps; it analyzes rows supplied by a scraper or CSV.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


def first(row, names, default=""):
    for name in names:
        value = row.get(name)
        if value not in (None, ""):
            return value
    return default


def parse_rating(value):
    try:
        rating = float(str(value).replace(",", ".").strip())
        return rating if 0 <= rating <= 5 else None
    except (TypeError, ValueError):
        return None


def parse_date(value):
    if not value:
        return None
    raw = str(value).strip()
    for candidate in (raw, raw.replace("Z", "+00:00")):
        try:
            dt = datetime.fromisoformat(candidate)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            pass
    return None


def has_owner_reply(row):
    reply = first(row, (
        "ownerResponse", "owner_response", "responseFromOwner",
        "reply", "businessReply", "response"
    ))
    return bool(str(reply).strip())


def analyze_rows(rows, now=None, recent_days=90):
    """Return ranked business opportunities and a transparent method summary."""
    now = now or datetime.now(timezone.utc)
    groups = defaultdict(list)
    for row in rows:
        name = first(row, ("title", "businessName", "business_name", "name", "placeName"), "Unknown business")
        address = first(row, ("address", "street", "fullAddress"))
        key = (str(name).strip().lower(), str(address).strip().lower())
        groups[key].append((row, str(name).strip(), str(address).strip()))

    leads = []
    for (_, _), items in groups.items():
        ratings, negative, unanswered, recent_unanswered = [], [], [], []
        evidence = []
        for row, name, address in items:
            rating = parse_rating(first(row, ("stars", "rating", "reviewRating", "review_rating")))
            if rating is None:
                continue
            ratings.append(rating)
            if rating <= 2:
                negative.append(row)
                if not has_owner_reply(row):
                    unanswered.append(row)
                    review_date = parse_date(first(row, ("publishedAtDate", "published_at", "date", "reviewDate", "createdAt")))
                    is_recent = review_date is None or (now - review_date).days <= recent_days
                    if is_recent:
                        recent_unanswered.append(row)
                    if len(evidence) < 3:
                        evidence.append({
                            "rating": rating,
                            "review_text": str(first(row, ("text", "reviewText", "review", "comment")))[:400],
                            "date": str(first(row, ("publishedAtDate", "published_at", "date", "reviewDate", "createdAt"))),
                        })
        if not ratings:
            continue
        avg = round(sum(ratings) / len(ratings), 2)
        total = len(ratings)
        unanswered_count = len(unanswered)
        recent_count = len(recent_unanswered)
        # Transparent 0-100 heuristic: recent unanswered 1-2 star reviews dominate.
        score = min(55, recent_count * 11) + min(25, unanswered_count * 5)
        if avg < 3.5:
            score += 15
        elif avg < 4.0:
            score += 8
        if total >= 20:
            score += 5
        score = min(100, score)
        sample = items[0][0]
        leads.append({
            "business_name": items[0][1],
            "address": items[0][2],
            "website": first(sample, ("website", "websiteUrl", "url")),
            "phone": first(sample, ("phone", "phoneNumber", "phone_number")),
            "average_rating_in_input": avg,
            "reviews_analyzed": total,
            "negative_reviews_1_2_star": len(negative),
            "unanswered_negative_reviews": unanswered_count,
            "recent_unanswered_negative_reviews": recent_count,
            "opportunity_score": score,
            "evidence": evidence,
            "reason": "Recent low-star reviews have no visible owner response in the supplied data.",
        })
    leads.sort(key=lambda item: (-item["opportunity_score"], -item["recent_unanswered_negative_reviews"], item["business_name"]))
    return {
        "method": "Heuristic ranking of supplied review rows; not proof of customer intent or guaranteed agency fit.",
        "recent_window_days": recent_days,
        "businesses_found": len(leads),
        "businesses_with_review_gaps": sum(x["unanswered_negative_reviews"] > 0 for x in leads),
        "leads": leads,
    }


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python review_gap_finder.py reviews.csv [output.json]")
    source = Path(sys.argv[1])
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    report = analyze_rows(rows)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(rendered, encoding="utf-8")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
