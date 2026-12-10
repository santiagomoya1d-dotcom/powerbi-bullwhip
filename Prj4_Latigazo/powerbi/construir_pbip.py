"""Escribe el proyecto de Power BI de Latigazo (PBIP): modelo semántico (TMDL) e informe (PBIR).

El juego se juega de verdad dentro de Power BI, solo con lo nativo y un visual certificado:
- cada semana es una página (semana01 … semana24) que filtra su semana en la tabla «Página»;
- el pedido se elige en un segmentador de botones (un teclado de 0 a 48) propio de cada semana; los 24 están en
  todas las páginas, ocultos menos el de la semana, y sincronizados: así lo elegido se conserva al pasar de página;
- «Pedir» lleva a la página siguiente con un destino condicional ([Destino pedir]): en blanco hasta que eliges,
  así que el botón está apagado y no se puede avanzar sin pedir;
- DAX simula la cadena entera desde los 24 segmentadores ([Simulación]); cada tarjeta es su propio visual HTML
  (HTML Content Secure, certificado) con su medida, sobre un visual de fondo por página (medidas.TARJETAS);
- el papel es un grupo de cálculo («Papel»): cambia la medida de cada tarjeta por su versión para ese papel, así
  que Power BI solo calcula la cadena del papel elegido;
- «Jugar» aplica un marcador que vacía los 24 segmentadores y lleva a la semana 1.
Todas las tablas son calculadas (DAX): el informe no lee ningún archivo.

Lánzalo con Power BI Desktop cerrado (si Desktop guarda después, pisa lo escrito).
Uso (desde la raíz del repositorio):  python Prj4_Latigazo/powerbi/construir_pbip.py
"""
from __future__ import annotations

import copy
import json
import shutil
import sys
import unicodedata
import uuid
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "motor"))
import medidas as M  # noqa: E402
from motor import N, Cadena, cargar_escenario  # noqa: E402

PRJ = AQUI.parent
RAIZ = PRJ.parent
NOMBRE = "Prj4_Latigazo"
INFORME = RAIZ / f"{NOMBRE}.Report"
MODELO = RAIZ / f"{NOMBRE}.SemanticModel"
TEMA = "TemaLatigazo.json"
TEMA_BASE = "Fluent2-CY26SU09"
ESQ = "https://developer.microsoft.com/json-schemas/fabric"
HTML = "htmlContent443BE3AD55E043BF878BED274D3A6865"        # HTML Content Secure (AppSource, certificado)
LETRA = "'Segoe UI Variable Display', 'Segoe UI', sans-serif"
ESPACIO = uuid.UUID("3b6a1d52-9f0e-4c1a-8e7d-2026b0a1c4d7")
ESC = cargar_escenario()
T = ESC["semanas"]
MAX_PEDIDO = 48                                              # el teclado va de 0 a 48 (7 × 7)
PAPELES = [("Tienda", 4), ("Mayorista", 3), ("Distribuidor", 2), ("Fábrica", 1)]   # (nombre, orden en la lista)


def guid(*partes) -> str:
    return str(uuid.uuid5(ESPACIO, "/".join(map(str, partes))))


def escribir(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(texto.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))


def escribir_json(ruta: Path, obj) -> None:
    escribir(ruta, json.dumps(obj, ensure_ascii=False, indent=2))


def nombre_tmdl(n: str) -> str:
    import re
    return n if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", n) else "'" + n.replace("'", "''") + "'"


# =================================================================== datos de las tablas calculadas

def referencias():
    """Pedidos de la mejor partida de cada papel (los costes de referencia van en las medidas: M.REFERENCIAS)."""
    with open(PRJ / "motor" / "mejor_partida.json", encoding="utf-8") as f:
        mejor = json.load(f)
    return [(p, w, o) for p in range(len(PAPELES)) for w, o in enumerate(mejor[str(p)]["pedidos"], start=1)]


def grupo_calculo_papel() -> str:
    """'Papel' es un grupo de cálculo (ver medidas.variantes_por_papel): el papel elegido cambia la medida de cada
    tarjeta por su versión para ese papel. Los elementos van en el orden de la lista de la portada, de la fábrica
    (Orden 0) a la tienda (Orden 3), y dax.PAPEL_ELEGIDO lo pasa al índice de la simulación (0 = tienda)."""
    if not M.GRUPO_PAPEL:
        M.construir()
    L = ["/// Los cuatro papeles, de la fábrica a la tienda. Es un grupo de cálculo: con un papel elegido, cada tarjeta "
         "de las páginas se calcula con su versión para ese papel (carpetas «Por papel»), así que Power BI solo prepara "
         "la cadena de ese papel.",
         "table Papel", f"\tlineageTag: {guid('tabla', 'Papel')}", "", "\tcalculationGroup", ""]
    for orden, (nombre, _) in enumerate(sorted(PAPELES, key=lambda x: x[1])):
        L.append(f"\t\tcalculationItem {nombre_tmdl(nombre)} =")
        L += ["\t\t\t\t" + l for l in M.GRUPO_PAPEL[nombre].splitlines()]
        L += [f"\t\t\tordinal: {orden}", ""]
    L += ["\tcolumn Papel", "\t\tdataType: string", f"\t\tlineageTag: {guid('columna', 'Papel', 'Papel')}",
          "\t\tsummarizeBy: none", "\t\tsourceColumn: Name", "\t\tsortByColumn: Orden", "",
          "\tcolumn Orden", "\t\tdataType: int64", "\t\tisHidden", "\t\tformatString: 0",
          f"\t\tlineageTag: {guid('columna', 'Papel', 'Orden')}", "\t\tsummarizeBy: sum", "\t\tsourceColumn: Ordinal", "",
          "\tpartition Papel = calculationGroup", ""]
    return "\n".join(L) + "\n"


