// Soporte de techo del lector de agua: placa con 3 ranuras en arco, columna
// con nervios y, abajo, el lado hembra del raíl (rail.scad).
// Ranuras a ang_ranuras (30/150/270°), fuera de la planta del bloque del raíl:
// bajo cada una sube recto un destornillador (test_ranuras_paso_herramienta).
// La de 270° queda delante de la boca, en el hueco de acceso al clip (es paso
// de herramienta, no material). Nervios a ang_nervios (90/210/330°), entre ranuras.
// Sin rebaje para la cabeza: tornillo 4 x 40 de cabeza alomada + arandela
// DIN 9021 M4 (Ø12) contra la cara inferior plana de la placa.
// Coordenadas del mundo (mm): origen en el centro del cristal, Z arriba, techo en
// z = h_techo (cara superior de la placa). El marco local del raíl se coloca con
// translate([0, 0, z_rail]) y nada más: el raíl queda centrado sobre el eje de la lente.
// Acceso al clip: delante de la boca (y < -largo_rail/2 + rail_saliente) no hay
// material hasta z_rail + 25, para pulsar la lengüeta con un dedo desde la puerta.
//
// Solo: openscad soporte.scad. Desde otro fichero, `use <soporte.scad>` o
// `include` con -D _soporte_solo=false.

include <rail.scad>

_soporte_solo = true;

col = 30;                 // lado de la sección de la columna (mínimo 30)
nervio_t = 4;             // grosor de los nervios
nervio_alto = 35;         // alto de los nervios bajo la placa
nervio_r = 34;            // alcance radial de los nervios en la placa
_ranuras_c = [0, 0];      // centro geométrico de las ranuras (eje Z)

module ranura_arco(r, a0, a1, w, h) {
    // arco de ancho w entre a0 y a1 grados (centros del tornillo), extruido h,
    // con extremos redondos de diametro w: el tornillo llega a +-giro completo
    rotate_extrude(angle = a1 - a0, $fn = 90)
        translate([r - w / 2, 0]) square([w, h]);
    for (a = [a0, a1]) rotate(a) translate([r, 0, 0]) cylinder(d = w, h = h, $fn = 32);
}

module placa_con_ranuras() {
    z0 = h_techo - placa[2];
    translate([_ranuras_c[0], _ranuras_c[1], z0])
    difference() {
        translate([-placa[0] / 2, -placa[1] / 2, 0]) cube(placa);
        // ranuras pasantes, sin rebaje: la cabeza y la arandela DIN 9021 (Ø arandela_d)
        // apoyan en la cara inferior plana, con todo el grueso de la placa debajo
        for (a = ang_ranuras)
            translate([0, 0, -1]) rotate(a - giro)
                ranura_arco(r_ranuras, 0, 2 * giro, ancho_ranura, placa[2] + 2);
    }
}

module nervios() {
    zt = h_techo - placa[2];
    for (a = ang_nervios) rotate(a)
        translate([0, nervio_t / 2, 0]) rotate([90, 0, 0]) linear_extrude(height = nervio_t)
            polygon([[0, zt + 0.5], [nervio_r, zt + 0.5], [nervio_r, zt],
                     [col / 2, zt - nervio_alto], [0, zt - nervio_alto]]);
}

// Del bloque hembra (mas largo que la columna) a la columna, a <= 45 grados: asi la
// cara superior plana del bloque no es un voladizo al imprimir con la placa en la cama.
module transicion(zb) {
    y0 = _boca(largo_rail);
    y1 = largo_rail / 2 + holgura + rail_tope;
    vuelo = max(y1 - col / 2, col / 2 + y0 < 0 ? -(y0 + col / 2) : 0, 0);
    hull() {
        translate([_hx0(), y0, zb - 1]) cube([_hx1() - _hx0(), y1 - y0, 1]);
        translate([-col / 2, -col / 2, zb + ceil(vuelo) + 1]) cube([col, col, 0.01]);
    }
}

module soporte() {
    echo("RANURAS_CENTRO", _ranuras_c);
    echo("RANURAS_ANG", ang_ranuras);
    echo("Z_RAIL", z_rail);
    zb = z_rail + rail_alto + holgura + rail_techo;   // cara superior del bloque hembra
    translate([0, 0, z_rail]) lado_hembra(largo_rail);
    // columna: solapa 1 mm con el bloque y con la placa
    translate([-col / 2, -col / 2, zb - 1]) cube([col, col, h_techo - placa[2] - zb + 2]);
    transicion(zb);
    nervios();
    placa_con_ranuras();
}

if (_soporte_solo) soporte();
