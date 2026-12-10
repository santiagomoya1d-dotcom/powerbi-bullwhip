"""Piezas de DAX para el informe de Bullwhip: literales, HTML y la simulación de la cadena.

La simulación es una traducción literal de Prj4_Bullwhip/motor/motor.py (mismo orden de operaciones, mismo
redondeo): una VAR por semana, eslabón y magnitud, desenrollada para las 24 semanas. DAX no tiene bucles ni guarda
estado, pero los segmentadores sí: los 24 pedidos del jugador salen de los segmentadores 'Pedido S01'…'Pedido S24'.
La medida [Simulación] devuelve todos los valores en un texto «v|v|v…» que las demás medidas leen con PATHITEM.

Convenciones del HTML (HTML Content Secure, visual certificado):
- texto fijo en literales DAX de 500 caracteres como mucho; lo dinámico, como expresiones (clase D);
- números a la vista con FORMAT(x, "0") (como la web: sin separador de miles por debajo de 10 000);
- números dentro de SVG o CSS con FORMAT(x, "0.0", "en-US"), porque con coma decimal no valen.
"""
from __future__ import annotations

# Orden de las magnitudes de cada semana y eslabón en el texto de [Simulación] (posición = base + índice + 1).
ORDEN = ("st", "pd", "sv", "pe")
POS = {q: i + 1 for i, q in enumerate(ORDEN)}
N = 4


class D(str):
    """Trozo de DAX dentro de una plantilla HTML (lo demás es texto fijo)."""


def lit(s: str) -> str:
    if not s:
        return '""'
    trozos = [s[i:i + 500] for i in range(0, len(s), 500)]
    return " & ".join('"' + t.replace('"', '""') + '"' for t in trozos)


def _aplanar(partes):
    for p in partes:
        if isinstance(p, (list, tuple)):
            yield from _aplanar(p)
        else:
            yield p


def html(*partes) -> str:
    """Une HTML fijo (str) y expresiones DAX (D) en una sola expresión DAX (admite listas anidadas)."""
    trozos, buf = [], ""
    for p in _aplanar(partes):
        if isinstance(p, D):
            if buf:
                trozos.append(lit(buf))
                buf = ""
            trozos.append(f"( {p} )")
        elif p:
            buf += p
    if buf:
        trozos.append(lit(buf))
    return "\n& ".join(trozos) if trozos else '""'


NB = "UNICHAR ( 160 )"


def n0(x: str) -> D:
    return D(f'FORMAT ( {x}, "0" )')


def eur(x: str) -> D:
    return D(f'FORMAT ( {x}, "0" ) & {NB} & "€"')


def f1(x: str) -> D:
    return D(f'FORMAT ( {x}, "0.0", "en-US" )')


def num_dax(v) -> str:
    """Número de Python como literal DAX (los decimales, con punto)."""
    return repr(v) if isinstance(v, float) else str(v)


PAPELES_DAX = ["Tienda", "Mayorista", "Distribuidor", "Fábrica"]

# El papel elegido, de 0 (tienda) a 3 (fábrica). 'Papel' es un grupo de cálculo y sus elementos van en el orden de la
# lista de la portada, de la fábrica (Orden 0) a la tienda (Orden 3); sin papel elegido, el distribuidor.
PAPEL_ELEGIDO = "( 3 - SELECTEDVALUE ( 'Papel'[Orden], 1 ) )"


def simulacion_selector() -> str:
    """[Simulación]: la simulación del papel elegido. IF y SWITCH preparan también las ramas que no toman, así que
    esto cuesta como dos cadenas; las tarjetas de las páginas no pasan por aquí (ver el grupo de cálculo Papel)."""
    ramas = ", ".join(f"{p}, [Simulación · {n}]" for p, n in enumerate(PAPELES_DAX[:-1]))
    return f"SWITCH ( {PAPEL_ELEGIDO}, {ramas}, [Simulación · {PAPELES_DAX[-1]}] )"


