# Review Gap Finder — Prototype

A focused prospecting workflow for local SEO and reputation-management agencies.

## The job it does

Ranks local businesses that have **unanswered 1–2 star reviews**, highlights the evidence, and exports a lead list. The intended buyer is an agency that sells review-response and reputation-management services.

## What works now

- Reads review exports in CSV or JSON format, including Apify-style JSON arrays and `{"items": [...]}` exports.
- Groups reviews by Google Place ID when available, otherwise by business name and address.
- Detects low-star reviews without a visible owner reply.
- Gives extra weight to recent unanswered reviews (within the default 90-day window).
- Produces a transparent 0–100 prioritization score and up to three evidence snippets per business.
- Includes website and phone fields when the source export contains them.
- Exports both a detailed JSON report and a simple lead CSV.

## Important limitation

This prototype **does not scrape Google Maps or discover businesses by itself**. It analyzes data supplied by a compatible scraper or export. Scraping, pagination, provider-specific field validation, and direct Apify integration are separate production tasks. No claim is made that a business will buy a service.

## Run locally

CSV input:
```bash
python prototype/review_gap_finder.py prototype/sample_reviews.csv report.json leads.csv
```

JSON input:
```bash
python prototype/review_gap_finder.py reviews.json report.json leads.csv
```

The JSON input can be a list of review objects or an object with an `items` array.

## Recognized common fields

- Business: `title`, `businessName`, `name`, `placeName`
- Stable business ID: `placeId`, `place_id`, `googlePlaceId`
- Address: `address`, `fullAddress`
- Rating: `stars`, `rating`, `reviewRating`
- Review text: `text`, `reviewText`, `review`
- Owner reply: `ownerResponse`, `owner_response`, `responseFromOwnerText`, `reply`, `businessReply`
- Date: `publishedAtDate`, `published_at`, `date`, `reviewDate`
- Contact: `website`, `websiteUrl`, `phone`, `phoneNumber`

Rows without a valid 0–5 rating are skipped and counted. Missing or unparseable dates are **not** counted as recent, to avoid overstating urgency.

## Scoring

Recent unanswered 1–2 star reviews carry the largest weight, followed by the total number of unanswered low-star reviews, low average rating, and review volume. The score is a sorting aid, not a prediction of conversion or a measure of the business owner's willingness to buy.

## Validation before launch

1. Test against real exports from at least two review-data providers.
2. Confirm each provider's owner-reply and date fields map correctly.
3. Review false positives with a reputation-management agency.
4. Only then package as a separate Apify Actor and connect a scraper.
