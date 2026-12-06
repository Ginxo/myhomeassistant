from draw import Sheet, W, MUTED, t


def step1():
    s = Sheet(900, 400, "s1", "Paso 1: la celda va a B+ y B− del TP4056; sus salidas OUT+ y OUT− forman las dos tiras.")
    tp = s.tp4056(200, 100)
    plus, minus = s.holder1(480, 200)
    s.rails(380, 880, 40, 360)
    s.wire([tp["B+"], (840, 142), (840, 229), plus], "red", 1, at=(620, 142))
    s.wire([tp["B−"], (470, 166), (470, 229), minus], "black", 2, at=(470, 198))
    s.wire([tp["OUT+"], (560, 118), (560, 40)], "red", 3, at=(500, 118))
    s.wire([tp["OUT−"], (430, 190), (430, 360)], "black", 4, at=(430, 290))
    s.dot(560, 40, "red"); s.dot(430, 360, "black")
    s.top.append(f'<line x1="150" y1="155" x2="186" y2="155" stroke="{MUTED}" stroke-width="1.4" stroke-dasharray="3 3"/>')
    s.label(144, 151, "USB-C:", 11, "end", weight=700)
    s.label(144, 166, "para cargar", 10, "end", MUTED)
    s.label(144, 180, "sin sacar la celda", 10, "end", MUTED)
    return s.svg()


def step2():
    s = Sheet(1000, 430, "s2", "Paso 2: el TPL5110 toma la batería de las tiras y, por su pin DRV, alimenta la entrada del MT3608.")
    s.rails(20, 980, 40, 400)
    tp = s.tpl5110(100, 90)
    mt = s.mt3608(520, 200)
    s.wire([(60, 40), (60, 290), (tp["VDD"][0], 290), tp["VDD"]], "red", 5, at=(60, 170)); s.dot(60, 40, "red")
    gx = tp["GND"][0]
    s.wire([tp["GND"], (gx, 400)], "black", 6, at=(gx, 340)); s.dot(gx, 400, "black")
    s.wire([tp["DRV"], (tp["DRV"][0], 330), (480, 330), (480, 220), mt["VIN+"]], "orange", 7, at=(350, 330))
    s.wire([mt["VIN−"], (505, 260), (505, 400)], "black", 8, at=(505, 360)); s.dot(505, 400, "black")
    # llamadas
    dash = f'stroke="{MUTED}" stroke-width="1.4" stroke-dasharray="3 3"'
    s.top.append(f'<line x1="170" y1="125" x2="300" y2="110" {dash}/>')
    s.label(306, 108, "Pwr: enciende la cámara a mano", 11, weight=700)
    s.label(306, 123, "(sirve para las comprobaciones)", 10, fill=MUTED)
    s.top.append(f'<line x1="165" y1="186" x2="300" y2="160" {dash}/>')
    s.label(306, 158, "potenciómetro: tiempo entre lecturas", 11, weight=700)
    s.label(306, 173, "no lo toques todavía", 10, fill=MUTED)
    s.top.append(f'<line x1="282" y1="208" x2="300" y2="205" {dash}/>')
    s.label(306, 209, "Delay y Done: nada por ahora", 11, weight=700)
    s.top.append(f'<line x1="569" y1="214" x2="600" y2="160" {dash}/>')
    s.label(606, 158, "tornillo: a la izquierda hasta 5,0 V", 11, weight=700, fill=W["red"])
    s.label(606, 173, "puede necesitar muchas vueltas", 10, fill=MUTED)
    s.label(730, 244, "← aquí mides 5,0 V", 11, weight=700)
    s.label(730, 259, "(entre VOUT+ y VOUT−)", 10, fill=MUTED)
    return s.svg()


def step3():
    s = Sheet(1000, 470, "s3", "Paso 3: el MT3608 alimenta el pin 5V de la cámara, con C1 al lado; el pin IO13 de la cámara avisa al TPL5110 por Done.")
    s.rails(20, 980, 40, 440)
    tp = s.tpl5110(60, 90, faded=True, hi=("Done",))
    mt = s.mt3608(300, 320, faded=True, hi=("VOUT+", "VOUT−"))
    cam = s.cam(720, 90, hi=("5V", "GND_L", "IO13"))
    # 9 · VOUT+ -> 5V
    s.wire([mt["VOUT+"], cam["5V"]], "blue", 9, at=(560, 340))
    # 10 · VOUT- -> tira -, GND de la cámara -> tira -
    s.wire([mt["VOUT−"], (520, 380), (520, 440)], "black", 10, at=(520, 412)); s.dot(520, 440, "black")
    s.wire([cam["GND_L"], (700, 310), (700, 440)], "black", 10, at=(700, 405), over=True); s.dot(700, 440, "black")
    # 11 · C1
    s.dot(630, 340, "blue")
    c1p, c1m = s.elec(630, 384, "C1", "1000 µF", side="left")
    s.wire([(630, 340), c1p], "blue")
    s.wire([c1m, (630, 440)], "black"); s.dot(630, 440, "black")
    s.badge(658, 384, 11)
    # 12 · IO13 -> Done
    s.wire([cam["IO13"], (680, 250), (680, 290), (tp["Done"][0], 290), tp["Done"]], "green", 12, at=(450, 290))
    # 13 · R1 entre Done y tira -
    dx = tp["Done"][0]
    s.dot(dx, 290, "green")
    r1a, r1b = s.resistor(dx, 345, "100k", True, "R1")
    s.wire([(dx, 290), r1a], "gray")
    s.wire([r1b, (dx, 440)], "black", 13, at=(dx, 400)); s.dot(dx, 440, "black")
    return s.svg()