def simulacion(esc: dict, papel: int) -> str:
    """Cuerpo de la medida [Simulación · <papel>]: la cadena entera con el jugador en ese papel.

    Cinco VAR por semana y eslabón (servido, stock, pendientes, previsión y pedido del bot) y un RETURN con
    «st|pd|sv|pe» de cada semana y eslabón. Lo demás se deduce de eso (serie_jugador y pedidos_cadena): llegadas,
    pedido recibido, coste y lo que viene en camino.

    Rendimiento (medido en Power BI Desktop, diciembre de 2026): el motor de fórmulas es lento con muchas VAR que
    dependen de segmentadores (2,3 s por cálculo). Con el papel fijo (una medida por papel, sin 96 IF) y todo el
    cálculo dentro de un iterador de una fila con los 24 pedidos como columnas, baja a unos 0,4 s."""
    T = esc["semanas"]
    b = esc["bot"]
    assert esc["plazo_camion"] == 2 and len(esc["camiones_iniciales"]) == 2, "la versión en DAX supone camiones de 2 semanas"
    assert not b.get("prevision_con_demanda"), "la versión en DAX es la del reto oficial"
    st0, cam0, p0, pv0 = (num_dax(esc["stock_inicial"]), [num_dax(x) for x in esc["camiones_iniciales"]],
                          num_dax(esc["pedido_inicial"]), num_dax(b["prevision_inicial"]))
    suav, a, be, s_obj = (num_dax(b["suavizado"]), num_dax(b["ajuste_stock"]), num_dax(b["peso_camino"]),
                          num_dax(b["stock_objetivo"]))

    def pe(i, w):
        return p0 if w <= 0 else f"_pe{i}_{w}"

    def st(i, w):
        return st0 if w == 0 else f"_st{i}_{w}"

    def pd(i, w):
        return "0" if w == 0 else f"_pd{i}_{w}"

    def pv(i, w):
        return pv0 if w == 0 else f"_pv{i}_{w}"

    def llega(i, w):              # camión que llega en la semana w
        if w <= 2:
            return cam0[w - 1]
        return f"_sv{i + 1}_{w - 2}" if i < N - 1 else pe(N - 1, w - 3)

    def entra(i, w):              # pedido que recibe en la semana w
        return num_dax(esc["demanda"][w - 1]) if i == 0 else pe(i - 1, w - 1)

    def camion_a(i, w):           # al decidir en la semana w: lo que llega la semana siguiente
        if w == 1:
            return cam0[1]
        return f"_sv{i + 1}_{w - 1}" if i < N - 1 else pe(N - 1, w - 2)

    def camion_b(i, w):           # … y lo que llega dentro de dos semanas
        return f"_sv{i + 1}_{w}" if i < N - 1 else pe(N - 1, w - 1)

    fila = ", ".join(f"\"@j{w}\", COALESCE ( SELECTEDVALUE ( 'Pedido S{w:02d}'[Cajas] ), 0 )" for w in range(1, T + 1))
    L = [f"VAR _t = ROW ( {fila} )", "RETURN CONCATENATEX ( _t,"]
    for w in range(1, T + 1):
        L.append(f"-- semana {w}")
        for i in range(N):
            L.append(f"VAR _sv{i}_{w} = MIN ( {st(i, w - 1)} + {llega(i, w)}, {pd(i, w - 1)} + {entra(i, w)} )")
            L.append(f"VAR _st{i}_{w} = {st(i, w - 1)} + {llega(i, w)} - _sv{i}_{w}")
            L.append(f"VAR _pd{i}_{w} = {pd(i, w - 1)} + {entra(i, w)} - _sv{i}_{w}")
        for i in range(N):
            if i == papel:                       # el jugador: su pedido sale del teclado de esa semana
                L.append(f"VAR _pe{i}_{w} = [@j{w}]")
                continue
            L.append(f"VAR _pv{i}_{w} = {pv(i, w - 1)} + {suav} * ( {entra(i, w)} - {pv(i, w - 1)} )")
            camino = f"{camion_a(i, w)} + {camion_b(i, w)}" + (f" + _pd{i + 1}_{w}" if i < N - 1 else "")
            L.append(f"VAR _pe{i}_{w} = MAX ( 0, INT ( _pv{i}_{w} + {a} * ( {s_obj} - ( _st{i}_{w} - _pd{i}_{w} ) ) "
                     f"+ {a} * {be} * ( 2 * _pv{i}_{w} - ( {camino} ) ) + 0.5 ) )")
    valores = [f"_{q}{i}_{w}" for w in range(1, T + 1) for i in range(N) for q in ORDEN]
    L.append("RETURN")
    L.append(concatenar_equilibrado(valores))
    L.append(")")
    return "\n".join(L)


