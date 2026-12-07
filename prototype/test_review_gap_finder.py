import unittest
from datetime import datetime, timezone
from review_gap_finder import analyze_rows


class ReviewGapFinderTests(unittest.TestCase):
    def test_ranks_business_with_unanswered_low_star_reviews(self):
        rows = [
            {"title":"Cafe A","address":"1 Road","stars":"1","text":"Bad","ownerResponse":"","publishedAtDate":"2026-12-01"},
            {"title":"Cafe A","address":"1 Road","stars":"5","text":"Great","ownerResponse":"Thanks","publishedAtDate":"2026-12-02"},
            {"title":"Cafe B","address":"2 Road","stars":"4","text":"Good","ownerResponse":"Thanks","publishedAtDate":"2026-12-02"},
        ]
        report = analyze_rows(rows, now=datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(report["businesses_found"], 2)
        self.assertEqual(report["leads"][0]["business_name"], "Cafe A")
        self.assertEqual(report["leads"][0]["unanswered_negative_reviews"], 1)

    def test_owner_reply_removes_review_from_unanswered_count(self):
        rows = [{"title":"Cafe A","stars":"1","ownerResponse":"We are sorry","publishedAtDate":"2026-12-01"}]
        report = analyze_rows(rows, now=datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(report["leads"][0]["unanswered_negative_reviews"], 0)


if __name__ == "__main__":
    unittest.main()