def escenarios():
    """Página de análisis: la cadena con los cuatro eslabones en bot, en cinco escenarios."""
    variantes = []
    variantes.append(("Reto oficial", ESC))
    e = copy.deepcopy(ESC); e["plazo_camion"] = 1; e["camiones_iniciales"] = [10]
    variantes.append(("Camión de 1 semana", e))
    e = copy.deepcopy(ESC); e["plazo_camion"] = 3; e["camiones_iniciales"] = [10, 10, 10]
    variantes.append(("Camión de 3 semanas", e))
    e = copy.deepcopy(ESC); e["bot"]["prevision_con_demanda"] = True
    variantes.append(("Venta real compartida", e))
    e = copy.deepcopy(ESC); e["demanda"] = [10] * T
    variantes.append(("Demanda sin cambios", e))
    nombres = ["Tienda", "Mayorista", "Distribuidor", "Fábrica"]
    filas = []
    for orden_e, (nombre, esc) in enumerate(variantes, start=1):
        c = Cadena(esc, None)
        while not c.fin:
            c.pedir()
        for w in range(T):
            filas.append((nombre, orden_e, "Cliente", 0, w + 1, esc["demanda"][w], 0, 0, 0))
            for i in range(N):
                h = c.hist
                filas.append((nombre, orden_e, nombres[i], i + 1, w + 1, h["pedido"][i][w], h["stock"][i][w], h["pend"][i][w], h["coste"][i][w]))
    return filas


def dax_texto(s: str) -> str:
    return '"' + s.replace('"', '""') + '"'


def datatable(columnas: list[tuple[str, str]], filas: list[tuple]) -> list[str]:
    cab = ", ".join(f'{dax_texto(n)}, {t}' for n, t in columnas)
    cuerpo = []
    for i, fila in enumerate(filas):
        vals = ", ".join(dax_texto(v) if isinstance(v, str) else str(v) for v in fila)
        cuerpo.append(f"\t{{ {vals} }}" + ("," if i < len(filas) - 1 else ""))
    return [f"DATATABLE ( {cab}, {{"] + cuerpo + ["} )"]


# =================================================================== modelo semántico (TMDL)

def tabla_calculada(nombre: str, desc: str, columnas: list[tuple], fuente: list[str], oculta=False) -> str:
    """columnas: (nombre, tipo TMDL, formato o None, ordenarPor o None, oculta)."""
    L = [f"/// {desc}", f"table {nombre_tmdl(nombre)}"]
    if oculta:
        L.append("\tisHidden")
    L += [f"\tlineageTag: {guid('tabla', nombre)}", ""]
    for c, tipo, formato, orden, col_oculta in columnas:
        L += [f"\tcolumn {nombre_tmdl(c)}", f"\t\tdataType: {tipo}"]
        if col_oculta:
            L.append("\t\tisHidden")
        if formato:
            L.append(f"\t\tformatString: {formato}")
        L += [f"\t\tlineageTag: {guid('columna', nombre, c)}", "\t\tsummarizeBy: none", "\t\tisNameInferred",
              f"\t\tsourceColumn: [{c}]"]
        if orden:
            L.append(f"\t\tsortByColumn: {nombre_tmdl(orden)}")
        L.append("")
    L += [f"\tpartition {nombre_tmdl(nombre)} = calculated", "\t\tmode: import", "\t\tsource ="]
    L += ["\t\t\t\t" + l for l in fuente]
    L.append("")
    return "\n".join(L) + "\n"


def medidas_tmdl() -> str:
    L = ["/// Las medidas del informe (y nada más)", "table Medidas", f"\tlineageTag: {guid('tabla', 'Medidas')}", ""]
    for m in M.construir():
        if m.descripcion:
            L.append(f"\t/// {m.descripcion}")
        cuerpo = [l for l in m.expr.splitlines() if l.strip()]
        if len(cuerpo) == 1:
            L.append(f"\tmeasure {nombre_tmdl(m.nombre)} = {cuerpo[0].strip()}")
        else:
            L.append(f"\tmeasure {nombre_tmdl(m.nombre)} =")
            L += ["\t\t\t" + l for l in cuerpo]
        if m.formato:
            L.append(f"\t\tformatString: {m.formato}")
        if m.oculta:
            L.append("\t\tisHidden")
        L += [f"\t\tdisplayFolder: {m.carpeta}", f"\t\tlineageTag: {guid('medida', m.nombre)}", ""]
    L += ["\tcolumn Oculta", "\t\tisHidden", f"\t\tlineageTag: {guid('columna', 'Medidas', 'Oculta')}", "\t\tisNameInferred",
          "\t\tsourceColumn: [Oculta]", "", "\tpartition Medidas = calculated", "\t\tmode: import", '\t\tsource = ROW("Oculta", BLANK())', ""]
    return "\n".join(L) + "\n"


