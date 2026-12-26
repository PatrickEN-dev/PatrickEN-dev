"""Draws the last year of GitHub contributions as a 3D skyline (animated SVG).

Runs in GitHub Actions with only the Python standard library:
    GITHUB_TOKEN=... python scripts/skyline.py PatrickEN-dev dist
writes dist/contributions.svg (dark theme) and dist/contributions-light.svg
"""
import json, os, sys, urllib.request

W, H = 760, 296
WEEK, DAY = (11.7, 2.55), (-8.6, 5.6)      # screen step for one week / one day
ORIGIN = (98, 104)
TALLEST = 96
# (top, left side, right side) from quiet to busy days
THEMES = {
    "": {"text": "#e6edf3", "muted": "#8b949e", "shades": [
        ("#1c222b", "#151a21", "#181e26"), ("#35506f", "#1f3044", "#294059"), ("#4474a8", "#294766", "#355c87"),
        ("#5f9ade", "#38608c", "#4a7cb5"), ("#b0d4ff", "#6293c9", "#86b6ec")]},
    "-light": {"text": "#1f2328", "muted": "#59636e", "shades": [
        ("#eef1f4", "#dde2e8", "#e5e9ee"), ("#c3d9f2", "#94b3d6", "#abc6e5"), ("#8dbaea", "#5f8dbf", "#76a4d6"),
        ("#4f8fd6", "#2f649f", "#3f7aba"), ("#1f5fae", "#113d75", "#184f93")]},
}


def fetch(login, token):
    query = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"login": login}}).encode(),
        {"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": login})
    with urllib.request.urlopen(req, timeout=30) as r:
        cal = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]


def level(n):
    return 0 if n == 0 else 1 if n < 3 else 2 if n < 6 else 3 if n < 12 else 4


def pts(*p):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in p)


def draw(total, weeks, theme=""):
    t = THEMES[theme]
    peak = max(max(w) for w in weeks) or 1
    out = []
    for wi, week in enumerate(weeks):
        cells = []
        for di, n in enumerate(week):
            x = ORIGIN[0] + wi * WEEK[0] + di * DAY[0]
            y = ORIGIN[1] + wi * WEEK[1] + di * DAY[1]
            g = .86                                          # gap between buildings
            a = (x, y)                                       # back corner
            b = (x + WEEK[0] * g, y + WEEK[1] * g)           # right
            c = (b[0] + DAY[0] * g, b[1] + DAY[1] * g)       # front
            d = (x + DAY[0] * g, y + DAY[1] * g)             # left
            h = 2 if n == 0 else 9 + (TALLEST - 9) * (min(n, peak) / peak) ** .55
            top, left, right = t["shades"][level(n)]
            up = lambda p, k=h: (p[0], p[1] - k)
            faces = [(left, lambda k: pts(up(d, k), up(c, k), c, d)),
                     (right, lambda k: pts(up(c, k), up(b, k), b, c)),
                     (top, lambda k: pts(up(a, k), up(b, k), up(c, k), up(d, k)))]
            for color, f in faces:
                if n == 0:
                    cells.append(f'<polygon fill="{color}" points="{f(h)}"/>')
                else:                                        # grow once, left to right
                    t0, t1 = .1 + wi * .03, .8 + wi * .03
                    cells.append(f'<polygon fill="{color}" points="{f(h)}"><animate attributeName="points" dur="2.6s" '
                                 f'values="{f(0)};{f(0)};{f(h)};{f(h)}" keyTimes="0;{t0/2.6:.3f};{t1/2.6:.3f};1" '
                                 f'calcMode="spline" keySplines="0 0 1 1;.2 .8 .2 1;0 0 1 1"/></polygon>')
        shine = f'<animate attributeName="opacity" values="1;1;.45;1;1" keyTimes="0;{.02+wi/90:.3f};{.05+wi/90:.3f};{.09+wi/90:.3f};1" dur="9s" begin="3s" repeatCount="indefinite"/>'
        out.append(f"<g>{shine}{''.join(cells)}</g>")
    font = 'font-family="Inter,-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"'
    label = f"{total} contributions in the last year"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">'
            f"<title>{label}</title>{''.join(out)}"
            f'<text x="24" y="{H-44}" {font} font-size="30" font-weight="600" fill="{t["text"]}">{total}</text>'
            f'<text x="24" y="{H-22}" {font} font-size="14" fill="{t["muted"]}">contributions in the last year</text></svg>')


if __name__ == "__main__":
    login, folder = sys.argv[1], sys.argv[2]
    total, weeks = fetch(login, os.environ["GITHUB_TOKEN"])
    os.makedirs(folder, exist_ok=True)
    for theme in THEMES:
        with open(f"{folder}/contributions{theme}.svg", "w") as f:
            f.write(draw(total, weeks, theme))
    print(f"{total} contributions, {len(weeks)} weeks")
