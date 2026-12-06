// Caja de la electrónica del lector de agua (cuerpo + tapa), PETG.
// Coordenadas del mundo (ver componentes.scad): la caja va ya encajada en el
// soporte, con la punta de la lente en [0, 0, d_lente].
//
// Cuerpo: cinco caras cerradas y la boca en +Y, que cierra la tapa. Encima
// lleva el raíl macho y el clip (rail.scad), compuestos como manda rail.scad:
//   caja = union(){ difference(){ cuerpo; clip_hueco(L); } rail_macho(L); clip_macho(L); }
// Tapa: placa en la cara +Y con 4 tornillos M2.5 (rosca directa en el PETG,
// agujero piloto de 2,2 mm) que muerden en cuatro columnas de las esquinas.
// Contra el goteo, la mitad interior de la pared del cuerpo sobresale labio_alto
// mm (el labio) y entra en una ranura de la tapa: el agua de la junta tendría que
// subir por encima del labio para entrar.
//
// Por fuera:
//   - Cara inferior: ventana de la lente con una visera troncocónica y, a
//     led_dist mm, el agujero del LED. Dentro, una pared separa el LED de la
//     cámara y un asiento inclinado sujeta la estrella a led_angulo grados.
//   - Cara +X: paso del USB del TP4056 con un rebaje para un tapón de TPU o de
//     silicona.
//   - Cara -Y (puerta): pulsador flexible impreso para el botón Pwr del TPL5110 y
//     un agujero de 3 mm para ajustar su potenciómetro Delay. El clip del raíl
//     también se suelta desde esta cara.
//   - Cara -X: agujero para un SMA de mampara (antena de 2,4 GHz fuera, cola
//     u.FL dentro).
//   - El potenciómetro del MT3608 se ajusta con la tapa quitada, mirando en -Y
//     por encima del portapilas.
//
// Impresión:
//   - Cuerpo sobre su cara -Y (pieza = "caja"): el raíl, las paredes, las
//     columnas de los tornillos y la pared del LED crecen en vertical; la
//     ventana, el USB y el SMA quedan como agujeros horizontales pequeños (puente
//     corto) y la visera es un voladizo de visera_alto mm.
//   - Tapa plana, con la cara exterior en la cama (pieza = "tapa").
//
// Solo: openscad caja.scad (montaje con los fantasmas en gris). Para exportar:
// -D 'pieza="caja"' o -D 'pieza="tapa"'. Desde otro fichero: include con
// -D _caja_solo=false.

include <componentes.scad>

_caja_solo = true;
pieza = "montaje";            // "montaje", "caja" o "tapa"

// Tornillos de la tapa
torn_off = 3.5;               // del eje del tornillo a las paredes interiores
torn_r = 3.5;                 // radio de la columna
torn_largo = 10;              // largo de la columna desde la boca
torn_piloto = 2.2;            // M2.5 en PETG
torn_paso = 2.9;
torn_cabeza = [5.4, 1.5];     // avellanado de la cabeza (Ø, hondo)

_r_ventana = lente_d / 2 + 1;
_led_luz = 16;                // Ø del paso de luz del LED
_pared_led = [-19, 1.6, 13, 15];   // x, grueso, y final, alto sobre el suelo
_flex = [6, 10, 0.8, 1.2];    // pulsador: ancho, largo, ranura, grueso de la lengüeta
_tapon = [2, 1.2];            // rebaje del tapón del USB: borde, hondo
_toque = 0.05;                // los apoyos se quedan a esto de su pieza (las pruebas no ven solape)

function _torn() = [for (sx = [-1, 1], z = [_F + torn_off, _C - torn_off])
                        [sx * (_x_in - torn_off), z]];
function _boton() = [tpl_x + tpl_boton[0], tpl_z + tpl_boton[1]];

module zona_clip() {   // lo que ocupan clip_hueco y el bolsillo del clip
    e = 1.2;           // grueso del bolsillo en rail.scad
    translate([0, 0, z_rail])
        translate([clip_x - clip_ranura - e, -largo_rail / 2 - pared - 1, -pared - clip_hundir - e])
            cube([clip_ancho + 2 * clip_ranura + 2 * e, clip_largo + pared + 1 + e,
                  pared + clip_hundir + e + 0.01]);
}

