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
        for i, lim in enumerate((60, 60, 30)):
            self.assertLessEqual(mx[i] - mn[i], lim)
        self.assertAlmostEqual(mn[2], 0, places=3)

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
        self.assertEqual(zr, 110)
        self.assertAlmostEqual(mn[2], zr + 0.3, delta=0.01)   # z_rail + holgura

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
        # vastago d=4 y cabeza (en el rebaje) en los extremos y el centro de cada ranura
        z0 = 180 - 6
        tornillos = ""
        for a in (90, 210, 330):
            for d in (-20, 0, 20):
                tornillos += ("rotate(%d) translate([30, 0, 0]) { "
                              "translate([0, 0, %s]) cylinder(d = 4, h = 6, $fn = 32); "
                              "translate([0, 0, %s]) cylinder(d = 8.5 - 0.02, h = 3 - 0.01, $fn = 32); } "
                              % (a + d, z0 + 0.01, z0 + 0.01))
        r = check.render("soporte.scad", {"_soporte_solo": False},
                         top="intersection(){soporte(); union(){ %s }}" % tornillos)
        self.assertTrue(r["empty"])

    def test_columna_seccion(self):
        # a media altura la columna ocupa al menos 30 x 30 (con nervios, algo mas)
        r = check.render("soporte.scad", {"_soporte_solo": False},
                         top="intersection(){soporte(); translate([-50,-50,150]) cube([100,100,0.5]);}")
        mn, mx = check.bbox(r["stl_path"])
        self.assertGreaterEqual(mx[0] - mn[0], 30)
        self.assertGreaterEqual(mx[1] - mn[1], 30)


if __name__ == "__main__":
    unittest.main()
