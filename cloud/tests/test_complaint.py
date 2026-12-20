import importlib.util
import pathlib
import unittest

spec = importlib.util.spec_from_file_location(
    "complaint_app", pathlib.Path(__file__).resolve().parents[1] / "functions" / "complaint" / "app.py")
complaint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(complaint)

TEXT = "To: Food Safety Officer. I screened a milk sample from the vendor and it failed the water test."


def body(**kw):
    b = {"consent": True, "recordHash": "c" * 64, "district": "East Godavari", "text": TEXT}
    b.update(kw)
    return b


class ComplaintTest(unittest.TestCase):
    def test_valid(self):
        c, err = complaint.validate(body(replyTo="me@example.com"))
        self.assertIsNone(err)
        self.assertEqual(c["replyTo"], "me@example.com")

    def test_needs_explicit_consent(self):
        for consent in (None, False, "true", 1):
            self.assertIn("consent", complaint.validate(body(consent=consent))[1])

    def test_rejects_bad_fields(self):
        for bad in (body(recordHash="x"), body(district=""), body(text="short"), body(replyTo="nope")):
            self.assertIsNotNone(complaint.validate(bad)[1])

    def test_officer_lookup_falls_back(self):
        d = {"east godavari": "fso@eg.example"}
        self.assertEqual(complaint.officer_for(" East Godavari ", d, "x@y.z"), "fso@eg.example")
        self.assertEqual(complaint.officer_for("Pune", d, "x@y.z"), "x@y.z")
        self.assertIsNone(complaint.officer_for("Pune", d, ""))

    def test_email_links_locked_report_and_says_screening(self):
        c, _ = complaint.validate(body())
        text = complaint.email_body(c, "https://api/verify/" + "c" * 64)
        self.assertIn("/verify/" + "c" * 64, text)
        self.assertIn("not laboratory certificates", text)


if __name__ == "__main__":
    unittest.main()
