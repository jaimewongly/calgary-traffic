"""The home screen icon (docs/icon-180.png for iPhone, icon-512.png for browser tabs): the map's own colours,
two roads crossing, one of them jammed on the way in. Run: .venv/Scripts/python scripts/make_icon.py"""
from pathlib import Path

from PIL import Image, ImageDraw

DOCS = Path(__file__).resolve().parents[1] / "docs"
N = 2048
BLUE, YELLOW, ORANGE, RED, INK = "#6fb1de", "#f5c518", "#f07a1c", "#ff4d63", "#1d2330"
im = Image.new("RGB", (N, N), INK)
d = ImageDraw.Draw(im)
u = N / 100


def road(pts, colour, w):
    p = [(x * u, y * u) for x, y in pts]
    r = w * u / 2
    d.line(p, fill=colour, width=int(w * u), joint="curve")
    for x, y in p:
        d.ellipse([x - r, y - r, x + r, y + r], fill=colour)


for pts in ([(-5, 22), (105, 22)], [(-5, 78), (105, 78)], [(20, -5), (20, 105)], [(80, -5), (80, 105)]):
    road(pts, "#2e3646", 4)                       # quiet side streets
road([(-10, 54), (30, 50), (110, 42)], BLUE, 13)   # the road that flows
road([(50, -10), (50, 46)], BLUE, 13)
road([(50, 110), (50, 90)], YELLOW, 13)            # the road that backs up
road([(50, 88), (50, 76)], ORANGE, 13)
road([(50, 74), (50, 52)], RED, 13)
for r, c in ((15, INK), (12, "#ffffff"), (5.5, RED)):
    d.ellipse([(50 - r) * u, (48 - r) * u, (50 + r) * u, (48 + r) * u], fill=c)
for s in (180, 512):
    im.resize((s, s), Image.LANCZOS).save(DOCS / f"icon-{s}.png", optimize=True)
