// Raíl en cola de milano con clip entre la caja (macho) y el soporte (hembra).
//
// Marco local (todos los módulos):
//   z = 0  plano de unión = cara superior de la caja. La caja queda en z <= 0.
//   X      cruza el raíl; el cuello del macho está centrado en x = 0.
//   Y      eje de deslizamiento: la caja entra moviéndose en +Y y sale en -Y
//          (puerta). Encajada, el macho ocupa y en [-largo/2, largo/2].
//
// Perfil (plano XZ), asimétrico para que la caja no entre girada 180°:
//   cuello recto de rail_ancho x rail_cuello y encima la cola de rail_cola de
//   alto. El flanco -X se abre a rail_flanco (60°) y sujeta la caja; el +X es
//   vertical (90°). Alto total rail_alto.
//   La hembra es el mismo perfil + holgura por cada lado (offset delta, también
//   por arriba). Su cara inferior está en z = holgura (caja y soporte no se
//   tocan), la boca está en -Y (y = -largo/2 + rail_saliente, abocinada) y el
//   tope en +Y: encajada, el extremo +Y del macho queda a `holgura` del tope.
//
// Clip:
//   clip_macho()  lengüeta en la tapa superior de la caja, en el lado +X del
//                 raíl, libre desde la cara -Y (y = -largo/2) hasta clip_largo;
//                 lleva un diente hacia arriba (cara -Y recta, rampa por +Y).
//                 Al meter la caja la rampa baja la lengüeta, que salta en la
//                 muesca del soporte. Para soltar: apretar con un dedo la punta
//                 de la lengüeta (el tramo rail_saliente que asoma por delante
//                 del soporte) HACIA ABAJO y tirar hacia la puerta.
//                 Opcionalmente trae un bolsillo cerrado bajo la lengüeta, para
//                 que el interior de la caja no quede abierto.
//   clip_hueco()  lo que hay que RESTAR al cuerpo de la caja (ranura alrededor
//                 de la lengüeta + hueco para que baje).
//   clip_hembra() la muesca del soporte. Es una CAVIDAD: se RESTA del soporte.
//
// Composición:
//   soporte = difference(){ union(){ rail_hembra(L); columna...; } clip_hembra(L); }
//   caja    = union(){ difference(){ cuerpo; clip_hueco(L); } rail_macho(L); clip_macho(L); }
// lado_hembra()/lado_macho() son esas composiciones solo con el raíl.

include <params.scad>

echo("RECORRIDO", recorrido);
echo("RAIL_ALTO", rail_alto);

_d_flanco = rail_cola / tan(rail_flanco);   // vuelo del flanco -X

// x del borde exterior de la hembra
function _hx0() = -(rail_ancho / 2 + _d_flanco) - holgura - rail_pared;
function _hx1() = clip_x + clip_ancho + 2;
// y de la boca del canal y de la cara -Y del diente (con la caja encajada)
function _boca(largo) = -largo / 2 + rail_saliente;
function _diente_y(largo) = _boca(largo) + clip_labio;

// Extruye un perfil XZ a lo largo de Y, entre y0 e y1.
module en_y(y0, y1) {
    translate([0, y1, 0]) rotate([90, 0, 0]) linear_extrude(height = y1 - y0) children();
}

module perfil_macho() {
    a = rail_ancho / 2;
    polygon([[-a, 0], [a, 0], [a, rail_alto], [-a - _d_flanco, rail_alto], [-a, rail_cuello]]);
}

module perfil_canal() {
    offset(delta = holgura) perfil_macho();
    // abierto hacia abajo aunque holgura sea pequeña
    translate([-rail_ancho / 2 - holgura, -1]) square([rail_ancho + 2 * holgura, 1]);
}

module rail_macho(largo) {
    en_y(-largo / 2, largo / 2) perfil_macho();
}

module rail_hembra(largo) {
    y0 = _boca(largo);
    y1 = largo / 2 + holgura;          // cara del tope
    ztop = rail_alto + holgura + rail_techo;
    difference() {
        translate([_hx0(), y0, holgura])
            cube([_hx1() - _hx0(), y1 + rail_tope - y0, ztop - holgura]);
        en_y(y0 - 1, y1) perfil_canal();
        hull() {   // boca abocinada
            en_y(y0 - 1, y0) offset(delta = rail_entrada) perfil_canal();
            en_y(y0 + 2 * rail_entrada, y0 + 2 * rail_entrada + 0.01) perfil_canal();
        }
    }
}

module clip_hueco(largo = largo_rail) {
    translate([clip_x - clip_ranura, -largo / 2 - pared - 1, -pared - clip_hundir])
        cube([clip_ancho + 2 * clip_ranura,
              clip_largo + pared + 1,
              pared + clip_hundir + 0.01]);
}

module clip_macho(largo = largo_rail, bolsillo = true) {
    yd = _diente_y(largo);
    // lengüeta (solapa 0.5 mm con la tapa de la caja en la raíz)
    translate([clip_x, -largo / 2, -pared]) cube([clip_ancho, clip_largo + 0.5, pared]);
    // diente: cara -Y recta, rampa hacia +Y
    translate([clip_x + 0.5, 0, 0]) rotate([90, 0, 90]) linear_extrude(height = clip_ancho - 1)
        polygon([[yd, -0.01], [yd, diente_alto], [yd + 1, diente_alto], [yd + diente_largo, -0.01]]);
    if (bolsillo) {
        e = 1.2;
        difference() {
            translate([clip_x - clip_ranura - e, -largo / 2, -pared - clip_hundir - e])
                cube([clip_ancho + 2 * clip_ranura + 2 * e, clip_largo + e, clip_hundir + e + 0.5]);
            clip_hueco(largo);
        }
    }
}

module clip_hembra(largo = largo_rail) {
    yd = _diente_y(largo);
    translate([clip_x + 0.5 - holgura, yd - holgura, -1])
        cube([clip_ancho - 1 + 2 * holgura, diente_largo + 2 * holgura, 1 + diente_alto + holgura]);
}

module lado_hembra(largo = largo_rail) {
    difference() { rail_hembra(largo); clip_hembra(largo); }
}

module lado_macho(largo = largo_rail, bolsillo = true) {
    rail_macho(largo);
    clip_macho(largo, bolsillo);
}
