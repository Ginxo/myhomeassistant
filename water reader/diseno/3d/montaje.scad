// Montaje: contador, soporte, caja y tapa en su sitio, con la hornacina como
// contexto semitransparente. Mundo: mm, origen en el centro del cristal, Z arriba,
// techo en z = h_techo, -Y = puerta. Distancias de la hornacina medidas desde el
// borde del contador (radio 42,5).
include <caja.scad>
include <soporte.scad>
_caja_solo = false;
_soporte_solo = false;

r_cont = 42.5;
pared_izq = -(r_cont + 260);
pared_der = r_cont + 250;
pared_fondo = r_cont + 155;
plano_puerta = -(r_cont + 65);
puerta = [347, 227];             // ancho x alto, centrada en X sobre el contador
grosor_ctx = 10;

module montaje() {
    // contador
    translate([0, 0, -40]) cylinder(d = 85, h = 40, $fn = 64);
    soporte();
    caja();
    tapa();
    // contexto (no forma parte de ninguna pieza)
    %translate([-300, -300, h_techo]) cube([600, 600 + pared_fondo + 300, 1]);
    %translate([pared_izq - grosor_ctx, plano_puerta, -40]) cube([grosor_ctx, pared_fondo - plano_puerta, h_techo + 40]);
    %translate([pared_der, plano_puerta, -40]) cube([grosor_ctx, pared_fondo - plano_puerta, h_techo + 40]);
    %translate([pared_izq, pared_fondo, -40]) cube([pared_der - pared_izq, grosor_ctx, h_techo + 40]);
    // pared de la puerta con su hueco
    %difference() {
        translate([pared_izq, plano_puerta - grosor_ctx, -40]) cube([pared_der - pared_izq, grosor_ctx, h_techo + 40]);
        translate([-puerta[0] / 2, plano_puerta - grosor_ctx - 1, (h_techo - puerta[1]) / 2])
            cube([puerta[0], grosor_ctx + 2, puerta[1]]);
    }
}

montaje();