def concatenar_equilibrado(valores: list[str], sep: str = '"|"') -> str:
    """a & "|" & b & … como árbol equilibrado: una cadena de 1.700 «&» seguidos es demasiado profunda para DAX."""
    if len(valores) <= 12:
        return "( " + f" & {sep} & ".join(valores) + " )"
    mitad = len(valores) // 2
    return "( " + concatenar_equilibrado(valores[:mitad], sep) + f"\n& {sep} & " + concatenar_equilibrado(valores[mitad:], sep) + " )"


def pos(w: str, i: str, q: str) -> str:
    """Posición en el texto de [Simulación] del valor q del eslabón i en la semana w (expresiones DAX)."""
    return f"( ( {w} - 1 ) * {N} + {i} ) * {len(ORDEN)} + {POS[q]}"


def serie_jugador(demanda: list[int], papel: str = "_p", texto: str = "_s", costes=(1, 3)) -> str:
    """Tabla de 24 filas ([Value] = semana) con lo del eslabón del jugador, leída de [Simulación]:
    @st stock, @pd pendientes, @sv servido, @pe pedido, @ll llegada, @en pedido recibido, @ca y @cb lo que llega
    la semana siguiente y la otra, @te lo que le debe su proveedor (la fábrica no espera a nadie) y @co coste."""
    v, p = "[Value]", papel
    dem = "|".join(str(x) for x in demanda)
    lee = lambda w, i, q: f"PATHITEM ( {texto}, {pos(w, i, q)}, 1 )"
    cols = [
        f'"@st", {lee(v, p, "st")}', f'"@pd", {lee(v, p, "pd")}', f'"@sv", {lee(v, p, "sv")}', f'"@pe", {lee(v, p, "pe")}',
        f'"@ll", IF ( {v} <= 2, 10, IF ( {p} < 3, {lee(f"{v} - 2", f"{p} + 1", "sv")}, IF ( {v} >= 4, {lee(f"{v} - 3", "3", "pe")}, 10 ) ) )',
        f'"@en", IF ( {p} = 0, PATHITEM ( "{dem}", {v}, 1 ), IF ( {v} >= 2, {lee(f"{v} - 1", f"{p} - 1", "pe")}, 10 ) )',
        f'"@ca", IF ( {p} < 3, IF ( {v} >= 2, {lee(f"{v} - 1", f"{p} + 1", "sv")}, 10 ), IF ( {v} >= 3, {lee(f"{v} - 2", "3", "pe")}, 10 ) )',
        f'"@cb", IF ( {p} < 3, {lee(v, f"{p} + 1", "sv")}, IF ( {v} >= 2, {lee(f"{v} - 1", "3", "pe")}, 10 ) )',
        f'"@te", IF ( {p} < 3, {lee(v, f"{p} + 1", "pd")}, 0 )',
    ]
    base = f"ADDCOLUMNS ( GENERATESERIES ( 1, 24, 1 ), {', '.join(cols)} )"
    return f'ADDCOLUMNS ( {base}, "@co", [@st] * {costes[0]} + [@pd] * {costes[1]} )'


def pedidos_cadena(texto: str = "_s") -> str:
    """Tabla con los pedidos de los cuatro eslabones: [@w] semana, [@e] eslabón (0 tienda … 3 fábrica), [@v] pedido."""
    return (f"SELECTCOLUMNS ( ADDCOLUMNS ( CROSSJOIN ( SELECTCOLUMNS ( GENERATESERIES ( 1, 24, 1 ), \"@w\", [Value] ), "
            f"SELECTCOLUMNS ( GENERATESERIES ( 0, {N - 1}, 1 ), \"@e\", [Value] ) ), "
            f"\"@v\", PATHITEM ( {texto}, {pos('[@w]', '[@e]', 'pe')}, 1 ) ), "
            f"\"@w\", [@w], \"@e\", [@e], \"@v\", [@v] )")
