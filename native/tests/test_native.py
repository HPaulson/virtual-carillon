"""Tests for the portable runtime, runnable without Home Assistant."""
from array import array
import importlib.util
import json
from datetime import datetime
from pathlib import Path
import tempfile
import unittest
import wave
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "custom_components/virtual_carillon_native"


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"{name}.py")
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


render = module("render")
selection = module("selection")
scheduling = module("scheduling")


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = render.load_catalog()

    def test_banks_cover_all_plans(self):
        self.assertGreater(len(self.catalog["assets"]), 80)
        for profile in render.PROFILES:
            with ZipFile(ROOT / "data" / f"{profile}.zip") as bank:
                names = set(bank.namelist())
                for asset in self.catalog["assets"]:
                    for verses in range(1, 11 if asset["type"] == "hymn" else 2):
                        for sample, *_ in render.plan_for(asset, verses)["events"]:
                            self.assertIn(f"{sample}.pcm", names)

    def test_arrangements_match_engine_reference(self):
        references = json.loads((ROOT.parents[1] / "tests/performance-reference.json").read_text())
        for asset in self.catalog["assets"]:
            if asset["type"] != "hymn":
                continue
            for verses, (count, duration) in enumerate(references[asset["id"]], start=1):
                plan = render.plan_for(asset, verses)
                self.assertEqual(len(plan["events"]), count, (asset["id"], verses))
                self.assertAlmostEqual(plan["duration"], duration, places=7)

    def test_render_and_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory)
            result = render.render(cache, self.catalog, "test-bell", "near", 1)
            with wave.open(str(result)) as audio:
                self.assertEqual(audio.getframerate(), 16000)
                self.assertEqual(audio.getnchannels(), 2)
                self.assertGreater(audio.getnframes(), 0)
            self.assertEqual(result, render.render(cache, self.catalog, "test-bell", "near", 1))
            self.assertFalse(list(cache.glob("*.tmp")))

    def test_fallback_mixer(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(render, "audioop", None):
            result = render.render(Path(directory), self.catalog, "test-bell", "near", 1)
            with wave.open(str(result)) as audio:
                self.assertGreater(audio.getnframes(), 0)
                self.assertTrue(any(audio.readframes(audio.getnframes())))

    @unittest.skipUnless(render.audioop, "audioop is unavailable")
    def test_mixers_agree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fast = render.render(root / "fast", self.catalog, "test-bell", "near", 1)
            with patch.object(render, "audioop", None):
                slow = render.render(root / "slow", self.catalog, "test-bell", "near", 1)
            with wave.open(str(fast)) as audio:
                first = array("h", audio.readframes(10000))
            with wave.open(str(slow)) as audio:
                second = array("h", audio.readframes(10000))
            self.assertLess(sum(abs(a - b) for a, b in zip(first, second)) / len(first), 3)

    def test_invalid_asset_and_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            for asset, profile, verses in (("../bad", "near", 1), ("test-bell", "bad", 1),
                                           ("test-bell", "near", 11)):
                with self.assertRaises(ValueError):
                    render.render(Path(directory), self.catalog, asset, profile, verses)

    def test_selection_primary_and_explicit_category(self):
        day = {"event_key": "Annunciation", "name": "Annunciation of the Lord",
               "season": "LENT", "grade": 6, "other_events": []}
        hymn = selection.select(self.catalog, day, {"strategy": "sequential"})
        self.assertIsNotNone(hymn)
        asset = next(a for a in self.catalog["assets"] if a["id"] == hymn)
        self.assertIn("annunciation", asset["liturgicalTags"]["feasts"] + asset["liturgicalTags"]["solemnities"])
        self.assertIsNotNone(selection.select(self.catalog, None, {"category_ids": ["marian"]}))
        self.assertIsNone(selection.select(self.catalog, None, {}))

    def test_schedule_overnight_and_westminster(self):
        trigger = {"weekdays": ["mon"], "notBefore": "22:00", "notAfter": "06:00",
                   "frequency": "hourly"}
        self.assertTrue(scheduling.matches(trigger, datetime(2026, 12, 29, 5)))
        self.assertFalse(scheduling.matches(trigger, datetime(2026, 12, 29, 7)))
        config = {"enabled": True, "cadence": "every_15"}
        self.assertEqual(scheduling.westminster_asset(config, datetime(2026, 12, 28, 13, 0)),
                         "westminster-hour-1")
        self.assertEqual(scheduling.westminster_asset(config, datetime(2026, 12, 28, 13, 45)),
                         "westminster-three-quarter")

    def test_ten_pass_render(self):
        hymn = next(a for a in self.catalog["assets"] if a["type"] == "hymn")
        with tempfile.TemporaryDirectory() as directory:
            result = render.render(Path(directory), self.catalog, hymn["id"], "half-mile", 10)
            with wave.open(str(result)) as audio:
                self.assertGreater(audio.getnframes() / audio.getframerate(), 60)


if __name__ == "__main__":
    unittest.main()
