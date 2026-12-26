"""Draws the last year of GitHub contributions as a 3D skyline (animated SVG).

Runs in GitHub Actions with only the Python standard library:
    GITHUB_TOKEN=... python scripts/skyline.py PatrickEN-dev dist/skyline.svg
"""
import json, os, sys, urllib.request

W, H = 760, 306
WEEK, DAY = (11.7, 2.55), (-8.6, 5.6)      # screen step for one week / one day
ORIGIN = (98, 104)
TALLEST = 96
# (top, left side, right side) from quiet to busy days
SHADES = [("#1b2430", "#131a23", "#161e28"), ("#0f6b2f", "#08401b", "#0b5223"),
          ("#12913d", "#0a5524", "#0e6f2f"), ("#1fc254", "#0f7431", "#159441"),
          ("#4dff7c", "#1c9c43", "#2bc75b")]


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


def draw(total, weeks):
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
            top, left, right = SHADES[level(n)]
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
    font = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'
    label = f"{total} contributions in the last year"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">'
            f"<title>{label}</title>"
            f'<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="12" fill="#0d1117" stroke="#1f6f35" stroke-width="1.5"/>'
            f'{"".join(out)}'
            f'<text x="34" y="{H-52}" {font} font-size="30" font-weight="700" fill="#00ff41">{total}</text>'
            f'<text x="34" y="{H-28}" {font} font-size="15" fill="#8b949e">contributions in the last year</text></svg>')


if __name__ == "__main__":
    login, path = sys.argv[1], sys.argv[2]
    total, weeks = fetch(login, os.environ["GITHUB_TOKEN"])
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        f.write(draw(total, weeks))
    print(f"{total} contributions, {len(weeks)} weeks")
