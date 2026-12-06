"""Dibujos de componentes 'de verdad' (estilo placa de montaje) para el lector del contador."""

import math

INK = "#1d2420"
MUTED = "#5c6661"
MAT = "#eef2ee"
W = dict(red="#d62828", black="#262626", orange="#f08c00", blue="#1c7ed6", green="#2f9e44",
         purple="#7048e8", teal="#0c8599", yellow="#c99700", gray="#6b7178")
BANDS = {"220": ["#d62828", "#d62828", "#7b3f00"], "10k": ["#7b3f00", "#111111", "#f08c00"],
         "47k": ["#f5c400", "#7b2cbf", "#f08c00"], "100k": ["#7b3f00", "#111111", "#f5c400"],
         "39": ["#f08c00", "#f4f4f4", "#111111"], "18": ["#7b3f00", "#8a8a8a", "#111111"]}


def t(x, y, s, size=11, anchor="start", fill=INK, weight=500):
    return (f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" '
            f'font-weight="{weight}">{s}</text>')


class Sheet:
    def __init__(self, w, h, sid, aria):
        self.w, self.h, self.sid, self.aria = w, h, sid, aria
        self.boards, self.wires, self.parts, self.top = [], [], [], []

    # ---------- primitivas ----------
    def wire(self, pts, color, n=None, at=None, over=False):
        d = " ".join(f"{x},{y}" for x, y in pts)
        if over:  # "puente": el cable pasa por encima de otro sin tocarlo
            self.wires.append(f'<polyline points="{d}" fill="none" stroke="{MAT}" stroke-width="13" '
                              f'stroke-linejoin="round" stroke-linecap="butt"/>')
        self.wires.append(f'<polyline points="{d}" fill="none" stroke="#00000045" stroke-width="7.5" '
                          f'stroke-linejoin="round" stroke-linecap="round"/>')
        self.wires.append(f'<polyline points="{d}" fill="none" stroke="{W[color]}" stroke-width="4.5" '
                          f'stroke-linejoin="round" stroke-linecap="round"/>')
        if n is not None:
            if at is None:
                best = max(range(len(pts) - 1), key=lambda i: abs(pts[i+1][0]-pts[i][0]) + abs(pts[i+1][1]-pts[i][1]))
                at = ((pts[best][0] + pts[best+1][0]) / 2, (pts[best][1] + pts[best+1][1]) / 2)
            self.badge(*at, n)

    def badge(self, x, y, n):
        self.top.append(f'<circle cx="{x}" cy="{y}" r="11.5" fill="#ffffff" stroke="{INK}" stroke-width="1.6"/>'
                        + t(x, y + 4, n, 12, "middle", INK, 700))

    def dot(self, x, y, color="black"):
        self.top.append(f'<circle cx="{x}" cy="{y}" r="5.2" fill="{W[color]}" stroke="#00000066" stroke-width="1"/>')

    def pad(self, x, y, hi=False):
        ring = f'<circle cx="{x}" cy="{y}" r="9" fill="none" stroke="#ffd43b" stroke-width="2.5"/>' if hi else ""
        self.top.append(ring + f'<circle cx="{x}" cy="{y}" r="5.5" fill="#d4a72c" stroke="#7a5c00" stroke-width="1.2"/>'
                        f'<circle cx="{x}" cy="{y}" r="2" fill="#5a4300"/>')

    def label(self, *a, **k):
        self.top.append(t(*a, **k))

    def rails(self, x0, x1, yr, yb, labels=True):
        self.boards.append(f'<rect x="{x0}" y="{yr-5}" width="{x1-x0}" height="10" rx="5" fill="{W["red"]}"/>'
                           f'<rect x="{x0}" y="{yb-5}" width="{x1-x0}" height="10" rx="5" fill="{W["black"]}"/>')
        if labels:
            self.label(x1, yr - 11, "TIRA +  (batería)", 11, "end", W["red"], 700)
            self.label(x1, yb + 22, "TIRA −  (GND)", 11, "end", W["black"], 700)

    # ---------- componentes ----------
    def resistor(self, x, y, val, vertical=False, name=None, side="right"):
        b = BANDS[val]
        rot = f" rotate(90)" if vertical else ""
        g = (f'<g transform="translate({x},{y}){rot}">'
             f'<rect x="-21" y="-7.5" width="42" height="15" rx="7" fill="#e6d2a5" stroke="#8a7350" stroke-width="1.2"/>'
             f'<rect x="-13" y="-7.5" width="4" height="15" fill="{b[0]}"/>'
             f'<rect x="-6" y="-7.5" width="4" height="15" fill="{b[1]}"/>'
             f'<rect x="1" y="-7.5" width="4" height="15" fill="{b[2]}"/>'
             f'<rect x="11" y="-7.5" width="3" height="15" fill="#c9a227"/></g>')
        self.parts.append(g)
        if name:
            txt = f"{name} {val}Ω" if val in ("220", "39", "18") else f"{name} {val}"
            if vertical:
                if side == "right":
                    self.label(x + 14, y + 4, txt)
                else:
                    self.label(x - 14, y + 4, txt, anchor="end")
            else:
                self.label(x, y - 14, txt, anchor="middle")
        if vertical:
            return (x, y - 21), (x, y + 21)
        return (x - 21, y), (x + 21, y)

    def diode(self, x, y, name="D1 SS14"):
        # vertical; franja (cátodo) abajo
        self.parts.append(f'<rect x="{x-8}" y="{y-16}" width="16" height="32" rx="3" fill="#222" stroke="#000" stroke-width="1"/>'
                          f'<rect x="{x-8}" y="{y+7}" width="16" height="6" fill="#d0d0d0"/>')
        self.label(x - 16, y - 2, name, anchor="end")
        self.label(x - 16, y + 13, "franja abajo", 10, "end", MUTED)
        return (x, y - 16), (x, y + 16)

    def elec(self, x, y, name, val, side="right"):
        # vertical: + arriba, − abajo
        self.parts.append(f'<rect x="{x-13}" y="{y-22}" width="26" height="44" rx="5" fill="#27457a" stroke="#14264a" stroke-width="1.2"/>'
                          f'<rect x="{x+4}" y="{y-22}" width="9" height="44" fill="#c9d3e0"/>'
                          f'<text x="{x+8.5}" y="{y-4}" font-size="11" font-weight="700" text-anchor="middle" fill="#27457a">−</text>'
                          f'<text x="{x+8.5}" y="{y+12}" font-size="11" font-weight="700" text-anchor="middle" fill="#27457a">−</text>'
                          f'<ellipse cx="{x}" cy="{y-22}" rx="13" ry="3.5" fill="#b8c2cc"/>')
        if side == "right":
            self.label(x + 20, y - 2, name, weight=700)
            self.label(x + 20, y + 13, val, 10, fill=MUTED)
        else:
            self.label(x - 20, y - 2, name, anchor="end", weight=700)
            self.label(x - 20, y + 13, val, 10, "end", MUTED)
        self.label(x - 17, y - 24, "+", 12, "middle", W["red"], 700)
        return (x, y - 22), (x, y + 22)

    def ceramic(self, x, y, side="right", txt="100 nF"):
        self.parts.append(f'<ellipse cx="{x}" cy="{y}" rx="9" ry="10" fill="#e39b3c" stroke="#9a5f14" stroke-width="1.2"/>'
                          f'<text x="{x}" y="{y+3}" font-size="7" text-anchor="middle" fill="#4a2c05">104</text>')
        if side == "right":
            self.label(x + 14, y + 4, txt, 10, fill=MUTED)
        elif side == "left":
            self.label(x - 14, y + 4, txt, 10, "end", MUTED)
        return (x, y - 10), (x, y + 10)

    def ptc(self, x, y):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="15" fill="#f2c94c" stroke="#a8861e" stroke-width="1.3"/>'
                          f'<text x="{x}" y="{y+3}" font-size="8" text-anchor="middle" fill="#5c4a0e">PTC</text>')
        self.label(x, y - 24, "F1 fusible", anchor="middle", weight=700)
        return (x - 15, y), (x + 15, y)

    def led(self, x, y, name):
        # LED apuntando hacia abajo (hacia el contador); patas hacia arriba
        self.parts.append(f'<line x1="{x-5}" y1="{y-30}" x2="{x-5}" y2="{y}" stroke="#9aa0a6" stroke-width="2.2"/>'
                          f'<line x1="{x+5}" y1="{y-22}" x2="{x+5}" y2="{y}" stroke="#9aa0a6" stroke-width="2.2"/>'
                          f'<rect x="{x-12}" y="{y}" width="24" height="5" rx="1" fill="#8fa6c2"/>'
                          f'<path d="M{x-10},{y+5} L{x-10},{y+18} A10,10 0 0 0 {x+10},{y+18} L{x+10},{y+5} Z" '
                          f'fill="#a9c1df" stroke="#5d7695" stroke-width="1.2"/>')
        self.label(x, y + 44, name, 10, "middle", weight=700)
        return (x - 5, y - 30), (x + 5, y - 22)

    def mosfet(self, x, y, name, sides, part=None, part_pos=None):
        """sides: {'G': 'left', 'S': 'top', 'D': 'right'} -> devuelve coordenadas de cada pata"""
        self.boards.append(f'<rect x="{x}" y="{y}" width="64" height="54" rx="4" fill="#1f5fa8" stroke="#123c6e" stroke-width="1.2"/>'
                           f'<rect x="{x+18}" y="{y+19}" width="28" height="16" rx="2" fill="#151515"/>'
                           + t(x + 32, y + 31, name, 10, "middle", "#ffffff", 700))
        pos = {"top": (x + 32, y), "bottom": (x + 32, y + 54), "left": (x, y + 27), "right": (x + 64, y + 27)}
        lpos = {"top": (x + 32, y + 14), "bottom": (x + 32, y + 49), "left": (x + 10, y + 31), "right": (x + 54, y + 31)}
        out = {}
        for k, s in sides.items():
            px, py = pos[s]
            self.pad(px, py)
            lx, ly = lpos[s]
            self.top.append(t(lx, ly, k, 10, "middle", "#ffffff", 700))
            out[k] = (px, py)
        return out

    def holder(self, x, y):
        b = [f'<rect x="{x}" y="{y}" width="300" height="124" rx="10" fill="#2f2f2f"/>',
             f'<rect x="{x+6}" y="{y+12}" width="10" height="100" rx="2" fill="#c7c7c7"/>',
             f'<rect x="{x+284}" y="{y+12}" width="10" height="100" rx="2" fill="#c7c7c7"/>']
        for cy in (y + 16, y + 68):
            b.append(f'<rect x="{x+20}" y="{cy}" width="252" height="40" rx="9" fill="#2f9e66" stroke="#1d6b44" stroke-width="1.2"/>'
                     f'<rect x="{x+272}" y="{cy+12}" width="10" height="16" rx="2" fill="#d0d0d0"/>'
                     + t(x + 146, cy + 25, "18650 · 3,7 V", 12, "middle", "#ffffff", 600)
                     + t(x + 258, cy + 26, "+", 15, "middle", "#ffffff", 700)
                     + t(x + 34, cy + 26, "−", 15, "middle", "#ffffff", 700))
        self.boards.append("".join(b))
        self.label(x + 150, y + 144, "Portapilas 2×18650 EN PARALELO", 12, "middle", weight=700)
        self.label(x + 150, y + 160, "+ unidas a la derecha, − a la izquierda", 10, "middle", MUTED)
        return (x + 294, y + 62), (x + 6, y + 62)

    def bms(self, x, y):
        self.boards.append(f'<rect x="{x}" y="{y}" width="140" height="92" rx="4" fill="#1f5fa8" stroke="#123c6e" stroke-width="1.2"/>'
                           f'<rect x="{x+54}" y="{y+36}" width="22" height="16" fill="#111"/>'
                           f'<rect x="{x+84}" y="{y+34}" width="20" height="20" fill="#111"/>')
        p = {"B+": (x + 12, y + 22), "B−": (x + 12, y + 70), "P+": (x + 128, y + 22), "P−": (x + 128, y + 70)}
        for k, (px, py) in p.items():
            self.top.append(f'<rect x="{px-7}" y="{py-6}" width="14" height="12" rx="2" fill="#d4a72c" stroke="#7a5c00"/>')
            left = px < x + 70
            self.top.append(t(px + (12 if left else -12), py + 4, k, 11, "start" if left else "end", "#ffffff", 700))
        self.label(x + 70, y + 110, "BMS1 · protección", 12, "middle", weight=700)
        return p

    def buck(self, x, y):
        self.boards.append(f'<rect x="{x}" y="{y}" width="120" height="92" rx="4" fill="#5b3fa0" stroke="#3a2470" stroke-width="1.2"/>'
                           f'<rect x="{x+40}" y="{y+24}" width="40" height="40" rx="5" fill="#4a4a4a"/>'
                           + t(x + 60, y + 48, "4R7", 9, "middle", "#dddddd"))
        p = {"VIN": (x + 10, y + 26), "GND": (x + 10, y + 70), "VOUT": (x + 110, y + 26), "GND2": (x + 110, y + 70)}
        for k, (px, py) in p.items():
            self.pad(px, py)
        self.top.append(t(x + 20, y + 30, "VIN", 9, "start", "#ffffff", 700) + t(x + 20, y + 74, "GND", 9, "start", "#ffffff", 700)
                        + t(x + 100, y + 30, "VOUT", 9, "end", "#ffffff", 700) + t(x + 100, y + 74, "GND", 9, "end", "#ffffff", 700))
        self.label(x + 60, y + 110, "U2 · convertidor", 12, "middle", weight=700)
        self.label(x + 60, y + 125, "3,3 V · ≥1 A", 10, "middle", MUTED)
        return p

    def c3(self, x, y, hi=(), faded=False, callouts=True):
        L = ["5V", "GND", "3V3", "IO4", "IO3", "IO2", "IO1", "IO0"]
        R = ["IO5", "IO6", "IO7", "IO8", "IO9", "IO10", "IO20", "IO21"]
        op = ' opacity="0.5"' if faded else ""
        g = [f'<g{op}>',
             f'<rect x="{x}" y="{y}" width="140" height="226" rx="9" fill="#22232b" stroke="#000" stroke-width="1"/>',
             f'<rect x="{x+45}" y="{y-11}" width="50" height="19" rx="6" fill="#a9afb6" stroke="#6d737a"/>',
             f'<rect x="{x+52}" y="{y+96}" width="36" height="36" rx="2" fill="#3a3a46"/>',
             t(x + 70, y + 118, "C3", 10, "middle", "#c9c9d6", 700),
             f'<rect x="{x+22}" y="{y+12}" width="14" height="10" rx="2" fill="#e6e6e6"/>',
             t(x + 29, y + 33, "RST", 7, "middle", "#bfbfbf"),
             f'<rect x="{x+112}" y="{y+13}" width="10" height="6" fill="#e03131"/>']
        pins = {}
        for i, (a, b) in enumerate(zip(L, R)):
            py = y + 46 + 23 * i
            pins[a] = (x + 14, py)
            pins[b] = (x + 126, py)
            g.append(t(x + 26, py + 4, a, 9.5, "start", "#ffffff", 600))
            g.append(t(x + 114, py + 4, b, 9.5, "end", "#ffffff", 600))
        g.append("</g>")
        self.boards.append("".join(g))
        for k, (px, py) in pins.items():
            if faded and k not in hi:
                continue
            self.pad(px, py, hi=k in hi)
        self.label(x + 70, y + 250, "U1 · ESP32-C3 Super Mini", 12, "middle", weight=700)
        return pins

    def cam(self, x, y, hi=(), faded=False, name="U4 · ESP32-CAM"):
        L = ["IO4", "IO2", "IO14", "IO15", "IO13", "IO12", "GND", "5V"]
        R = ["GND", "U0T", "U0R", "VCC", "GND", "IO0", "IO16", "3V3"]
        op = ' opacity="0.5"' if faded else ""
        zig = " ".join(f"{x+44+i*10},{y+(10 if i % 2 == 0 else 24)}" for i in range(10))
        g = [f'<g{op}>',
             f'<rect x="{x}" y="{y}" width="180" height="292" rx="7" fill="#2b2f36" stroke="#000" stroke-width="1"/>',
             f'<polyline points="{zig}" fill="none" stroke="#d4a72c" stroke-width="2.5"/>',
             f'<circle cx="{x+158}" cy="{y+16}" r="5" fill="#c0c0c0" stroke="#777"/>',
             f'<rect x="{x+64}" y="{y+96}" width="52" height="52" rx="3" fill="#111"/>',
             f'<circle cx="{x+90}" cy="{y+122}" r="18" fill="#333"/>',
             f'<circle cx="{x+90}" cy="{y+122}" r="9" fill="#1c3d6e"/>',
             f'<rect x="{x+72}" y="{y+56}" width="36" height="22" rx="2" fill="#f1f3f5" stroke="#999"/>',
             t(x + 90, y + 71, "flash", 8, "middle", "#555"),
             f'<rect x="{x+64}" y="{y+176}" width="52" height="60" rx="3" fill="#9aa0a6"/>',
             t(x + 90, y + 210, "microSD", 8, "middle", "#2b2f36")]
        pins = {}
        for i, (a, b) in enumerate(zip(L, R)):
            py = y + 40 + 30 * i
            pins[a if a != "GND" else "GND_L"] = (x + 14, py)
            pins[{"GND": f"GND_R{i}"}.get(b, b)] = (x + 166, py)
            g.append(t(x + 26, py + 4, a, 9.5, "start", "#ffffff", 600))
            g.append(t(x + 154, py + 4, b, 9.5, "end", "#ffffff", 600))
        g.append("</g>")
        self.boards.append("".join(g))
        for k, (px, py) in pins.items():
            if faded and k not in hi:
                continue
            self.pad(px, py, hi=k in hi)
        self.label(x + 90, y + 314, name, 12, "middle", weight=700)
        return pins


    # ---------- módulos v0.3 ----------
    def holder1(self, x, y):
        self.boards.append(
            f'<rect x="{x}" y="{y}" width="300" height="58" rx="9" fill="#2f2f2f"/>'
            f'<rect x="{x+6}" y="{y+9}" width="10" height="40" rx="2" fill="#c7c7c7"/>'
            f'<rect x="{x+284}" y="{y+9}" width="10" height="40" rx="2" fill="#c7c7c7"/>'
            f'<rect x="{x+20}" y="{y+9}" width="252" height="40" rx="9" fill="#2f9e66" stroke="#1d6b44" stroke-width="1.2"/>'
            f'<rect x="{x+272}" y="{y+21}" width="10" height="16" rx="2" fill="#d0d0d0"/>'
            + t(x + 146, y + 34, "18650 · 3,7 V", 12, "middle", "#ffffff", 600)
            + t(x + 258, y + 35, "+", 15, "middle", "#ffffff", 700)
            + t(x + 34, y + 35, "−", 15, "middle", "#ffffff", 700))
        self.label(x + 150, y + 82, "Portapilas 1×18650", 12, "middle", weight=700)
        self.label(x + 150, y + 98, "+ a la derecha, − a la izquierda", 10, "middle", MUTED)
        return (x + 294, y + 29), (x + 6, y + 29)

    def _sqpads(self, p, inside_left):
        for k, (px, py) in p.items():
            self.top.append(f'<rect x="{px-7}" y="{py-6}" width="14" height="12" rx="2" fill="#d4a72c" stroke="#7a5c00"/>')
            right = px > inside_left
            self.top.append(t(px + (-12 if right else 12), py + 4, k, 10, "end" if right else "start", "#ffffff", 700))

    def tp4056(self, x, y, faded=False, hi=()):
        op = ' opacity="0.5"' if faded else ""
        self.boards.append(
            f'<g{op}><rect x="{x}" y="{y}" width="210" height="110" rx="4" fill="#1f5fa8" stroke="#123c6e" stroke-width="1.2"/>'
            f'<rect x="{x-12}" y="{y+38}" width="30" height="34" rx="6" fill="#b9bec4" stroke="#6d737a"/>'
            f'<rect x="{x-6}" y="{y+48}" width="18" height="14" rx="4" fill="#2b2f36"/>'
            f'<rect x="{x+58}" y="{y+38}" width="44" height="34" rx="2" fill="#151515"/>'
            + t(x + 80, y + 59, "TP4056", 8, "middle", "#cfcfcf", 600)
            + f'<rect x="{x+118}" y="{y+30}" width="18" height="14" rx="1" fill="#151515"/>'
            f'<rect x="{x+116}" y="{y+62}" width="24" height="18" rx="1" fill="#151515"/>'
            f'<rect x="{x+34}" y="{y+16}" width="9" height="6" fill="#ff6b6b"/>'
            f'<rect x="{x+34}" y="{y+88}" width="9" height="6" fill="#4dabf7"/></g>')
        p = {"OUT+": (x + 198, y + 18), "B+": (x + 198, y + 42), "B−": (x + 198, y + 66), "OUT−": (x + 198, y + 90)}
        if faded:
            p = {k: v for k, v in p.items() if k in hi}
        self._sqpads(p, x + 100)
        self.label(x + 105, y + 134, "U1 · TP4056 con protección", 12, "middle", weight=700)
        self.label(x + 105, y + 150, "cargador + protección de la batería", 10, "middle", MUTED)
        return {"OUT+": (x + 198, y + 18), "B+": (x + 198, y + 42), "B−": (x + 198, y + 66), "OUT−": (x + 198, y + 90)}

    def tpl5110(self, x, y, faded=False, hi=()):
        op = ' opacity="0.5"' if faded else ""
        names = ["VDD", "GND", "Delay", "DRV", "Done"]
        g = [f'<g{op}><rect x="{x}" y="{y}" width="180" height="160" rx="10" fill="#1f6fc2" stroke="#123c6e" stroke-width="1.2"/>',
             f'<circle cx="{x+160}" cy="{y+20}" r="10" fill="#f1f3f5" stroke="#d4a72c" stroke-width="4"/>',
             f'<circle cx="{x+20}" cy="{y+68}" r="10" fill="#f1f3f5" stroke="#d4a72c" stroke-width="4"/>',
             f'<rect x="{x+34}" y="{y+12}" width="46" height="46" rx="3" fill="#b9bec4" stroke="#6d737a"/>',
             f'<circle cx="{x+57}" cy="{y+35}" r="12" fill="#2b2b2b"/>',
             t(x + 98, y + 50, "Pwr", 9, "start", "#ffffff", 700),
             f'<rect x="{x+102}" y="{y+16}" width="14" height="9" fill="#e9ecef"/>',
             t(x + 122, y + 50, "Timer", 8, "start", "#ffffff", 600),
             f'<rect x="{x+90}" y="{y+70}" width="34" height="22" rx="2" fill="#151515"/>',
             f'<rect x="{x+130}" y="{y+70}" width="22" height="14" rx="1" fill="#151515"/>',
             f'<circle cx="{x+50}" cy="{y+96}" r="14" fill="#e9ecef" stroke="#9aa0a6"/>',
             f'<line x1="{x+42}" y1="{y+96}" x2="{x+58}" y2="{y+96}" stroke="#555" stroke-width="2.5"/>',
             t(x + 128, y + 108, "TPL5110", 9, "middle", "#ffffff", 700)]
        pins = {}
        for i, n in enumerate(names):
            px, py = x + 22 + 34 * i, y + 142
            pins[n] = (px, py)
            g.append(t(px, py - 14, n, 8.5, "middle", "#ffffff", 600))
        g.append("</g>")
        self.boards.append("".join(g))
        for k, (px, py) in pins.items():
            if faded and k not in hi:
                continue
            self.pad(px, py, hi=k in hi)
        self.label(x + 90, y - 12, "U2 · TPL5110 temporizador", 12, "middle", weight=700)
        return pins

    def mt3608(self, x, y, faded=False, hi=()):
        op = ' opacity="0.5"' if faded else ""
        self.boards.append(
            f'<g{op}><rect x="{x}" y="{y}" width="200" height="80" rx="4" fill="#1f5fa8" stroke="#123c6e" stroke-width="1.2"/>'
            f'<rect x="{x+34}" y="{y+12}" width="30" height="56" rx="2" fill="#2f6fdb" stroke="#173f86"/>'
            f'<circle cx="{x+49}" cy="{y+20}" r="6" fill="#d4a72c" stroke="#7a5c00"/>'
            f'<line x1="{x+45}" y1="{y+20}" x2="{x+53}" y2="{y+20}" stroke="#5a4300" stroke-width="1.6"/>'
            f'<rect x="{x+86}" y="{y+18}" width="40" height="40" rx="5" fill="#4a4a4a"/>'
            + t(x + 106, y + 42, "22", 9, "middle", "#dddddd")
            + f'<rect x="{x+136}" y="{y+30}" width="16" height="12" rx="1" fill="#151515"/></g>')
        p = {"VIN+": (x + 12, y + 20), "VIN−": (x + 12, y + 60), "VOUT+": (x + 188, y + 20), "VOUT−": (x + 188, y + 60)}
        for k, (px, py) in p.items():
            if faded and k not in hi:
                continue
            self.pad(px, py)
        self.top.append(t(x + 22, y + 9, "VIN+", 8, "start", "#ffffff", 700) + t(x + 22, y + 77, "VIN−", 8, "start", "#ffffff", 700)
                        + t(x + 178, y + 9, "VOUT+", 8, "end", "#ffffff", 700) + t(x + 178, y + 77, "VOUT−", 8, "end", "#ffffff", 700))
        self.label(x + 100, y + 100, "U3 · MT3608 (sube a 5 V)", 12, "middle", weight=700)
        return p

    def led3w(self, cx, cy, name="LED1 · 3 W 850 nm"):
        pts = " ".join(f"{cx + (40 if i % 2 == 0 else 33) * math.cos(math.pi * i / 6)},"
                       f"{cy + (40 if i % 2 == 0 else 33) * math.sin(math.pi * i / 6)}" for i in range(12))
        self.parts.append(f'<polygon points="{pts}" fill="#c9ced4" stroke="#8a9096" stroke-width="1.2"/>'
                          f'<circle cx="{cx}" cy="{cy}" r="17" fill="#f8f9fa" stroke="#adb5bd"/>'
                          f'<circle cx="{cx}" cy="{cy}" r="11" fill="#e8d9b0" stroke="#b39b5c"/>'
                          f'<rect x="{cx-36}" y="{cy-7}" width="13" height="14" rx="2" fill="#d4a72c" stroke="#7a5c00"/>'
                          f'<rect x="{cx+23}" y="{cy-7}" width="13" height="14" rx="2" fill="#d4a72c" stroke="#7a5c00"/>')
        self.label(cx - 29, cy - 12, "+", 13, "middle", W["red"], 700)
        self.label(cx + 29, cy - 12, "−", 13, "middle", INK, 700)
        if name:
            self.label(cx, cy + 58, name, 11, "middle", weight=700)
        return (cx - 30, cy), (cx + 30, cy)

    def svg(self):
        grid = f"g{self.sid}"
        return (f'<svg class="bb" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{self.aria}">'
                f'<defs><pattern id="{grid}" width="20" height="20" patternUnits="userSpaceOnUse">'
                f'<circle cx="10" cy="10" r="1.3" fill="#cfd8d2"/></pattern></defs>'
                f'<rect width="{self.w}" height="{self.h}" fill="{MAT}"/>'
                f'<rect width="{self.w}" height="{self.h}" fill="url(#{grid})"/>'
                + "".join(self.boards) + "".join(self.wires) + "".join(self.parts) + "".join(self.top) + "</svg>")
