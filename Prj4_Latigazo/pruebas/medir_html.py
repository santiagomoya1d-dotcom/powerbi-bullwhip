"""Compone las páginas del informe con lo que dibujan sus medidas HTML en Power BI Desktop (abierto con el proyecto),
sin capturar la pantalla, y mide el turno: todas las medidas de una página a la vez, como cuando Desktop la dibuja.

Uso: python medir_html.py <puerto> [carpeta_salida] [repeticiones]
Partida de ejemplo: el distribuidor pide lo mismo que le piden (la de la web que cuesta 339 €).
Cada visual va dentro de una caja que imita su contenedor nativo (fondo, borde de 1 px, esquinas y sombra), donde
lo pone medidas.TARJETAS; los objetos nativos (teclado, botones, selectores y gráficos) van como cajas de referencia.
El tiempo de cada página es la mediana de varias repeticiones (3 si no se dice).
"""
import json
import os
import statistics
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
sys.path.insert(0, os.path.join(AQUI, "..", "powerbi"))
from motor import cargar_escenario, jugar_regla, regla_pasar  # noqa: E402
import medidas as M  # noqa: E402
from construir_pbip import ESTILOS, MAX_PEDIDO  # noqa: E402
from dax import PAPELES_DAX  # noqa: E402

SCRIPT = os.path.join(AQUI, "..", "herramientas", "consultar_dax.ps1")
LETRA = "'Segoe UI Variable Display','Segoe UI',sans-serif"


def filtros(papel, pedidos, semana=None):
    f = [f"TREATAS ( {{ \"{PAPELES_DAX[papel]}\" }}, 'Papel'[Papel] )"]   # 'Papel' es un grupo de cálculo
    f += [f"TREATAS ( {{ {o} }}, 'Pedido S{w:02d}'[Cajas] )" for w, o in enumerate(pedidos, start=1)]
    if semana:
        f.append(f"TREATAS ( {{ {semana} }}, 'Página'[Semana] )")
    return ", ".join(f)


def consultar(puerto, consultas, paralelo=False):
    tmp = tempfile.mkdtemp()
    ent, sal = os.path.join(tmp, "q.json"), os.path.join(tmp, "r.json")
    with open(ent, "w", encoding="utf-8") as f:
        json.dump(consultas, f, ensure_ascii=False)
    orden = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", SCRIPT, "-Puerto", str(puerto), "-Entrada", ent, "-Salida", sal]
    subprocess.run(orden + (["-Paralelo"] if paralelo else []), check=True, capture_output=True)
    with open(sal, encoding="utf-8-sig") as f:
        return json.load(f)


def caja(t, contenido):
    """El HTML de una medida dentro de una caja como la del contenedor nativo de su visual."""
    x, y, w, h = t.caja
    if t.estilo == "fondo":
        return f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px'>{contenido}</div>"
    fondo, radio, borde = ESTILOS[t.estilo]
    sombra = "box-shadow:0 0 14px 0 rgba(20,24,40,.2);" if t.sombra else ""
    return (f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;box-sizing:border-box;background:{fondo};"
            f"border:1px solid {borde or fondo};border-radius:{radio}px;{sombra}overflow:hidden'>{contenido}</div>")


def boton(x, y, w, h, texto, negro=True, apagado=False):
    fondo, letra = (("#D9DCE2", "#6B7080") if apagado else ("#121318", "#FFFFFF")) if negro else ("#FFFFFF", "#121318")
    return (f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;box-sizing:border-box;border-radius:12px;"
            f"background:{fondo};color:{letra};border:1px solid {fondo if negro else '#ECEDF1'};display:flex;align-items:center;"
            f"justify-content:center;font:700 12px {LETRA}'>{texto}</div>")


