"""Exercise the published snapshot and directory maintenance interface."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.catalog import load_directory, refresh

DIRECTORY = Path(__file__).resolve().parents[1] / "web/static/directory.json"


class CatalogTests(unittest.TestCase):
    def test_public_catalog_offers_all_three_networks_and_hf_alternatives(self) -> None:
        self.assertTrue(DIRECTORY.is_file(), "Missing public receiver directory")
        receivers = json.loads(DIRECTORY.read_text())["receivers"]
        self.assertEqual(
            {r["network"] for r in receivers}, {"KiwiSDR", "WebSDR", "OpenWebRX"}
        )
        for frequency in (1_900_000, 7_100_000, 14_250_000, 29_600_000):
            matches = [r for r in receivers if r["minHz"] <= frequency <= r["maxHz"]]
            self.assertGreaterEqual(len(matches), 4)
            self.assertTrue(any(r["lon"] < -70 and r["lat"] > 30 for r in matches))
            self.assertTrue(any(r["lat"] < 0 for r in matches))

    def test_midwest_listeners_have_a_public_hf_receiver_with_status(self) -> None:
        receivers = json.loads(DIRECTORY.read_text())["receivers"]
        self.assertTrue(
            any(
                -97 < r["lon"] < -82
                and 38 < r["lat"] < 49
                and r["minHz"] <= 7_100_000 <= r["maxHz"]
                and r["statusUrl"]
                for r in receivers
            )
        )

    def test_asian_listeners_can_open_a_40m_receiver(self) -> None:
        receivers = json.loads(DIRECTORY.read_text())["receivers"]
        self.assertTrue(
            any(
                70 < r["lon"] < 140
                and 0 < r["lat"] < 60
                and r["minHz"] <= 7_100_000 <= r["maxHz"]
                and "LSB" in r["modes"]
                for r in receivers
            )
        )

    def test_maintenance_command_validates_the_published_directory(self) -> None:
        result = subprocess.run(
            [sys.executable, "scripts/catalog.py"],
            capture_output=True,
            text=True,
            check=False,
            cwd=DIRECTORY.parents[2],
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("validated", result.stdout)

    def test_rejects_malformed_or_unsafe_entries(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "directory.json"
            for changes in (
                {"baseUrl": "http://127.0.0.1/"},
                {"baseUrl": "https://example.com@localhost/"},
                {"baseUrl": "javascript:alert(1)"},
                {"baseUrl": "https://radio.host:65536/"},
                {"source": ""},
                {"baseUrl": "https://site.example/redirect", "statusUrl": None},
                {"statusUrl": None, "baseUrl": "https://site.example/../"},
                {"modes": ["CW", "CW"]},
                {"statusUrl": "https://example.org/status"},
                {"modes": list[str]()},
                {"lat": float("nan")},
                {"maxHz": 0},
                {"reviewedOn": "tomorrow"},
                {"restricted": True},
                {"automatic": "yes"},
            ):
                with self.subTest(changes=changes):
                    data = json.loads(DIRECTORY.read_text())
                    data["receivers"][0].update(changes)
                    path.write_text(json.dumps(data))
                    with self.assertRaises(ValueError):
                        load_directory(path)

            data = json.loads(DIRECTORY.read_text())
            data["receivers"].append(data["receivers"][0])
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                load_directory(path)

    def test_refresh_only_accepts_newer_reviewed_metadata_without_redirects(
        self,
    ) -> None:
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "snapshot.json"
            candidate = Path(tmp) / "candidate.json"
            data = json.loads(DIRECTORY.read_text())
            for entry in data["receivers"]:
                entry["reviewedOn"] = "2025-01-01"
            data["updatedAt"] = "2025-01-01T23:59:59Z"
            target.write_text(json.dumps(data))
            original = target.read_bytes()
            self.assertFalse(refresh(target))
            self.assertEqual(original, target.read_bytes())
            data["updatedAt"] = "2025-01-02T00:00:00Z"
            index = next(
                i for i, entry in enumerate(data["receivers"]) if entry["statusUrl"]
            )
            receiver = data["receivers"][index]
            for changes in (
                {"baseUrl": "https://unapproved.example/", "statusUrl": None},
                {"source": "https://unapproved.example/"},
                {"id": "unknown"},
                {"network": "WebSDR", "statusUrl": None},
                {"statusUrl": None},
                {"restricted": True},
                {"quality": 1},
            ):
                with self.subTest(changes=changes):
                    data["receivers"][index] = receiver | changes
                    candidate.write_text(json.dumps(data))
                    with self.assertRaises(ValueError):
                        refresh(target, candidate)
                    self.assertEqual(original, target.read_bytes())
            data["receivers"][index] = receiver | {"antenna": "Dipole"}
            candidate.write_text(json.dumps(data))
            self.assertTrue(refresh(target, candidate))
            self.assertEqual(json.loads(target.read_text()), data)
            with self.assertRaises(ValueError):
                refresh(target, candidate)
