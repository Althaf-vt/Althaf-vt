"""Draw a GitHub-style contribution calendar as assets/contributions.svg."""
import datetime as dt
import json
import os
import urllib.request

USER = os.environ.get("GH_USER", "Althaf-vt")
OUT = "assets/contributions.svg"
COLORS = {"NONE": "#161b22", "FIRST_QUARTILE": "#0e4429", "SECOND_QUARTILE": "#006d32",
          "THIRD_QUARTILE": "#26a641", "FOURTH_QUARTILE": "#39d353"}
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions
    weeks { contributionDays { date weekday contributionCount contributionLevel } } } } } }"""


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": "bearer " + os.environ["TOKEN"]})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise SystemExit(data["errors"])
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def text(x, y, value, color="#e6edf3", size=12):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{value}</text>'


def square(x, y, color, title=""):
    tip = f"<title>{title}</title>" if title else ""
    return f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{color}">{tip}</rect>'


def draw(calendar):
    weeks = calendar["weeks"]
    left, top, step = 48, 64, 15
    width = left + len(weeks) * step + 16
    height = top + 7 * step + 36
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="8" '
        'fill="#0d1117" stroke="#30363d"/>',
        text(16, 28, f'{calendar["totalContributions"]:,} contributions in the last year', size=15),
    ]
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(text(16, top + row * step + 10, name))

    month, label_x = None, -100
    for column, week in enumerate(weeks):
        x = left + column * step
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != month:
            # Skip a label that would collide with the previous one or run off the edge.
            stub = column == 0 and len(weeks) > 2 and dt.date.fromisoformat(
                weeks[2]["contributionDays"][0]["date"]).month != first.month
            if not stub and x - label_x >= 30 and column < len(weeks) - 1:
                parts.append(text(x, top - 10, first.strftime("%b")))
                label_x = x
            month = first.month
        for day in week["contributionDays"]:
            parts.append(square(x, top + day["weekday"] * step,
                                COLORS[day["contributionLevel"]],
                                f'{day["contributionCount"]} on {day["date"]}'))

    y = top + 7 * step + 10
    legend = width - 150
    parts.append(text(legend, y + 10, "Less", "#8b949e"))
    for i, color in enumerate(COLORS.values()):
        parts.append(square(legend + 32 + i * step, y, color))
    parts.append(text(legend + 110, y + 10, "More", "#8b949e"))
    parts.append("</svg>")
    return "\n".join(parts)


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as file:
        file.write(draw(fetch()))