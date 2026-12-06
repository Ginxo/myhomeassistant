#!/bin/sh
# Exporta los STL imprimibles, cada pieza en su postura de impresión (z = 0 es la cama).
# Uso: ./exportar.sh [directorio_de_salida]   (por defecto ./stl junto a este script)
set -eu
cd "$(dirname "$0")"
SALIDA="${1:-stl}"
mkdir -p "$SALIDA"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# exporta NOMBRE FICHERO.scad SENTENCIAS [-D ...]
exportar() {
    nombre="$1"; fuente="$2"; top="$3"; shift 3
    printf 'include <%s/%s>\n%s\n' "$PWD" "$fuente" "$top" > "$TMP/$nombre.scad"
    openscad -o "$SALIDA/$nombre.stl" --export-format binstl "$@" "$TMP/$nombre.scad" > "$TMP/$nombre.log" 2>&1 || {
        cat "$TMP/$nombre.log" >&2; echo "FALLO al exportar $nombre" >&2; exit 1; }
    if grep -q "ERROR" "$TMP/$nombre.log"; then
        cat "$TMP/$nombre.log" >&2; echo "ERROR de OpenSCAD en $nombre" >&2; exit 1
    fi
    echo "$SALIDA/$nombre.stl"
}

# Soporte: boca del canal hacia arriba, placa en la cama (giro de 180° sobre X).
exportar soporte soporte.scad 'translate([0, 0, h_techo]) rotate([180, 0, 0]) soporte();' -D _soporte_solo=false
# Cuerpo de la caja sobre su cara -Y y tapa plana: caja.scad ya las deja en postura de impresión.
exportar caja caja.scad '' -D 'pieza="caja"'
exportar tapa caja.scad '' -D 'pieza="tapa"'
# Probeta: ya en postura de impresión (hembra boca arriba, macho de pie sobre su extremo -Y).
exportar probeta probeta.scad ''
