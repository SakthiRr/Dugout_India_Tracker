import unittest

from dugout_india.source_registry import load_registry, source_summary
from dugout_india.source_report import render_markdown


class SourceReportTests(unittest.TestCase):
    def test_report_contains_all_registered_sources(self):
        summary = source_summary(load_registry())
        report = render_markdown(summary)
        self.assertIn("# Dugout India Tracker - Source Readiness", report)
        for source in summary["sources"]:
            self.assertIn(source["display_name"], report)

    def test_report_warns_against_zero_sales_inference(self):
        report = render_markdown(source_summary(load_registry()))
        self.assertIn("not a zero-sales result", report)
        self.assertIn("not proof of a paid transaction", report)


if __name__ == "__main__":
    unittest.main()
