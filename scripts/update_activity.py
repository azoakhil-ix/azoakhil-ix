"""Generate an SVG from public GitHub API data. No third-party dependencies."""
from collections import Counter
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path
import json
import os
import urllib.request

USER = "azoakhil-ix"
DEST = Path("assets/activity.svg")
API = "https://api.github.com"
FONT = "ui-monospace, SFMono-Regular, Consolas, monospace"
COLORS = ["#243d35", "#1e654b", "#258c60", "#34bc7d", "#63efa9"]
LANG_COLORS = ["#63efa9", "#73d3e9", "#e6c47c", "#c6a2ee", "#8bb3a0"]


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


def public_languages():
    # Unauthenticated by design: no private repository content is collected.
    counts = Counter()
    repos = []
    for page in range(1, 101):
        batch = request(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
        if not isinstance(batch, list):
            raise ValueError("Unexpected repository response")
        repos.extend(r for r in batch if not r["private"] and not r["fork"] and r["name"] != USER)
        if len(batch) < 100:
            break
    for repo in repos:
        from urllib.parse import quote
        counts.update(request(f"/repos/{USER}/{quote(repo['name'], safe='')}/languages"))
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


def svg_text(x, y, value, size=13, color="#deede5", weight="400", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')


def render(repo_count, languages, calendar):
    height = 278 if calendar else 232
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="860" height="{height}" viewBox="0 0 860 {height}" role="img" aria-labelledby="t d">',
             '<title id="t">GitHub statistics</title>',
             '<desc id="d">Public non-fork repository language breakdown and GitHub contribution calendar where available.</desc>',
             f'<rect x="1" y="1" width="858" height="{height-2}" rx="15" fill="#101b19" stroke="#2c4a41"/>',
             f'<g font-family="{FONT}">',
             svg_text(24, 34, "Public repository languages", 17, "#63efa9", "700"),
             svg_text(836, 34, f"{repo_count} repositories", 12, "#8aaba1", anchor="end"),
             svg_text(24, 52, "By source bytes · owned, non-fork repositories · excludes this profile", 11, "#8aaba1")]
    total = sum(languages.values())
    if total:
        top = languages.most_common(4)
        other = total - sum(n for _, n in top)
        if other:
            top.append(("Other", other))
        x = 24.0
        for i, (lang, n) in enumerate(top):
            width = 812 * n / total
            color = LANG_COLORS[i]
            parts.append(f'<rect x="{x:.2f}" y="66" width="{width:.2f}" height="12" fill="{color}"/>')
            x += width
        for i, (lang, n) in enumerate(top):
            x = 24 + 162 * i
            label = lang if len(lang) <= 16 else lang[:15] + "…"
            parts.extend([f'<circle cx="{x+4}" cy="95" r="4" fill="{LANG_COLORS[i]}"/>',
                          svg_text(x+15, 99, label, 11),
                          svg_text(x+15, 115, f"{100*n/total:.1f}%", 11, "#8aaba1")])
    else:
        parts.append(svg_text(24, 86, "No language data reported by GitHub.", 13, "#8aaba1"))
    parts.append('<path d="M24 134H836" stroke="#2c4a41"/>')
    parts.append(svg_text(24, 160, "Contribution activity", 17, "#63efa9", "700"))
    if calendar:
        parts.append(svg_text(836, 160, f"{calendar['totalContributions']} contributions · past year", 12, "#8aaba1", anchor="end"))
        weeks = calendar["weeks"]
        level = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
                 "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
        for w, week in enumerate(weeks[-54:]):
            for day in week["contributionDays"]:
                x = 24 + 15 * w
                y = 176 + 11 * int(day["weekday"])
                color = COLORS[level.get(day["contributionLevel"], 0)]
                title = escape(f"{day['date']}: {day['contributionCount']} contributions")
                parts.append(f'<rect x="{x}" y="{y}" width="12" height="8" rx="2" fill="{color}"><title>{title}</title></rect>')
        parts.append(svg_text(24, 263, "Updated " + datetime.now(timezone.utc).date().isoformat() + " UTC", 10, "#8aaba1"))
        parts.append(svg_text(722, 263, "Less", 10, "#8aaba1"))
        for i, color in enumerate(COLORS):
            parts.append(f'<rect x="{753+12*i}" y="254" width="9" height="9" rx="1" fill="{color}"/>')
        parts.append(svg_text(836, 263, "More", 10, "#8aaba1", anchor="end"))
    else:
        parts.extend([svg_text(24, 184, "Calendar unavailable to the workflow token; see the native GitHub graph below.", 12, "#8aaba1"),
                      svg_text(24, 211, "Languages updated " + datetime.now(timezone.utc).date().isoformat() + " UTC", 10, "#8aaba1")])
    parts.append("</g></svg>")
    return "\n".join(parts) + "\n"


def main():
    repo_count, languages = public_languages()
    try:
        calendar = contribution_calendar(os.environ.get("GITHUB_TOKEN"))
    except Exception as exc:
        print(f"Calendar unavailable ({type(exc).__name__}); rendering verified language data only.")
        calendar = None
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(render(repo_count, languages, calendar), encoding="utf-8")


if __name__ == "__main__":
    main()