module estructura_interior() {
    // pared entre el LED y la cámara
    translate([_pared_led[0], _yi0 - 0.01, _F - 0.01])
        cube([_pared_led[1], _pared_led[2] - _yi0, _pared_led[3]]);
    // columnas de los tornillos de la tapa, unidas a la esquina
    for (t = _torn()) hull() {
        translate([t[0], _y_boca - torn_largo, t[1]]) rotate([-90, 0, 0])
            cylinder(r = torn_r, h = torn_largo, $fn = 32);
        translate([t[0] > 0 ? _x_in - 0.49 : -_x_in - 0.01, _y_boca - torn_largo,
                   t[1] < (_F + _C) / 2 ? _F - 0.01 : _C - 0.49])
            cube([0.5, torn_largo, 0.5]);
    }
    // apoyos de la ESP32-CAM
    for (x = [-esp32_lente_x + 0.5, -esp32_lente_x + esp32cam[0] - 3.5],
         y = [-esp32cam[1] / 2 + 0.5, esp32cam[1] / 2 - 3.5])
        translate([x, y, _F - 0.01]) cube([3, 3, _esp_z0 - _F + 0.01 - _toque]);
    // asiento inclinado del LED, del suelo a la cara de la estrella
    intersection() {
        translate(_led_c) rotate([0, -led_angulo, 0]) translate([0, 0, -led_alto / 2 - 30 - _toque])
            cylinder(d = led_estrella_d + 2, h = 30, $fn = 48);
        translate([-caja_max[0] / 2, _y_cara, _F - 0.01]) cube([caja_max[0], caja_max[1], alto_caja]);
    }
    // saliente del pulsador flexible que aprieta el botón Pwr
    translate([_boton()[0], _yi0 - 0.01, _boton()[1]]) rotate([-90, 0, 0])
        cylinder(d = 3, h = _tpl_y0 - _yi0 + 0.01 - _toque, $fn = 24);
}

module huecos() {
    // ventana de la lente y visera
    translate([0, 0, _z_inf - 0.01]) cylinder(r = _r_ventana, h = pared + 0.02, $fn = 48);
    translate([0, 0, _z_inf - visera_alto - 0.01])
        cylinder(h = visera_alto + 0.02, r1 = _r_ventana + (visera_alto + 0.01) * tan(visera_ang),
                 r2 = _r_ventana, $fn = 48);
    // paso de luz del LED, por su eje
    translate(_led_c) rotate([0, -led_angulo, 0]) translate([0, 0, -40])
        cylinder(d = _led_luz, h = 40, $fn = 48);
    // USB del TP4056 (cara +X) con el rebaje del tapón
    translate([_x_in - 0.01, usb_y - usb_hueco[0] / 2, _usb_z - usb_hueco[1] / 2])
        cube([pared + 1, usb_hueco[0], usb_hueco[1]]);
    translate([caja_max[0] / 2 - _tapon[1], usb_y - usb_hueco[0] / 2 - _tapon[0],
               _usb_z - usb_hueco[1] / 2 - _tapon[0]])
        cube([_tapon[1] + 1, usb_hueco[0] + 2 * _tapon[0], usb_hueco[1] + 2 * _tapon[0]]);
    // SMA (cara -X)
    translate([-caja_max[0] / 2 - 1, sma[0], sma[1]]) rotate([0, 90, 0])
        cylinder(d = sma_d, h = pared + 1.01, $fn = 32);
    // pulsador flexible (cara -Y): ranura en U, bisagra arriba, lengüeta adelgazada
    b = _boton();
    difference() {
        translate([b[0] - _flex[0] / 2 - _flex[2], _y_cara - 1, b[1] - 2 - _flex[2]])
            cube([_flex[0] + 2 * _flex[2], pared + 1.01, _flex[1] + _flex[2]]);
        translate([b[0] - _flex[0] / 2, _y_cara - 2, b[1] - 2])
            cube([_flex[0], pared + 3, _flex[1] + 1]);
    }
    translate([b[0] - _flex[0] / 2, _y_cara - 1, b[1] - 2])
        cube([_flex[0], 1 + pared - _flex[3], _flex[1]]);
    // potenciómetro Delay del TPL5110 (cara -Y)
    translate([tpl_x + tpl_pot[0], _y_cara - 1, tpl_z + tpl_pot[1]]) rotate([-90, 0, 0])
        cylinder(d = 3, h = pared + 1.01, $fn = 24);
    // agujeros piloto de los tornillos
    for (t = _torn())
        translate([t[0], _y_boca - torn_largo + 1, t[1]]) rotate([-90, 0, 0])
            cylinder(d = torn_piloto, h = torn_largo, $fn = 20);
}

