"""Draw the last year of GitHub contributions as weekly bars (light and dark SVG)."""
import datetime as dt
import json
import os
import pathlib
import urllib.request

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }"""

THEMES = {
    "dark": dict(bg="#0d1520", line="#223246", text="#eef4fa", mute="#93a7bc", bar="#ffb454"),
    "light": dict(bg="#f3f6f9", line="#c9d5e0", text="#13202e", mute="#4f6275", bar="#b85c00"),
}
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
LEFT, RIGHT, TOP, BASE = 56, 1144, 122, 244


def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-activity"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def plural(count, word):
    return f"{count:,} {word}{'' if count == 1 else 's'}"


def render(calendar, t):
    weeks = [w["contributionDays"] for w in calendar["weeks"]]
    totals = [sum(d["contributionCount"] for d in w) for w in weeks]
    active = sum(d["contributionCount"] > 0 for w in weeks for d in w)
    peak = max(totals)
    step = (RIGHT - LEFT) / len(weeks)
    width = step - 6
    summary = f"{plural(calendar['totalContributions'], 'contribution')} on {plural(active, 'day')}"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" role="img" aria-labelledby="t" font-family="{FONT}">',
        f'<title id="t">GitHub activity in the last 12 months: {summary}</title>',
        f'<rect x="1" y="1" width="1198" height="298" rx="14" fill="{t["bg"]}" stroke="{t["line"]}" stroke-width="2"/>',
        f'<text x="{LEFT}" y="58" font-size="28" font-weight="700" fill="{t["text"]}">{summary}</text>',
        f'<text x="{LEFT}" y="88" font-size="20" fill="{t["mute"]}">Contributions per week, last 12 months</text>',
        f'<path d="M{LEFT} {BASE}H{RIGHT}" stroke="{t["line"]}" stroke-width="2"/>',
    ]
    last_month, last_x, labelled = None, -99, False
    for i, (days, total) in enumerate(zip(weeks, totals)):
        x = LEFT + i * step + 3
        if total:
            h = max(6, (BASE - TOP) * total / peak)
            r = min(4, h)
            y = BASE - h
            out.append(
                f'<path d="M{x:.1f} {BASE}V{y + r:.1f}q0 -{r} {r} -{r}h{width - 2 * r:.1f}q{r} 0 {r} {r}V{BASE}z" fill="{t["bar"]}"/>'
            )
            if total == peak and not labelled:
                labelled = True
                out.append(f'<text x="{x + width / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-size="18" fill="{t["text"]}">{total}</text>')
        first = dt.date.fromisoformat(days[0]["date"])
        if first.month != last_month:
            # Skip a label that would touch the previous one or the right edge.
            if x - last_x > 48 and x < RIGHT - 36:
                out.append(f'<text x="{x:.1f}" y="274" font-size="18" fill="{t["mute"]}">{first:%b}</text>')
                last_x = x
            last_month = first.month
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    data = fetch(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"])
    for name, theme in THEMES.items():
        pathlib.Path(f"assets/activity-{name}.svg").write_text(render(data, theme), encoding="utf-8")
