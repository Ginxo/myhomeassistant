// Marco de la caja y volúmenes ("fantasmas") de los componentes, en coordenadas
// del mundo (mm): origen en el centro del cristal, Z arriba, -Y hacia la puerta.
// La caja es el marco local del raíl (rail.scad) trasladado [0, 0, z_rail].
//
// Caja: X de -60 a 60 (120), Y de -30 (cara -Y, la del clip) a 40 (70, con la
// tapa en +Y), Z de d_lente - visera_alto a z_rail. La lente está en x = y = 0 y
// su punta en z = d_lente, a ras de la cara inferior.
//
// Reparto (vista desde arriba, -Y abajo):
//
//   y=40 +--------------------------------------------------+  tapa
//        | [sílice]  [========= portapilas 18650 =========] |
//   y=14 |                                                  |
//        |  SMA(arriba)   |  [ ESP32-CAM, lente en 0,0 ]  [TP4056]=> USB +X
//        | [AO]  (LED) pared                                |
//        |                |                [C1]             |
//  y=-30 +--[TPL5110 en la pared -Y]-----[MT3608 en la pared -Y, arriba]
//        x=-60                0                          x=60
//
// i  componente                 posición (mundo)
// 0  ESP32-CAM + lente          placa x[-13,27] y[-13.5,13.5] z[d+5,d+17]; lente bajo ella;
//                               sujeta con dos pestañas elásticas en los extremos cortos
// 1  portapilas 18650 (boca +Y) x[-38.5,38.5] y[16.5,35.5] z[F,F+21]: la celda sale por la tapa
// 2  TP4056                     x[31.6,57.6] y[-4,13] sobre un apoyo de 1,2, tope en -X; USB por la cara +X
// 3  TPL5110 (vertical)         de pie contra la pared -Y, en una cuna (topes +Y y guías X); botón Pwr hacia fuera
// 4  MT3608 (vertical)          contra la pared -Y, arriba; potenciómetro hacia +Y (tapa)
// 5  C1 1000 uF (de pie)        centro (40, -15)
// 6  AO3401 (placa adaptadora)  x[-56,-46] y[-18,-8] sobre el suelo
// 7  LED 3 W en estrella        centro (-led_dist, 0), inclinado led_angulo hacia +X
// 8  gel de sílice (de pie)     x[-49.5,-41.5] y[15,35]
// 9  SMA de mampara (por dentro) en la pared -X, arriba; cola u.FL hasta la ESP32-CAM
// Los cables van por los huecos que quedan (sobre todo encima de la ESP32-CAM y
// del portapilas).

include <rail.scad>

// --- Marco de la caja (mundo) ---
tapa_t = 4;                  // grueso de la tapa (cara +Y)
labio_t = 1.2;               // labio contra goteo: la mitad interior de la pared, saliente en +Y
labio_alto = 2;

_x_in = caja_max[0] / 2 - pared;          // cara interior de las paredes ±X
_y_cara = -largo_rail / 2;                // cara -Y de la caja
_y_fin = _y_cara + caja_max[1];           // cara exterior de la tapa
_y_boca = _y_fin - tapa_t;                // boca del cuerpo = cara interior de la tapa
_yi0 = _y_cara + pared;                   // cara interior de la pared -Y
_z_sup = z_rail;                          // cara superior (marco local z = 0)
_z_inf = z_rail - alto_caja;              // cara inferior exterior
_F = _z_inf + pared;                      // suelo interior
_C = _z_sup - pared;                      // techo interior