def construir_modelo() -> list[str]:
    if MODELO.exists():
        for viejo in (MODELO / "definition").rglob("*.tmdl"):
            viejo.unlink()
    d = MODELO / "definition"
    escribir_json(MODELO / ".platform", {
        "$schema": f"{ESQ}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NOMBRE},
        "config": {"version": "2.0", "logicalId": guid("modelo")}})
    escribir_json(MODELO / "definition.pbism", {
        "$schema": f"{ESQ}/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
    escribir(d / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n\n")
    tablas = {}
    for w in range(1, T + 1):
        n = f"Pedido S{w:02d}"
        tablas[n] = tabla_calculada(n, f"Valores del teclado de pedido de la semana {w} (0–{MAX_PEDIDO} cajas).",
                                    [("Cajas", "int64", "0", None, False)],
                                    [f'SELECTCOLUMNS ( GENERATESERIES ( 0, {MAX_PEDIDO}, 1 ), "Cajas", [Value] )'])
    filas_mejor = referencias()
    tablas["Papel"] = grupo_calculo_papel()
    tablas["Mejor partida"] = tabla_calculada(
        "Mejor partida", "Pedidos de la mejor partida encontrada para cada papel (Prj4_Latigazo/motor/mejor_partida.json).",
        [("Índice", "int64", "0", None, False), ("Semana", "int64", "0", None, False), ("Pedido", "int64", "0", None, False)],
        datatable([("Índice", "INTEGER"), ("Semana", "INTEGER"), ("Pedido", "INTEGER")], filas_mejor), oculta=True)
    tablas["Página"] = tabla_calculada(
        "Página", "Semana de cada página de la partida (cada página filtra la suya).",
        [("Semana", "int64", "0", None, False)], ['SELECTCOLUMNS ( GENERATESERIES ( 1, 24, 1 ), "Semana", [Value] )'], oculta=True)
    tablas["Escenarios"] = tabla_calculada(
        "Escenarios", "La cadena con los cuatro eslabones en bot, en cinco escenarios (lo calcula motor.py al construir).",
        [("Escenario", "string", None, "Orden escenario", False), ("Orden escenario", "int64", "0", None, True),
         ("Eslabón", "string", None, "Orden eslabón", False), ("Orden eslabón", "int64", "0", None, True),
         ("Semana", "int64", "0", None, False), ("Pedido", "int64", "0", None, False), ("Stock", "int64", "0", None, False),
         ("Pendientes", "int64", "0", None, False), ("Coste", "int64", "0", None, False)],
        datatable([("Escenario", "STRING"), ("Orden escenario", "INTEGER"), ("Eslabón", "STRING"), ("Orden eslabón", "INTEGER"),
                   ("Semana", "INTEGER"), ("Pedido", "INTEGER"), ("Stock", "INTEGER"), ("Pendientes", "INTEGER"), ("Coste", "INTEGER")],
                  escenarios()))
    nombres = list(tablas) + ["Medidas"]
    escribir(d / "model.tmdl", "\n".join([
        "/// Latigazo: el juego del efecto látigo, jugable dentro de Power BI. Datos ficticios.",
        "model Model", "\tculture: es-ES", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tdiscourageImplicitMeasures",
        "\tsourceQueryCulture: es-ES", "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
        "annotation __PBI_TimeIntelligenceEnabled = 0", "",
        'annotation PBI_ProTooling = ["MCP-PBIModeling","DevMode"]', "",
        *[f"ref table {nombre_tmdl(n)}" for n in nombres], ""]) + "\n")
    for n, texto in tablas.items():
        escribir(d / "tables" / f"{n}.tmdl", texto)
    escribir(d / "tables" / "Medidas.tmdl", medidas_tmdl())
    return nombres


# =================================================================== informe (PBIR)

def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def texto(s: str):
    return lit("'" + s.replace("'", "''") + "'")


def color(h: str):
    return {"solid": {"color": texto(h)}}


def col(tabla: str, campo: str):
    return {"Column": {"Expression": {"SourceRef": {"Entity": tabla}}, "Property": campo}}


def med(campo: str):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "Medidas"}}, "Property": campo}}


def med_expr(campo: str):
    return {"expr": med(campo)}


def proy(campo: dict, **extra):
    tipo = "Column" if "Column" in campo else "Measure"
    tabla = campo[tipo]["Expression"]["SourceRef"]["Entity"]
    prop = campo[tipo]["Property"]
    return {"field": campo, "queryRef": f"{tabla}.{prop}", "nativeQueryRef": prop, **extra}


