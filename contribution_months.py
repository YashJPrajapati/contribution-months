"""Draws your GitHub contributions by month as a light and a dark SVG card."""
import collections
import datetime
import json
import os
import pathlib
import sys
import urllib.request

QUERY = """query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) { contributionsCollection(from: $from, to: $to) { contributionCalendar {
    weeks { contributionDays { date contributionCount } }
  } } }
}"""
THEMES = {
    "light": dict(bg="#ffffff", line="#d1d9e0", ink="#1f2328", soft="#59636e", grid="#e7e7e7", base="#c2c2c2", mark="#257de0"),
    "dark": dict(bg="#0d1117", line="#3d444d", ink="#f0f6fc", soft="#9198a1", grid="#262c36", base="#474d57", mark="#338ced"),
}


def by_month(days, today):
    """Adds daily counts up into the last 12 calendar months, oldest first."""
    counts = collections.Counter()
    for date, count in days:
        counts[date[:7]] += count
    last = today.year * 12 + today.month - 1
    months = [datetime.date(n // 12, n % 12 + 1, 1) for n in range(last - 11, last + 1)]
    return [(month, counts[f"{month:%Y-%m}"]) for month in months]


def card(months, c):
    total, peak = sum(count for _, count in months), max(count for _, count in months)
    busiest = next(month for month, count in months if count == peak)
    since = f"{months[0][0]:%B %Y}"
    label = f"{total:,} contributions since {since}." + (f" Busiest month: {busiest:%B}, {peak:,}." if peak else "")
    left, right, base, height, width = 52, 355, 216, 104, 16
    step, scale = (right - left) / 12, height / (peak or 1)
    tick = next(n * 10**e for e in range(9) for n in (1, 2, 5) if peak <= 3 * n * 10**e)
    plot = []
    for value in range(tick, peak + 1, tick):
        y = base - value * scale
        plot.append(f'<path stroke="{c["grid"]}" d="M{left} {y:.1f}H{right}"/>'
                    f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end">{value:,}</text>')
    for i, (month, count) in enumerate(months):
        x, h = left + step * (i + .5), count * scale
        r = min(4, h)
        if count:
            plot.append(f'<path class="bar" fill="{c["mark"]}" d="M{x - width / 2:.1f} {base}v-{h - r:.1f}q0-{r:.1f} {r:.1f}-{r:.1f}'
                        f'h{width - 2 * r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{h - r:.1f}z"/>')
        # The current month goes unlabelled when the busiest month is right beside it, so the two numbers never touch.
        if count and (count == peak or i == 11 and months[10][1] != peak):
            plot.append(f'<text class="k v" x="{x:.1f}" y="{base - h - 6:.1f}" text-anchor="middle">{count:,}</text>')
        plot.append(f'<text x="{x:.1f}" y="{base + 17}" text-anchor="middle">{month:%b}</text>')
    # The view box leaves 4px above and below the card, so cards that wrap onto a new line don't touch.
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -4 375 258" width="375" height="258" role="img" aria-label="{label}">
<style>
text{{font:11px -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;fill:{c["soft"]}}}
.k{{font-weight:600;fill:{c["ink"]}}}
.v{{font-size:13px;paint-order:stroke;stroke:{c["bg"]};stroke-width:5px}}
</style>
<rect x=".5" y=".5" width="374" height="249" rx="6" fill="{c["bg"]}" stroke="{c["line"]}"/>
<text class="k" x="20" y="33" style="font-size:15px">Contributions since {since}</text>
<text class="k" x="19" y="80" style="font-size:44px">{total:,}</text>
{chr(10).join(plot)}
<path stroke="{c["base"]}" d="M{left} {base}.5H{right}"/>
</svg>
'''


def fetch(start, now):
    variables = {"login": os.environ["GITHUB_REPOSITORY_OWNER"], "from": f"{start}T00:00:00Z", "to": f"{now:%Y-%m-%dT%H:%M:%SZ}"}
    request = urllib.request.Request(
        os.environ["GITHUB_GRAPHQL_URL"], json.dumps({"query": QUERY, "variables": variables}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json", "User-Agent": "contribution-months"})
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        sys.exit("GitHub's API refused: " + answer["errors"][0]["message"])
    weeks = answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(day["date"], day["contributionCount"]) for week in weeks for day in week["contributionDays"]]


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    months = by_month(fetch(by_month([], now)[0][0], now), now)
    folder = pathlib.Path("assets")
    folder.mkdir(exist_ok=True)
    for theme, colours in THEMES.items():
        (folder / f"activity-{theme}.svg").write_text(card(months, colours), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
