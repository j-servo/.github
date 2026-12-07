"""Build the brand SVGs for the J. SERVO GitHub profiles: the organisation and the founder's own.

Run from the repository root:
    python3 scripts/build_sections.py                    # organisation profile -> profile/assets
    python3 scripts/build_sections.py --personal DIR     # also the founder profile -> DIR

Brand source: the J. Servo design system (colour tokens, Syne and Open Sans, the pill, the flat mark and lockups
in scripts/brand). An SVG shown through <img> cannot load web fonts, so each file embeds a subset of the fonts it
uses (scripts/fonts, SIL Open Font License). Every animation's first keyframe is the resting look, and
prefers-reduced-motion stops them all. Every figure in the copy is the one jservo.com/case-studies/ publishes.
"""
import argparse
import base64
import io
import json
import os
import re
from html import escape

from fontTools import subset as ftsubset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "scripts", "fonts")
BRAND_DIR = os.path.join(ROOT, "scripts", "brand")
OUT = os.path.join(ROOT, "profile", "assets")
with open(os.path.join(ROOT, "scripts", "simple_icons.json"), encoding="utf-8") as _fh:
    SI = json.load(_fh)
REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"

CYAN, PURPLE, ORANGE, GREEN = "#20AACF", "#804199", "#F77E11", "#0A9181"
THEMES = {
    "dark": {"ground": "#0D1015", "raised": "#12161D", "panel": "#1A2130", "hair": "#212836", "ink": "#F7F7F7",
                 "muted": "#94A3B8", "ptext": "#B98BD0", "atext": "#20AACF", "otext": "#F77E11", "gtext": "#2DB89F",
                 "fade_top": "#151A23", "fade_bot": "#0F1319", "grid_ink": "#FFFFFF", "grid_op": ".045", "hi_op": ".05",
                 "cta_ink": "#FFFFFF", "glow_op": ".95", "glow_sd": 9, "page": "#0D1117", "lockup": "jservo-lockup-on-dark.svg"},
    "light": {"ground": "#FFFFFF", "raised": "#F6F4F9", "panel": "#ECE8F2", "hair": "#DDD8E5", "ink": "#1A2130",
                  "muted": "#5A6273", "ptext": "#804199", "atext": "#07657F", "otext": "#9A4407", "gtext": "#066B5E",
                  "fade_top": "#FBFAFD", "fade_bot": "#F3F0F7", "grid_ink": "#1A2130", "grid_op": ".05", "hi_op": ".9",
                  "cta_ink": PURPLE, "glow_op": ".45", "glow_sd": 7, "page": "#FFFFFF", "lockup": "jservo-lockup-on-light.svg"},
}


# --------------------------------------------------------------------------- fonts
class Face:
    """One static weight of a brand font: measures text and embeds subsets of itself."""

    def __init__(self, file, wght):
        font = instantiateVariableFont(TTFont(os.path.join(FONT_DIR, file), recalcTimestamp=False), {"wght": wght})
        font.flavor = None
        buf = io.BytesIO()
        font.save(buf)
        self.data = buf.getvalue()
        self.upm = font["head"].unitsPerEm
        self.cmap = font.getBestCmap()
        self.hmtx = font["hmtx"].metrics

    def width(self, s, size, ls=0):
        units = sum(self.hmtx[self.cmap.get(ord(c), ".notdef")][0] for c in s)
        return units * size / self.upm + ls * max(len(s) - 1, 0)

    def woff2_b64(self, chars):
        font = TTFont(io.BytesIO(self.data), recalcTimestamp=False)
        opts = ftsubset.Options()
        opts.flavor = "woff2"
        opts.hinting = False
        sub = ftsubset.Subsetter(opts)
        sub.populate(text="".join(sorted(chars)))
        sub.subset(font)
        buf = io.BytesIO()
        font.save(buf)
        return base64.b64encode(buf.getvalue()).decode()


FACES = {"s6": Face("Syne-Variable.woff2", 600), "s7": Face("Syne-Variable.woff2", 700),
         "s8": Face("Syne-Variable.woff2", 800), "o4": Face("OpenSans-Variable.woff2", 400),
         "o6": Face("OpenSans-Variable.woff2", 600)}


def e(s):
    return escape(s, quote=True)


def wrap(s, face, size, width, ls=0):
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if not cur or FACES[face].width(trial, size, ls) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + ([cur] if cur else [])


# --------------------------------------------------------------------------- icons (24-unit outline set)
def ring(cx, cy, r):
    return f"M{cx - r} {cy}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"


ICONS = {
    "globe": ring(12, 12, 9) + "M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9M12 3c-2.5 2.6-3.8 5.6-3.8 9s1.3 6.4 3.8 9",
    "layers": "M12 3 21 8 12 13 3 8ZM3 12.5l9 5 9-5M3 16.5l9 5 9-5",
    "briefcase": "M4 8h16v11H4ZM9 8V5.5h6V8M4 13h16",
    "route": ring(5, 18, 2) + ring(19, 6, 2) + "M7 18h6.5a3.5 3.5 0 0 0 0-7h-3a3.5 3.5 0 0 1 0-7H17",
    "bulb": "M9.5 18h5M10.5 21h3M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2v.1h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3Z",
    "linkedin": "M4 4h16v16H4ZM8 10.5V16M8 7.6v.1M11.5 16v-5.5M11.5 13c0-1.7 1-2.6 2.3-2.6s2.2.9 2.2 2.6V16",
    "mail": "M3.5 6h17v12h-17ZM4 7l8 6 8-6",
    "calendar": "M4 6h16v14H4ZM4 10h16M8 3.5v4M16 3.5v4",
    "user": ring(12, 8, 4) + "M4.5 20c1-3.6 4-5.5 7.5-5.5s6.5 1.9 7.5 5.5",
    "award": ring(12, 9, 5) + "M8.6 13.2 7 21l5-2.5 5 2.5-1.6-7.8",
    "code": "M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 5l-3 14",
    "arrow": "M5 12h14M13 6l6 6-6 6",
    "check": "M5 12.5l4.5 4.5L19 7.5",
    "agents": ring(12, 5, 2.2) + ring(5, 18, 2.2) + ring(19, 18, 2.2) + "M10.9 7 6.2 16M13.1 7l4.7 9M7.2 18h9.6",
    "flow": "M3 5h7v6H3ZM14 13h7v6h-7ZM10 8h4.5a2 2 0 0 1 2 2v3M14.5 11l2 2 2-2",
    "database": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3ZM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    "shield": "M12 3l7.5 3v5.5c0 4.6-3.1 8.3-7.5 9.5-4.4-1.2-7.5-4.9-7.5-9.5V6ZM9.5 11.5h5v4h-5ZM10.5 11.5v-1.3a1.5 1.5 0 0 1 3 0v1.3",
    "clipboard": "M8 4.5H6v16h12v-16h-2M8.5 3h7v3h-7ZM8.5 13l2.5 2.5 4.5-5",
    "trend": "M3.5 20.5h17M5 16l5-5 3.5 3.5L20 7M15.5 7H20v4.5",
    "eye": "M2.5 12s3.5-6.5 9.5-6.5 9.5 6.5 9.5 6.5-3.5 6.5-9.5 6.5S2.5 12 2.5 12Z" + ring(12, 12, 3),
    "sliders": "M5 4v16M12 4v16M19 4v16M3 8h4M10 15h4M17 10h4",
    "lock": "M6 11h12v9H6ZM8.5 11V8a3.5 3.5 0 0 1 7 0v3",
    "nodes": "M4 5h6v4H4ZM14 5h6v4h-6ZM9 15h6v4H9ZM7 9v3h10V9M12 12v3",
    "palette": "M12 3a9 9 0 0 0 0 18c1.4 0 1.8-1.1 1.2-2-.6-.9-.3-2.2 1-2.2H17a4 4 0 0 0 4-4c0-5.5-4-9.8-9-9.8Z"
               + ring(7.5, 11, 1.2) + ring(11, 7, 1.2) + ring(16, 8.5, 1.2),
    "terminal": "M3.5 5h17v14h-17ZM7.5 10l2.5 2-2.5 2M12.5 14.5h4",
    "envelope": "M3.5 6h17v12h-17ZM4 7l8 6 8-6M7 15h4",
    "cap": "M2.5 9 12 4.5 21.5 9 12 13.5ZM6.5 11v4.5c1.6 1.4 3.4 2 5.5 2s3.9-.6 5.5-2V11M21.5 9v5",
}


