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


if __name__ == "__main__":
    unittest.main()
