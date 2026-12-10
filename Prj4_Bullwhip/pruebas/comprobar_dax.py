"""Comprueba la simulación en DAX con el motor de Power BI de verdad: abre el proyecto en Power BI Desktop,
y este script lanza una consulta por partida de vectores.json (los 24 pedidos se aplican con TREATAS sobre los
segmentadores) y compara el texto de [Simulación] con lo que da el motor de referencia.

Uso: python comprobar_dax.py <puerto>     (el puerto de Desktop: lo da ListLocalInstances del MCP o DAX Studio)
Solo prueba partidas con pedidos de 0 a 48, que es lo que permite el teclado del informe.
"""
import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "powerbi"))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
from dax import PAPELES_DAX, simulacion, simulacion_selector  # noqa: E402
from motor import cargar_escenario  # noqa: E402
from comprobar_dax_en_python import ejecutar  # noqa: E402


def consulta(papel: int, pedidos: list[int], definir: str | None = None) -> str:
    filtros = [f"TREATAS ( {{ \"{PAPELES_DAX[papel]}\" }}, 'Papel'[Papel] )"]   # 'Papel' es un grupo de cálculo
    filtros += [f"TREATAS ( {{ {o} }}, 'Pedido S{w:02d}'[Cajas] )" for w, o in enumerate(pedidos, start=1)]
    if definir:   # prueba las medidas tal como las escribe hoy el generador, sin tocar el modelo abierto
        return (f"DEFINE\n{definir}\n"
                f"EVALUATE ROW ( \"s\", CALCULATE ( [Simulación prueba], {', '.join(filtros)} ) )")
    return f"EVALUATE ROW ( \"s\", CALCULATE ( [Simulación], {', '.join(filtros)} ) )"


def main():
    puerto = int(sys.argv[1])
    con_definir = "--definir" in sys.argv
    esc = cargar_escenario()
    cuerpos = [simulacion(esc, p) for p in range(4)]
    definiciones = "\n".join(f"MEASURE Medidas[Simulación · {n}] =\n{cuerpos[p]}" for p, n in enumerate(PAPELES_DAX))
    definiciones += "\nMEASURE Medidas[Simulación prueba] = " + simulacion_selector()
    with open(os.path.join(AQUI, "vectores.json"), encoding="utf-8") as f:
        casos = [c for c in json.load(f)["casos"] if c["papel"] is not None and max(c["pedidos"]) <= 48]
    consultas = [{"id": str(k), "query": consulta(c["papel"], c["pedidos"], definiciones if con_definir else None)}
                 for k, c in enumerate(casos)]
    tmp = tempfile.mkdtemp(prefix="bullwhip_dax_")
    entrada, salida = os.path.join(tmp, "consultas.json"), os.path.join(tmp, "resultados.json")
    with open(entrada, "w", encoding="utf-8") as f:
        json.dump(consultas, f, ensure_ascii=False)
    script = os.path.join(AQUI, "..", "herramientas", "consultar_dax.ps1")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script,
                        "-Puerto", str(puerto), "-Entrada", entrada, "-Salida", salida], capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        sys.exit(2)
    with open(salida, encoding="utf-8-sig") as f:
        resultados = json.load(f)
    if isinstance(resultados, dict):
        resultados = [resultados]
    fallos, tiempos = 0, []
    for caso, res in zip(casos, resultados):
        tiempos.append(res["ms"])
        if res.get("error"):
            fallos += 1
            print(f"✗ {caso['nombre']}: {res['error'][:300]}")
            continue
        obtenido = res["rows"][0]["[s]"]
        esperado = ejecutar(cuerpos[caso["papel"]], caso["papel"], caso["pedidos"])
        if obtenido != esperado:
            fallos += 1
            a, b = obtenido.split("|"), esperado.split("|")
            k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            print(f"✗ {caso['nombre']}: primera diferencia en la posición {k} (DAX {a[k] if k < len(a) else '—'}, motor {b[k] if k < len(b) else '—'})")
    print(f"{len(casos)} partidas comprobadas con el motor de DAX: {fallos} distintas; "
          f"tiempo por consulta {min(tiempos)}–{max(tiempos)} ms (mediana {sorted(tiempos)[len(tiempos) // 2]} ms)")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
