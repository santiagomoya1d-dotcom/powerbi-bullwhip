"""La mejor partida de cada papel: el menor coste que ha encontrado el ordenador sabiendo de antemano la demanda
y cómo deciden los bots.

Cómo se busca: una simulación compilada con numba (unos microsegundos por partida) y una búsqueda local iterada
con muchos arranques en paralelo: cambia el pedido de una semana, mueve cajas de una semana a otra, perturba al azar
y vuelve a mejorar. Entre partidas de igual coste se queda con la que más se parece a «pedir lo que te piden», para
que la repetición se lea bien (lo que se pide en las tres últimas semanas ya no cambia el coste).

Probé también a plantearlo como programación lineal entera (HiGHS): en 4 minutos no bajó de 300 € en la tienda
(la búsqueda encuentra 53 €), así que no hay demostración de óptimo. Por eso el juego dice «la mejor partida que ha
encontrado el ordenador» y, si alguien la bate, lo celebra.

Al final vuelve a jugar cada secuencia con el motor de referencia (motor.py) y comprueba que da el mismo coste.

Uso:  python mejor_partida.py [--segundos 45] [--procesos 24]
Necesita numpy y numba (solo para recalcular estas cifras; no hace falta para jugar).
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from numba import njit

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
from motor import N, NOMBRES, cargar_escenario, jugar, jugar_regla, regla_bot, regla_pasar  # noqa: E402

TOPE = 60          # pedido máximo que se prueba en la búsqueda


@njit(cache=True)
def simular(pedidos, papel, demanda, stock0, cam0a, cam0b, p0, c_stock, c_pend,
            prev0, suav, a, be, s_obj):
    """Coste del jugador y desviación frente a «pedir lo que te piden». Mismo orden de cálculo que motor.py."""
    T = demanda.shape[0]
    stock = np.full(4, stock0, np.int64)
    pend = np.zeros(4, np.int64)
    c1 = np.full(4, cam0a, np.int64)        # llega la semana que viene
    c2 = np.full(4, cam0b, np.int64)        # llega dentro de dos semanas
    correo = np.full(4, p0, np.int64)
    prev = np.full(4, prev0, np.float64)
    ent = np.zeros(4, np.int64)
    serv = np.zeros(4, np.int64)
    nuevos = np.zeros(4, np.int64)
    coste = 0
    desv = 0
    for t in range(T):
        # llegadas
        for i in range(4):
            stock[i] += c1[i]
            c1[i] = c2[i]
        # pedidos que llegan
        ent[0] = demanda[t]
        for i in range(1, 4):
            ent[i] = correo[i - 1]
        # servir
        for i in range(4):
            quiere = pend[i] + ent[i]
            s = stock[i] if stock[i] < quiere else quiere
            serv[i] = s
            stock[i] -= s
            pend[i] = quiere - s
        for i in range(1, 4):
            c2[i - 1] = serv[i]
        c2[3] = correo[3]
        coste += stock[papel] * c_stock + pend[papel] * c_pend
        # pedidos
        for i in range(4):
            if i == papel:
                nuevos[i] = pedidos[t]
                d = pedidos[t] - ent[i]
                desv += d if d > 0 else -d
            else:
                p = prev[i] + suav * (ent[i] - prev[i])
                prev[i] = p
                neto = stock[i] - pend[i]
                camino = c1[i] + c2[i] + (pend[i + 1] if i < 3 else 0)
                o = p + a * (s_obj - neto) + a * be * (2 * p - camino)
                r = np.int64(np.floor(o + 0.5))
                nuevos[i] = r if r > 0 else 0
        for i in range(4):
            correo[i] = nuevos[i]
    return coste, desv


@njit(cache=True)
def mejor(c1, d1, c2, d2):
    return c1 < c2 or (c1 == c2 and d1 < d2)


@njit(cache=True)
def busqueda_local(o, papel, demanda, args):
    stock0, cam0a, cam0b, p0, c_stock, c_pend, prev0, suav, a, be, s_obj = args
    T = o.shape[0]
    bc, bd = simular(o, papel, demanda, stock0, cam0a, cam0b, p0, c_stock, c_pend, prev0, suav, a, be, s_obj)
    mejora = True
    while mejora:
        mejora = False
        # una semana, todos los valores
        for t in range(T):
            orig = o[t]
            mv = orig
            for v in range(TOPE + 1):
                if v == orig:
                    continue
                o[t] = v
                c, d = simular(o, papel, demanda, stock0, cam0a, cam0b, p0, c_stock, c_pend, prev0, suav, a, be, s_obj)
                if mejor(c, d, bc, bd):
                    bc, bd, mv, mejora = c, d, v, True
            o[t] = mv
        # mover cajas de una semana a otra
        for x in range(T):
            for y in range(T):
                if x == y:
                    continue
                for k in (1, 2, 3, 5, 8):
                    if o[y] - k < 0 or o[x] + k > TOPE:
                        continue
                    o[x] += k
                    o[y] -= k
                    c, d = simular(o, papel, demanda, stock0, cam0a, cam0b, p0, c_stock, c_pend, prev0, suav, a, be, s_obj)
                    if mejor(c, d, bc, bd):
                        bc, bd, mejora = c, d, True
                    else:
                        o[x] -= k
                        o[y] += k
    return o, bc, bd


def tarea(papel, semilla, inicio, segundos, demanda, args):
    rng = np.random.default_rng(semilla)
    o = np.array(inicio, np.int64)
    o, bc, bd = busqueda_local(o, papel, demanda, args)
    best_o, best_c, best_d = o.copy(), bc, bd
    fin = time.time() + segundos
    iters = 0
    while time.time() < fin:
        iters += 1
        cand = best_o.copy()
        for _ in range(rng.integers(2, 7)):
            t = rng.integers(0, len(cand))
            cand[t] = int(np.clip(cand[t] + rng.integers(-8, 9), 0, TOPE))
        cand, c, d = busqueda_local(cand, papel, demanda, args)
        if mejor(c, d, best_c, best_d):
            best_o, best_c, best_d = cand.copy(), c, d
    return int(best_c), int(best_d), [int(x) for x in best_o], iters


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--segundos", type=float, default=45)
    ap.add_argument("--procesos", type=int, default=24)
    ap.add_argument("--salida", default=os.path.join(AQUI, "..", "motor", "mejor_partida.json"))
    args_cli = ap.parse_args()
    esc = cargar_escenario()
    b = esc["bot"]
    demanda = np.array(esc["demanda"], np.int64)
    args = (esc["stock_inicial"], esc["camiones_iniciales"][0], esc["camiones_iniciales"][1], esc["pedido_inicial"],
            esc["coste_stock"], esc["coste_pendiente"], float(b["prevision_inicial"]), b["suavizado"],
            b["ajuste_stock"], b["peso_camino"], float(b["stock_objetivo"]))
    resultados = {}
    for papel in range(N):
        t0 = time.time()
        inicios = [jugar_regla(esc, papel, regla_pasar).hist["pedido"][papel],
                   jugar_regla(esc, papel, regla_bot).hist["pedido"][papel]]
        rng = np.random.default_rng(1000 + papel)
        while len(inicios) < args_cli.procesos:
            inicios.append([int(x) for x in rng.integers(0, 25, esc["semanas"])])
        with ProcessPoolExecutor(max_workers=args_cli.procesos) as ex:
            futs = [ex.submit(tarea, papel, 7 + k, inicios[k], args_cli.segundos, demanda, args)
                    for k in range(args_cli.procesos)]
            res = [f.result() for f in futs]
        res.sort(key=lambda r: (r[0], r[1]))
        coste, desv, pedidos, _ = res[0]
        iteraciones = sum(r[3] for r in res)
        coste_motor = jugar(esc, papel, pedidos).coste_total[papel]
        distintos = sorted({r[0] for r in res})
        resultados[str(papel)] = {
            "papel": papel, "nombre": NOMBRES[papel], "coste": coste_motor, "pedidos": pedidos,
            "desviacion": desv, "arranques": args_cli.procesos, "iteraciones": iteraciones,
            "costes_por_arranque": distintos[:8], "segundos": round(time.time() - t0, 1),
        }
        ok = "igual" if coste_motor == coste else f"¡DISTINTO! motor {coste_motor}"
        print(f"{NOMBRES[papel]}: {coste} € ({ok}); mejores arranques {distintos[:6]}; "
              f"{iteraciones} perturbaciones; pedidos={pedidos}", flush=True)
    with open(args_cli.salida, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
