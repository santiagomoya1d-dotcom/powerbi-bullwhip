"""Escribe docs/js/escenario.js: el reto oficial y las referencias de cada papel (mejor partida y jugador típico).

Lee Prj4_Bullwhip/motor/escenario.json y mejor_partida.json (este último lo calcula mejor_partida.py) y juega
las referencias con el motor de referencia, para que la web muestre exactamente las mismas cifras.

Uso: python generar_web.py
"""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
from motor import N, cargar_escenario, jugar, jugar_regla, regla_bot  # noqa: E402


def main():
    esc = cargar_escenario()
    with open(os.path.join(AQUI, "..", "motor", "mejor_partida.json"), encoding="utf-8") as f:
        mejor = json.load(f)
    refs = {"mejor": {"coste": [], "pedidos": []}, "tipico": {"coste": [], "pedidos": []}}
    for p in range(N):
        m = mejor[str(p)]
        c = jugar(esc, p, m["pedidos"])
        assert c.coste_total[p] == m["coste"], f"papel {p}: la mejor partida no da {m['coste']}"
        refs["mejor"]["coste"].append(m["coste"])
        refs["mejor"]["pedidos"].append(m["pedidos"])
        t = jugar_regla(esc, p, regla_bot)
        refs["tipico"]["coste"].append(t.coste_total[p])
        refs["tipico"]["pedidos"].append(t.hist["pedido"][p])
    texto = (
        "// Generado por Prj4_Bullwhip/herramientas/generar_web.py a partir de Prj4_Bullwhip/motor: no editar a mano.\n"
        f"export const ESCENARIO = {json.dumps(esc, ensure_ascii=False)};\n"
        "// Referencias de cada papel (0 tienda, 1 mayorista, 2 distribuidor, 3 fábrica):\n"
        "// «mejor» = la partida de menor coste que ha encontrado el ordenador; «tipico» = un bot en tu puesto.\n"
        f"export const REFERENCIAS = {json.dumps(refs, ensure_ascii=False)};\n"
    )
    destino = os.path.join(RAIZ, "docs", "js", "escenario.js")
    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    print("escrito", destino, "· mejor", refs["mejor"]["coste"], "· típico", refs["tipico"]["coste"])


if __name__ == "__main__":
    main()
