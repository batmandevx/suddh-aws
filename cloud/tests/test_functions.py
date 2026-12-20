"""Unit tests for the pure logic of the Lane A Lambdas. Run: python3 -m unittest discover cloud/tests"""
import importlib.util
import pathlib
import time
import unittest
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[1] / "functions"


def load(name):
    spec = importlib.util.spec_from_file_location(f"{name}_app", ROOT / name / "app.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ingest, hotspots, evidence = load("ingest"), load("hotspots"), load("evidence")
NOW = int(time.time() * 1000)
DAY = 86_400_000
HASH = "a" * 64


def report(**kw):
    base = {"id": str(uuid.uuid4()), "product": "milk", "verdict": "SAFE", "confidence": 0.8,
            "lat": 17.00123, "lon": 81.78456, "ts": NOW, "district": "East Godavari", "source": "app"}
    base.update(kw)
    return base


class IngestTest(unittest.TestCase):
    def test_valid_report_is_rounded_and_keyed(self):
        item, err = ingest.validate(report(pincode="533101"))
        self.assertIsNone(err)
        self.assertEqual(item["lat"], "17.0")
        self.assertEqual(item["lon"], "81.78")
        self.assertEqual(item["district"], "east godavari")
        self.assertTrue(item["sk"].endswith(item["id"]))

    def test_plain_vendor_name_rejected(self):
        _, err = ingest.validate(report(vendorHash="Ramesh Dairy"))
        self.assertIn("vendorHash", err)

    def test_bad_inputs_rejected(self):
        for bad in (report(verdict="MAYBE"), report(product="beer"), report(confidence=2),
                    report(ts=NOW - 40 * DAY), report(district=""), report(pincode="12"), report(lat="x")):
            self.assertIsNotNone(ingest.validate(bad)[1], bad)

    def test_uuid_is_strict_and_canonical(self):
        self.assertIsNotNone(ingest.validate(report(id="--------"))[1])
        item, _ = ingest.validate(report(id="6F9619FF-8B86-D011-B42D-00C04FC964FF"))
        self.assertEqual(item["id"], "6f9619ff-8b86-d011-b42d-00c04fc964ff")

    def test_water_pct_clamped(self):
        item, _ = ingest.validate(report(waterPct=140))
        self.assertEqual(item["waterPct"], "100.0")


def stored(district="east godavari", pincode="533101", verdict="UNSAFE", days_ago=0.5, vendor=None):
    return {"district": district, "pincode": pincode, "product": "milk", "verdict": verdict, "lat": "17.0", "lon": "81.78",
            "ts": NOW - int(days_ago * DAY), "id": str(uuid.uuid4()), **({"vendorHash": vendor} if vendor else {})}


class HotspotsTest(unittest.TestCase):
    def status(self, reports):
        return {(h["pincode"]): h for h in hotspots.assess(reports, NOW)}

    def test_cluster_from_several_vendors_alerts(self):
        rs = [stored(vendor=c * 64) for c in "abc"] + [stored(verdict="SAFE")]
        h = self.status(rs)["533101"]
        self.assertEqual(h["status"], "ALERT")
        self.assertEqual((h["unsafe"], h["total"]), (3, 4))

    def test_one_vendor_alone_never_alerts(self):
        # Protects an honest vendor from one person filing many reports about them.
        rs = [stored(vendor="a" * 64) for _ in range(5)]
        self.assertEqual(self.status(rs)["533101"]["status"], "WATCH")

    def test_single_report_is_clear_or_watch_not_alert(self):
        self.assertNotEqual(self.status([stored()])["533101"]["status"], "ALERT")

    def test_area_with_usual_failures_does_not_alert(self):
        usual = [stored(days_ago=d) for d in range(4, 17)] * 2   # ~26 unsafe in 14 days, ~5.6 expected per 3 days
        recent = [stored(vendor=c * 64) for c in "abcd"]
        self.assertNotEqual(self.status(usual + recent)["533101"]["status"], "ALERT")

    def test_old_reports_ignored(self):
        self.assertEqual(hotspots.assess([stored(days_ago=30)], NOW), [])

    def test_hotspot_has_map_pin(self):
        h = hotspots.assess([stored(vendor=c * 64) for c in "abc"], NOW)[0]
        self.assertEqual((h["lat"], h["lon"]), (17.0, 81.78))

    def test_public_view_hides_clear_and_sorts(self):
        items = [{"district": "d", "pincode": "1", "product": "milk", "unsafe": 1, "total": 1, "z": "1.0", "status": "WATCH", "since": 1},
                 {"district": "d", "pincode": "2", "product": "milk", "unsafe": 3, "total": 3, "z": "4.2", "status": "ALERT", "since": 1, "lat": "17.0", "lon": "81.78"},
                 {"district": "d", "pincode": "3", "product": "milk", "unsafe": 0, "total": 2, "z": "0", "status": "CLEAR", "since": 1}]
        rows = hotspots.public_view(items)
        self.assertEqual([r["pincode"] for r in rows], ["2", "1"])
        self.assertEqual(rows[0]["lat"], 17.0)
        self.assertNotIn("lat", rows[1])

    def test_alert_text_says_screening(self):
        h = hotspots.assess([stored(vendor=c * 64) for c in "abc"], NOW)[0]
        self.assertIn("not lab results", hotspots.alert_text(h))

    def test_validate_inspect_and_public_view_inspected(self):
        req, err = hotspots.validate_inspect({"district": "East Godavari", "pincode": "533101", "product": "milk", "note": "Sample drawn"})
        self.assertIsNone(err)
        self.assertEqual(req["district"], "east godavari")
        self.assertIsNotNone(hotspots.validate_inspect({"district": "", "pincode": "533101", "product": "milk"})[1])
        rows = hotspots.public_view([{"district": "d", "pincode": "533101", "product": "milk", "unsafe": 3, "total": 3, "z": "4.2",
                                      "status": "ALERT", "since": 1, "inspectedAt": 1765950000000, "inspectedNote": "Sample drawn"}])
        self.assertEqual(rows[0]["inspectedAt"], 1765950000000)
        self.assertEqual(rows[0]["inspectedNote"], "Sample drawn")


class EvidenceTest(unittest.TestCase):
    def test_found_page_escapes_and_links(self):
        html = evidence.page(HASH, True, "05 Dec 2026", "04 Jan 2027", "b" * 64, "https://x/y?a=1&b=2")
        self.assertIn("Report on record", html)
        self.assertIn("a=1&amp;b=2", html)

    def test_missing_page(self):
        self.assertIn("No report on record", evidence.page(HASH, False))

    def test_xss_escaped(self):
        self.assertNotIn("<script>", evidence.page("<script>", False))

    def test_verify_json_payload(self):
        found = evidence.verify_payload(HASH, True, "20 Dec 2026", "19 Jan 2027", "b" * 64, "https://s3/doc.pdf")
        self.assertTrue(found["found"])
        self.assertEqual(found["lockedUntil"], "19 Jan 2027")
        missing = evidence.verify_payload(HASH, False)
        self.assertEqual(missing, {"found": False, "recordHash": HASH})


if __name__ == "__main__":
    unittest.main()
