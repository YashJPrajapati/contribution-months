"""Run with: python -m unittest"""
import datetime
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET

import contribution_months as cm

SCRIPT = pathlib.Path(cm.__file__).resolve()


def month(year, number):
    return datetime.date(year, number, 1)


def bars(svg):
    return [path for path in svg.iter("{http://www.w3.org/2000/svg}path") if path.get("class") == "bar"]


class Months(unittest.TestCase):
    def test_days_land_in_their_own_month_across_new_year(self):
        days = [("2026-01-31", 9), ("2026-02-01", 1), ("2026-12-31", 2), ("2027-01-01", 3), ("2027-01-15", 4)]
        quiet = [(month(2026, n), 0) for n in range(3, 12)]
        self.assertEqual(cm.by_month(days, datetime.date(2027, 1, 15)),
                         [(month(2026, 2), 1), *quiet, (month(2026, 12), 2), (month(2027, 1), 7)])


class Card(unittest.TestCase):
    def draw(self, counts):
        return ET.fromstring(cm.card([(month(2026, n), count) for n, count in enumerate(counts, 1)], cm.THEMES["light"]))

    def test_describes_the_numbers_and_draws_a_bar_for_each_active_month(self):
        svg = self.draw([5, 0, 0, 0, 2, 38, 30, 0, 6, 32, 29, 1122])
        self.assertEqual(svg.get("aria-label"), "1,264 contributions since January 2026. Busiest month: December, 1,122.")
        self.assertEqual(len(bars(svg)), 8)

    def test_a_year_without_contributions_still_draws(self):
        svg = self.draw([0] * 12)
        self.assertEqual(svg.get("aria-label"), "0 contributions since January 2026.")
        self.assertEqual(bars(svg), [])


class Run(unittest.TestCase):
    """Runs the script the way the Action does, against a stand-in for GitHub's API."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.assets = pathlib.Path(folder.name) / "assets"

    def run_script(self, answer):
        asked = []

        class Api(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                asked.append((self.headers["Authorization"], json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(answer).encode())

            def log_message(self, *args):
                pass

        with http.server.HTTPServer(("127.0.0.1", 0), Api) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            done = subprocess.run([sys.executable, SCRIPT], cwd=self.assets.parent, capture_output=True, text=True, timeout=30,
                                  env={**os.environ, "GITHUB_GRAPHQL_URL": f"http://127.0.0.1:{server.server_port}",
                                       "GITHUB_TOKEN": "test-token", "GITHUB_REPOSITORY_OWNER": "octocat"})
            server.shutdown()
        return done, asked

    def test_writes_a_light_and_a_dark_card_for_the_repository_owner(self):
        today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        weeks = [{"contributionDays": [{"date": today, "contributionCount": 7}]}]
        done, asked = self.run_script({"data": {"user": {"contributionsCollection": {"contributionCalendar": {"weeks": weeks}}}}})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual((asked[0][0], asked[0][1]["variables"]["login"]), ("Bearer test-token", "octocat"))
        for theme in ("light", "dark"):
            self.assertTrue(ET.parse(self.assets / f"activity-{theme}.svg").getroot().get("aria-label").startswith("7 contributions since"))

    def test_keeps_the_last_good_card_when_the_api_refuses(self):
        self.assets.mkdir()
        (self.assets / "activity-light.svg").write_text("last good card")
        done, _ = self.run_script({"data": {"user": None}, "errors": [{"message": "Could not resolve to a User"}]})
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("Could not resolve to a User", done.stderr)
        self.assertEqual((self.assets / "activity-light.svg").read_text(), "last good card")


if __name__ == "__main__":
    unittest.main()
