"""Renderiza OpenSCAD y comprueba el resultado (solo stdlib)."""
import os
import re
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def _lit(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return "[" + ",".join(_lit(x) for x in v) + "]"
    if isinstance(v, str):
        return '"' + v.replace('"', '\\"') + '"'
    return repr(v)


def render(scad, defs=None, top=None):
    """scad: ruta de un .scad existente o código fuente. top: sentencia a
    evaluar tras `include` del fichero."""
    tmp = tempfile.mkdtemp(prefix="scad_")
    if os.path.isfile(scad):
        path = os.path.abspath(scad)
    elif os.path.isfile(os.path.join(HERE, scad)):
        path = os.path.join(HERE, scad)
    else:
        path = os.path.join(tmp, "src.scad")
        with open(path, "w") as f:
            f.write(scad)
    if top is not None:
        wrapper = os.path.join(tmp, "top.scad")
        with open(wrapper, "w") as f:
            f.write("include <%s>\n%s\n" % (path, top))
        path = wrapper
    stl = os.path.join(tmp, "out.stl")
    cmd = ["openscad", "-o", stl, "--export-format", "asciistl"]
    for k, v in (defs or {}).items():
        cmd += ["-D", "%s=%s" % (k, _lit(v))]
    cmd.append(path)
    p = subprocess.run(cmd, capture_output=True, text=True)
    err = p.stderr
    empty = "top level object is empty" in err
    if (p.returncode != 0 and not empty) or "ERROR:" in err:
        raise RuntimeError("openscad falló:\n" + err)
    echoes = [l[len("ECHO: "):] for l in err.splitlines() if l.startswith("ECHO: ")]
    has_stl = False
    if os.path.isfile(stl):
        with open(stl) as f:
            has_stl = "vertex" in f.read()
    return {"stl_path": stl if has_stl else None,
            "empty": empty or not has_stl, "echoes": echoes}


def bbox(stl_path):
    mn = [float("inf")] * 3
    mx = [float("-inf")] * 3
    with open(stl_path) as f:
        for line in f:
            t = line.split()
            if t and t[0] == "vertex":
                for i in range(3):
                    x = float(t[i + 1])
                    mn[i] = min(mn[i], x)
                    mx[i] = max(mx[i], x)
    return tuple(mn), tuple(mx)


def echo_vec(echoes, tag):
    """Lee líneas como `"LENTE", [0, 0, 65]` y devuelve [0, 0, 65]."""
    for e in echoes:
        m = re.match(r'"%s",\s*(.*)$' % re.escape(tag), e.strip())
        if m:
            return [float(x) if "." in x else int(x)
                    for x in re.findall(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", m.group(1))]
    raise KeyError(tag)
