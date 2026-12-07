"""Rank local businesses by unanswered low-star reviews in supplied CSV/JSON exports.

This module analyzes exported review rows. It does not scrape Google Maps.
"""
from __future__ import annotations

import csv
import json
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
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(raw, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    for candidate in (raw, raw.replace("Z", "+00:00")):
        try:
            dt = datetime.fromisoformat(candidate)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except ValueError:
            pass
    return None


def has_owner_reply(row):
    reply = first(row, (
        "ownerResponse", "owner_response", "responseFromOwner",
        "reply", "businessReply", "response", "ownerReply",
        "responseFromOwnerText", "responseFromOwnerTextTranslated", "ownerResponseText"
    ))
    return bool(str(reply).strip())


def analyze_rows(rows, now=None, recent_days=90):
    """Return ranked opportunities and transparent data-quality notes."""
    now = now or datetime.now(timezone.utc)
    groups = defaultdict(list)
    rows_without_rating = 0

    for row in rows:
        rating = parse_rating(first(row, ("stars", "rating", "reviewRating", "review_rating")))
        if rating is None:
            rows_without_rating += 1
            continue
        name = str(first(row, (
            "title", "businessName", "business_name", "name", "placeName", "placeTitle"
        ), "Unknown business")).strip()
        address = str(first(row, ("address", "street", "fullAddress"))).strip()
        place_id = str(first(row, ("placeId", "place_id", "googlePlaceId"))).strip()
        key = ("id", place_id) if place_id else ("name_address", name.lower(), address.lower())
        groups[key].append((row, name, address, rating))

    leads = []
    for items in groups.values():
        ratings = [item[3] for item in items]
        negative, unanswered, recent_unanswered, evidence = [], [], [], []
        for row, _, _, rating in items:
            if rating > 2:
                continue
            negative.append(row)
            if has_owner_reply(row):
                continue
            unanswered.append(row)
            review_date = parse_date(first(row, (
                "publishedAtDate", "published_at", "date", "reviewDate", "createdAt"
            )))
            if review_date and 0 <= (now - review_date).days <= recent_days:
                recent_unanswered.append(row)
            if len(evidence) < 3:
                evidence.append({
                    "rating": rating,
                    "review_text": str(first(row, ("text", "reviewText", "review", "comment")))[:400],
                    "date": str(first(row, (
                        "publishedAtDate", "published_at", "date", "reviewDate", "createdAt"
                    ))),
                    "date_verified": review_date is not None,
                })

        avg, total = round(sum(ratings) / len(ratings), 2), len(ratings)
        unanswered_count, recent_count = len(unanswered), len(recent_unanswered)
        score = min(55, recent_count * 11) + min(25, unanswered_count * 5)
        if avg < 3.5:
            score += 15
        elif avg < 4.0:
            score += 8
        if total >= 20:
            score += 5
        sample = items[0][0]
        leads.append({
            "business_name": items[0][1],
            "address": items[0][2],
            "website": first(sample, ("website", "websiteUrl", "url", "placeUrl")),
            "phone": first(sample, ("phone", "phoneNumber", "phone_number", "phoneUnformatted")),
            "average_rating_in_input": avg,
            "reviews_analyzed": total,
            "negative_reviews_1_2_star": len(negative),
            "unanswered_negative_reviews": unanswered_count,
            "recent_unanswered_negative_reviews": recent_count,
            "opportunity_score": min(100, score),
            "evidence": evidence,
            "reason": "Low-star reviews have no visible owner response in the supplied data.",
        })

    leads.sort(key=lambda item: (
        -item["opportunity_score"],
        -item["recent_unanswered_negative_reviews"],
        item["business_name"]
    ))
    return {
        "method": "Heuristic ranking of supplied review rows; not proof of buyer intent or guaranteed agency fit.",
        "recent_window_days": recent_days,
        "businesses_found": len(leads),
        "businesses_with_review_gaps": sum(
            item["unanswered_negative_reviews"] > 0 for item in leads
        ),
        "input_rows_without_valid_rating": rows_without_rating,
        "leads": leads,
    }


def load_rows(source):
    """Load CSV or JSON. JSON may be a list or an Apify {items: [...]} export."""
    if source.suffix.lower() == ".csv":
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))
    if source.suffix.lower() == ".json":
        payload = json.loads(source.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict) and isinstance(payload.get("items"), list):
            return payload["items"]
        raise ValueError("JSON must be a list of review objects or an object with an 'items' list.")
    raise ValueError("Input file must end in .csv or .json.")


def write_leads_csv(leads, destination):
    fields = [
        "business_name", "address", "website", "phone", "average_rating_in_input",
        "reviews_analyzed", "negative_reviews_1_2_star",
        "unanswered_negative_reviews", "recent_unanswered_negative_reviews",
        "opportunity_score", "evidence"
    ]
    with destination.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for lead in leads:
            row = dict(lead)
            row["evidence"] = " | ".join(
                f'{item["rating"]}★: {item["review_text"]}' for item in lead["evidence"]
            )
            writer.writerow(row)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(
            "Usage: python review_gap_finder.py reviews.csv|reviews.json [report.json] [leads.csv]"
        )
    source = Path(sys.argv[1])
    report = analyze_rows(load_rows(source))
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(rendered, encoding="utf-8")
    else:
        print(rendered)
    if len(sys.argv) > 3:
        write_leads_csv(report["leads"], Path(sys.argv[3]))


if __name__ == "__main__":
    main()