def contenedor(fondo: str | None = None, radio: int = 0, borde: str | None = None, sombra: bool = False):
    """Caja nativa del visual: fondo, borde de 1 px con esquinas redondeadas y, si se pide, una sombra suave."""
    c = {
        "background": [{"properties": {"show": lit("false")}}],
        "border": [{"properties": {"show": lit("false")}}],
        "dropShadow": [{"properties": {"show": lit("false")}}],
        "visualHeader": [{"properties": {"show": lit("false")}}],
        "padding": [{"properties": {k: lit("0D") for k in ("top", "bottom", "left", "right")}}],
        "title": [{"properties": {"show": lit("false")}}],
        "subTitle": [{"properties": {"show": lit("false")}}],
    }
    if fondo:
        c["background"] = [{"properties": {"show": lit("true"), "color": color(fondo), "transparency": lit("0D")}}]
    if borde or radio:
        c["border"] = [{"properties": {"show": lit("true"), "color": color(borde or fondo or "#FFFFFF"), "radius": lit(f"{radio}D"),
                                       "width": lit("1D")}}]
    if sombra:
        c["dropShadow"] = [{"properties": {"show": lit("true"), "color": color("#141828"), "preset": texto("Center"), "angle": lit("0L"),
                                           "shadowDistance": lit("0L"), "shadowBlur": lit("14L"), "shadowSpread": lit("0L"),
                                           "transparency": lit("80L")}}]
    return c


# Contenedor nativo de cada estilo de tarjeta (medidas.TARJETAS): color de fondo, radio y color del borde.
ESTILOS = {"blanca": ("#FFFFFF", 16, "#ECEDF1"), "naranja": ("#FF5A1F", 16, None), "gris": ("#AEB3BF", 16, None),
           "indigo": ("#3A31D3", 16, None)}


def visual(nombre, caja, z, cuerpo, oculto=False, filtros=None):
    v = {"$schema": f"{ESQ}/item/report/definition/visualContainer/2.12.0/schema.json", "name": nombre,
         "position": {"x": caja[0], "y": caja[1], "z": z, "width": caja[2], "height": caja[3], "tabOrder": z}}
    if oculto:
        v["isHidden"] = True
    v["visual"] = cuerpo
    if filtros:
        v["filterConfig"] = filtros
    return v


def v_html(nombre, caja, z, medida, estilo: str = "fondo", sombra: bool = False):
    """Visual HTML Content Secure con su medida; salvo el fondo de la página, la caja del visual es la tarjeta."""
    caja_nativa = contenedor() if estilo == "fondo" else contenedor(*ESTILOS[estilo], sombra=sombra)
    return visual(nombre, caja, z, {
        "visualType": HTML,
        "query": {"queryState": {"content": {"projections": [proy(med(medida))]}}},
        "objects": {"contentFormatting": [{"properties": {"format": texto("html"), "renderMode": texto("rebuild"),
                                                          "userSelect": lit("false"), "noDataMessage": texto("")}}],
                    "compatibility": [{"properties": {"legacyRendering": lit("true")}}]},
        "visualContainerObjects": caja_nativa,
        "drillFilterOtherVisuals": True,
    })


def tarjetas(pagina: str) -> list:
    """Los visuales HTML de una página (medidas.TARJETAS), en su orden: el fondo debajo y cada tarjeta encima."""
    if not M.TARJETAS:
        M.construir()
    return [v_html(t.visual, t.caja, 0 if t.estilo == "fondo" else 10 + i, t.medida, t.estilo, t.sombra)
            for i, t in enumerate(x for x in M.TARJETAS if x.pagina == pagina)]


def accion_pagina(destino: str | None = None, medida: str | None = None, rotulo: str = ""):
    p = {"show": lit("true"), "type": texto("PageNavigation"), "tooltip": texto(rotulo)}
    p["navigationSection"] = med_expr(medida) if medida else texto(destino)
    return [{"properties": p}]


def accion_marcador(marcador: str, rotulo: str = ""):
    return [{"properties": {"show": lit("true"), "type": texto("Bookmark"), "bookmark": texto(marcador), "tooltip": texto(rotulo)}}]


def v_transparente(nombre, caja, z, accion):
    """Botón invisible encima de algo que dibuja el HTML."""
    return visual(nombre, caja, z, {
        "visualType": "actionButton",
        "objects": {"icon": [{"properties": {"shapeType": texto("blank")}, "selector": {"id": "default"}},
                             {"properties": {"show": lit("false")}}],
                    "text": [{"properties": {"show": lit("false")}}],
                    "fill": [{"properties": {"show": lit("false")}}],
                    "outline": [{"properties": {"show": lit("false")}}]},
        "visualContainerObjects": {**contenedor(), "visualLink": accion},
        "drillFilterOtherVisuals": True,
    })


