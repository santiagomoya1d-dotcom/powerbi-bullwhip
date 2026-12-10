"""Casos de prueba del motor: partidas jugadas con el motor de referencia (Python) para comprobar que la web (JS)
y, más adelante, el informe (DAX) dan exactamente lo mismo, semana a semana y eslabón a eslabón.

Uso: python generar_vectores.py  ->  escribe vectores.json en esta carpeta.
"""
import json
import os
import random
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
from motor import N, cargar_escenario, jugar, jugar_regla, regla_bot, regla_pasar  # noqa: E402

CAMPOS = ("llega", "entrante", "servido", "stock", "pend", "coste", "en_camino", "te_debe", "pedido")


def caso(nombre, partida, papel, pedidos):
    return {"nombre": nombre, "papel": papel, "pedidos": pedidos,
            "coste_total": partida.coste_total, "hist": {k: partida.hist[k] for k in CAMPOS}}


def main():
    esc = cargar_escenario()
    casos = [caso("cuatro bots", jugar(esc, None, None), None, None)]
    for p in range(N):
        for nombre, regla in (("jugador típico", regla_bot), ("pedir lo que te piden", regla_pasar)):
            c = jugar_regla(esc, p, regla)
            casos.append(caso(f"{nombre} · papel {p}", c, p, c.hist["pedido"][p]))
    rnd = random.Random(2026)
    for k in range(40):
        p = k % N
        tipo = k // N % 3
        if tipo == 0:
            pedidos = [rnd.randint(0, 40) for _ in range(24)]          # al azar
        elif tipo == 1:
            pedidos = [rnd.choice([0, 0, 30, 60, 99]) for _ in range(24)]  # extremos: roturas y excesos
        else:
            base = rnd.randint(8, 16)
            pedidos = [max(0, base + rnd.randint(-3, 3)) for _ in range(24)]
        casos.append(caso(f"al azar {k} · papel {p}", jugar(esc, p, pedidos), p, pedidos))
    mejor = os.path.join(AQUI, "..", "motor", "mejor_partida.json")
    if os.path.exists(mejor):
        with open(mejor, encoding="utf-8") as f:
            for r in json.load(f).values():
                casos.append(caso(f"mejor partida · papel {r['papel']}", jugar(esc, r["papel"], r["pedidos"]), r["papel"], r["pedidos"]))
    with open(os.path.join(AQUI, "vectores.json"), "w", encoding="utf-8") as f:
        json.dump({"escenario": esc, "casos": casos}, f, ensure_ascii=False)
    print(f"{len(casos)} casos")


if __name__ == "__main__":
    main()