def step4():
    s = Sheet(1200, 500, "s4", "Paso 4: la cámara mide la batería en IO14 con R2 y R3, y enciende el LED de 3 W con el transistor Q1 desde su pin 3V3.")
    s.rails(20, 1180, 40, 470)
    tp = s.tpl5110(60, 90, faded=True, hi=("DRV",))
    cam = s.cam(620, 110, hi=("IO14", "IO2", "3V3"))
    # 14 · DRV -> R2 -> IO14
    r2a, r2b = s.resistor(400, 210, "100k", False, "R2")
    s.wire([tp["DRV"], (tp["DRV"][0], 280), (340, 280), (340, 210), r2a], "orange", 14, at=(258, 280))
    s.wire([r2b, cam["IO14"]], "teal")
    # 15 · R3 + 100 nF a la tira -
    s.dot(480, 210, "teal")
    r3a, r3b = s.resistor(480, 300, "100k", True, "R3", "left")
    s.wire([(480, 210), r3a], "teal")
    s.wire([r3b, (480, 470)], "black", 15, at=(480, 400)); s.dot(480, 470, "black")
    s.dot(560, 210, "teal")
    ca, cb = s.ceramic(560, 300, side="right")
    s.wire([(560, 210), ca], "teal")
    s.wire([cb, (560, 470)], "black"); s.dot(560, 470, "black")
    # 16 · 3V3 -> S de Q1
    q1 = s.mosfet(960, 200, "Q1", {"S": "top", "G": "left", "D": "bottom"})
    s.label(1034, 231, "Q1 · AO3401", 11, weight=700)
    s.wire([cam["3V3"], (820, 360), (820, 140), (992, 140), q1["S"]], "purple", 16, at=(820, 250))
    # 17 · IO2 -> R4 -> G de Q1
    r4a, r4b = s.resistor(760, 75, "220", False, "R4")
    s.wire([cam["IO2"], (605, 180), (605, 75), r4a], "yellow", 17, at=(605, 128))
    s.wire([r4b, (930, 75), (930, 227)], "yellow", over=True)
    s.dot(930, 227, "yellow")
    # 18 · R5 entre G y S de Q1
    s.dot(870, 140, "purple")
    r5a, r5b = s.resistor(870, 184, "10k", True, "R5")
    s.wire([(870, 140), r5a], "purple")
    s.wire([r5b, (870, 227), q1["G"]], "gray", 18, at=(900, 227))
    # 19 · D de Q1 -> R6 -> + del LED
    r6a, r6b = s.resistor(992, 305, "18", True, "R6")
    s.label(1006, 320, "½ W", 10, fill=MUTED)
    s.wire([q1["D"], r6a], "gray")
    an, ka = s.led3w(1060, 395)
    s.wire([r6b, (992, 395), an], "gray", 19, at=(992, 365))
    # 20 · - del LED -> tira -
    s.wire([ka, (1140, 395), (1140, 470)], "black", 20, at=(1140, 435)); s.dot(1140, 470, "black")
    return s.svg()


def gloss():
    """Pequeños dibujos para el glosario."""
    out = {}
    s = Sheet(150, 60, "gr", "Resistencia con bandas de color")
    a, b = s.resistor(75, 32, "100k"); s.wire([(25, 32), a], "gray"); s.wire([b, (125, 32)], "gray")
    out["R"] = s.svg()
    s = Sheet(150, 90, "gq", "Transistor MOSFET soldado en una placa adaptadora, con sus patas G, S y D")
    s.mosfet(43, 18, "Q", {"G": "left", "S": "top", "D": "right"})
    out["Q"] = s.svg()
    s = Sheet(150, 80, "gc", "Condensador electrolítico con franja negativa")
    s.elec(60, 44, "", "")
    out["C"] = s.svg()
    s = Sheet(150, 60, "gk", "Condensador cerámico marcado 104")
    s.ceramic(75, 30, side="none")
    out["K"] = s.svg()
    s = Sheet(150, 100, "gl", "LED de 3 W sobre su estrella de aluminio, con los contactos + y −")
    s.led3w(75, 52, "")
    out["L"] = s.svg()
    return out