def v_boton(nombre, caja, z, accion, rotulo: str | None = None, medida_rotulo: str | None = None, negro=True):
    """Botón visible con el estilo de la web (negro o blanco), con estado apagado en gris."""
    fondo, letra = ("#121318", "#FFFFFF") if negro else ("#FFFFFF", "#121318")
    texto_prop = med_expr(medida_rotulo) if medida_rotulo else texto(rotulo or "")
    estados = []
    for estado, (f, t) in {"default": (fondo, letra), "hover": ("#2A2B33" if negro else "#F4F5F7", letra),
                           "press": ("#000000" if negro else "#ECEDF1", letra), "disabled": ("#D9DCE2", "#6B7080")}.items():
        estados.append((estado, f, t))
    # El interruptor «show» va en su propia entrada, sin selector de estado: con selector («default», «hover»…) Desktop
    # lo ignora y usa el del tema, que deja el botón sin rótulo. El formato de cada estado va aparte, con su selector.
    return visual(nombre, caja, z, {
        "visualType": "actionButton",
        "objects": {
            "icon": [{"properties": {"show": lit("false")}}],
            "text": [{"properties": {"show": lit("true")}}] + [
                {"properties": {"text": texto_prop, "fontColor": color(t), "fontSize": lit("12D"), "fontFamily": texto(LETRA),
                                "bold": lit("true")}, "selector": {"id": e}} for e, _, t in estados],
            "fill": [{"properties": {"show": lit("true")}}] + [
                {"properties": {"fillColor": color(f), "transparency": lit("0D")}, "selector": {"id": e}} for e, f, _ in estados],
            "outline": [{"properties": {"show": lit("true" if not negro else "false")}},
                        {"properties": {"lineColor": color("#ECEDF1"), "weight": lit("1D"), "roundEdge": lit("12D")},
                         "selector": {"id": "default"}}],
            "shape": [{"properties": {"tileShape": texto("rectangleRounded"), "rectangleRoundedCurve": lit("12L")}}],
        },
        "visualContainerObjects": {**contenedor(), "visualLink": accion},
        "drillFilterOtherVisuals": True,
    })


def filtro_valor(tabla: str, campo: str, valor, nombre: str, bloqueado=True):
    v = f"{valor}L" if isinstance(valor, int) else "'" + str(valor).replace("'", "''") + "'"
    f = {"name": nombre, "field": col(tabla, campo), "type": "Categorical",
         "filter": {"Version": 2, "From": [{"Name": "t", "Entity": tabla, "Type": 0}],
                    "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": campo}}],
                                                    "Values": [[{"Literal": {"Value": v}}]]}}}]},
         "howCreated": "User"}
    if bloqueado:
        f["isLockedInViewMode"] = True
    return f


def seleccion_inicial(tabla, campo, valor):
    v = "'" + valor.replace("'", "''") + "'"
    return {"Version": 2, "From": [{"Name": "s", "Entity": tabla, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": campo}}],
                                            "Values": [[{"Literal": {"Value": v}}]]}}}]}


def disposicion(filas: int, columnas: int) -> int:
    """layout.orientation del segmentador de botones, según el esquema de temas de Microsoft: 0 = cuadrícula,
    1 = una columna, 2 = una fila. Con 2 en todos, el teclado de 7 × 7 salía en una fila de 49 botones."""
    if filas == 1:
        return 2
    return 1 if columnas == 1 else 0


def segmentador(nombre, caja, z, tabla, campo, grupo, filas, columnas, oculto=False, transparente=False,
                estricto=False, inicial=None, fuente=13, margen: int | None = None):
    """Segmentador de botones (advancedSlicerVisual), sincronizado con el resto de páginas por «grupo».
    margen: relleno interior de cada botón en px; sin él vale el del tema base (12 px a los lados), que no deja
    sitio a dos cifras en los botones de 34 px del teclado."""
    if transparente:
        relleno = [{"properties": {"show": lit("false")}, "selector": {"id": s}} for s in ("default", "selection:selected", "interaction:hover")]
        contorno = [{"properties": {"show": lit("false")}}]
        valor = [{"properties": {"show": lit("false")}}]
    else:
        relleno = [{"properties": {"show": lit("true"), "fillColor": color(c), "transparency": lit("0D")}, "selector": {"id": s}}
                   for s, c in (("default", "#FFFFFF"), ("selection:selected", "#4F46E5"), ("interaction:hover", "#EAE9FD"))]
        contorno = [{"properties": {"show": lit("true"), "lineColor": color(c), "weight": lit("1D"), "transparency": lit("0D")}, "selector": {"id": s}}
                    for s, c in (("default", "#ECEDF1"), ("selection:selected", "#4F46E5"))]
        valor = [{"properties": {"show": lit("true"), "fontColor": color(c), "fontSize": lit(f"{fuente}D"), "fontFamily": texto(LETRA),
                                 "horizontalAlignment": texto("center")}, "selector": {"id": s}}
                 for s, c in (("default", "#121318"), ("selection:selected", "#FFFFFF"))]
    objetos = {
        "selection": [{"properties": {"singleSelect": lit("true"), "strictSingleSelect": lit("true" if estricto else "false"),
                                      "selectAllCheckboxEnabled": lit("false")}}],
        "layout": [{"properties": {"style": texto("Cards"), "orientation": lit(f"{disposicion(filas, columnas)}L"), "rowCount": lit(f"{filas}L"),
                                   "columnCount": lit(f"{columnas}L"), "autoGrid": lit("false"), "cellPadding": lit("3L"),
                                   "maxTiles": lit(f"{filas * columnas}L")}}],
        "shapeCustomRectangle": [{"properties": {"tileShape": texto("rectangleRoundedByPixel"), "rectangleRoundedCurve": lit("9L")}}],
        "fillCustom": relleno, "outline": contorno, "value": valor,
        "glowCustom": [{"properties": {"show": lit("false")}}],
        "label": [{"properties": {"show": lit("false")}}],
        "general": [{"properties": {"filter": {"filter": inicial}} if inicial else {}}],
    }
    if margen is not None:
        objetos["padding"] = [{"properties": {"paddingSelection": texto("Custom"), **{f"{lado}Margin": lit(f"{margen}L")
                                              for lado in ("left", "right", "top", "bottom")}}, "selector": {"id": "default"}}]
    if oculto:      # los ocultos solo están para conservar la selección: sin formato
        objetos = {"selection": objetos["selection"], "general": objetos["general"]}
    return visual(nombre, caja, z, {
        "visualType": "advancedSlicerVisual",
        "query": {"queryState": {"Values": {"projections": [proy(col(tabla, campo), active=True)]}}},
        "objects": objetos,
        "visualContainerObjects": contenedor(),
        "syncGroup": {"groupName": grupo, "fieldChanges": True, "filterChanges": True},
        "drillFilterOtherVisuals": True,
    }, oculto=oculto)