# --------------------------------------------------------------------------- the document
class Doc:
    def __init__(self, w, h, t, label):
        self.w, self.h, self.t, self.label = w, h, t, label
        self.b, self.css, self.used = [], [], {}
        self.defs = [
            (f'<linearGradient id="cf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["fade_top"]}"/>'
            f'<stop offset="1" stop-color="{t["fade_bot"]}"/></linearGradient>'),
            (f'<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" '
            f'stroke="{t["grid_ink"]}" stroke-opacity="{t["grid_op"]}"/></pattern>'),
            (f'<filter id="glow" x="-20%" y="-80%" width="140%" height="260%"><feDropShadow dx="0" dy="2" '
            f'stdDeviation="{t["glow_sd"]}" flood-color="{PURPLE}" flood-opacity="{t["glow_op"]}"/></filter>'),
        ]

    def add(self, *parts):
        self.b.extend(parts)

    def text(self, x, y, s, face, size, fill, anchor="start", ls=0, cls="", style="", op=1):
        self.used.setdefault(face, set()).update(s)
        extra = (f' text-anchor="{anchor}"' if anchor != "start" else "") + (f' letter-spacing="{ls}"' if ls else "")
        extra += (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
        extra += f' fill-opacity="{op}"' if op != 1 else ""
        self.b.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="F{face}, Arial, sans-serif" font-size="{size}" '
                      f'fill="{fill}"{extra}>{e(s)}</text>')
        return FACES[face].width(s, size, ls)

    def para(self, x, y, s, face, size, fill, width, lh, **kw):
        lines = wrap(s, face, size, width, kw.get("ls", 0))
        for i, line in enumerate(lines):
            self.text(x, y + i * lh, line, face, size, fill, **kw)
        return y + (len(lines) - 1) * lh

    def icon(self, name, x, y, size, color, sw=1.75, cls="", style=""):
        k = size / 24
        c = f' class="{cls}"' if cls else ""
        st = f' style="{style}"' if style else ""
        self.add(f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.4f})"><g{c}{st}><path d="{ICONS[name]}" '
                 f'fill="none" stroke="{color}" stroke-width="{sw / k:.2f}" stroke-linecap="round" '
                 f'stroke-linejoin="round"/></g></g>')

    def logo(self, name, x, y, size, color, op=1):
        k = size / 24
        self.add(f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.4f})"><path d="{SI[name]}" fill="{color}" '
                 f'fill-opacity="{op}"/></g>')

    def card(self, x, y, w, h, rx=18, delay=None):
        t = self.t
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#cf)"/>',
                 f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="none" stroke="{t["hair"]}"/>',
                 f'<path d="M{x + rx} {y + 1}H{x + w - rx}" stroke="#FFFFFF" stroke-opacity="{t["hi_op"]}"/>')
        if delay is not None:
            self.add(f'<rect class="hl" style="animation-delay:{delay:.2f}s" x="{x + .5}" y="{y + .5}" width="{w - 1}" '
                     f'height="{h - 1}" rx="{rx}" fill="none" stroke="{CYAN}" stroke-width="1.5"/>')

    def panel(self, rx=22):
        t = self.t
        self.add(f'<rect width="{self.w}" height="{self.h}" rx="{rx}" fill="{t["ground"]}"/>',
                 f'<rect width="{self.w}" height="{self.h}" rx="{rx}" fill="url(#grid)"/>',
                 f'<rect x=".5" y=".5" width="{self.w - 1}" height="{self.h - 1}" rx="{rx}" fill="none" stroke="{t["hair"]}"/>')
        for x, y, sx, sy in ((18, 18, 1, 1), (self.w - 18, 18, -1, 1), (18, self.h - 18, 1, -1),
                             (self.w - 18, self.h - 18, -1, -1)):
            self.add(f'<path d="M{x} {y + 12 * sy}V{y}H{x + 12 * sx}" fill="none" stroke="{t["muted"]}" '
                     f'stroke-opacity=".45"/>')

    def chip(self, x, y, label, color, h=26, size=12, anchor="start"):
        w = FACES["s7"].width(label, size, 1.6) + 26
        x0 = x - w if anchor == "end" else x
        self.add(f'<rect x="{x0:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="{color}" fill-opacity=".08" '
                 f'stroke="{color}" stroke-opacity=".55"/>')
        self.text(x0 + 13, y + h / 2 + size * .36, label, "s7", size, color, ls=1.6)
        return w

    def nested(self, file, x, y, h):
        with open(os.path.join(BRAND_DIR, file), encoding="utf-8") as fh:
            src = fh.read()
        vb = re.search(r'viewBox="([^"]+)"', src).group(1)
        vw, vh = (float(v) for v in vb.split()[2:])
        inner = re.sub(r"(?s)^.*?<svg[^>]*>|</svg>\s*$", "", src)
        inner = re.sub(r"(?s)<title>.*?</title>", "", inner)
        w = vw * h / vh
        self.add(f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="{vb}">{inner}</svg>')
        return w

    def render(self):
        faces = "".join(f"@font-face{{font-family:F{k};src:url(data:font/woff2;base64,{FACES[k].woff2_b64(c)}) "
                        f"format('woff2')}}" for k, c in sorted(self.used.items()))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} '
                f'{self.h}" role="img" aria-label="{e(self.label)}">\n<title>{e(self.label)}</title>\n<style>{faces}\n'
                + "\n".join(self.css) + f"\n{REDUCED}\n</style>\n<defs>" + "".join(self.defs) + "</defs>\n"
                + "\n".join(self.b) + "\n</svg>\n")


CSS_HL = ".hl{stroke-opacity:0;animation:hl 10s ease-in-out infinite}" \
         "@keyframes hl{0%,14%,100%{stroke-opacity:0}6%{stroke-opacity:.7}}"


