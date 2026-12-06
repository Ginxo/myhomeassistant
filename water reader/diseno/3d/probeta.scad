// Probeta de raíl y clip: imprimir antes que las piezas para ajustar `holgura`.
// Dos piezas de L_PROBETA mm, ya en postura de impresión (z = 0 en la cama):
//   - hembra: trozo de canal con el tope (+Y) y la muesca, boca abajo
//     (la cara superior del canal sobre la cama);
//   - macho: placa de `pared` mm (la tapa superior de la caja) con el raíl, la
//     lengüeta del clip y su pulsador, DE PIE sobre su extremo -Y como la caja
//     (que se imprime sobre su cara -Y): la placa queda vertical y el raíl y la
//     lengüeta crecen a lo largo de su largo, con las capas cruzando la flexión
//     igual que en la caja. Un pie bajo la placa (lado -X, lejos de la lengüeta)
//     le da base en la cama.
// Prueba: el macho entra por la boca de la hembra hasta el tope, el clip salta
// solo, y se suelta apretando el pulsador de la lengüeta hacia la placa.
//
// Solo: openscad probeta.scad. Desde otro fichero: include con
// -D _probeta_solo=false.

include <rail.scad>

_probeta_solo = true;

L_PROBETA = 40;
separacion = 4;
pie = [12, 3];            // pie del macho: fondo bajo la placa (-Z local), alto (en Y local)

_ztop = rail_alto + holgura + rail_techo;
_px0 = -(rail_ancho / 2 + rail_cola / tan(rail_flanco)) - 2;
_px1 = clip_x + clip_ancho + clip_ranura + 2;

module probeta_hembra() {
    // girada 180° sobre X: la cara superior del canal queda en z = 0
    translate([0, 0, _ztop]) rotate([180, 0, 0]) lado_hembra(L_PROBETA);
}

// Macho en el marco local del raíl (z = 0 cara superior de la placa).
module probeta_macho() {
    translate([0, 0, pared]) {
        difference() {
            translate([_px0, -L_PROBETA / 2, -pared]) cube([_px1 - _px0, L_PROBETA, pared]);
            clip_hueco(L_PROBETA);
        }
        lado_macho(L_PROBETA, bolsillo = false);
        // pie: bajo la placa, en el extremo -Y y solo en el lado -X (la lengüeta
        // tiene que poder bajar)
        translate([_px0, -L_PROBETA / 2, -pared - pie[0]])
            cube([clip_x - clip_ranura - 1 - _px0, pie[1], pie[0] + 0.01]);
    }
}

// De pie sobre el extremo -Y: y local -> z de impresión.
module probeta_macho_impresion() {
    translate([0, 0, L_PROBETA / 2]) rotate([90, 0, 0]) probeta_macho();
}

if (_probeta_solo) {
    // una al lado de la otra en X, centradas en el origen
    _ancho_h = _hx1() - _hx0();
    _ancho_m = _px1 - _px0;
    _total = _ancho_h + separacion + _ancho_m;
    translate([-_total / 2 - _hx0(), 0, 0]) probeta_hembra();
    translate([-_total / 2 + _ancho_h + separacion - _px0, 0, 0]) probeta_macho_impresion();
}
