"""Generate an SVG from public GitHub API data. No third-party dependencies."""
from base64 import b64encode
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import json
import os
import urllib.request
from urllib.parse import quote
from xml.etree import ElementTree

USER = "azoakhil-ix"
DEST = Path(__file__).resolve().parents[1] / "assets/activity.svg"
API = "https://api.github.com"
FONT = "VT323, Liberation Mono, Courier New, Courier, monospace"
COLORS = ["#132d1d", "#09552d", "#08793a", "#20ad48", "#40df59"]
LANG_COLORS = ["#40df59", "#20ad48", "#08793a", "#a3ee97", "#648e75"]


def terminal_style():
    # GitHub displays SVGs as images, so external font requests cannot be relied on.
    font = Path(__file__).resolve().parents[1] / "assets/fonts/VT323.woff"
    data = b64encode(font.read_bytes()).decode("ascii")
    return ('<style>@font-face{font-family:VT323;size-adjust:140%;'
            f'src:url(data:font/woff;base64,{data}) format("woff")}}'
            'text{font-weight:400}</style>')


def request(path, *, token=None, payload=None):
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "azoakhil-ix-profile", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(payload).encode() if payload is not None else None
    if body:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def public_languages(token=None):
    # Filter before requesting language counts, even when authenticated.
    counts = Counter()
    repos = []
    for page in range(1, 101):
        batch = request(f"/users/{USER}/repos?type=owner&per_page=100&page={page}", token=token)
        if not isinstance(batch, list):
            raise ValueError("Unexpected repository response")
        repos.extend(r for r in batch if not r["private"] and not r["fork"] and r["name"] != USER)
        if len(batch) < 100:
            break
    for repo in repos:
        counts.update(request(f"/repos/{USER}/{quote(repo['name'], safe='')}/languages", token=token))
    return len(repos), counts


def contribution_calendar(token):
    if not token:
        return None
    query = """query($login:String!) {
      user(login:$login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date weekday contributionCount contributionLevel } }
          }
        }
      }
    }"""
    result = request("/graphql", token=token, payload={"query": query, "variables": {"login": USER}})
    if result.get("errors"):
        raise RuntimeError("Contribution calendar unavailable with current token")
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def svg_text(x, y, value, size=13, color="#c3e6c6", weight="400", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')


def render(repo_count, languages, calendar):
    from math import log1p

    weeks = calendar["weeks"]
    counts = [day["contributionCount"] for week in weeks for day in week["contributionDays"]]
    total = calendar["totalContributions"]
    if not counts or sum(counts) != total:
        raise ValueError("Incomplete contribution calendar")
    streak = longest = 0
    for count in counts:
        streak = streak + 1 if count else 0
        longest = max(longest, streak)

    green, muted = "#72eb86", "#a0c4aa"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="860" height="598" viewBox="0 0 860 598" font-family="{FONT}">',
           terminal_style(),
           f'<title>About Akhil · {total} contributions in the past year</title>',
           '<rect width="860" height="598" rx="0" fill="#071109"/>']

    def box(x, y, w, h, color, radius=2):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>')

    def heading(x, y, title):
        out.append(svg_text(x, y, title, 18, green))

    heading(24, 33, "akhil@linux:~$ cat about.txt")
    out.append(svg_text(24, 67, "I want to make computing faster, more efficient and more secure.", 18))
    out.append(svg_text(24, 98, "I work with C++, Python, Linux and Git.", 18))

    heading(24, 161, "activity")
    out.append(svg_text(136, 161, "past year / log scale", 15, muted))
    stats = [("Total", total), ("Days", sum(map(bool, counts))),
             ("Peak/day", max(counts)), ("Streak", longest), ("Repos", repo_count)]
    scale = max(1, max(log1p(n) for _, n in stats))
    for i, (label, n) in enumerate(stats):
        x = 49 + 79*i
        bars = max(int(bool(n)), round(10*log1p(n)/scale))
        for j in range(bars):
            for k in range(3):
                box(x-17+k*12, 326-j*13, 10, 11, COLORS[1+j//3])
        out.extend([svg_text(x, 327-bars*13, n, 17, anchor="middle"),
                    svg_text(x, 362, label, 15, muted, anchor="middle")])

    heading(455, 161, "languages")
    out.append(svg_text(607, 161, "by source bytes", 15, muted))
    size = sum(languages.values())
    if size:
        groups = languages.most_common(4)
        remainder = size - sum(n for _, n in groups)
        if remainder:
            groups.append(("Other", remainder))
        start = cumulative = 0
        for i, (name, n) in enumerate(groups):
            cumulative += n
            end = round(100*cumulative/size)
            color = LANG_COLORS[i]
            for cell in range(start, end):
                box(455+cell%10*16, 187+cell//10*16, 14, 14, color)
            start = end
            y = 203+32*i
            box(636, y-12, 12, 12, color)
            label = name if len(name) <= 11 else name[:10] + "…"
            out.extend([svg_text(657, y, label, 16),
                        svg_text(840, y, f"{100*n/size:.1f}%", 16, anchor="end")])
        out.append(svg_text(455, 368, "1 square ≈ 1%", 13, muted))
    else:
        out.append(svg_text(455, 221, "No language data available", 15, muted))

    heading(24, 437, "contributions")
    out.append(svg_text(836, 437, f"{total} contributions · past year", 15, muted, anchor="end"))
    levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    for w, week in enumerate(weeks):
        for day in week["contributionDays"]:
            x, y = 24+15*w, 456+15*day["weekday"]
            color = COLORS[levels.index(day["contributionLevel"])]
            title = escape(f"{day['date']}: {day['contributionCount']} contributions")
            out.append(f'<rect x="{x}" y="{y}" width="13" height="13" rx="2" fill="{color}"><title>{title}</title></rect>')
    out.append(svg_text(24, 582, "Updated " + datetime.now(timezone.utc).date().isoformat() + " UTC", 13, muted))
    out.append(svg_text(668, 582, "Less", 13, muted))
    for i, color in enumerate(COLORS):
        box(710+17*i, 570, 13, 13, color)
    out.append(svg_text(836, 582, "More", 13, muted, anchor="end"))
    return "\n".join(out + ["</svg>", ""])


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Run the GitHub Actions workflow to refresh the calendar.")
    calendar = contribution_calendar(token)
    if not calendar or not calendar["weeks"]:
        raise ValueError("Missing contribution calendar")
    repo_count, languages = public_languages(token)
    graphic = render(repo_count, languages, calendar)
    ElementTree.fromstring(graphic)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(graphic, encoding="utf-8")


if __name__ == "__main__":
    main()
