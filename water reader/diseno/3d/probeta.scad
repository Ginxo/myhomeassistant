// Probeta de raíl y clip: imprimir antes que las piezas para ajustar `holgura`.
// Dos piezas de L_PROBETA mm, ya en postura de impresión (z = 0 en la cama):
//   - hembra: trozo de canal con el tope (+Y) y la muesca, boca abajo
//     (la cara superior del canal sobre la cama);
//   - macho: placa de `pared` mm (la tapa superior de la caja) con el raíl y
//     la lengüeta del clip, placa sobre la cama.
// Prueba: el macho entra por la boca de la hembra hasta el tope, el clip salta
// solo, y se suelta apretando la punta de la lengüeta hacia la placa.

include <rail.scad>

L_PROBETA = 40;
separacion = 4;

_ztop = rail_alto + holgura + rail_techo;
_px0 = -(rail_ancho / 2 + rail_cola / tan(rail_flanco)) - 2;
_px1 = clip_x + clip_ancho + clip_ranura + 2;

module probeta_hembra() {
    // girada 180° sobre X: la cara superior del canal queda en z = 0
    translate([0, 0, _ztop]) rotate([180, 0, 0]) lado_hembra(L_PROBETA);
}

module probeta_macho() {
    translate([0, 0, pared]) {
        difference() {
            translate([_px0, -L_PROBETA / 2, -pared]) cube([_px1 - _px0, L_PROBETA, pared]);
            clip_hueco(L_PROBETA);
        }
        lado_macho(L_PROBETA, bolsillo = false);
    }
}

// una al lado de la otra en X, centradas en el origen
_ancho_h = _hx1() - _hx0();
_ancho_m = _px1 - _px0;
_total = _ancho_h + separacion + _ancho_m;
translate([-_total / 2 - _hx0(), 0, 0]) probeta_hembra();
translate([-_total / 2 + _ancho_h + separacion - _px0, 0, 0]) probeta_macho();
