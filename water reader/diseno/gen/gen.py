import sys
from draw import W
from steps import step1, step2, step3, step4, gloss

OUT = sys.argv[1]
G = gloss()


def wl(n, color, text):
    return (f'<li><span class="wn" style="--wc:{W[color]}">{n}</span>'
            f'<span>{text}</span></li>')


def step(num, title, intro, svg, wires, after="", before=""):
    return f"""
  <section class="step">
    <div class="step-head"><span class="sn">Paso {num}</span><h2>{title}</h2></div>
    <p>{intro}</p>
    {before}
    <figure class="mat"><div class="scroll">{svg}</div></figure>
    <ol class="wires">{''.join(wires)}</ol>
    {after}
  </section>"""


def note(kind, text):
    return f'<p class="note {kind}"><b>{"Antes de empezar" if kind == "pre" else "Comprueba"}:</b> {text}</p>'


CSS = open(__file__.replace("gen.py", "page.css")).read()

parts = [
    ("R", "Resistencia", "R1…R6",
     "Frena la corriente. Da igual en qué sentido la pongas. El valor se lee en las bandas de colores: "
     "<span class='mono'>100 k</span> marrón-negro-amarillo · <span class='mono'>10 k</span> marrón-negro-naranja · "
     "<span class='mono'>220 Ω</span> rojo-rojo-marrón · <span class='mono'>18 Ω</span> marrón-gris-negro. "
     "Si dudas, mídela con el multímetro."),
    ("Q", "Transistor (MOSFET)", "Q1",
     "Es <b>un interruptor sin partes móviles</b>: en vez de pulsarlo con el dedo, se acciona con una señal en su pata <b>G</b>. "
     "Las otras dos patas, <b>S</b> y <b>D</b>, son los dos lados del interruptor. Es diminuto: suéldalo a una placa "
     "adaptadora SOT-23. En el AO3401, la pata 1 es G, la 2 es S y la 3 es D.<br>"
     "<b>Q1</b> enciende y apaga el LED cuando la cámara se lo pide."),
    ("C", "Condensador electrolítico", "C1",
     "Un pequeño depósito de energía para los picos de consumo. <b>Tiene sentido:</b> la pata larga es + y el lado "
     "de la franja con «−» va a la tira −. Si lo pones al revés, se estropea."),
    ("K", "Condensador cerámico", "C2 · 100 nF",
     "Filtra ruido eléctrico. Lleva impreso «104» y da igual en qué sentido lo pongas."),
    ("L", "LED de 3 W", "LED1",
     "Viene soldado en una estrella de aluminio con dos contactos, <b>+</b> y <b>−</b>, marcados al lado. "
     "Aquí trabaja a unos 100 mA, muy por debajo de sus 3 W, así que no necesita disipador. Es infrarrojo y no se ve "
     "a simple vista: para comprobar si enciende, míralo con la cámara del móvil."),
]

gloss_html = "".join(
    f'<div class="part"><div class="pic">{G[k]}</div><div class="ptxt"><h3>{name} <span class="refs">{refs}</span></h3>'
    f'<p>{txt}</p></div></div>' for k, name, refs, txt in parts)

html = f"""<title>Hardware del lector de agua</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap">
<style>{CSS}</style>
<div class="wrap">
  <header>
    <div class="eyebrow">Lector del contador · montaje · v0.3</div>
    <h1>Hardware del lector de agua</h1>
    <p class="lead">Cómo conectarlo todo en cuatro pasos, con las piezas que ya tienes. Cada cable lleva un número, y la lista de debajo de cada dibujo dice de dónde a dónde va. Iluminación y lente siguen pendientes de la prueba.</p>
    <ul class="rules">
      <li><b>Las dos tiras</b> son dos pistas largas de la placa perforada (o dos cables gruesos). La <b class="c-red">roja</b> es el + de la batería y la <b class="c-blk">negra</b> es GND (−). Todo lo que el dibujo une a una tira se suelda a esa tira.</li>
      <li><b>Los cables pueden cruzarse.</b> Solo se conectan donde hay un punto o una pata. Si un cable pasa por encima de otro sin tocarlo, se dibuja con un hueco.</li>
      <li><b>Monta sin la celda puesta</b> y ponla solo para las comprobaciones.</li>
      <li><b>Guíate por los nombres impresos en cada placa</b> (OUT+, DRV, IO13…). El orden de los pines del dibujo es el de las placas más comunes, pero puede cambiar.</li>
    </ul>
  </header>

  <section>
    <h2>Las piezas y cómo reconocerlas</h2>
    <p>Las letras indican el tipo de pieza: <b>R</b> resistencia, <b>Q</b> transistor, <b>C</b> condensador y <b>U</b> placa o módulo. Hay cuatro módulos: <b>U1</b> TP4056 (carga y protege la batería), <b>U2</b> TPL5110 (el temporizador que enciende y apaga la cámara), <b>U3</b> MT3608 (sube la tensión de la batería a 5 V) y <b>U4</b> la ESP32-CAM.</p>
    <div class="parts">{gloss_html}</div>
  </section>
"""