def nativos(grupo):
    """Cajas de referencia para los objetos nativos de cada página (no salen de ninguna medida)."""
    if grupo == "juego":
        celdas = "".join(f"<div style='border:1px solid #ECEDF1;border-radius:9px;background:#fff;display:flex;align-items:center;"
                         f"justify-content:center;font-size:13px;color:#121318'>{n}</div>" for n in range(MAX_PEDIDO + 1))
        return (f"<div style='position:absolute;left:980px;top:398px;width:256px;height:232px;display:grid;grid-template-columns:repeat(7,1fr);"
                f"grid-template-rows:repeat(7,1fr);gap:3px;font-family:{LETRA}'>{celdas}</div>"
                + boton(972, 648, 272, 44, "Elige tu pedido", apagado=True))
    if grupo == "inicio":
        return boton(660, 400, 480, 50, "Jugar como distribuidor")
    if grupo == "resultado":
        return boton(972, 548, 272, 44, "Ver el análisis por escenarios", negro=False) + boton(972, 600, 272, 44, "Jugar otra vez")
    if grupo == "reglas":
        return boton(140, 600, 180, 44, "Volver")
    if grupo == "analisis":
        nombres = ["Reto oficial", "Camión de 1 semana", "Camión de 3 semanas", "Venta real compartida", "Demanda sin cambios"]
        chips = "".join(f"<div style='border:1px solid {'#4F46E5' if i == 0 else '#ECEDF1'};border-radius:9px;background:{'#4F46E5' if i == 0 else '#fff'};"
                        f"color:{'#fff' if i == 0 else '#121318'};display:flex;align-items:center;justify-content:center;font-size:12px'>{n}</div>"
                        for i, n in enumerate(nombres))

        def grafico(x, ancho, titulo):
            return (f"<div style='position:absolute;left:{x}px;top:278px;width:{ancho}px;height:404px;box-sizing:border-box;background:#fff;"
                    f"border:1px solid #ECEDF1;border-radius:16px;padding:14px;font:700 12px {LETRA};color:#121318'>{titulo}"
                    "<div style='margin-top:150px;text-align:center;font-weight:400;color:#A1A5AF'>(gráfico nativo)</div></div>")
        return (f"<div style='position:absolute;left:38px;top:122px;width:1204px;height:44px;display:grid;grid-template-columns:repeat(5,1fr);"
                f"gap:3px;font-family:{LETRA}'>{chips}</div>"
                + grafico(38, 790, "Pedidos de cada eslabón, semana a semana") + grafico(842, 400, "Coste de cada eslabón en 24 semanas (€)"))
    return ""


def main():
    puerto = int(sys.argv[1])
    salida = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="latigazo_html_")
    repeticiones = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    os.makedirs(salida, exist_ok=True)
    esc = cargar_escenario()
    papel = 2
    pedidos = jugar_regla(esc, papel, regla_pasar).hist["pedido"][papel]
    M.construir()
    paginas = {f"semana{k:02d}": ("juego", filtros(papel, pedidos[:k - 1], k)) for k in (1, 5, 11, 22, 24)}
    paginas.update({"resultado": ("resultado", filtros(papel, pedidos)), "inicio": ("inicio", filtros(papel, [])),
                    "reglas": ("reglas", None), "analisis": ("analisis", None)})
    cabeza = "<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'><style>body{margin:0}</style></head><body>"
    for pid, (grupo, f) in paginas.items():
        tarjetas = [t for t in M.TARJETAS if t.pagina == grupo]
        consultas = [{"id": t.visual, "query": (f"EVALUATE ROW ( \"h\", CALCULATE ( [{t.medida}], {f} ) )" if f
                                                 else f"EVALUATE ROW ( \"h\", [{t.medida}] )")} for t in tarjetas]
        tiempos, html, lenta = [], {}, None
        for _ in range(repeticiones):
            resultados = consultar(puerto, consultas, paralelo=True)
            tiempos.append(next(r["ms"] for r in resultados if r["id"] == "_total"))
            for r in resultados:
                if r.get("error"):
                    print(f"✗ {pid} {r['id']}: {r['error'][:300]}")
            html = {r["id"]: (r["rows"][0]["[h]"] if r["rows"] else "") or "" for r in resultados if r["id"] != "_total" and not r.get("error")}
            lenta = max((r for r in resultados if r["id"] != "_total"), key=lambda r: r["ms"])
        print(f"{pid:10} {len(consultas):2} visuales HTML a la vez: {statistics.median(tiempos):6.0f} ms (mediana de {tiempos}); "
              f"la más lenta, {lenta['id']} ({lenta['ms']} ms)")
        capas = "".join(caja(t, html.get(t.visual, "")) for t in tarjetas)
        pagina = f"<div style='position:relative;width:1280px;height:720px;overflow:hidden;background:#AEB6C4'>{capas}{nativos(grupo)}</div>"
        with open(os.path.join(salida, f"{pid}.html"), "w", encoding="utf-8") as fh:
            fh.write(cabeza + pagina + "</body></html>")
    print("HTML en", salida)


if __name__ == "__main__":
    main()
