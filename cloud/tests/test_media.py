import base64
import importlib.util
import pathlib
import unittest

spec = importlib.util.spec_from_file_location(
    "media_app", pathlib.Path(__file__).resolve().parents[1] / "functions" / "media" / "app.py")
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)

JPEG = base64.b64encode(b"\xff\xd8\xff\xe0" + b"0" * 100).decode()


class MediaTest(unittest.TestCase):
    def test_speak(self):
        self.assertEqual(media.validate_speak({"text": "Doodh surakshit hai"})[0]["languageCode"], "hi-IN")
        self.assertEqual(media.validate_speak({"text": "Safe", "lang": "en"})[0]["languageCode"], "en-IN")
        for bad in ({}, {"text": " "}, {"text": "x" * 601}, {"text": "ok", "lang": "fr"}):
            self.assertIsNotNone(media.validate_speak(bad)[1])

    def test_translate(self):
        self.assertEqual(media.validate_translate({"text": "Milk failed", "target": "te"})[0]["target"], "te")
        for bad in ({"text": "x"}, {"text": "x", "target": "xx"}, {"target": "hi"}):
            self.assertIsNotNone(media.validate_translate(bad)[1])

    def test_label_image_checks(self):
        self.assertIsNone(media.validate_label({"imageB64": JPEG})[1])
        for bad in ({}, {"imageB64": "%%%"}, {"imageB64": base64.b64encode(b"GIF89a").decode()}):
            self.assertIsNotNone(media.validate_label(bad)[1])

    def test_reads_fssai_number(self):
        det = [
            {"Type": "LINE", "DetectedText": "TONED MILK 500 ml", "Confidence": 99},
            {"Type": "LINE", "DetectedText": "FSSAI Lic. No. 1002 1011 0004 52", "Confidence": 95},
            {"Type": "WORD", "DetectedText": "10021011000452", "Confidence": 99},
        ]
        out = media.read_label(det)
        self.assertEqual(out["license"], "10021011000452")
        self.assertEqual(len(out["lines"]), 2)
        self.assertIsNone(media.read_label([{"Type": "LINE", "DetectedText": "Batch 123", "Confidence": 99}])["license"])
        self.assertEqual(media.read_label([{"Type": "LINE", "DetectedText": "10021011000452", "Confidence": 40}])["lines"], [])


if __name__ == "__main__":
    unittest.main()