module cuerpo() {
    difference() {
        union() {
            difference() {
                union() {
                    translate([-caja_max[0] / 2, _y_cara, _z_inf])
                        cube([caja_max[0], _y_boca - _y_cara, alto_caja]);
                    // labio contra goteo (la parte interior queda hueca abajo)
                    translate([-_x_in - labio_t, _y_boca - 0.01, _F - labio_t])
                        cube([2 * (_x_in + labio_t), labio_alto + 0.01, _C - _F + 2 * labio_t]);
                    // visera de la cámara
                    translate([0, 0, _z_inf - visera_alto])
                        cylinder(h = visera_alto + 0.01,
                                 r1 = _r_ventana + 1.6 + visera_alto * tan(visera_ang),
                                 r2 = _r_ventana + 1.6, $fn = 48);
                }
                translate([-_x_in, _yi0, _F]) cube([2 * _x_in, caja_max[1], _C - _F]);
            }
            estructura_interior();
        }
        huecos();
    }
}

module caja(rail = true) {
    echo("LENTE", _lente);
    echo("Z_RAIL", z_rail);
    difference() {
        cuerpo();
        translate([0, 0, z_rail]) clip_hueco(largo_rail);
    }
    if (rail) translate([0, 0, z_rail]) {
        rail_macho(largo_rail);
        clip_macho(largo_rail);
    }
}

module tapa() {
    g = labio_t + holgura;
    difference() {
        translate([-caja_max[0] / 2, _y_boca, _z_inf]) cube([caja_max[0], tapa_t, alto_caja]);
        // ranura del labio
        difference() {
            translate([-_x_in - g, _y_boca - 0.01, _F - g])
                cube([2 * (_x_in + g), labio_alto + holgura + 0.01, _C - _F + 2 * g]);
            translate([-_x_in + holgura, _y_boca - 0.02, _F + holgura])
                cube([2 * (_x_in - holgura), labio_alto + holgura + 0.04, _C - _F - 2 * holgura]);
        }
        for (t = _torn()) {
            translate([t[0], _y_boca - 1, t[1]]) rotate([-90, 0, 0])
                cylinder(d = torn_paso, h = tapa_t + 2, $fn = 20);
            translate([t[0], _y_fin - torn_cabeza[1], t[1]]) rotate([-90, 0, 0])
                cylinder(d = torn_cabeza[0], h = torn_cabeza[1] + 1, $fn = 24);
        }
    }
}

// Volumen interior útil: el hueco de la caja más la ventana de la lente, menos
// lo que hay dentro (pared del LED, columnas, apoyos, asiento, pulsador) y menos
// el clip y su bolsillo.
module cavidad() {
    difference() {
        union() {
            translate([-_x_in, _yi0, _F]) cube([2 * _x_in, _y_boca - _yi0, _C - _F]);
            translate([0, 0, _z_inf - visera_alto]) cylinder(r = _r_ventana, h = visera_alto + pared + 0.01, $fn = 48);
        }
        estructura_interior();
        zona_clip();
    }
}

if (_caja_solo) {
    if (pieza == "caja") translate([0, 0, -_y_cara]) rotate([90, 0, 0]) caja();
    else if (pieza == "tapa") translate([0, 0, _y_fin]) rotate([-90, 0, 0]) tapa();
    else {
        caja();
        tapa();
        %fantasmas();
    }
}
