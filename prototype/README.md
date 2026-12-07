# Review Gap Finder — Prototype

A focused prospecting workflow for local SEO and reputation-management agencies.

## The job it does
Rank local businesses that have **recent unanswered 1–2 star reviews**, show the evidence, and produce a short lead list. The intended buyer is an agency that sells review-response and reputation-management services.

## Current prototype
- Accepts review rows exported as CSV from a review/Google Maps data source.
- Groups reviews by business name and address.
- Detects low-star reviews without a visible owner reply.
- Prioritizes recent unanswered negative reviews.
- Produces a transparent 0–100 opportunity score and up to three evidence snippets per business.
- Includes business website and phone when present in the input.

## Important limitation
This prototype **does not scrape Google Maps or discover businesses by itself**. It analyzes data supplied by a compatible scraper or CSV. Scraping, pagination, source reliability, and Apify integration are separate production tasks.

## Run locally
```bash
python prototype/review_gap_finder.py reviews.csv report.json
```

Recognized common column names include:
- Business: `title`, `businessName`, `name`
- Address: `address`, `fullAddress`
- Rating: `stars`, `rating`, `reviewRating`
- Review text: `text`, `reviewText`, `review`
- Owner reply: `ownerResponse`, `owner_response`, `reply`
- Date: `publishedAtDate`, `date`, `reviewDate`
- Contact: `website`, `phone`

## Scoring
Recent unanswered 1–2 star reviews carry the largest weight, followed by total unanswered negative reviews, low average rating, and review volume. The score is a prioritization heuristic, not a prediction of conversion.

## Validation before launch
1. Test against several real exported datasets from different providers.
2. Verify field mappings and date formats.
3. Compare ranked leads with agency feedback.
4. Only then decide whether to package and publish as an Apify Actor.
