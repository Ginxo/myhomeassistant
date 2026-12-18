// Parámetros compartidos de la caja y el soporte del lector de agua (mm).

// Soporte / geometría de montaje (Z hacia arriba, cristal en z=0, lente en el eje Z)
h_techo = 180;          // distancia cristal-techo; la cara superior de la placa está en z = h_techo
d_lente = 65;           // distancia punta de la lente-cristal (50-80); la punta queda en [0,0,d_lente]
placa = [80, 80, 6];    // placa del techo (máx. 100 x 100 de zona plana)
r_ranuras = 30;         // radio del arco de las 3 ranuras (centradas en el eje Z)
ang_ranuras = [30, 150, 270];   // centro de cada ranura: fuera de la planta del bloque del raíl
                                // (x -11,6..15,5, y -24..33,3), así el destornillador sube recto
ang_nervios = [90, 210, 330];   // nervios de la columna, a medio camino entre las ranuras
ancho_ranura = 4.5;     // ancho de ranura para tornillo de 4 mm (taco de 6 mm)
// Sin rebaje: cabeza + arandela ancha apoyan en la cara inferior plana de la placa.
arandela_d = 12;        // arandela DIN 9021 M4 (Ø exterior)
arandela_alto = 4;      // arandela (1 mm) + cabeza alomada del tornillo 4 x 40 (~3 mm)
giro = 20;              // recorrido de giro de la placa: +-giro grados

// Caja
caja_max = [120, 70, 50];   // tamaño máximo de la caja (paso por la puerta)
pared = 2.4;               // grosor de pared
holgura = 0.3;             // holgura de ajuste entre piezas

// Raíl en cola de milano y clip (Tarea 1; módulos en rail.scad).
// Marco local: z = 0 es la cara superior de la caja, X cruza el raíl, la caja
// entra en +Y y sale en -Y (hacia la puerta).
largo_rail = 60;           // largo del raíl macho; la cara -Y de la caja queda en y = -largo_rail/2
rail_ancho = 12;           // ancho del cuello del macho (centrado en x = 0)
rail_cuello = 1.5;         // alto del cuello recto
rail_cola = 4;             // alto de la parte en cola de milano
rail_flanco = 60;          // flanco -X a 60 grados; el +X es vertical (90): perfil asimétrico
rail_alto = rail_cuello + rail_cola;
rail_techo = 2.5;          // material del soporte por encima del canal
rail_pared = 3;            // pared del soporte junto al flanco -X
rail_tope = 3;             // grosor del tope en +Y
rail_saliente = 6;         // tramo -Y del macho que queda fuera del canal: ahí se aprieta el clip
rail_entrada = 2.5;        // abocinado de la boca del canal (guía al meter a ciegas)
rail_nariz = 2.5;          // chaflán de la punta +Y del macho (arriba y a los lados)
clip_largo = 30;           // largo libre de la lengüeta (desde la cara -Y de la caja)
clip_ancho = 5;
clip_x = rail_ancho / 2 + 2.5;   // borde -X de la lengüeta (va en el lado +X del raíl)
clip_ranura = 1;           // ranura alrededor de la lengüeta
clip_hundir = 4;           // hueco bajo la lengüeta para que baje al apretarla
clip_labio = 2.5;          // material del soporte entre la boca y la muesca
diente_alto = 1.5;
diente_largo = 4;
diente_chaflan = 0.3;      // chaflán de sacrificio al pie de la cara recta del diente (impresión)
pulsador_alto = 4.5;       // pulsador estriado sobre la punta de la lengüeta (dedo)
pulsador_largo = rail_saliente - 1;   // en Y, desde la cara -Y; acaba 1 mm antes de la boca
// Distancia en -Y para sacar la caja: el extremo +Y del macho pasa la boca del canal, más 2 mm.
recorrido = largo_rail - rail_saliente + 2;

// Componentes (medidas provisionales)
esp32cam = [40, 27, 12];      // MEDIR
lente_d = 8;                  // MEDIR
lente_alto = 5;               // MEDIR
portapilas = [77, 21, 19];    // MEDIR (largo, ancho, alto con la boca arriba)
celda = [18.5, 65];           // celda 18650 (Ø, largo)
esp32_pcb_z = 6;              // MEDIR: de la cara inferior del volumen de la ESP32-CAM a la cara superior de la placa
tp4056 = [26, 17, 5];         // MEDIR
tpl5110 = [20, 18, 5];        // MEDIR
mt3608 = [37, 17, 6];         // MEDIR
c1 = [10, 20];                // MEDIR (Ø, alto)
led_estrella_d = 20;          // MEDIR
led_alto = 6;                 // MEDIR (estrella + lente del LED)
ao3401 = [10, 10, 4];         // MEDIR (placa adaptadora SOT-23 con el AO3401)
esp32_lente_x = 13;           // MEDIR: del eje de la lente al borde corto más cercano de la placa
silice = [30, 20, 8];         // hueco para la bolsita de gel de sílice
usb_hueco = [13, 8];          // MEDIR: paso de la clavija USB del TP4056 (ancho, alto)

// Óptica
led_angulo = 20;              // inclinación del LED hacia el centro del cristal (grados)
led_dist = 32;                // distancia del LED al eje de la lente (>= 20)
visera_alto = 4;              // visera alrededor de la ventana de la cámara, bajo la caja
visera_ang = 35;              // MEDIR: semiángulo de la visera (no debe tapar el campo de la lente)

// Soporte (Tarea 2) y caja (Tarea 3).
alto_caja = 40;               // de la punta de la lente (= cara inferior de la caja) a la cara superior
z_rail = d_lente + alto_caja; // cota mundo de la cara superior de la caja = plano local z = 0 del raíl
