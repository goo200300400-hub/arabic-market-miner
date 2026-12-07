import unittest
from datetime import datetime, timezone
from review_gap_finder import analyze_rows


class ReviewGapFinderTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 7, tzinfo=timezone.utc)

    def test_ranks_business_with_unanswered_low_star_reviews(self):
        rows = [
            {"title": "Cafe A", "address": "1 Road", "stars": "1",
             "text": "Bad", "ownerResponse": "", "publishedAtDate": "2026-12-01"},
            {"title": "Cafe A", "address": "1 Road", "stars": "5",
             "text": "Great", "ownerResponse": "Thanks", "publishedAtDate": "2026-12-02"},
            {"title": "Cafe B", "address": "2 Road", "stars": "4",
             "text": "Good", "ownerResponse": "Thanks", "publishedAtDate": "2026-12-02"},
        ]
        report = analyze_rows(rows, now=self.now)
        self.assertEqual(report["businesses_found"], 2)
        self.assertEqual(report["leads"][0]["business_name"], "Cafe A")
        self.assertEqual(report["leads"][0]["unanswered_negative_reviews"], 1)
        self.assertEqual(report["leads"][0]["recent_unanswered_negative_reviews"], 1)

    def test_owner_reply_removes_review_from_unanswered_count(self):
        rows = [{"title": "Cafe A", "stars": "1", "ownerResponse": "We are sorry",
                 "publishedAtDate": "2026-12-01"}]
        report = analyze_rows(rows, now=self.now)
        self.assertEqual(report["leads"][0]["unanswered_negative_reviews"], 0)

    def test_google_scraper_owner_reply_field_is_recognized(self):
        rows = [{"title": "Cafe A", "stars": "1",
                 "responseFromOwnerText": "Thank you for the feedback.",
                 "publishedAtDate": "2026-12-01"}]
        lead = analyze_rows(rows, now=self.now)["leads"][0]
        self.assertEqual(lead["unanswered_negative_reviews"], 0)

    def test_missing_date_is_not_mislabelled_as_recent(self):
        rows = [{"title": "Cafe A", "stars": "1", "ownerResponse": ""}]
        lead = analyze_rows(rows, now=self.now)["leads"][0]
        self.assertEqual(lead["unanswered_negative_reviews"], 1)
        self.assertEqual(lead["recent_unanswered_negative_reviews"], 0)
        self.assertFalse(lead["evidence"][0]["date_verified"])

    def test_stable_place_id_keeps_same_named_businesses_separate(self):
        rows = [
            {"title": "Cafe A", "placeId": "place-1", "stars": "1"},
            {"title": "Cafe A", "placeId": "place-2", "stars": "5"},
        ]
        report = analyze_rows(rows, now=self.now)
        self.assertEqual(report["businesses_found"], 2)

    def test_ignores_invalid_ratings_and_reports_them(self):
        report = analyze_rows([{"title": "Cafe A", "stars": "unknown"}], now=self.now)
        self.assertEqual(report["businesses_found"], 0)
        self.assertEqual(report["input_rows_without_valid_rating"], 1)


if __name__ == "__main__":
    unittest.main()