# --------------------------------------------------------------------------- org hero
def hero(t):
    d = Doc(1280, 440, t, "J. SERVO, Your AI Partner in Business. Achieve More With Less: AI agents, n8n automation, "
                          "WhatsApp AI and custom ERP for startups and SMEs in Egypt and the GCC.")
    d.defs.append('<linearGradient id="gm" x1="0" x2="1"><stop offset=".25" stop-color="#fff" stop-opacity=".25"/>'
                  '<stop offset=".7" stop-color="#fff"/></linearGradient><mask id="gmask"><rect width="1280" height="440" '
                  'fill="url(#gm)"/></mask>')
    d.css += [CSS_HL,
              (".pulse{stroke-dasharray:46 900;stroke-dashoffset:46;animation:pulse 5s cubic-bezier(.45,0,.55,1) infinite}"
              "@keyframes pulse{0%{stroke-dashoffset:46}70%,100%{stroke-dashoffset:-560}}"),
              (".ign{stroke-opacity:0;animation:ign 5s ease-in-out infinite}"
              "@keyframes ign{0%,100%{stroke-opacity:0}6%,16%{stroke-opacity:.95}30%{stroke-opacity:0}}"),
              (".w{opacity:0;animation:w 15s ease-in-out infinite}.w0{opacity:1}"
              "@keyframes w{0%,17%{opacity:1;transform:none}19.5%,97.5%{opacity:0;transform:translateY(-8px)}"
              "100%{opacity:1;transform:none}}")]
    W, H = d.w, d.h
    d.add(f'<rect width="{W}" height="{H}" rx="24" fill="{t["ground"]}"/>',
          f'<rect width="{W}" height="{H}" rx="24" fill="url(#grid)" mask="url(#gmask)"/>',
          f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="24" fill="none" stroke="{t["hair"]}"/>')
    d.nested(t["lockup"], 72, 60, 84)
    d.text(74, 200, "AI AGENTS  ·  AUTOMATION  ·  ERP", "s7", 16, t["ptext"], ls=2.6)
    d.text(70, 256, "Achieve More With Less", "s7", 48, t["ink"])
    d.para(73, 302, "AI agents, n8n automation, WhatsApp AI and custom ERP for startups and SMEs in Egypt and the GCC.",
           "o4", 21, t["muted"], 600, 31)
    # rotating "we build" line
    d.add(f'<rect x="72" y="350" width="372" height="46" rx="23" fill="{t["raised"]}" stroke="{t["hair"]}"/>')
    d.text(96, 379, "WE BUILD", "s7", 13, t["muted"], ls=2.2)
    d.add(f'<path d="M180 364v18" stroke="{t["hair"]}" stroke-width="1.5"/>')
    words = ["AI agents", "n8n automations", "WhatsApp AI", "AI-integrated ERP", "Private RAG", "Voice agents"]
    for i, word in enumerate(words):
        d.text(198, 380, word, "s7", 19, t["atext"], cls=f"w w{i}", style=f"animation-delay:{i * 2.5:.1f}s")
    # the request path: WhatsApp -> AI agent -> ERP
    left = [("WHATSAPP", 120), ("WEB", 210), ("VOICE", 300)]
    right = [("N8N", 120), ("RAG", 210), ("ERP", 300)]
    lx, cx, rx = 790, 992, 1170
    for _, y in left:
        d.add(f'<path d="M850 {y} C886 {y} 880 210 917 210" fill="none" stroke="{t["muted"]}" stroke-opacity=".5" '
              f'stroke-width="1.5"/>')
    for _, y in right:
        d.add(f'<path d="M1067 210 C1092 210 1088 {y} 1120 {y}" fill="none" stroke="{t["muted"]}" stroke-opacity=".5" '
              f'stroke-width="1.5"/>')
    path = "M850 120 C886 120 880 210 917 210 L1067 210 C1092 210 1088 300 1120 300"
    d.add(f'<path d="{path}" fill="none" stroke="{CYAN}" stroke-width="1.5"/>',
          f'<path class="pulse" d="{path}" fill="none" stroke="{CYAN}" stroke-width="4" stroke-linecap="round"/>')

    def node(label, x, y, w, h, hot, delay=0.0):
        d.add(f'<rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" rx="{h / 2}" fill="{t["raised"]}" '
              f'stroke="{CYAN if hot else t["hair"]}" stroke-opacity="{.7 if hot else 1}" stroke-width="1.5"/>')
        if hot:
            d.add(f'<rect class="ign" style="animation-delay:{delay:.2f}s" x="{x - w / 2 - 4}" y="{y - h / 2 - 4}" '
                  f'width="{w + 8}" height="{h + 8}" rx="{h / 2 + 4}" fill="none" stroke="{CYAN}" stroke-width="1.5"/>')
        d.text(x, y + 5, label, "s7", 14, t["ink"] if hot else t["muted"], anchor="middle", ls=1.8)

    for label, y in left:
        node(label, lx, y, 120, 40, label == "WHATSAPP", 0.0)
    node("AI AGENT", cx, 210, 150, 52, True, 1.4)
    for label, y in right:
        node(label, rx, y, 100, 40, label == "ERP", 2.9)
    d.text(1230, 396, "FIG. 01  ·  ONE REQUEST, FROM WHATSAPP TO THE ERP", "s6", 12, t["muted"], anchor="end", ls=2)
    return d.render()


# --------------------------------------------------------------------------- personal hero
def hero_personal(t):
    d = Doc(1280, 440, t, "Yousef Ali, Founder and Lead AI Architect at J. SERVO LLC. I help startups and SMEs achieve "
                          "more, with less.")
    d.defs.append('<linearGradient id="gm" x1="0" x2="1"><stop offset=".3" stop-color="#fff" stop-opacity=".2"/>'
                  '<stop offset=".75" stop-color="#fff"/></linearGradient><mask id="gmask"><rect width="1280" height="440" '
                  'fill="url(#gm)"/></mask>')
    d.css += [(".orb{transform-origin:1040px 214px;animation:orb 40s linear infinite}"
              ".orb2{transform-origin:1040px 214px;animation:orb 64s linear infinite reverse}"
              "@keyframes orb{to{transform:rotate(360deg)}}")]
    W, H = d.w, d.h
    d.add(f'<rect width="{W}" height="{H}" rx="24" fill="{t["ground"]}"/>',
          f'<rect width="{W}" height="{H}" rx="24" fill="url(#grid)" mask="url(#gmask)"/>',
          f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="24" fill="none" stroke="{t["hair"]}"/>')
    d.text(76, 112, "FOUNDER & LEAD AI ARCHITECT  ·  J. SERVO LLC", "s7", 16, t["ptext"], ls=2.6)
    d.text(70, 196, "Yousef Ali", "s8", 82, t["ink"])
    d.para(76, 246, "I help startups and SMEs achieve more, with less: AI agents, n8n automation, WhatsApp AI and "
                    "AI-integrated ERP, in Egypt and the GCC.", "o4", 22, t["muted"], 640, 33)
    x = 76
    for label, col in (("15+ YEARS IN ENTERPRISE IT", t["atext"]), ("ENGLISH  ·  ARABIC", t["ptext"]),
                       ("NEW CAIRO, EGYPT", t["gtext"])):
        x += d.chip(x, 340, label, col, h=34, size=13) + 12
    # the mark, with engineering orbits around it
    cx, cy = 1040, 214
    d.add(f'<circle cx="{cx}" cy="{cy}" r="150" fill="none" stroke="{t["muted"]}" stroke-opacity=".35" '
          f'stroke-dasharray="2 7"/>',
          f'<circle cx="{cx}" cy="{cy}" r="186" fill="none" stroke="{t["hair"]}"/>')
    for a in range(0, 360, 15):
        ln = 10 if a % 45 == 0 else 5
        d.add(f'<line x1="{cx}" y1="{cy - 186}" x2="{cx}" y2="{cy - 186 + ln}" stroke="{t["muted"]}" '
              f'stroke-opacity=".6" transform="rotate({a} {cx} {cy})"/>')
    d.add(f'<g class="orb"><circle cx="{cx}" cy="{cy - 150}" r="5" fill="{CYAN}"/>'
          f'<circle cx="{cx + 150}" cy="{cy}" r="3.5" fill="{t["muted"]}"/></g>',
          f'<g class="orb2"><circle cx="{cx - 186}" cy="{cy}" r="4.5" fill="{ORANGE}"/></g>')
    d.nested("jservo-mark-flat.svg", cx - 96, cy - 95, 190)
    d.text(1230, 408, "J. SERVO  ·  YOUR AI PARTNER IN BUSINESS", "s6", 12, t["muted"], anchor="end", ls=2)
    return d.render()


# --------------------------------------------------------------------------- nav and buttons
def pill(t, icon, label, kind="quiet", h=52, size=15):
    """kind: quiet (hairline), primary (outlined, glowing) or nav."""
    pad, isz = 24, 20
    tw = FACES["s7"].width(label, size, 1.6)
    w = int(pad * 2 + isz + 12 + tw) + 2
    m = 12 if h >= 56 else 2
    d = Doc(w + 2 * m, h + 2 * m, t, label.title())
    x, y = m, m
    if kind == "primary":
        d.css.append(".g{animation:g 4s ease-in-out infinite}@keyframes g{0%,100%{opacity:1}50%{opacity:.55}}")
        d.add(f'<rect class="g" filter="url(#glow)" x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" rx="{h / 2}" '
              f'fill="{t["ground"]}"/>',
              f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" rx="{h / 2 - 1}" fill="{t["ground"]}" '
              f'stroke="{t["cta_ink"]}" stroke-width="2"/>')
        ink, icol = t["cta_ink"], t["cta_ink"]
    else:
        d.add(f'<rect x="{x + .75}" y="{y + .75}" width="{w - 1.5}" height="{h - 1.5}" rx="{h / 2}" fill="{t["raised"]}" '
              f'stroke="{t["hair"]}" stroke-width="1.5"/>')
        ink, icol = t["ink"], t["atext"]
    if icon in SI:
        d.logo(icon, x + pad, y + (h - isz) / 2, isz, icol)
    else:
        d.icon(icon, x + pad, y + (h - isz) / 2, isz, icol, sw=1.9)
    d.text(x + pad + isz + 12, y + h / 2 + size * .36, label, "s7", size, ink, ls=1.6)
    return d.render()


# --------------------------------------------------------------------------- section header
def header(t, num, eyebrow, title):
    d = Doc(1280, 118, t, title)
    tw = FACES["s6"].width(title, 46)
    end = 1280 - tw - 40
    d.css.append(f".sw{{animation:sw 7s ease-in-out infinite}}@keyframes sw{{0%,100%{{transform:none}}"
                 f"50%{{transform:translateX({end - 90:.0f}px)}}}}")
    nw = d.text(0, 32, num, "s7", 17, t["ptext"], ls=1)
    d.add(f'<path d="M{nw + 12:.0f} 26H{nw + 30:.0f}" stroke="{t["ptext"]}" stroke-width="1.5"/>')
    d.text(nw + 42, 32, eyebrow, "s7", 17, t["ptext"], ls=2.8)
    d.text(-2, 92, title, "s6", 46, t["ink"])
    x0 = tw + 28
    d.add(f'<path d="M{x0:.0f} 78H1280" stroke="{t["hair"]}" stroke-width="1.5"/>',
          f'<rect class="sw" x="{x0:.0f}" y="76.5" width="90" height="3" rx="1.5" fill="{CYAN}"/>')
    return d.render()


# --------------------------------------------------------------------------- services
SERVICES = [
    ("agents", "Agentic AI", ("Multi-agent systems and conversational agents on WhatsApp, web and voice, grounded "
                             "in your own data.")),
    ("flow", "Intelligent Automation", ("Self-hosted n8n workflows for data entry, compliance checks, documents, "
                                       "customer service and forecasting.")),
    ("database", "Enterprise Systems", ("Custom ERP, CRM, HRMS, QMS and DMS that bring finance, HR, sales, projects "
                                       "and QA/QC under one roof.")),
    ("shield", "Private AI", ("RAG and inference on self-hosted models, in your own cloud or on your premises, for data "
                             "that must stay inside.")),
    ("clipboard", "Governance & Compliance", ("HSE, QA/QC and SOP frameworks, templates and document control: the "
                                             "foundation AI runs on.")),
    ("trend", "Transformation & Project Controls", ("Process redesign, change management, and cost, schedule, risk "
                                                   "and quality control.")),
]


def services(t):
    cw, g, inner = 410, 25, 350
    blocks = [(wrap(n, "s6", 26, inner), wrap(b, "o4", 20, inner)) for _, n, b in SERVICES]
    need = [150 + (len(a) - 1) * 32 + 40 + (len(b) - 1) * 30 + 40 for a, b in blocks]
    rows = [max(need[0:3]), max(need[3:6])]
    d = Doc(1280, sum(rows) + g, t, "What we build: " + "; ".join(f"{n}: {s}" for _, n, s in SERVICES))
    d.css.append(CSS_HL)
    for i, (ic, name, body) in enumerate(SERVICES):
        r = i // 3
        x, y, ch = (i % 3) * (cw + g), (rows[0] + g) * r, rows[r]
        d.card(x, y, cw, ch, delay=i * 1.4)
        col = (CYAN, PURPLE, GREEN)[i % 3]
        d.add(f'<rect x="{x + 30}" y="{y + 30}" width="60" height="60" rx="16" fill="{col}" fill-opacity=".1" '
              f'stroke="{col}" stroke-opacity=".45"/>')
        d.icon(ic, x + 44, y + 44, 32, (t["atext"], t["ptext"], t["gtext"])[i % 3], sw=1.8)
        d.text(x + cw - 30, y + 56, f"{i + 1:02d}", "s7", 16, t["muted"], anchor="end", ls=1.5)
        yy = d.para(x + 30, y + 140, name, "s6", 26, t["ink"], inner, 32)
        d.para(x + 30, yy + 40, body, "o4", 20, t["muted"], inner, 30)
    return d.render()


# --------------------------------------------------------------------------- selected work (mirrors /case-studies/)
CLIENT_WORK = [
    {"cat": "HOTEL OPERATIONS PLATFORM", "status": "LIVE", "name": "Diar Al Manasik",
         "desc": "Bilingual website and CRM for a Makkah Hajj and Umrah company: guest requests, night-by-night hotel "
              "allotments, prices and payment links.",
         "fig": "632", "lab": "checks passed on the live system at the release of 28 Nov 2026", "src": "TESTS",
         "by": "Next.js · Payload CMS · EspoCRM · n8n · PostgreSQL"},
    {"cat": "AI DESIGN AGENT", "status": "EARLY 2026", "name": "Delta",
         "desc": "An executive AI assistant for aquarium design and sourcing, built for Blue Marine Life and its "
              "partner Green Life Aquatics.",
         "fig": "1 request", "lab": "returns a full design pack: pressure checks, a bill of materials in QAR, a plan "
                              "and a render", "src": "RECORDS",
         "by": "Mastra · Next.js · Qdrant · Grok 4.1 Fast · FLUX.2"},
    {"cat": "STANDARDS AND CALCULATIONS AI", "status": "JAN 2026", "name": "BRICS",
         "desc": "A question-answering engine for a CosmoPetra project: a standards lookup, a sandboxed Python "
              "calculation or a web search, then the answer.",
         "fig": "3 routes", "lab": "every question is labelled Search, Standards or Code before any answer is written",
         "src": "RECORDS", "by": "Next.js · FastAPI · Llama 3 on Groq · DeepSeek V3 · Qdrant"},
]
PRODUCT_WORK = [
    {"cat": "EVIDENCE-GATED AI", "status": "PRIVATE  ·  LIVE", "name": "Ra3d",
         "desc": "An advisor for the 241 EGX stocks on Thndr: Buy, Wait or Avoid, with reasons and an evidence level. "
              "It never trades. Our own research tool, not an advisory service.",
         "figs": [("198", "automated tests, all run offline", "TESTS"),
               ("0 · 3 · 23", "Strong, Moderate, Watch under rules registered before the test", "STUDY")]},
    {"cat": "LEAD VERIFICATION", "status": "LIVE", "name": "Qwirva",
         "desc": "Checks B2B leads before outreach money is spent: email, phone, WhatsApp, domain, and whether the "
              "business is real at all. Built with our strategic partner Aghrba.",
         "figs": [("2,387", "automated tests", "TESTS"),
               ("“", "Ships with a limitations document that “exists so we never oversell”", "DOCS")]},
]


def work(t):
    W, pad, g = 1280, 36, 22
    cw3 = (W - 2 * pad - 2 * g) / 3
    cw2 = (W - 2 * pad - g) / 2
    i3, i2 = cw3 - 56, cw2 - 60
    half = (i2 - 24) / 2
    srccol = {"TESTS": t["gtext"], "RECORDS": t["atext"], "STUDY": t["ptext"], "DOCS": t["atext"], "CODE": t["atext"]}

    dl = max(len(wrap(c["desc"], "o4", 18, i3)) for c in CLIENT_WORK)
    ll = max(len(wrap(c["lab"], "o4", 18, i3)) for c in CLIENT_WORK)
    bl = max(len(wrap(c["by"], "o4", 14, i3)) for c in CLIENT_WORK)
    fig_y = 126 + 27 * (dl - 1) + 74
    rule_y = fig_y + 36 + 27 * (ll - 1) + 30

    def client_h(c):
        return rule_y + 68 + 21 * bl + 10

    def product_h(p):
        figs = max(len(wrap(b, "o6" if a == "“" else "o4", 16, half - 8)) for a, b, _ in p["figs"])
        return 110 + 27 * len(wrap(p["desc"], "o4", 18, i2)) + 30 + 58 + 23 * figs + 58

    ch3 = max(client_h(c) for c in CLIENT_WORK)
    ch2 = max(product_h(p) for p in PRODUCT_WORK)
    y2 = 74 + ch3 + 50
    H = y2 + 46 + ch2 + 72
    d = Doc(W, H, t, "Selected work, as published on jservo.com/case-studies. Client projects: " + "; ".join(
        f"{c['name']} ({c['cat'].lower()}): {c['fig']} {c['lab']}" for c in CLIENT_WORK) + ". Products and systems: "
        + "; ".join(f"{p['name']}: " + ", ".join(f"{a} {b}" for a, b, _ in p["figs"]) for p in PRODUCT_WORK) + ".")
    d.css.append(CSS_HL)
    d.panel()
    d.text(pad, 52, "CLIENT PROJECTS", "s7", 15, t["ptext"], ls=2.6)
    d.text(W - pad, 52, "EACH FIGURE CARRIES ITS SOURCE", "s6", 13, t["muted"], anchor="end", ls=2)
    for i, c in enumerate(CLIENT_WORK):
        x, y = pad + i * (cw3 + g), 74
        d.card(x, y, cw3, ch3, delay=i * 1.2)
        ix = x + 28
        d.text(ix, y + 44, c["cat"], "s7", 13, t["ptext"], ls=2)
        d.text(ix, y + 88, c["name"], "s6", 32, t["ink"])
        d.para(ix, y + 126, c["desc"], "o4", 18, t["muted"], i3, 27)
        d.text(ix - 2, y + fig_y, c["fig"], "s7", 48, t["otext"])
        d.para(ix, y + fig_y + 36, c["lab"], "o4", 18, t["ink"], i3, 27)
        d.add(f'<path d="M{ix} {y + rule_y}H{x + cw3 - 28}" stroke="{t["hair"]}"/>')
        cx = ix + d.chip(ix, y + rule_y + 18, c["src"], srccol[c["src"]], size=11, h=24) + 8
        d.chip(cx, y + rule_y + 18, c["status"], t["gtext"] if c["status"] == "LIVE" else t["muted"], size=11, h=24)
        d.para(ix, y + rule_y + 68, c["by"], "o4", 14, t["muted"], i3, 21)
    d.text(pad, y2 + 24, "PRODUCTS AND SYSTEMS", "s7", 15, t["ptext"], ls=2.6)
    for i, p in enumerate(PRODUCT_WORK):
        x, y = pad + i * (cw2 + g), y2 + 46
        d.card(x, y, cw2, ch2, delay=4 + i * 1.2)
        ix = x + 30
        d.text(ix, y + 44, p["cat"], "s7", 13, t["ptext"], ls=2)
        d.chip(x + cw2 - 26, y + 24, p["status"], t["gtext"], anchor="end", size=11, h=24)
        d.text(ix, y + 88, p["name"], "s6", 32, t["ink"])
        yy = d.para(ix, y + 126, p["desc"], "o4", 18, t["muted"], i2, 27)
        for j, (fig, lab, src) in enumerate(p["figs"]):
            fx = ix + j * (half + 24)
            top = yy + 30
            d.add(f'<path d="M{fx} {top}H{fx + half}" stroke="{t["hair"]}"/>')
            if fig == "“":
                ly = d.para(fx, top + 40, lab, "o6", 16, t["ink"], half - 8, 23)
            else:
                d.text(fx - 1, top + 50, fig, "s7", 38, t["otext"])
                ly = d.para(fx, top + 80, lab, "o4", 16, t["ink"], half - 8, 23)
            d.chip(fx, ly + 16, src, srccol[src], size=10, h=22)
    d.text(pad, H - 30, "Tests: counted from the project's own test suite.  Study: a written test with its method and "
                        "limits.  Records: diagrams and screenshots of the delivered system.", "o4", 15, t["muted"])
    return d.render()


# --------------------------------------------------------------------------- client plates
def plate(t, name, domain):
    d = Doc(300, 92, t, name)
    d.add(f'<rect x=".75" y=".75" width="298.5" height="90.5" rx="16" fill="{t["raised"]}" stroke="{t["hair"]}" '
          f'stroke-width="1.5"/>')
    d.text(150, 47, name, "s6", 22, t["ink"], anchor="middle")
    d.text(150, 70, domain, "o4", 14, t["muted"], anchor="middle", ls=.5)
    return d.render()


# --------------------------------------------------------------------------- Diwan facts
DIWAN = [
    ("eye", "Observe", "See what each agent is reading, writing, running or searching, in real time.", "CODE"),
    ("sliders", "Steer", ("Launch agents with an exact model, effort and token budget; approve or deny each tool "
                         "call; every action goes to an audit log."), "CODE"),
    ("lock", "Secure by design", ("Answers only on the local machine. Steering needs a token issued for each run, and "
                                 "secrets are masked before anything leaves."), "CODE"),
]


def diwan_facts(t):
    W, g = 1280, 22
    cw = (W - 3 * g) / 4
    inner = cw - 56
    lab = "lines written by our team, counted 23 Oct 2026, apart from the open-source code it builds on."
    need = [148 + 26 * len(wrap(b, "o4", 17, inner)) + 70 for _, _, b, _ in DIWAN] + [140 + 26 * len(
        wrap(lab, "o4", 17, inner)) + 70]
    ch = max(need)
    d = Doc(W, ch + 64, t, "Diwan: " + "; ".join(f"{n}: {s}" for _, n, s, _ in DIWAN)
            + "; 42,620 lines written by our team. Built with TypeScript, Node, Fastify, three.js, React Three Fiber "
              "and the Claude Agent SDK, on the open-source Pixel Agents by Pablo De Lucca (MIT).")
    d.css.append(CSS_HL)
    for i, (ic, name, body, src) in enumerate(DIWAN):
        x = i * (cw + g)
        d.card(x, 0, cw, ch, delay=i * 1.3)
        d.icon(ic, x + 28, 30, 34, t["atext"], sw=1.8)
        d.text(x + 28, 110, name, "s6", 24, t["ink"])
        d.para(x + 28, 146, body, "o4", 17, t["muted"], inner, 26)
        d.chip(x + 28, ch - 48, src, t["atext"], size=11, h=24)
    x = 3 * (cw + g)
    d.card(x, 0, cw, ch, delay=4)
    d.text(x + 26, 96, "42,620", "s7", 50, t["otext"])
    d.para(x + 28, 140, lab, "o4", 17, t["ink"], inner, 26)
    d.chip(x + 28, ch - 48, "CODE", t["atext"], size=11, h=24)
    d.text(0, ch + 46, "TypeScript · Node · Fastify · three.js · React Three Fiber · Claude Agent SDK  ·  built on "
                       "Pixel Agents by Pablo De Lucca (MIT)", "o4", 16, t["muted"])
    return d.render()


# --------------------------------------------------------------------------- free tools
TOOLS = [
    ("nodes", "Dragonfly AI Architect", ("Describe a business bottleneck and get an automation blueprint, an n8n "
                                        "workflow, a cost and payback forecast and a compliance check."),
     "CODE", "The money figures come from a fixed calculation, not from the AI."),
    ("envelope", "Masar", ("B2B outreach as an email and a matching WhatsApp message, in Modern Standard, Gulf or "
                          "Egyptian Arabic, in English, or both."),
     "CODE", "Four message frameworks; flags phrases that could trip spam filters."),
    ("palette", "Image & Color Studio", ("Converts and compresses images, builds brand palettes and picks colours, "
                                        "all inside your browser."),
     "CODE", "No upload: your images never leave your device."),
    ("terminal", "AI Prompt Generator", ("Turn a short brief into a ready-to-paste prompt for ChatGPT, Claude or "
                                        "Gemini, in English or Arabic."),
     "LIVE", "Free on jservo.com."),
]


def tool(t, i):
    ic, name, body, src, fact = TOOLS[i]
    d = Doc(630, 300, t, f"{name}: {body} Try it on jservo.com.")
    d.css += [CSS_HL, (".ar{animation:ar 2.4s ease-in-out infinite}@keyframes ar{0%,100%{transform:none}"
                      "50%{transform:translateX(5px)}}")]
    d.card(0, 0, 630, 300, delay=i * 1.5)
    col = (CYAN, PURPLE, GREEN, CYAN)[i]
    tcol = (t["atext"], t["ptext"], t["gtext"], t["atext"])[i]
    d.add(f'<rect x="30" y="30" width="58" height="58" rx="16" fill="{col}" fill-opacity=".1" stroke="{col}" '
          f'stroke-opacity=".45"/>')
    d.icon(ic, 44, 44, 30, tcol, sw=1.8)
    d.text(108, 70, name, "s6", 27, t["ink"])
    yy = d.para(30, 130, body, "o4", 19, t["muted"], 570, 28)
    cw = d.chip(30, yy + 24, src, t["gtext"] if src == "LIVE" else t["atext"], size=11, h=24)
    d.text(30 + cw + 12, yy + 41, fact, "o4", 15, t["ink"])
    tw = d.text(30, 270, "TRY IT", "s7", 15, t["atext"], ls=2)
    d.icon("arrow", 30 + tw + 12, 255, 20, t["atext"], sw=2, cls="ar")
    return d.render()


# --------------------------------------------------------------------------- the blueprint
PHASES = [("01", "Discovery", "WEEK 1", "Free assessment, top three opportunities, KPIs, ROI projection, roadmap"),
          ("02", "Design", "WEEKS 2–3", "Solution architecture, UX, integrations and success metrics"),
          ("03", "Build", "WEEKS 4–8", "Agile sprints, weekly reviews, continuous testing, documentation"),
          ("04", "Deploy", "WEEKS 9–10", "Phased rollout, training, go-live support, monitoring"),
          ("05", "Optimize", "ONGOING", "Usage analytics, iteration and expansion planning")]
FAB = [("Credibility", "trust and compliance"), ("Usability", "adoption"), ("Visibility", "clear insights"),
       ("Sellability", "helps win business"), ("Scalability", "grows without debt")]
MODELS = [("Starter", "One use case, fast implementation, essentials training"),
          ("Growth", "Several solutions, deeper training, extended optimisation"),
          ("Transformation", "A full AI ecosystem, change management, long-term partnership")]


def blueprint(t):
    W, H = 1280, 660
    T = 10
    d = Doc(W, H, t, "The J. SERVO AI Blueprint, 90 days in five phases: " + "; ".join(
        f"{n} ({w.lower()}): {s}" for _, n, w, s in PHASES) + ". The Fab Five quality bar: " + ", ".join(
        f"{a} ({b})" for a, b in FAB) + ". Engagement models: " + "; ".join(f"{a}: {b}" for a, b in MODELS) + ".")
    d.css += [(f".comet{{animation:comet {T}s linear infinite}}@keyframes comet{{0%{{transform:none;opacity:0}}"
              f"3%{{opacity:1}}78%{{transform:translateX(1024px);opacity:1}}82%,100%{{transform:translateX(1024px);"
              f"opacity:0}}}}"),
              (f".ign{{stroke-opacity:0;animation:ign {T}s ease-in-out infinite}}@keyframes ign{{0%,100%"
              f"{{stroke-opacity:0}}3%,9%{{stroke-opacity:1}}16%{{stroke-opacity:0}}}}")]
    d.panel()
    xs = [148 + 246 * i for i in range(5)]
    ly = 96
    d.add(f'<path d="M{xs[0]} {ly}H{xs[-1]}" stroke="{t["muted"]}" stroke-opacity=".5" stroke-width="1.5"/>',
          f'<path d="M{xs[0]} {ly}H{xs[-1]}" stroke="{CYAN}" stroke-width="1.5" stroke-dasharray="4 8"/>',
          f'<g class="comet"><circle cx="{xs[0]}" cy="{ly}" r="5" fill="{CYAN}"/></g>')
    for i, (num, name, weeks, desc) in enumerate(PHASES):
        x = xs[i]
        d.add(f'<circle cx="{x}" cy="{ly}" r="31" fill="{t["raised"]}" stroke="{t["hair"]}" stroke-width="1.5"/>',
              f'<circle class="ign" style="animation-delay:{i * T * .19:.2f}s" cx="{x}" cy="{ly}" r="35" fill="none" '
              f'stroke="{CYAN}" stroke-width="1.5"/>')
        d.text(x, ly + 7, num, "s7", 19, t["ptext"], anchor="middle")
        d.text(x, 170, weeks, "s7", 13, t["atext"], anchor="middle", ls=2)
        d.text(x, 206, name, "s6", 27, t["ink"], anchor="middle")
        for j, line in enumerate(wrap(desc, "o4", 17, 208)):
            d.text(x, 238 + j * 25, line, "o4", 17, t["muted"], anchor="middle")
    d.add(f'<path d="M36 344H{W - 36}" stroke="{t["hair"]}"/>')
    d.text(40, 394, "THE FAB FIVE  ·  OUR QUALITY BAR", "s7", 14, t["ptext"], ls=2.4)
    for i, (name, gloss) in enumerate(FAB):
        x = 40 + i * 122
        d.add(f'<rect x="{x}" y="420" width="54" height="54" rx="14" fill="{PURPLE}" fill-opacity=".1" '
              f'stroke="{PURPLE}" stroke-opacity=".5"/>')
        d.text(x + 27, 456, name[0], "s7", 24, t["ptext"], anchor="middle")
        d.text(x, 506, name, "s7", 16, t["ink"])
        for j, line in enumerate(wrap(gloss, "o4", 15, 112)):
            d.text(x, 530 + j * 21, line, "o4", 15, t["muted"])
    d.add(f'<path d="M660 380V{H - 40}" stroke="{t["hair"]}"/>')
    d.text(700, 394, "ENGAGEMENT MODELS", "s7", 14, t["ptext"], ls=2.4)
    for i, (name, desc) in enumerate(MODELS):
        y = 440 + i * 62
        d.add(f'<rect x="700" y="{y - 22}" width="10" height="10" rx="5" fill="{(CYAN, PURPLE, ORANGE)[i]}"/>')
        d.text(724, y - 12, name, "s6", 20, t["ink"])
        d.text(724, y + 14, desc, "o4", 16, t["muted"])
    d.text(700, H - 50, "Always fixed deliverables, transparent pricing and no vendor lock-in.", "o6", 16, t["ink"])
    return d.render()


# --------------------------------------------------------------------------- technology
STACK = [("Interfaces", "Web, 3D and apps", ["Next.js", "React", "TypeScript", "three.js"]),
         ("Services", "APIs, data, runtimes", ["Node.js", "Python", "FastAPI", "PostgreSQL", "Redis", "Docker"]),
         ("Intelligence", "Models and retrieval", ["Claude", "Gemini", "Ollama", "Qdrant", "LangGraph"]),
         ("Automation", "Workflows, channels", ["n8n", "WhatsApp", "Cloudflare"])]


def tech(t):
    W, rowh, top = 1280, 92, 34
    H = top * 2 + rowh * len(STACK) - 20
    tg, tx0 = 12, 292
    d = Doc(W, H, t, "Technology. " + " ".join(f"{a}: {', '.join(c)}." for a, _, c in STACK))
    d.css.append(CSS_HL)
    d.panel()
    k = 0
    for r, (layer, desc, items) in enumerate(STACK):
        y = top + r * rowh
        d.text(40, y + 34, layer, "s6", 21, t["ink"])
        d.text(40, y + 58, desc, "o4", 15, t["muted"])
        d.add(f'<path d="M240 {y + 38}H{tx0 - 14}" stroke="{t["muted"]}" stroke-opacity=".5" stroke-dasharray="2 5"/>')
        x = tx0
        for name in items:
            tw = FACES["s6"].width(name, 16) + 76
            d.card(x, y + 6, tw, 62, rx=31, delay=k * .45)
            k += 1
            d.logo(name, x + 22, y + 27, 20, t["ink"], op=.85)
            d.text(x + 54, y + 43, name, "s6", 16, t["ink"])
            x += tw + tg
    return d.render()


# --------------------------------------------------------------------------- call to action
def cta(t):
    W, H = 1280, 340
    d = Doc(W, H, t, "Start With a 30-Minute Call. Free, within 3 business days, followed by a fixed-price scope. No "
                     "sales pressure. The free assessment covers a review of your workflows, your top opportunities, "
                     "an ROI projection and a tailored roadmap.")
    circ = 2 * 3.14159 * 84
    d.css.append(f".arc{{stroke-dasharray:{circ / 2:.1f} {circ:.1f};animation:arc 6s ease-in-out infinite}}"
                 f"@keyframes arc{{0%,60%,100%{{stroke-dashoffset:0}}20%{{stroke-dashoffset:{circ / 2:.1f}}}}}")
    d.panel()
    d.text(56, 84, "NEXT STEP", "s7", 15, t["ptext"], ls=2.6)
    d.text(53, 146, "Start With a 30-Minute Call", "s7", 40, t["ink"])
    d.para(56, 194, "Free, within 3 business days, followed by a fixed-price scope. No sales pressure.", "o4", 21,
           t["muted"], 560, 31)
    d.text(716, 84, "THE FREE ASSESSMENT COVERS", "s7", 13, t["muted"], ls=2.2)
    for i, item in enumerate(["A review of your workflows", "Your top opportunities", "An ROI projection",
                              "A tailored roadmap"]):
        y = 124 + i * 50
        d.add(f'<circle cx="730" cy="{y}" r="14" fill="{GREEN}" fill-opacity=".14" stroke="{GREEN}" '
              f'stroke-opacity=".7"/>')
        d.icon("check", 721, y - 9, 18, t["gtext"], sw=2.2)
        d.text(758, y + 7, item, "o6", 19, t["ink"])
    cx, cy = 1140, 170
    d.add(f'<circle cx="{cx}" cy="{cy}" r="100" fill="none" stroke="{t["hair"]}"/>',
          f'<circle cx="{cx}" cy="{cy}" r="84" fill="none" stroke="{t["hair"]}" stroke-width="6"/>')
    for a in range(0, 360, 30):
        d.add(f'<line x1="{cx}" y1="{cy - 100}" x2="{cx}" y2="{cy - (88 if a % 90 else 82)}" stroke="{t["muted"]}" '
              f'stroke-width="1.5" transform="rotate({a} {cx} {cy})"/>')
    d.add(f'<circle class="arc" cx="{cx}" cy="{cy}" r="84" fill="none" stroke="{CYAN}" stroke-width="6" '
          f'stroke-linecap="round" transform="rotate(-90 {cx} {cy})"/>')
    d.text(cx, cy + 12, "30", "s7", 46, t["ink"], anchor="middle")
    d.text(cx, cy + 38, "MIN", "s7", 13, t["muted"], anchor="middle", ls=2.4)
    return d.render()


# --------------------------------------------------------------------------- founder: selected work and credentials
PERSONAL_WORK = [
    ("HOTEL OPERATIONS PLATFORM", "Diar Al Manasik", "632", "checks passed at the 28 Nov 2026 release", "TESTS"),
    ("EVIDENCE-GATED AI", "Ra3d", "198", "automated tests, all run offline", "TESTS"),
    ("LEAD VERIFICATION", "Qwirva", "2,387", "automated tests; built with Aghrba", "TESTS"),
    ("AGENT OPERATIONS", "Diwan", "42,620", "lines written by our team", "CODE"),
    ("AI DESIGN AGENT", "Delta", "1 request", "returns a full design pack, BOM and render", "RECORDS"),
    ("ARABIC OUTREACH", "Masar", "4", "message frameworks, in three forms of Arabic and in English", "CODE"),
]


def personal_work(t):
    cw, ch, g = 410, 250, 25
    d = Doc(1280, 2 * ch + g, t, "Built at J. SERVO: " + "; ".join(f"{n}: {f} {lab}" for _, n, f, lab, _ in
                                                                   PERSONAL_WORK) + ".")
    d.css.append(CSS_HL)
    for i, (cat, name, fig, lab, src) in enumerate(PERSONAL_WORK):
        x, y = (i % 3) * (cw + g), (i // 3) * (ch + g)
        d.card(x, y, cw, ch, delay=i * 1.2)
        d.text(x + 28, y + 42, cat, "s7", 13, t["ptext"], ls=2)
        d.text(x + 28, y + 82, name, "s6", 27, t["ink"])
        d.text(x + 26, y + 148, fig, "s7", 46, t["otext"])
        d.para(x + 28, y + 182, lab, "o4", 17, t["muted"], cw - 150, 24)
        d.chip(x + cw - 24, y + ch - 48, src, t["gtext"] if src == "TESTS" else t["atext"], anchor="end", size=11,
               h=24)
    return d.render()


CREDS = [("15+", "years", "Enterprise IT consulting, AI systems design and digital transformation"),
         ("award", "Google AI", "Professional Certificate, May 2026"),
         ("code", "Google Cloud", "Skill badges, listed on Credly"),
         ("cap", "B.Eng.", "Communications and Electronics Engineering")]


def credentials(t):
    g = 22
    cw, ch = (1280 - 3 * g) / 4, 230
    d = Doc(1280, ch, t, "Credentials: 15+ years in enterprise IT consulting, AI systems design and digital "
                         "transformation; Google AI Professional Certificate, May 2026; Google Cloud skill badges, "
                         "listed on Credly; B.Eng. in Communications and Electronics Engineering.")
    d.css.append(CSS_HL)
    for i, (a, b, c) in enumerate(CREDS):
        x = i * (cw + g)
        d.card(x, 0, cw, ch, delay=i * 1.3)
        if a == "15+":
            w = d.text(x + 26, 86, a, "s7", 56, t["otext"])
            d.text(x + 26 + w + 10, 86, b, "s6", 20, t["ink"])
        else:
            d.icon(a, x + 28, 34, 36, t["atext"], sw=1.8)
            d.text(x + 28, 106, b, "s6", 25, t["ink"])
        d.para(x + 28, 142, c, "o4", 17, t["muted"], cw - 56, 25)
    return d.render()


# --------------------------------------------------------------------------- footer
def footer(t, line, personal=False):
    d = Doc(1280, 176, t, "J. SERVO · Your AI Partner in Business · " + line)
    d.css.append(".sw{animation:sw 9s ease-in-out infinite}@keyframes sw{0%,100%{transform:none}"
                 "50%{transform:translateX(1150px)}}")
    d.add(f'<path d="M0 18H1280" stroke="{t["hair"]}" stroke-width="1.5"/>',
          f'<rect class="sw" x="0" y="16.5" width="130" height="3" rx="1.5" fill="{CYAN}"/>')
    if personal:
        d.nested("jservo-mark-flat.svg", 614, 50, 52)
    else:
        lw = 823 * 58 / 200
        d.nested(t["lockup"], 640 - lw / 2, 46, 58)
    d.text(640, 150, line, "o4", 17, t["muted"], anchor="middle", ls=.3)
    return d.render()


# --------------------------------------------------------------------------- Diwan gallery tiles (baked images)
GALLERY = [("frame-1-golden-wide.jpg", "The House of Wisdom at golden hour"),
           ("frame-6-ui-bubbles.jpg", "Live activity above every scholar"),
           ("frame-8-armillary.jpg", "The armillary at the heart of the court")]


def gallery(out):
    cap = ImageFont.truetype(io.BytesIO(FACES["o4"].data), 36)
    for mode, t in THEMES.items():
        for name, caption in GALLERY:
            src = Image.open(os.path.join(OUT, "diwan", name)).convert("RGB")
            w, h = 900, 506
            s = max(w / src.width, h / src.height)
            img = src.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS)
            img = img.crop(((img.width - w) // 2, (img.height - h) // 2, (img.width - w) // 2 + w,
                            (img.height - h) // 2 + h))
            tile = Image.new("RGB", (w, h + 78), t["page"])
            mask = Image.new("L", (w, h), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), 16, fill=255)
            tile.paste(img, (0, 0), mask)
            dr = ImageDraw.Draw(tile)
            dr.rounded_rectangle((0, 0, w - 1, h - 1), 16, outline=t["hair"], width=2)
            tw = dr.textlength(caption, font=cap)
            dr.text(((w - tw) / 2, h + 20), caption, font=cap, fill=t["muted"])
            tile.save(os.path.join(out, f"{os.path.splitext(name)[0]}-{mode}.jpg"), quality=84, optimize=True,
                      progressive=True)


# --------------------------------------------------------------------------- write everything
def write(folder, name, content):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


ORG_HEADERS = [("services", "01", "WHAT WE DO", "What We Build"),
               ("showcase", "02", "SHOWCASE", "Diwan: Agent Operations in 3D"),
               ("work", "03", "SELECTED WORK", "Built and Tested"),
               ("tools", "04", "FREE TOOLS", "Try Our Tools"),
               ("method", "05", "HOW WE WORK", "The J. SERVO AI Blueprint™"),
               ("stack", "06", "TECHNOLOGY", "The Stack We Build On")]
ORG_PILLS = [("globe", "WEBSITE"), ("layers", "SOLUTIONS"), ("briefcase", "CASE STUDIES"), ("route", "BLUEPRINT"),
             ("bulb", "INSIGHTS")]
BUTTONS = [("book", "calendar", "BOOK A FREE ASSESSMENT", "primary"), ("whatsapp", "WhatsApp", "TALK WITH AN EXPERT",
                                                                       "quiet"),
           ("email", "mail", "EMAIL US", "quiet"), ("email-me", "mail", "EMAIL ME", "quiet"),
           ("linkedin", "linkedin", "LINKEDIN", "quiet"), ("demo", "calendar", "ASK FOR A DEMO", "primary"),
           ("org", "layers", "J. SERVO ON GITHUB", "quiet"), ("cases", "briefcase", "READ THE CASE STUDIES", "quiet")]
PERSONAL_HEADERS = [("focus", "01", "FOCUS", "What I Build"),
                    ("work", "02", "SELECTED WORK", "Built at J. SERVO"),
                    ("creds", "03", "CREDENTIALS", "Training and Record"),
                    ("stack", "04", "TECHNOLOGY", "The Stack I Build On")]
PERSONAL_PILLS = [("globe", "J. SERVO"), ("user", "FOUNDER BIO"), ("linkedin", "LINKEDIN"), ("award", "CREDLY"),
                  ("code", "GOOGLE DEV")]
CLIENTS = [("diar", "Diar Al Manasik", "diarmanasik.cloud"), ("bml", "Blue Marine Life", "bluemarinelife.qa"),
           ("axle", "Axle Engineering", "axleeng.net"), ("xyz", "XYZ Survey", "xyz-survey.com")]


def build_org():
    for m, t in THEMES.items():
        write(OUT, f"banner-{m}.svg", hero(t))
        for slug, num, eyebrow, title in ORG_HEADERS:
            write(os.path.join(OUT, "headers"), f"{slug}-{m}.svg", header(t, num, eyebrow, title))
        for icon, label in ORG_PILLS:
            write(os.path.join(OUT, "nav"), f"{label.lower().replace(' ', '-')}-{m}.svg", pill(t, icon, label))
        for slug, icon, label, kind in BUTTONS:
            if slug in ("book", "whatsapp", "email", "linkedin", "demo"):
                write(os.path.join(OUT, "buttons"), f"{slug}-{m}.svg", pill(t, icon, label, kind, h=56, size=16))
        sec = os.path.join(OUT, "sections")
        write(sec, f"services-{m}.svg", services(t))
        write(sec, f"diwan-facts-{m}.svg", diwan_facts(t))
        write(sec, f"work-{m}.svg", work(t))
        write(sec, f"blueprint-{m}.svg", blueprint(t))
        write(sec, f"tech-{m}.svg", tech(t))
        write(sec, f"cta-{m}.svg", cta(t))
        write(sec, f"footer-{m}.svg", footer(t, "New Cairo, Egypt  ·  Serving Egypt and the GCC"))
        for slug, name, domain in CLIENTS:
            write(sec, f"client-{slug}-{m}.svg", plate(t, name, domain))
        for i in range(len(TOOLS)):
            write(os.path.join(OUT, "tools"), f"tool-{i + 1}-{m}.svg", tool(t, i))
    gallery(os.path.join(OUT, "diwan"))
    print("organisation profile written to", OUT)


def build_personal(out):
    for m, t in THEMES.items():
        write(out, f"banner-{m}.svg", hero_personal(t))
        for slug, num, eyebrow, title in PERSONAL_HEADERS:
            write(os.path.join(out, "headers"), f"{slug}-{m}.svg", header(t, num, eyebrow, title))
        for icon, label in PERSONAL_PILLS:
            write(os.path.join(out, "nav"), f"{label.lower().replace(' ', '-').replace('.', '')}-{m}.svg",
                  pill(t, icon, label))
        for slug, icon, label, kind in BUTTONS:
            if slug in ("book", "email-me", "linkedin", "org", "cases"):
                write(os.path.join(out, "buttons"), f"{slug}-{m}.svg", pill(t, icon, label, kind, h=56, size=16))
        write(out, f"focus-{m}.svg", services(t))
        write(out, f"work-{m}.svg", personal_work(t))
        write(out, f"creds-{m}.svg", credentials(t))
        write(out, f"tech-{m}.svg", tech(t))
        write(out, f"footer-{m}.svg", footer(t, "Yousef Ali  ·  Founder & Lead AI Architect, J. SERVO LLC  ·  New Cairo, "
                                                "Egypt", personal=True))
    print("founder profile written to", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--personal", metavar="DIR", help="also build the founder profile's assets into DIR")
    args = ap.parse_args()
    build_org()
    if args.personal:
        build_personal(os.path.abspath(os.path.expanduser(args.personal)))