def teclado(w: int, visible: bool):
    return segmentador(f"s{w:02d}", (980, 398, 256, 232), 5000 + w, f"Pedido S{w:02d}", "Cajas", f"Pedido S{w:02d}",
                       7, 7, oculto=not visible, margen=2)


def segmentador_papel():
    """El papel lo guarda un segmentador oculto, sincronizado en todas las páginas, portada incluida. En la portada lo
    fijan los botones de la lista (botones_papel). Un segmentador transparente encima del HTML no servía: al pulsar
    marcaba otro papel o no cambiaba."""
    return segmentador("papel", (1260, 700, 10, 10), 6000, "Papel", "Papel", "Papel", 4, 1, oculto=True, transparente=True,
                       estricto=True, inicial=seleccion_inicial("Papel", "Papel", "Distribuidor"))


# Los papeles en el orden de la lista de la portada (de arriba abajo), con el nombre de su elemento de cálculo.
PAPELES_PORTADA = ("Fábrica", "Distribuidor", "Mayorista", "Tienda")


def marcador_papel_nombre(papel: str) -> str:
    return "bmPapel" + unicodedata.normalize("NFKD", papel).encode("ascii", "ignore").decode()


def botones_papel():
    """Un botón invisible encima de cada fila de la lista de papeles (filas de 57 px desde y = 157). Cada uno aplica
    el marcador de su papel. En Desktop, Ctrl + clic, como el resto de botones."""
    return [v_transparente(f"elegir{marcador_papel_nombre(p)[7:]}", (660, 157 + 57 * i, 480, 57), 6001 + i,
                           accion_marcador(marcador_papel_nombre(p), f"Elegir {p.lower()}"))
            for i, p in enumerate(PAPELES_PORTADA)]


def ocultos(menos: int | None = None, papel=True):
    v = [teclado(w, False) for w in range(1, T + 1) if w != menos]
    if papel:
        v.append(segmentador_papel())
    return v


def nav(x0, y0, partida=None, reglas="reglas", analisis="analisis", nueva=None):
    """Botones invisibles sobre las pastillas de navegación que dibuja el HTML."""
    v = []
    if partida:
        v.append(v_transparente("navPartida", (x0, y0, 76, 38), 9000, partida))
    if reglas:
        v.append(v_transparente("navReglas", (x0 + 76, y0, 114, 38), 9001, accion_pagina(reglas, rotulo="Cómo se juega")))
    if analisis:
        v.append(v_transparente("navAnalisis", (x0 + 190, y0, 80, 38), 9002, accion_pagina(analisis, rotulo="Análisis")))
    if nueva:
        v.append(v_transparente("navNueva", (848, 32, 32, 32), 9003, accion_pagina("inicio", rotulo="Nueva partida")))
    return v


def grafico_lineas():
    return visual("lineasEscenario", (38, 278, 790, 404), 3000, {
        "visualType": "lineChart",
        "query": {"queryState": {
            "Category": {"projections": [proy(col("Escenarios", "Semana"), active=True)]},
            "Y": {"projections": [proy(med("Pedido (escenario)"), displayName="Pedido")]},
            "Series": {"projections": [proy(col("Escenarios", "Eslabón"))]}}},
        "objects": {
            "lineStyles": [{"properties": {"strokeWidth": lit("2D")}}],
            "valueAxis": [{"properties": {"gridlineShow": lit("true"), "labelColor": color("#6B7080"), "gridlineColor": color("#ECEDF1"),
                                          "showAxisTitle": lit("false"), "fontSize": lit("9D"), "fontFamily": texto(LETRA)}}],
            "categoryAxis": [{"properties": {"labelColor": color("#6B7080"), "showAxisTitle": lit("false"), "gridlineShow": lit("false"),
                                             "fontSize": lit("9D"), "fontFamily": texto(LETRA)}}],
            "legend": [{"properties": {"show": lit("true"), "position": texto("TopRight"), "labelColor": color("#121318"),
                                       "fontSize": lit("9D"), "showTitle": lit("false"), "fontFamily": texto(LETRA)}}]},
        "visualContainerObjects": {**contenedor("#FFFFFF", 16, "#ECEDF1"),
                                   "padding": [{"properties": {k: lit("14D") for k in ("top", "bottom", "left", "right")}}],
                                   "title": [{"properties": {"show": lit("true"), "text": texto("Pedidos de cada eslabón, semana a semana"),
                                                             "fontColor": color("#121318"), "fontSize": lit("12D"), "fontFamily": texto(LETRA),
                                                             "bold": lit("true"), "alignment": texto("left")}}]},
        "drillFilterOtherVisuals": True,
    })