html += step(1, "Batería y tiras de alimentación",
             "La celda se conecta al TP4056, que la protege y permite cargarla por USB sin sacarla. Sus salidas OUT forman las dos tiras de las que cuelga todo lo demás.",
             step1(),
             [wl(1, "red", "+ del portapilas → <b>B+</b> del TP4056"),
              wl(2, "black", "− del portapilas → <b>B−</b> del TP4056"),
              wl(3, "red", "<b>OUT+</b> del TP4056 → tira +"),
              wl(4, "black", "<b>OUT−</b> del TP4056 → tira −")],
             after=note("chk", "pon la celda y mide con el multímetro entre la tira + y la tira −. Debe marcar entre 3,0 y 4,2 V. Si marca 0 V, enchufa un momento el USB: la protección se activa sola con una celda nueva y se libera al cargar. Quita la celda para seguir."))

html += step(2, "El temporizador y el elevador a 5 V",
             "El TPL5110 está siempre conectado a la batería, gastando casi nada. Cada cierto tiempo da corriente por su pin <b>DRV</b>, y el MT3608 la convierte en los 5 V que alimentarán la cámara.",
             step2(),
             [wl(5, "red", "tira + → <b>VDD</b> del TPL5110"),
              wl(6, "black", "<b>GND</b> del TPL5110 → tira −"),
              wl(7, "orange", "<b>DRV</b> del TPL5110 → <b>VIN+</b> del MT3608"),
              wl(8, "black", "<b>VIN−</b> del MT3608 → tira −")],
             before=note("pre", "en la cara de abajo del TPL5110 hay un puente marcado <b>LED Enable</b>: dos cuadraditos unidos por una pista muy fina. Córtala con un cúter para que el LED «Timer» no se encienda dentro de la caja (la cámara lo vería). El puente <b>Trim Enable</b> déjalo como está."),
             after=note("chk", "este es el paso importante. El MT3608 suele venir ajustado muy por encima de 5 V, y así quemaría la cámara. Pon la celda y pulsa <b>Pwr</b> en el TPL5110. Mide entre <b>VOUT+</b> y <b>VOUT−</b> del MT3608 y gira el tornillo de su potenciómetro azul hacia la izquierda hasta que marque <b>5,0 V</b>. Puede necesitar muchas vueltas antes de empezar a bajar."))

html += step(3, "La cámara",
             "La cámara recibe los 5 V por su pin 5V; su propio regulador los baja a 3,3 V. Cuando termina, pone su pin IO13 a nivel alto, y el TPL5110 corta la corriente hasta la siguiente vez.",
             step3(),
             [wl(9, "blue", "<b>VOUT+</b> del MT3608 → pin <b>5V</b> de la cámara"),
              wl(10, "black", "<b>VOUT−</b> del MT3608 → tira −, y pin <b>GND</b> de la cámara (el que está junto a 5V) → tira −"),
              wl(11, "gray", "<b>C1</b> (1000 µF) entre el cable azul y la tira −, lo más cerca posible del pin 5V. Pata larga al azul"),
              wl(12, "green", "pin <b>IO13</b> de la cámara → <b>Done</b> del TPL5110"),
              wl(13, "gray", "<b>R1</b> (100 k): entre <b>Done</b> y la tira −")],
             before=note("pre", "en la ESP32-CAM, cambia la resistencia diminuta de 0 Ω que elige la antena a la posición del conector externo (u.FL) y conecta ahí el latiguillo de la antena. Si no te ves con ello, déjalo para el final: la prueba dirá si hace falta. Pon la cámara sobre tira de pines hembra para poder sacarla y programarla en el ESP32-CAM-MB."),
             after=note("chk", "con la celda puesta, pulsa <b>Pwr</b>. El pin 3V3 de la cámara debe marcar 3,3 V y la cámara debe arrancar. Mientras no tenga su programa, se quedará encendida; quita la celda para apagarla."))

html += step(4, "Medida de la batería y luz",
             "Dos cosas: la cámara mide la tensión de la batería en IO14 (R2 y R3 la reducen a la mitad, para que la cámara pueda leerla), y enciende el LED de 3 W a través del transistor Q1.",
             step4(),
             [wl(14, "orange", "desde <b>DRV</b> del TPL5110 (el cable naranja 7) → <b>R2</b> (100 k) → pin <b>IO14</b> de la cámara"),
              wl(15, "black", "<b>R3</b> (100 k) y un cerámico de 100 nF: entre el pin IO14 y la tira −"),
              wl(16, "purple", "pin <b>3V3</b> de la cámara → pata <b>S</b> de Q1"),
              wl(17, "yellow", "pin <b>IO2</b> de la cámara → <b>R4</b> (220 Ω) → pata <b>G</b> de Q1"),
              wl(18, "gray", "<b>R5</b> (10 k): entre la pata <b>G</b> y la pata <b>S</b> de Q1"),
              wl(19, "gray", "pata <b>D</b> de Q1 → <b>R6</b> (18 Ω, ½ W) → contacto <b>+</b> del LED"),
              wl(20, "black", "contacto <b>−</b> del LED → tira −")],
             after='<p class="note">R6 puede ser también <b>dos resistencias de 39 Ω</b> puestas una al lado de la otra (las dos patas de un lado juntas y las dos del otro, juntas). Coloca el LED <b>inclinado unos 45°</b> respecto al cristal del contador para que no haga reflejo. Si la prueba dice que funciona mejor la luz <b>blanca</b>, este paso cambia: lo rehacemos entonces.</p>')

html += open(__file__.replace("gen.py", "tail.html")).read()
open(OUT, "w").write(html)
print("ok", len(html))
