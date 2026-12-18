import unittest

import check


class TestHerramientas(unittest.TestCase):
    def test_render_cubo(self):
        r = check.render("cube([10, 20, 30]);")
        self.assertFalse(r["empty"])
        self.assertEqual(check.bbox(r["stl_path"]), ((0, 0, 0), (10, 20, 30)))

    def test_echo(self):
        r = check.render('echo("LENTE", [0, 0, 65]); cube(1);')
        self.assertEqual(check.echo_vec(r["echoes"], "LENTE"), [0, 0, 65])

    def test_vacio(self):
        self.assertTrue(check.render("")["empty"])

    def test_defs_y_top(self):
        r = check.render("module a(){cube(s);}", {"s": 5}, top="a();")
        self.assertEqual(check.bbox(r["stl_path"]), ((0, 0, 0), (5, 5, 5)))

    def test_params(self):
        r = check.render("params.scad", top='echo("H", h_techo); echo("P", placa); cube(1);')
        self.assertEqual(check.echo_vec(r["echoes"], "H"), [180])
        self.assertEqual(check.echo_vec(r["echoes"], "P"), [80, 80, 6])


class TestRail(unittest.TestCase):
    def test_rail_encaja(self):
        r = check.render("rail.scad", top="intersection(){rail_hembra(40); rail_macho(40);}")
        self.assertTrue(r["empty"])

    def test_rail_sin_holgura_choca(self):
        r = check.render("rail.scad", {"holgura": -0.2},
                         top="intersection(){rail_hembra(40); rail_macho(40);}")
        self.assertFalse(r["empty"])

    def test_probeta_cabe(self):
        r = check.render("probeta.scad")
        self.assertFalse(r["empty"])
        mn, mx = check.bbox(r["stl_path"])
        for i, lim in enumerate((60, 60, 45)):
            self.assertLessEqual(mx[i] - mn[i], lim)
        self.assertAlmostEqual(mn[2], 0, places=3)

    def test_probeta_macho_de_pie(self):
        # El macho se imprime como la caja: de pie sobre su extremo -Y (la punta
        # de la lengüeta en la cama), con el largo del raíl y de la lengüeta en Z.
        r = check.render("probeta.scad", {"_probeta_solo": False},
                         top='echo("L", L_PROBETA); probeta_macho_impresion();')
        mn, mx = check.bbox(r["stl_path"])
        L = check.echo_vec(r["echoes"], "L")[0]
        self.assertAlmostEqual(mn[2], 0, places=3)
        self.assertAlmostEqual(mx[2] - mn[2], L, places=2)
        # la punta de la lengüeta (con su pulsador) apoya en la cama
        t = check.render("probeta.scad", {"_probeta_solo": False},
                         top="intersection(){probeta_macho_impresion(); "
                             "translate([clip_x + 0.5, -50, -1]) cube([clip_ancho - 1, 100, 1.2]);}")
        self.assertFalse(t["empty"])
        # la hembra sigue boca arriba, con la cara superior del canal en la cama
        h = check.render("probeta.scad", {"_probeta_solo": False}, top="probeta_hembra();")
        mn, mx = check.bbox(h["stl_path"])
        self.assertAlmostEqual(mn[2], 0, places=3)
        self.assertLess(mx[2], 10)

    def test_entrada_guia(self):
        # Meter a ciegas: con la caja desviada 2 mm en X (y 1,5 mm baja), la punta
        # del macho entra 0,5 mm en la boca abocinada sin tocar ninguna cara plana.
        for dx in (-2, 2):
            for dz in (0, -1.5):
                with self.subTest(dx=dx, dz=dz):
                    r = check.render("rail.scad", top="intersection(){rail_hembra(largo_rail); "
                                     "translate([%s, _boca(largo_rail) + 0.5 - largo_rail / 2, %s]) "
                                     "rail_macho(largo_rail);}" % (dx, dz))
                    self.assertTrue(r["empty"])
        # el abocinado deja 1 mm de techo y de pared -X en la boca
        for sonda in ("translate([_hx0() + 0.01, _boca(largo_rail) + 0.01, rail_alto + holgura + rail_techo - 0.99]) "
                      "cube([_hx1() - _hx0() - 0.02, 10, 0.98]);",
                      "translate([_hx0() + 0.01, _boca(largo_rail) + 0.01, holgura + 0.01]) "
                      "cube([0.98, 10, rail_alto + rail_techo - 0.02]);"):
            self.assertTrue(check.render("rail.scad", top="difference(){%s rail_hembra(largo_rail);}" % sonda)["empty"])

    def test_pulsador_clip(self):
        # Pulsador en la punta de la lengüeta: delante de la boca (no entra en el
        # canal), con altura de sobra para bajar la lengüeta el recorrido del diente.
        r = check.render("rail.scad", top="clip_pulsador(largo_rail);")
        self.assertFalse(r["empty"])
        mn, mx = check.bbox(r["stl_path"])
        boca = -60 / 2 + 6
        self.assertLessEqual(mx[1], boca - 1 + 1e-6)
        self.assertGreaterEqual(mx[2], 1.5 + 0.3 + 2)     # diente + holgura + margen del dedo
        # forma parte del clip
        r = check.render("rail.scad", top="difference(){clip_pulsador(largo_rail); clip_macho(largo_rail);}")
        self.assertTrue(r["empty"])
        # libre del soporte encajado, apretado y a lo largo de todo el recorrido de salida
        barrido = ("hull(){clip_pulsador(largo_rail); translate([0, -recorrido, 0]) clip_pulsador(largo_rail); "
                   "translate([0, 0, -(diente_alto + holgura)]) clip_pulsador(largo_rail);}")
        r = check.render("rail.scad", top="intersection(){lado_hembra(largo_rail); %s}" % barrido)
        self.assertTrue(r["empty"])

    def test_clip_encaja(self):
        r = check.render("rail.scad", top="intersection(){lado_hembra(largo_rail); lado_macho(largo_rail);}")
        self.assertTrue(r["empty"])

    def test_libre_tras_recorrido(self):
        mov = "translate([0, -recorrido, 0]) lado_macho(largo_rail);"
        r = check.render("rail.scad", top="intersection(){lado_hembra(largo_rail); %s}" % mov)
        self.assertTrue(r["empty"])
        rec = check.echo_vec(r["echoes"], "RECORRIDO")[0]
        self.assertGreater(rec, 0)
        m = check.render("rail.scad", top=mov)
        h = check.render("rail.scad", top="lado_hembra(largo_rail);")
        self.assertLess(check.bbox(m["stl_path"])[1][1], check.bbox(h["stl_path"])[0][1])

    def test_clip_retiene(self):
        # 1 mm hacia la puerta, el diente choca con la muesca; 1 mm hacia el fondo, el tope
        for dy in (-1, 1):
            r = check.render("rail.scad", top="intersection(){lado_hembra(largo_rail); "
                             "translate([0, %d, 0]) lado_macho(largo_rail);}" % dy)
            self.assertFalse(r["empty"], dy)
        r = check.render("rail.scad", top="intersection(){lado_hembra(largo_rail); "
                         "translate([0, -1, 0]) rail_macho(largo_rail);}")
        self.assertTrue(r["empty"])

    def test_rail_compacto(self):
        r = check.render("rail.scad", top="rail_macho(largo_rail);")
        mn, mx = check.bbox(r["stl_path"])
        self.assertLessEqual(mx[2] - mn[2], 12)
        self.assertAlmostEqual(mn[2], 0, places=3)