def grafico_barras():
    return visual("barrasCoste", (842, 278, 400, 404), 3001, {
        "visualType": "clusteredBarChart",
        "query": {"queryState": {
            "Category": {"projections": [proy(col("Escenarios", "Eslabón"), active=True)]},
            "Y": {"projections": [proy(med("Coste (escenario)"), displayName="Coste")]}},
            "sortDefinition": {"sort": [{"field": col("Escenarios", "Eslabón"), "direction": "Ascending"}], "isDefaultSort": True}},
        "objects": {
            "dataPoint": [{"properties": {"fill": color("#4F46E5")}}],
            "labels": [{"properties": {"show": lit("true"), "color": color("#121318"), "fontSize": lit("10D"), "fontFamily": texto(LETRA)}}],
            "valueAxis": [{"properties": {"show": lit("false"), "gridlineShow": lit("false")}}],
            "categoryAxis": [{"properties": {"labelColor": color("#121318"), "fontSize": lit("10D"), "fontFamily": texto(LETRA),
                                             "showAxisTitle": lit("false")}}]},
        "visualContainerObjects": {**contenedor("#FFFFFF", 16, "#ECEDF1"),
                                   "padding": [{"properties": {k: lit("14D") for k in ("top", "bottom", "left", "right")}}],
                                   "title": [{"properties": {"show": lit("true"), "text": texto("Coste de cada eslabón en 24 semanas (€)"),
                                                             "fontColor": color("#121318"), "fontSize": lit("12D"), "fontFamily": texto(LETRA),
                                                             "bold": lit("true"), "alignment": texto("left")}}]},
        "drillFilterOtherVisuals": True,
    })


def segmentador_escenario():
    s = segmentador("escenario", (38, 122, 1204, 44), 6100, "Escenarios", "Escenario", "Escenario", 1, 5, estricto=True,
                    inicial=seleccion_inicial("Escenarios", "Escenario", "Reto oficial"), fuente=12)
    return s


def pagina(pid, objetos, filtros=None, oculta=True, sin_filtrar=None):
    """sin_filtrar: pares (origen, destino) en los que el origen no filtra al destino (interacción «ninguna»)."""
    p = {"$schema": f"{ESQ}/item/report/definition/page/2.1.0/schema.json", "name": pid, "displayName": pid,
         "displayOption": "FitToPage", "height": 720, "width": 1280,
         "objects": {"background": [{"properties": {"color": color("#AEB6C4"), "transparency": lit("0D")}}],
                     "outspace": [{"properties": {"color": color("#8E99AE"), "transparency": lit("0D")}}]}}
    if oculta:
        p["visibility"] = "HiddenInViewMode"
    if filtros:
        p["filterConfig"] = {"filters": filtros}
    if sin_filtrar:
        p["visualInteractions"] = [{"source": o, "target": d, "type": "NoFilter"} for o, d in sin_filtrar]
    return p, objetos


def marcador_nueva():
    """Vacía los 24 teclados (están sincronizados en todas las páginas) y lleva a la semana 1."""
    visuales = {f"s{w:02d}": {"singleVisual": {"visualType": "advancedSlicerVisual", "objects": {}}} for w in range(1, T + 1)}
    return {"$schema": f"{ESQ}/item/report/definition/bookmark/2.1.0/schema.json", "displayName": "Nueva partida", "name": "bmNueva",
            "options": {"applyOnlyToTargetVisuals": True, "targetVisualNames": list(visuales), "suppressDisplay": True},
            "explorationState": {"version": "1.0", "activeSection": "semana01",
                                 "sections": {"semana01": {"visualContainers": visuales}}}}


def marcador_papel(papel: str):
    """Fija el segmentador oculto del papel de la portada (la sincronización lo lleva al resto de páginas). Solo toca
    ese visual, no cambia lo que se ve y no navega: es el patrón del escenario de Torre Control."""
    filtro = {"merge": {"general": [{"properties": {"filter": {"filter": seleccion_inicial("Papel", "Papel", papel)}}}]}}
    return {"$schema": f"{ESQ}/item/report/definition/bookmark/2.1.0/schema.json", "displayName": f"Papel: {papel.lower()}",
            "name": marcador_papel_nombre(papel),
            "options": {"applyOnlyToTargetVisuals": True, "targetVisualNames": ["papel"], "suppressDisplay": True},
            "explorationState": {"version": "1.0", "activeSection": "inicio", "sections": {"inicio": {"visualContainers": {
                "papel": {"singleVisual": {"visualType": "advancedSlicerVisual", "objects": filtro}}}}}}}


