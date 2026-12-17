import threading
import unittest

from tests import helpers  # noqa: F401
from isobar import settings


class Settings(unittest.TestCase):
    def setUp(self):
        try:
            (settings._file()).unlink()
        except OSError:
            pass

    def test_http_servers_only_on_your_own_network(self):
        # A key sent over plain http can be read on every network it crosses.
        entries = [{"address": a, "key": "k" * 20} for a in (
            "http://192.168.1.3:8787", "http://nas:8787", "http://box.local", "http://100.101.2.3:8787",
            "http://[fd00::5]:8787", "http://weather.example.net", "http://8.8.8.8:8787", "https://weather.example.net")]
        saved = [s["address"] for s in settings.save({"servers": entries})["servers"]]
        self.assertEqual(saved, ["http://192.168.1.3:8787", "http://nas:8787", "http://box.local",
                                 "http://100.101.2.3:8787", "http://[fd00::5]:8787", "https://weather.example.net"])
        settings.save({"servers": []})

    def test_load_hands_out_copies(self):
        settings.save({"units": "metric"})
        first = settings.load()
        first["units"] = "us"
        first["radar_layers"]["warnings"] = False
        again = settings.load()
        self.assertEqual(again["units"], "metric", "changing what load() returned changes nothing stored")
        self.assertTrue(again["radar_layers"]["warnings"])

    def test_load_sees_a_file_changed_behind_its_back(self):
        import json
        settings.save({"units": "metric"})
        settings.load()
        data = json.loads(settings._file().read_text(encoding="utf-8"))
        data["units"] = "us"
        data["clock"] = "24"  # a different size too, so the change shows even within one clock tick
        settings._file().write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.assertEqual(settings.load()["clock"], "24")

    def test_defaults(self):
        s = settings.load()
        self.assertEqual(s["units"], "us")
        self.assertIn("reports", s["radar_options"])
        self.assertIn("mcd", s["radar_layers"])

    def test_bad_enum_is_dropped(self):
        s = settings.save({"theme": "chartreuse", "units": "metric"})
        self.assertEqual(s["theme"], "system")
        self.assertEqual(s["units"], "metric")

    def test_numbers_are_clamped(self):
        s = settings.save({"radar_speed_ms": 0, "radar_opacity": 7})
        self.assertEqual(s["radar_speed_ms"], 100)
        self.assertEqual(s["radar_opacity"], 1.0)

    def test_wrong_types_keep_old_value(self):
        s = settings.save({"radar_speed_ms": "fast", "tray_on_close": "yes", "radar_site": "../etc"})
        self.assertEqual(s["radar_speed_ms"], 450)
        self.assertFalse(s["tray_on_close"])
        self.assertEqual(s["radar_site"], "mosaic")

    def test_places_are_cleaned(self):
        s = settings.save({"location": {"name": "x" * 500, "lat": "34.5", "lon": -83.3},
                           "saved": [{"lat": 91, "lon": 0}, {"lat": 1, "lon": 2}]})
        self.assertEqual(len(s["location"]["name"]), 120)
        self.assertEqual(s["saved"], [{"name": "1.000, 2.000", "lat": 1.0, "lon": 2.0, "notify": False}])
        self.assertNotIn("notify", s["location"])

    def test_saved_place_keeps_its_bell(self):
        s = settings.save({"saved": [{"name": "A", "lat": 1, "lon": 2, "notify": True},
                                     {"name": "B", "lat": 3, "lon": 4, "notify": "yes"}]})
        self.assertEqual([p["notify"] for p in s["saved"]], [True, False])

    def test_new_themes_and_quiet_hours(self):
        s = settings.save({"theme": "verdigris", "quiet_start": 22.4, "quiet_end": 99})
        self.assertEqual(s["theme"], "verdigris")
        self.assertEqual(s["quiet_start"], 22)
        self.assertEqual(s["quiet_end"], 23)
        for theme in ("kawaii-light", "kawaii-dark"):
            self.assertEqual(settings.save({"theme": theme})["theme"], theme)

    def test_new_layers_default(self):
        layers = settings.load()["radar_layers"]
        self.assertFalse(layers["attrs"])
        self.assertTrue(layers["tropical"])
        self.assertFalse(layers["labels"])

    def test_nested_layers_merge(self):
        settings.save({"radar_layers": {"counties": True}})
        s = settings.save({"radar_layers": {"reports": True}})
        self.assertTrue(s["radar_layers"]["counties"])
        self.assertTrue(s["radar_layers"]["reports"])

    def test_concurrent_saves_keep_every_change(self):
        keys = ["warnings", "watches", "advisories", "outlook", "counties", "sites", "mcd", "reports"]
        start = {k: False for k in keys}
        settings.save({"radar_layers": start})
        threads = [threading.Thread(target=settings.save, args=({"radar_layers": {k: True}},)) for k in keys]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertTrue(all(settings.load()["radar_layers"][k] for k in keys))


if __name__ == "__main__":
    unittest.main()