class TestSoporte(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = check.render("soporte.scad")

    def test_soporte_techo(self):
        self.assertFalse(self.r["empty"])
        mn, mx = check.bbox(self.r["stl_path"])
        self.assertAlmostEqual(mx[2], 180, places=2)
        self.assertLessEqual(mx[0] - mn[0], 100)
        self.assertLessEqual(mx[1] - mn[1], 100)

    def test_soporte_base(self):
        mn, _ = check.bbox(self.r["stl_path"])
        zr = check.echo_vec(self.r["echoes"], "Z_RAIL")[0]
        self.assertEqual(zr, 105)   # d_lente 65 + alto_caja 40
        self.assertAlmostEqual(mn[2], zr + 0.3, delta=0.01)   # z_rail + holgura

    def test_sin_voladizos_al_imprimir(self):
        # Postura de impresion: placa en la cama, columna hacia arriba (z del modelo
        # decrece al subir). Cada corte tiene que quedar contenido, con margen de
        # 45 grados (1,05 mm por mm de altura), en el corte 1 mm por debajo en la
        # impresion (z + 1 en el modelo): sin voladizos planos.
        top = '''
        module corte(z) { projection(cut = true) translate([0, 0, -z]) soporte(); }
        for (z = [z_rail + rail_alto + holgura + rail_techo - 0.5 : 1 : h_techo - placa[2] - 2])
            linear_extrude(0.1) difference() {
                corte(z);
                offset(delta = 1.05) corte(z + 1);
            }
        '''
        r = check.render("soporte.scad", {"_soporte_solo": False}, top=top)
        self.assertTrue(r["empty"])

    def test_ranuras_centradas(self):
        self.assertEqual(check.echo_vec(self.r["echoes"], "RANURAS_CENTRO"), [0, 0])

    def test_soporte_cabe_en_hueco(self):
        r = check.render("params.scad", {"d_lente": 80},
                         top='echo("ZR", z_rail); echo("LIM", h_techo - placa[2] - 10); cube(1);')
        zr = check.echo_vec(r["echoes"], "ZR")[0]
        lim = check.echo_vec(r["echoes"], "LIM")[0]
        self.assertLess(zr, lim)

    def test_acceso_clip(self):
        r = check.render("soporte.scad", {"_soporte_solo": False},
                         top="intersection(){soporte(); translate([-60, -100, z_rail]) "
                             "cube([120, 100 + (-largo_rail/2 + rail_saliente) - 0.01, 25]);}")
        self.assertTrue(r["empty"])

    def test_tornillos_recorrido_completo(self):
        # vástago Ø4 por la placa y, debajo, arandela DIN 9021 + cabeza (Ø arandela_d,
        # alto arandela_alto) apoyadas en la cara inferior plana de la placa, en los
        # extremos y el centro de cada ranura
        top = ("intersection(){soporte(); for (a = ang_ranuras, d = [-giro, 0, giro]) "
               "rotate(a + d) translate([r_ranuras, 0, h_techo - placa[2]]) { "
               "translate([0, 0, 0.01]) cylinder(d = 4, h = placa[2], $fn = 32); "
               "translate([0, 0, -arandela_alto - 0.01]) cylinder(d = arandela_d, h = arandela_alto, $fn = 32); }}")
        r = check.render("soporte.scad", {"_soporte_solo": False}, top='echo("A", ang_ranuras, arandela_d); ' + top)
        self.assertEqual(len(check.echo_vec(r["echoes"], "A")), 4)   # las variables existen
        self.assertTrue(r["empty"])

    def test_ranuras_paso_herramienta(self):
        # Bajo cada ranura (extremos y centro del arco) cabe un destornillador Ø6
        # vertical desde z_rail - 50 hasta la placa: el bloque del raíl no lo tapa.
        a = check.echo_vec(self.r["echoes"], "RANURAS_ANG")
        self.assertEqual(len(a), 3)
        for d in (50, 65, 80):
            with self.subTest(d_lente=d):
                top = ("intersection(){soporte(); for (a = %s, da = [-giro, 0, giro]) "
                       "rotate(a + da) translate([r_ranuras, 0, z_rail - 50]) "
                       "cylinder(d = 6, h = h_techo - placa[2] - 0.01 - (z_rail - 50), $fn = 32);}"
                       % check._lit(a))
                r = check.render("soporte.scad", {"_soporte_solo": False, "d_lente": d}, top=top)
                self.assertTrue(r["empty"])

    def test_nervios_entre_ranuras(self):
        # cada nervio queda a medio camino entre dos ranuras, fuera de su arco
        r = check.render("soporte.scad", {"_soporte_solo": False},
                         top='echo("N", ang_nervios); echo("R", ang_ranuras); echo("G", giro); cube(1);')
        n = check.echo_vec(r["echoes"], "N")
        a = check.echo_vec(r["echoes"], "R")
        g = check.echo_vec(r["echoes"], "G")[0]
        self.assertEqual((len(n), len(a)), (3, 3))
        for x in n:
            dmin = min(abs((x - y + 180) % 360 - 180) for y in a)
            self.assertGreaterEqual(dmin, g + 20, (x, a))

    def test_columna_seccion(self):
        # a media altura la columna ocupa al menos 30 x 30 (con nervios, algo mas)
        r = check.render("soporte.scad", {"_soporte_solo": False},
                         top="intersection(){soporte(); translate([-50,-50,150]) cube([100,100,0.5]);}")
        mn, mx = check.bbox(r["stl_path"])
        self.assertGreaterEqual(mx[0] - mn[0], 30)
        self.assertGreaterEqual(mx[1] - mn[1], 30)


CAJA = {"_caja_solo": False}
MAX = (120, 70, 50)


def _caja(top, defs=None):
    d = dict(CAJA)
    d.update(defs or {})
    return check.render("caja.scad", d, top=top)


class TestCaja(unittest.TestCase):
    def test_caja_maximo(self):
        # cuerpo + tapa, sin el raíl ni el clip (que encajan en el soporte)
        r = _caja("caja(rail = false); tapa();")
        mn, mx = check.bbox(r["stl_path"])
        for i in range(3):
            self.assertLessEqual(mx[i] - mn[i], MAX[i] + 1e-6, i)

    def test_lente(self):
        for d in (50, 65, 80):
            r = _caja("caja(rail = false);", {"d_lente": d})
            v = check.echo_vec(r["echoes"], "LENTE")
            for a, b in zip(v, [0, 0, d]):
                self.assertAlmostEqual(a, b, delta=0.01, msg=(d, v))

    def test_caja_sobre_contador(self):
        r = _caja("caja(); tapa();", {"d_lente": 50})
        mn, _ = check.bbox(r["stl_path"])
        self.assertGreater(mn[2], 0)

    def test_cara_superior(self):
        r = _caja("caja(rail = false);")
        _, mx = check.bbox(r["stl_path"])
        zr = check.echo_vec(r["echoes"], "Z_RAIL")[0]
        self.assertAlmostEqual(mx[2], zr, places=3)

    def test_tapa_encaja(self):
        # se tocan en el plano de la boca: 0,01 mm de separación para que la cara
        # común no cuente como solape
        r = _caja("intersection(){caja(); translate([0, 0.01, 0]) tapa();}")
        self.assertTrue(r["empty"])

    def test_encaja_en_soporte(self):
        src = ("include <%s/caja.scad>\ninclude <%s/soporte.scad>\n"
               "intersection(){caja(); soporte();}\n" % (check.HERE, check.HERE))
        defs = {"_caja_solo": False, "_soporte_solo": False}
        self.assertTrue(check.render(src, defs)["empty"])
        # que no sea vacía por un módulo que no existe
        u = check.render(src.replace("intersection", "union"), defs)
        mn, mx = check.bbox(u["stl_path"])
        self.assertLess(mn[2], 65)
        self.assertAlmostEqual(mx[2], 180, places=2)

    def test_led(self):
        r = _caja("cube(1);")
        x, y, _ = check.echo_vec(r["echoes"], "LED")
        self.assertGreaterEqual((x * x + y * y) ** 0.5, 20)
        self.assertEqual(check.echo_vec(r["echoes"], "LED_ANGULO"), [20])

    def test_pasos_abiertos(self):
        # sondas que no deben tocar la caja: campo de la lente, haz del LED, USB, SMA
        sondas = {
            "vista": "translate([0, 0, d_lente - 30]) cylinder(h = 29.99, r1 = lente_d / 2 + 30 * tan(visera_ang), "
                     "r2 = lente_d / 2);",
            "led": "translate(_led_c) rotate([0, -led_angulo, 0]) translate([0, 0, -50]) "
                   "cylinder(d = 10, h = 50 - led_alto / 2 - 0.1);",
            "usb": "translate([_x_in - 1, usb_y - 5, _usb_z - 3]) cube([10, 10, 6]);",
            "sma": "translate([-70, sma[0], sma[1]]) rotate([0, 90, 0]) cylinder(d = 6, h = 20);",
        }
        for k, v in sondas.items():
            with self.subTest(k):
                self.assertTrue(_caja("intersection(){caja(); %s}" % v)["empty"])

    def test_rebaje_usb_no_corta_el_canto(self):
        # franja de 0,8 mm sobre el canto inferior de la cara +X: macizo
        r = _caja("difference(){translate([caja_max[0] / 2 - 0.5, -29, _z_inf + 0.01]) "
                  "cube([0.49, 64, 0.78]); caja();}")
        self.assertTrue(r["empty"])

    def test_celda_sale_por_la_tapa(self):
        self.assertTrue(_caja("difference(){celda_18650(); fantasma(1);}")["empty"])
        barrido = "hull(){celda_18650(); translate([0, 40, 0]) celda_18650();}"
        otros = " ".join("fantasma(%d);" % i for i in range(10) if i != 1)
        r = _caja("intersection(){union(){caja(); %s} %s}" % (otros, barrido))
        self.assertTrue(r["empty"])

    def test_pulsador_apoya_en_la_cama(self):
        # la lengüeta se adelgaza por dentro: su cara exterior (cara -Y, la de
        # la cama al imprimir) sigue maciza
        r = _caja("difference(){translate([_boton()[0] - 2.5, -largo_rail / 2 + 0.01, _boton()[1] - 1.5]) "
                  "cube([5, 1.1, 8]); caja();}")
        self.assertTrue(r["empty"])

    def test_imprimible_desde_la_pared(self):
        # La caja se imprime sobre su cara -Y. Cada nervio o pestaña interior debe
        # ser macizo sin cortes desde dentro de la pared -Y hasta su punta, así
        # que ninguna capa queda en el aire.
        def caja_(x0, x1, y0, y1, z0, z1):
            return "translate([%s, %s, %s]) cube([(%s) - (%s), (%s) - (%s), (%s) - (%s)]);" % (
                x0, y0, z0, x1, x0, y1, y0, z1, z0)
        tg0 = "(tpl_x - tpl5110[0] / 2 - _toque - 1.6)"
        tg1 = "(tpl_x + tpl5110[0] / 2 + _toque)"
        ty1 = "(_tpl_y0 + tpl5110[2] + _toque)"
        txs = "(_x_in - tp4056[0] - _toque)"
        sondas = {
            "pestaña izq": caja_("_pest_xo(0) - pest_t + 0.1", "_pest_xo(0) - 0.1", -29.5, "_pest_y1 - 0.1",
                                 "_pest_z0 + 0.1", "_pest_z1 - 0.1"),
            "pestaña der": caja_("_pest_xo(1) + 0.1", "_pest_xo(1) + pest_t - 0.1", -29.5, "_pest_y1 - 0.1",
                                 "_pest_z0 + 0.1", "_pest_z1 - 0.1"),
            "guía -Y izq": caja_("-esp32_lente_x + 1.1", "-esp32_lente_x + 4.9", -29.5,
                                 "-esp32cam[1] / 2 - _toque - 0.1", "_F + 0.1", "_esp_pcb - 0.1"),
            "guía -Y der": caja_("-esp32_lente_x + esp32cam[0] - 4.9", "-esp32_lente_x + esp32cam[0] - 1.1",
                                 -29.5, "-esp32cam[1] / 2 - _toque - 0.1", "_F + 0.1", "_esp_pcb - 0.1"),
            "TPL guía izq": caja_(tg0 + " + 0.1", tg0 + " + 1.5", -29.5, ty1 + " + 1.5", "_F + 0.1", "_F + 7.9"),
            "TPL guía der": caja_(tg1 + " + 0.1", tg1 + " + 1.5", -29.5, ty1 + " + 1.5", "_F + 0.1", "_F + 7.9"),
            "TPL barra": caja_(tg0 + " + 0.1", tg1 + " + 1.5", ty1 + " + 0.1", ty1 + " + 1.5", "_F + 0.1", "_F + 7.9"),
            "TP4056 tope": caja_(txs + " - 1.5", txs + " - 0.1", -29.5, "usb_y + tp4056[1] / 2 - 0.1",
                                 "_F + 0.1", "_F + tp_elev + 2.9"),
        }
        for k, v in sondas.items():
            with self.subTest(k):
                self.assertTrue(_caja("difference(){%s caja();}" % v)["empty"])

    def test_pestanas_deformacion(self):
        r = _caja("cube(1);")
        self.assertLessEqual(check.echo_vec(r["echoes"], "PESTANA_DEFORMACION")[0], 0.03)

    def test_sujeciones(self):
        # movida 0,2 mm en cada sentido, la pieza choca con su sujeción
        casos = {0: ["[0.2,0,0]", "[-0.2,0,0]", "[0,0.2,0]", "[0,-0.2,0]", "[0,0,0.2]", "[0,0,-0.2]"],
                 2: ["[-0.2,0,0]", "[0,0,-0.2]"],
                 3: ["[0,0.2,0]", "[0,-0.2,0]", "[0.2,0,0]", "[-0.2,0,0]"]}
        for i, movs in casos.items():
            for m in movs:
                with self.subTest(i=i, m=m):
                    r = _caja("intersection(){caja(); translate(%s) fantasma(%d);}" % (m, i))
                    self.assertFalse(r["empty"])


class TestFantasmas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = _caja("cube(1);")
        cls.n = check.echo_vec(r["echoes"], "N_FANTASMAS")[0]

    def test_hay_fantasmas(self):
        self.assertGreaterEqual(self.n, 10)
        for i in range(self.n):
            self.assertFalse(_caja("fantasma(%d);" % i)["empty"], i)

    def test_fantasmas_dentro(self):
        r = _caja("difference(){fantasmas(); cavidad();}")
        self.assertTrue(r["empty"])

    def test_fantasmas_sin_solape(self):
        for i in range(self.n):
            for j in range(i + 1, self.n):
                with self.subTest(i=i, j=j):
                    r = _caja("intersection(){fantasma(%d); fantasma(%d);}" % (i, j))
                    self.assertTrue(r["empty"])

    def test_clip_libre(self):
        r = _caja("intersection(){fantasmas(); translate([0, 0, z_rail]) clip_hueco(largo_rail);}")
        self.assertTrue(r["empty"])


def _mont(top, defs=None):
    src = ("include <%s/caja.scad>\ninclude <%s/soporte.scad>\n%s\n" % (check.HERE, check.HERE, top))
    d = {"_caja_solo": False, "_soporte_solo": False}
    d.update(defs or {})
    return check.render(src, d)


# Hornacina (desde el borde del contador, radio 42,5)
PARED_X = (-(42.5 + 260), 42.5 + 250)
PARED_Y = 42.5 + 155
PUERTA_Y = -(42.5 + 65)
GIRO = 20                 # = giro de params.scad
PUERTA = (347, 227)       # hueco de la puerta (montaje.scad): ancho x alto
PUERTA_Z0 = (180 - 227) / 2   # borde inferior del hueco en montaje.scad (bajo el contador)
CAJA_TAPA = "union(){caja(); tapa();}"


class TestMontaje(unittest.TestCase):
    def test_montaje_scad(self):
        r = check.render("montaje.scad")
        self.assertFalse(r["empty"])
        mn, mx = check.bbox(r["stl_path"])
        self.assertLess(mn[2], 0)            # el contador baja de z = 0
        self.assertAlmostEqual(mx[2], 180, places=2)

    def test_encajada_no_choca(self):
        for d in (50, 65, 80):
            with self.subTest(d_lente=d):
                r = _mont("intersection(){soporte(); %s}" % CAJA_TAPA, {"d_lente": d})
                self.assertTrue(r["empty"])

    def test_al_reves_choca(self):
        for d in (50, 65, 80):
            with self.subTest(d_lente=d):
                r = _mont("intersection(){soporte(); rotate([0, 0, 180]) %s}" % CAJA_TAPA, {"d_lente": d})
                self.assertFalse(r["empty"])

    def test_sale_hacia_puerta(self):
        mov = "translate([0, -recorrido - 1, 0])"
        for d in (50, 65, 80):
            with self.subTest(d_lente=d):
                r = _mont("intersection(){soporte(); %s %s}" % (mov, CAJA_TAPA), {"d_lente": d})
                self.assertTrue(r["empty"])
                # barrido del cuerpo sin raíl ni clip: solo puede tocar el soporte por el raíl
                r = _mont("intersection(){soporte(); hull(){ union(){caja(rail = false); tapa();} "
                          "%s union(){caja(rail = false); tapa();} }}" % mov, {"d_lente": d})
                self.assertTrue(r["empty"])
                # Ya suelta, la caja sale recta en -Y por el hueco de la puerta.
                # Hueco (montaje.scad): 347 de ancho centrado en X sobre el contador;
                # en vertical se supone que va de debajo del contador (z = -23,5) hasta
                # el techo. Obstáculos: soporte, contador y la pared de la puerta
                # (10 mm de grueso en y = PUERTA_Y) con ese hueco.
                fuera = "translate([0, %s - 10 - 40 - 1, 0])" % PUERTA_Y   # cara +Y de la tapa (y = 40) pasada la pared
                pared = ("difference(){translate([-400, %s - 10, -40]) cube([800, 10, 220]); "
                         "translate([-%s, %s - 11, %s]) cube([%s, 12, 180 - (%s) + 1]);}"
                         % (PUERTA_Y, PUERTA[0] / 2, PUERTA_Y, PUERTA_Z0, PUERTA[0], PUERTA_Z0))
                # Barrido por partes convexas (un hull de todo rellenaría por encima de la
                # cara superior hasta la altura del raíl, bajo el bloque del soporte).
                obst = "union(){soporte(); translate([0, 0, -40]) cylinder(d = 85, h = 40); %s}" % pared
                cuerpo = "union(){caja(rail = false); tapa();}"
                rail = "translate([0, 0, z_rail]) lado_macho(largo_rail);"
                for parte in (cuerpo, rail):
                    r = _mont("intersection(){%s hull(){%s %s %s %s}}" % (obst, mov, parte, fuera, parte),
                              {"d_lente": d})
                    self.assertTrue(r["empty"], parte)
                r = _mont("%s %s" % (mov, CAJA_TAPA), {"d_lente": d})
                mn, mx = check.bbox(r["stl_path"])
                self.assertGreater(mn[0], -PUERTA[0] / 2)
                self.assertLess(mx[0], PUERTA[0] / 2)
                self.assertGreater(mn[2], PUERTA_Z0)
                self.assertLess(mx[2], 180)

    def test_pulsador_clip_libre(self):
        # el pulsador del clip (material de la caja) no toca el soporte ni encajada
        # ni apretado ni a lo largo del recorrido de salida
        for d in (50, 65, 80):
            with self.subTest(d_lente=d):
                p = "translate([0, 0, z_rail]) clip_pulsador(largo_rail);"
                r = _mont("intersection(){soporte(); hull(){%s translate([0, -recorrido - 1, 0]) %s "
                          "translate([0, 0, -(diente_alto + holgura)]) %s}}" % (p, p, p), {"d_lente": d})
                self.assertTrue(r["empty"])

    def test_no_toca_contador(self):
        for d in (50, 65, 80):
            with self.subTest(d_lente=d):
                r = _mont(CAJA_TAPA, {"d_lente": d})
                mn, _ = check.bbox(r["stl_path"])
                self.assertGreater(mn[2], 0)

    def test_cabe_en_hornacina(self):
        for d in (50, 65, 80):
            for ang in (0, GIRO, -GIRO):
                with self.subTest(d_lente=d, giro=ang):
                    r = _mont("rotate([0, 0, %s]) union(){soporte(); %s}" % (ang, CAJA_TAPA), {"d_lente": d})
                    mn, mx = check.bbox(r["stl_path"])
                    self.assertGreater(mn[0], PARED_X[0])
                    self.assertLess(mx[0], PARED_X[1])
                    self.assertLess(mx[1], PARED_Y)
                    self.assertGreater(mn[1], PUERTA_Y)
                    self.assertLessEqual(mx[2], 180 + 1e-6)


class TestExport(unittest.TestCase):
    """exportar.sh: 4 STL binarios, cada pieza apoyada en la cama (z mín = 0)."""

    @staticmethod
    def _zs(path):
        import struct
        with open(path, "rb") as f:
            data = f.read()
        n = struct.unpack_from("<I", data, 80)[0]
        return [struct.unpack_from("<3f", data, 84 + 50 * i + 12 + 12 * v)[2]
                for i in range(n) for v in range(3)]

    @classmethod
    def _zmin(cls, path):
        return min(cls._zs(path))

    @classmethod
    def _zmax(cls, path):
        return max(cls._zs(path))

    def test_exportar(self):
        import os
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as out:
            script = os.path.join(check.HERE, "exportar.sh")
            p = subprocess.run([script, out], capture_output=True, text=True, cwd=tempfile.gettempdir())
            self.assertEqual(p.returncode, 0, p.stderr)
            for nombre in ("soporte", "caja", "tapa", "probeta"):
                f = os.path.join(out, nombre + ".stl")
                self.assertTrue(os.path.isfile(f), nombre)
                self.assertGreater(os.path.getsize(f), 1024, nombre)
                self.assertAlmostEqual(self._zmin(f), 0, delta=0.01, msg=nombre)
            # probeta: el macho va de pie (40 mm de alto), la hembra tumbada
            self.assertAlmostEqual(self._zmax(os.path.join(out, "probeta.stl")), 40, delta=0.01)


if __name__ == "__main__":
    unittest.main()