def construir_informe() -> int:
    if INFORME.exists():
        shutil.rmtree(INFORME / "definition", ignore_errors=True)
    d = INFORME / "definition"
    escribir_json(INFORME / ".platform", {
        "$schema": f"{ESQ}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NOMBRE},
        "config": {"version": "2.0", "logicalId": guid("informe")}})
    escribir_json(INFORME / "definition.pbir", {
        "$schema": f"{ESQ}/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{NOMBRE}.SemanticModel"}}})
    escribir_json(d / "version.json", {"$schema": f"{ESQ}/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    recursos = INFORME / "StaticResources"
    destino_base = recursos / "SharedResources" / "BaseThemes" / f"{TEMA_BASE}.json"
    destino_base.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(AQUI / f"{TEMA_BASE}.json", destino_base)
    escribir(recursos / "RegisteredResources" / TEMA, (AQUI / TEMA).read_text(encoding="utf-8").rstrip("\r\n"))
    version = {"visual": "2.12.0", "report": "3.4.0", "page": "2.3.1"}
    escribir_json(d / "report.json", {
        "$schema": f"{ESQ}/item/report/definition/report/3.3.0/schema.json",
        "themeCollection": {"baseTheme": {"name": TEMA_BASE, "reportVersionAtImport": version, "type": "SharedResources"},
                            "customTheme": {"name": TEMA, "reportVersionAtImport": version, "type": "RegisteredResources"}},
        "objects": {"section": [{"properties": {"verticalAlignment": texto("Middle")}}],
                    "outspacePane": [{"properties": {"visible": lit("false")}}]},
        "publicCustomVisuals": [HTML],
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": TEMA_BASE, "path": f"BaseThemes/{TEMA_BASE}.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": TEMA, "path": TEMA, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized", "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True,
                     "enableDeveloperMode": True, "queryLimitOption": "None", "customMemoryLimit": "1048576", "customTimeoutLimit": "225"},
    })

    paginas = []
    # inicio
    paginas.append(pagina("inicio", [
        *tarjetas("inicio"),
        segmentador_papel(), *botones_papel(),
        v_boton("jugar", (660, 400, 480, 50), 7000, accion_marcador("bmNueva", "Empezar la partida"), medida_rotulo="Texto jugar"),
        *nav(470, 72, partida=None),
    ], oculta=False))
    # semanas
    for w in range(1, T + 1):
        html_semana = tarjetas("juego")
        paginas.append(pagina(f"semana{w:02d}", [
            *html_semana,
            teclado(w, True), *ocultos(menos=w),
            v_boton("pedir", (972, 648, 272, 44), 7000, accion_pagina(medida="Destino pedir", rotulo="Pedir"), medida_rotulo="Texto pedir"),
            *nav(318, 30, partida=None, nueva=True),
        ], filtros=[filtro_valor("Página", "Semana", w, f"filtroSemana{w:02d}")],
            # elegir en el teclado no recalcula la página (solo cambia el rótulo de «Pedir»)
            sin_filtrar=[(f"s{w:02d}", v["name"]) for v in html_semana]))
    # resultado
    paginas.append(pagina("resultado", [
        *tarjetas("resultado"), *ocultos(),
        v_boton("analisis", (972, 548, 272, 44), 7000, accion_pagina("analisis", rotulo="Ver el análisis"), rotulo="Ver el análisis por escenarios", negro=False),
        v_boton("otraVez", (972, 600, 272, 44), 7001, accion_pagina("inicio", rotulo="Jugar otra vez"), rotulo="Jugar otra vez"),
        *nav(318, 30, partida=None),
    ]))
    # reglas
    paginas.append(pagina("reglas", [
        *tarjetas("reglas"), *ocultos(),
        v_boton("volver", (140, 600, 180, 44), 7000, accion_pagina(medida="Destino volver", rotulo="Volver"), rotulo="Volver"),
        *nav(470, 52, partida=accion_pagina(medida="Destino volver", rotulo="Partida"), reglas=None),
    ]))
    # análisis
    paginas.append(pagina("analisis", [
        *tarjetas("analisis"), *ocultos(),
        segmentador_escenario(), grafico_lineas(), grafico_barras(),
        *nav(478, 30, partida=accion_pagina(medida="Destino volver", rotulo="Partida"), analisis=None),
    ]))
    total = 0
    for pdef, objetos in paginas:
        escribir_json(d / "pages" / pdef["name"] / "page.json", pdef)
        for v in objetos:
            escribir_json(d / "pages" / pdef["name"] / "visuals" / v["name"] / "visual.json", v)
        total += len(objetos)
    escribir_json(d / "pages" / "pages.json", {"$schema": f"{ESQ}/item/report/definition/pagesMetadata/1.1.0/schema.json",
                                              "pageOrder": [p["name"] for p, _ in paginas], "activePageName": "inicio"})
    marcadores = [marcador_nueva(), *(marcador_papel(p) for p in PAPELES_PORTADA)]
    for m in marcadores:
        escribir_json(d / "bookmarks" / f"{m['name']}.bookmark.json", m)
    escribir_json(d / "bookmarks" / "bookmarks.json", {"$schema": f"{ESQ}/item/report/definition/bookmarksMetadata/1.0.0/schema.json",
                                                      "items": [{"name": m["name"]} for m in marcadores]})
    escribir_json(RAIZ / f"{NOMBRE}.pbip", {
        "$schema": f"{ESQ}/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
        "artifacts": [{"report": {"path": f"{NOMBRE}.Report"}}], "settings": {"enableAutoRecovery": True}})
    return len(paginas), total


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tablas = construir_modelo()
    print(f"Modelo: {len(tablas) - 1} tablas calculadas, el grupo de cálculo Papel y {len(M.MEDIDAS)} medidas")
    paginas, visuales = construir_informe()
    print(f"Informe: {paginas} páginas y {visuales} objetos visuales en {INFORME.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
