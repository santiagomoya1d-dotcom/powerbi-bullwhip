"""Comprueba la lógica de la medida [Simulación] y de las lecturas que hacen las páginas (dax.serie_jugador) sin
abrir Power BI: traduce las VAR a Python, las ejecuta con los pedidos de cada caso de vectores.json y deduce las
llegadas, el pedido recibido, lo que viene en camino y el coste con las mismas reglas que el DAX de las páginas.
La comprobación final, con el motor de DAX de verdad, es comprobar_dax.py.

Uso: python comprobar_dax_en_python.py
"""
import json
import math
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "powerbi"))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
from dax import ORDEN, simulacion  # noqa: E402
from motor import cargar_escenario  # noqa: E402

Q = {q: k for k, q in enumerate(ORDEN)}


def traducir(expr: str) -> str:
    e = re.sub(r"\[@j(\d+)\]", r"_j\1", expr)
    return e.replace("MIN (", "min(").replace("MAX (", "max(").replace("INT (", "math.floor(")


def ejecutar(cuerpo: str, papel: int, pedidos: list[int]) -> str:
    entorno = {"math": math, "_papel": papel}
    for w, o in enumerate(pedidos, start=1):
        entorno[f"_j{w}"] = o
    lineas = cuerpo.splitlines()
    i_ret = lineas.index("RETURN")
    for linea in lineas[:i_ret]:
        if not linea.startswith("VAR ") or linea.startswith("VAR _t ="):
            continue
        nombre, expr = linea[4:].split(" = ", 1)
        entorno[nombre] = eval(traducir(expr), {}, entorno)
    retorno = " ".join(lineas[i_ret + 1:]).replace("(", " ").replace(")", " ").replace('& "|" &', ",")
    return "|".join(str(entorno[n.strip()]) for n in retorno.split(","))


def valor(v, w, i, q):
    return v[((w - 1) * 4 + i) * len(ORDEN) + Q[q]]


def derivar(v, demanda, p, w):
    """Lo mismo que calcula dax.serie_jugador en DAX para el papel p en la semana w."""
    ll = 10 if w <= 2 else (valor(v, w - 2, p + 1, "sv") if p < 3 else (valor(v, w - 3, 3, "pe") if w >= 4 else 10))
    en = demanda[w - 1] if p == 0 else (valor(v, w - 1, p - 1, "pe") if w >= 2 else 10)
    if p < 3:
        ca = valor(v, w - 1, p + 1, "sv") if w >= 2 else 10
        cb = valor(v, w, p + 1, "sv")
        te = valor(v, w, p + 1, "pd")
    else:
        ca = valor(v, w - 2, 3, "pe") if w >= 3 else 10
        cb = valor(v, w - 1, 3, "pe") if w >= 2 else 10
        te = 0
    co = valor(v, w, p, "st") * 1 + valor(v, w, p, "pd") * 3
    return {"llega": ll, "entrante": en, "coste": co, "en_camino": ca + cb + te, "te_debe": te}


def main():
    esc = cargar_escenario()
    cuerpos = [simulacion(esc, p) for p in range(4)]
    for p, c in enumerate(cuerpos):
        n_var = sum(1 for l in c.splitlines() if l.startswith("VAR "))
        print(f"[Simulación · papel {p}]: {n_var} VAR, {len(c) / 1024:.0f} KB de DAX")
    with open(os.path.join(AQUI, "vectores.json"), encoding="utf-8") as f:
        casos = json.load(f)["casos"]
    valores = fallos = 0
    directos = {"st": "stock", "pd": "pend", "sv": "servido", "pe": "pedido"}
    for caso in casos:
        if caso["papel"] is None:
            continue
        v = [int(x) for x in ejecutar(cuerpos[caso["papel"]], caso["papel"], caso["pedidos"]).split("|")]
        for w in range(1, 25):
            for i in range(4):
                for q, campo in directos.items():
                    valores += 1
                    if valor(v, w, i, q) != caso["hist"][campo][i][w - 1]:
                        fallos += 1
                        if fallos <= 8:
                            print(f"✗ {caso['nombre']} · {campo}[{i}] semana {w}: esperado {caso['hist'][campo][i][w - 1]}, sale {valor(v, w, i, q)}")
                for campo, x in derivar(v, esc["demanda"], i, w).items():
                    valores += 1
                    if x != caso["hist"][campo][i][w - 1]:
                        fallos += 1
                        if fallos <= 8:
                            print(f"✗ {caso['nombre']} · {campo} (deducido)[{i}] semana {w}: esperado {caso['hist'][campo][i][w - 1]}, sale {x}")
    print(f"{sum(1 for c in casos if c['papel'] is not None)} partidas, {valores} valores comparados, {fallos} distintos")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
