"""Comprueba el grupo de cálculo Papel con Power BI Desktop abierto con el proyecto.

Para cada papel, cada tarjeta que simula debe dar el mismo HTML de dos maneras:
- a través del grupo de cálculo, que la cambia por su versión «… · <papel>»;
- con la tarjeta genérica, que pasa por el SWITCH de [Simulación]. Se define en la propia consulta y el grupo no la toca.
Se mira en las semanas 1, 11 y 24 y en el resultado, con la partida «pedir lo que te piden» de cada papel.

Uso: python comprobar_grupo_papel.py <puerto>
"""
import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
sys.path.insert(0, os.path.join(AQUI, "..", "powerbi"))
from motor import cargar_escenario, jugar_regla, regla_pasar  # noqa: E402
import medidas as M  # noqa: E402
from dax import PAPELES_DAX  # noqa: E402

SCRIPT = os.path.join(AQUI, "..", "herramientas", "consultar_dax.ps1")
SEMANAS = (1, 11, 24)
LOTE = 12          # consultas a la vez


def filtros(papel, pedidos, semana):
    f = [f"TREATAS ( {{ \"{PAPELES_DAX[papel]}\" }}, 'Papel'[Papel] )"]
    f += [f"TREATAS ( {{ {o} }}, 'Pedido S{w:02d}'[Cajas] )" for w, o in enumerate(pedidos, start=1)]
    if semana:
        f.append(f"TREATAS ( {{ {semana} }}, 'Página'[Semana] )")
    return ", ".join(f)


def consultar(puerto, consultas):
    tmp = tempfile.mkdtemp(prefix="latigazo_grupo_")
    ent, sal = os.path.join(tmp, "q.json"), os.path.join(tmp, "r.json")
    with open(ent, "w", encoding="utf-8") as f:
        json.dump(consultas, f, ensure_ascii=False)
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", SCRIPT, "-Puerto", str(puerto),
                    "-Entrada", ent, "-Salida", sal, "-Paralelo"], check=True, capture_output=True)
    with open(sal, encoding="utf-8-sig") as f:
        return [r for r in json.load(f) if r["id"] != "_total"]


def main():
    puerto = int(sys.argv[1])
    esc = cargar_escenario()
    expr = {m.nombre: m.expr for m in M.construir()}
    simulan = [t for t in M.TARJETAS if "[Simulación]" in expr[t.medida]]
    casos = []
    for p in range(len(PAPELES_DAX)):
        pedidos = jugar_regla(esc, p, regla_pasar).hist["pedido"][p]
        for t in simulan:
            for semana in (SEMANAS if t.pagina == "juego" else (None,)):
                hechos = pedidos[:semana - 1] if semana else pedidos
                f = filtros(p, hechos, semana)
                consulta = (f"DEFINE MEASURE Medidas[Tarjeta genérica] =\n{expr[t.medida]}\n"
                            f"EVALUATE ROW ( \"grupo\", CALCULATE ( [{t.medida}], {f} ), "
                            f"\"generica\", CALCULATE ( [Tarjeta genérica], {f} ) )")
                casos.append((f"{PAPELES_DAX[p]} · {t.visual} · {'semana ' + str(semana) if semana else 'resultado'}", consulta))
    distintas = 0
    for i in range(0, len(casos), LOTE):
        lote = casos[i:i + LOTE]
        res = {r["id"]: r for r in consultar(puerto, [{"id": n, "query": q} for n, q in lote])}
        for n, _ in lote:
            r = res[n]
            if r.get("error"):
                distintas += 1
                print(f"✗ {n}: {r['error'][:300]}")
                continue
            fila = r["rows"][0]
            if not fila["[grupo]"] or fila["[grupo]"] != fila["[generica]"]:
                distintas += 1
                print(f"✗ {n}: el HTML no coincide")
    print(f"{len(casos)} tarjetas comparadas (grupo de cálculo frente a la tarjeta genérica): {distintas} distintas")
    sys.exit(1 if distintas else 0)


if __name__ == "__main__":
    main()
