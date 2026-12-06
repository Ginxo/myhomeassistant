// Parámetros compartidos de la caja y el soporte del lector de agua (mm).

// Soporte / geometría de montaje (Z hacia arriba, cristal en z=0, lente en el eje Z)
h_techo = 180;          // distancia cristal-techo; la cara superior de la placa está en z = h_techo
d_lente = 65;           // distancia punta de la lente-cristal (50-80); la punta queda en [0,0,d_lente]
placa = [80, 80, 6];    // placa del techo (máx. 100 x 100 de zona plana)
r_ranuras = 30;         // radio del arco de las 3 ranuras (centradas en el eje Z, a 90/210/330 grados)
ancho_ranura = 4.5;     // ancho de ranura para tornillo de 4 mm (taco de 6 mm)
giro = 20;              // recorrido de giro de la placa: +-giro grados

// Caja
caja_max = [120, 70, 50];   // tamaño máximo de la caja (paso por la puerta)
pared = 2.4;               // grosor de pared
holgura = 0.3;             // holgura de ajuste entre piezas
// recorrido: lo fija la Tarea 1

// Componentes (medidas provisionales)
esp32cam = [40, 27, 12];      // MEDIR
lente_d = 8;                  // MEDIR
lente_alto = 5;               // MEDIR
portapilas = [77, 21, 19];    // MEDIR
tp4056 = [26, 17, 5];         // MEDIR
tpl5110 = [20, 18, 5];        // MEDIR
mt3608 = [37, 17, 6];         // MEDIR
c1 = [10, 20];                // MEDIR (Ø, alto)
led_estrella_d = 20;          // MEDIR