// --- Posiciones ---
_lente = [0, 0, _z_inf];                  // punta de la lente, a ras de la cara inferior
_esp_z0 = _lente[2] + lente_alto;         // cara inferior de la placa ESP32-CAM
_bat_y0 = _y_boca - 0.5 - portapilas[2];   // de lado: la boca mira a +Y
_toque = 0.05;                            // los apoyos se quedan a esto de su pieza (las pruebas no ven solape)
_esp_pcb = _esp_z0 + esp32_pcb_z;         // cara superior de la placa de la ESP32-CAM
tp_elev = 1.2;                            // apoyo bajo el TP4056 (el rebaje del tapón no llega al canto)
usb_y = 4.5;                              // centro del USB del TP4056 en Y
_usb_z = _F + tp_elev + tp4056[2] - 1.7;            // centro de la clavija (encima de la placa)
tpl_x = -44;                              // centro del TPL5110 en X
tpl_z = _F + tpl5110[1] / 2 + _toque;     // centro del TPL5110 en Z (de pie en el suelo)
tpl_boton = [-5, -4];                     // MEDIR: botón Pwr respecto al centro (x, z)
tpl_pot = [5, 4];                         // MEDIR: potenciómetro Delay respecto al centro (x, z)
_tpl_y0 = _yi0 + 1.1;                     // deja sitio al pulsador que empuja el botón
_mt_x0 = 18;
_c1 = [40, -15];
_ao = [-56, -18];
led_elev = led_estrella_d / 2 * sin(led_angulo) + led_alto / 2 * cos(led_angulo) + 0.5;
_led_c = [-led_dist, 0, _F + led_elev];   // centro de la estrella
_sil = [-49.5, _y_boca - 1 - silice[1], _F + 1];
sma = [-4, _C - 7];                       // agujero del SMA en la pared -X (y, z)
sma_d = 6.6;                              // rosca 1/4-36 del SMA de mampara
sma_dentro = [10, 12];                    // tuerca y cola por dentro (Ø, largo)

n_fantasmas = 10;
echo("N_FANTASMAS", n_fantasmas);
echo("LED", _led_c);
echo("LED_ANGULO", led_angulo);

module fantasma(i) {
    if (i == 0) {          // ESP32-CAM con la lente hacia abajo
        translate([-esp32_lente_x, -esp32cam[1] / 2, _esp_z0]) cube([esp32cam[0], esp32cam[1], esp32_pcb_z]);
        // pines y tarjeta SD: dejan libres 3 mm de cada extremo corto para las pestañas
        translate([-esp32_lente_x + 3, -esp32cam[1] / 2, _esp_pcb])
            cube([esp32cam[0] - 6, esp32cam[1], esp32cam[2] - esp32_pcb_z]);
        translate(_lente) cylinder(d = lente_d, h = lente_alto, $fn = 32);
    } else if (i == 1) {   // portapilas 18650
        translate([-portapilas[0] / 2, _bat_y0, _F]) cube([portapilas[0], portapilas[2], portapilas[1]]);
    } else if (i == 2) {   // TP4056, USB contra la pared +X
        translate([_x_in - tp4056[0], usb_y - tp4056[1] / 2, _F + tp_elev]) cube(tp4056);
    } else if (i == 3) {   // TPL5110 de canto, componentes hacia la pared -Y
        translate([tpl_x - tpl5110[0] / 2, _tpl_y0, tpl_z - tpl5110[1] / 2])
            cube([tpl5110[0], tpl5110[2], tpl5110[1]]);
    } else if (i == 4) {   // MT3608 de canto, componentes hacia +Y
        translate([_mt_x0, _yi0 + 0.5, _C - 0.5 - mt3608[1]])
            cube([mt3608[0], mt3608[2], mt3608[1]]);
    } else if (i == 5) {   // C1
        translate([_c1[0], _c1[1], _F]) cylinder(d = c1[0], h = c1[1], $fn = 32);
    } else if (i == 6) {   // AO3401
        translate([_ao[0], _ao[1], _F]) cube(ao3401);
    } else if (i == 7) {   // LED en estrella, emite hacia -Z girado led_angulo hacia +X
        translate(_led_c) rotate([0, -led_angulo, 0]) translate([0, 0, -led_alto / 2])
            cylinder(d = led_estrella_d, h = led_alto, $fn = 48);
    } else if (i == 8) {   // gel de sílice
        translate(_sil) cube([silice[2], silice[1], silice[0]]);
    } else if (i == 9) {   // SMA de mampara, parte interior
        translate([-_x_in, sma[0], sma[1]]) rotate([0, 90, 0])
            cylinder(d = sma_dentro[0], h = sma_dentro[1], $fn = 32);
    }
}

// la celda dentro del portapilas (para comprobar que sale en +Y por la boca)
module celda_18650() {
    translate([-celda[1] / 2, _bat_y0 + portapilas[2] / 2, _F + portapilas[1] / 2]) rotate([0, 90, 0])
        cylinder(d = celda[0], h = celda[1], $fn = 48);
}

module fantasmas() {
    for (i = [0 : n_fantasmas - 1]) fantasma(i);
}
