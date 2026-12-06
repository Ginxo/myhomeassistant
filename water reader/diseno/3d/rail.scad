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
//   Para meter a ciegas, la boca se abre rail_entrada por lado y la punta +Y
//   del macho lleva un chaflán de rail_nariz (arriba y a los lados).
//
// Clip:
//   clip_macho()  lengüeta en la tapa superior de la caja, en el lado +X del
//                 raíl, libre desde la cara -Y (y = -largo/2) hasta clip_largo;
//                 lleva un diente hacia arriba (cara -Y recta, rampa por +Y).
//                 Al meter la caja la rampa baja la lengüeta, que salta en la
//                 muesca del soporte. Para soltar: apretar con un dedo el
//                 pulsador estriado de la punta de la lengüeta (clip_pulsador(),
//                 en el tramo rail_saliente que asoma por delante del soporte)
//                 HACIA ABAJO y tirar hacia la puerta.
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

// Trozos convexos del perfil macho (su unión es perfil_macho): el cuerpo hasta
// el borde del cuello y el triángulo de la cola en -X. Sirven para hacer hull()
// por trozos sin rellenar el rebaje de la cola de milano.
module _trozo_macho(i) {
    a = rail_ancho / 2;
    if (i == 0) polygon([[-a, 0], [a, 0], [a, rail_alto], [-a, rail_alto]]);
    else polygon([[-a, rail_cuello], [-a, rail_alto], [-a - _d_flanco, rail_alto]]);
}

module rail_macho(largo) {
    // Punta +Y en chaflán (rail_nariz a 45° arriba y a los dos lados) para que
    // entre a ciegas por la boca abocinada; el perfil sigue siendo asimétrico.
    a = rail_ancho / 2;
    n = rail_nariz;
    intersection() {
        en_y(-largo / 2, largo / 2) perfil_macho();
        hull() {
            translate([-a - _d_flanco, -largo / 2 - 1, -1])
                cube([rail_ancho + _d_flanco, largo + 1 - n, rail_alto + 1]);
            translate([-a - _d_flanco + n, largo / 2 - 0.01, -1])
                cube([rail_ancho + _d_flanco - 2 * n, 0.02, rail_alto + 1 - n]);
        }
    }
}

// Boca abocinada: en y0 el canal es rail_entrada mayor por cada lado y se
// estrecha a 45° hasta el canal en y0 + 2 * rail_entrada. Se recorta para dejar
// 1 mm de pared en -X y en el techo (rail_techo) de la boca.
module _abocinado(y0) {
    ztope = rail_alto + holgura + min(rail_entrada, rail_techo - 1);
    for (i = [0, 1]) hull() {
        en_y(y0 - 1, y0) intersection() {
            offset(delta = holgura + rail_entrada) _trozo_macho(i);
            translate([_hx0() + 1, -10]) square([_hx1() - _hx0() - 2, ztope + 10]);
        }
        en_y(y0 + 2 * rail_entrada, y0 + 2 * rail_entrada + 0.01)
            offset(delta = holgura) _trozo_macho(i);
    }
}

module rail_hembra(largo) {
    y0 = _boca(largo);
    y1 = largo / 2 + holgura;          // cara del tope
    ztop = rail_alto + holgura + rail_techo;
    difference() {
        translate([_hx0(), y0, holgura])
            cube([_hx1() - _hx0(), y1 + rail_tope - y0, ztop - holgura]);
        en_y(y0 - 1, y1) perfil_canal();
        _abocinado(y0);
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
    // diente: cara -Y recta, rampa hacia +Y; al pie de la cara recta, un chaflán
    // de sacrificio de diente_chaflan a 45° (al imprimir la caja de pie, esa cara
    // mira hacia la cama y así no empieza en voladizo)
    translate([clip_x + 0.5, 0, 0]) rotate([90, 0, 90]) linear_extrude(height = clip_ancho - 1)
        polygon([[yd - diente_chaflan, -0.01], [yd, diente_chaflan], [yd, diente_alto],
                 [yd + 1, diente_alto], [yd + diente_largo, -0.01]]);
    clip_pulsador(largo);
    if (bolsillo) {
        e = 1.2;
        difference() {
            translate([clip_x - clip_ranura - e, -largo / 2, -pared - clip_hundir - e])
                cube([clip_ancho + 2 * clip_ranura + 2 * e, clip_largo + e, clip_hundir + e + 0.5]);
            clip_hueco(largo);
        }
    }
}

// Pulsador estriado sobre la punta de la lengüeta: pulsador_alto mm por encima
// de la caja, para que el dedo baje la lengüeta el recorrido del diente sin
// tocar antes la cara superior de la caja. Ocupa y en [-largo/2, boca - 1]:
// queda delante de la boca y nunca entra en el canal. Estrías a 45° a lo largo
// de X (agarre al tirar hacia la puerta, imprimibles con la caja de pie).
module clip_pulsador(largo = largo_rail) {
    y0 = -largo / 2;
    p = 1.2;                                   // paso de las estrías
    n = floor(pulsador_largo / p);
    translate([clip_x, y0, -0.01]) cube([clip_ancho, pulsador_largo, pulsador_alto - p / 2 + 0.01]);
    for (i = [0 : n - 1])
        translate([clip_x, y0 + i * p, pulsador_alto - p / 2 - 0.01]) rotate([90, 0, 90])
            linear_extrude(height = clip_ancho) polygon([[0, 0], [p, 0], [p / 2, p / 2 + 0.01]]);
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
