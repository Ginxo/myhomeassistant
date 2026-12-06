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


if __name__ == "__main__":
    unittest.main()
