"""Medidas DAX del informe de Bullwhip.

- [Simulación]: la cadena entera en DAX (dax.simulacion), leída del resto con PATHITEM.
- Medidas pequeñas: semana de la página, pedido elegido, textos y destinos de los botones.
- Medidas HTML (HTML Content Secure), con el estilo de la web (docs/css/estilo.css): una por tarjeta. Cada tarjeta es
  su propio visual y la caja del visual es la tarjeta: el fondo, el borde y las esquinas los pone el contenedor nativo
  y el HTML solo el contenido (en las de color, también el degradado). Cada página tiene además un visual de fondo
  con los paneles, la marca, la navegación y el título. Encima van los objetos nativos (teclado de pedido, botones,
  selector de papel). Dónde va cada visual y con qué contenedor está en TARJETAS, que lee construir_pbip.py.
- Cada medida HTML lleva solo las VAR que usa (vars_necesarias) y solo el CSS que usa (css_para): las que no
  necesitan la simulación (el fondo, la pregunta, las reglas…) no la calculan.
"""
from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
from dax import (D, NB, PAPEL_ELEGIDO, PAPELES_DAX, eur, f1, html, lit, n0, pedidos_cadena, serie_jugador,  # noqa: E402
                 simulacion, simulacion_selector)
from motor import cargar_escenario, jugar_regla, regla_bot  # noqa: E402

ESC = cargar_escenario()
T = ESC["semanas"]


def referencias_papel() -> dict[int, tuple[int, int]]:
    """Coste de la mejor partida encontrada (motor/mejor_partida.json) y del jugador típico (un bot) en cada papel."""
    with open(os.path.join(AQUI, "..", "motor", "mejor_partida.json"), encoding="utf-8") as f:
        mejor = json.load(f)
    return {p: (mejor[str(p)]["coste"], jugar_regla(ESC, p, regla_bot).coste_total[p]) for p in range(len(PAPELES_DAX))}


REFERENCIAS = referencias_papel()


def segun_indice(valores: list) -> str:
    """El valor del papel elegido (_p, de 0 a 3) entre cuatro constantes."""
    return f"SWITCH ( _p, 0, {valores[0]}, 1, {valores[1]}, 2, {valores[2]}, {valores[3]} )"
REPO_WEB = "santiagomoya1d-dotcom.github.io/powerbi-bullwhip"


@dataclass
class Medida:
    nombre: str
    expr: str
    carpeta: str
    formato: str | None = None
    descripcion: str | None = None
    oculta: bool = False


MEDIDAS: list[Medida] = []


def medida(nombre, expr, carpeta, formato=None, descripcion=None, oculta=False):
    MEDIDAS.append(Medida(nombre, expr.strip(), carpeta, formato, descripcion, oculta))


@dataclass
class Tarjeta:
    """Un visual HTML de una página: su medida, su caja (x, y, ancho, alto) y el contenedor nativo que lleva."""
    pagina: str
    visual: str
    medida: str
    caja: tuple
    estilo: str = "blanca"      # blanca, naranja, gris o indigo (el color del contenedor); fondo = sin caja
    sombra: bool = False


TARJETAS: list[Tarjeta] = []
CARPETA = {"juego": "Juego", "inicio": "Inicio", "reglas": "Reglas", "resultado": "Resultado", "analisis": "Análisis"}


# ------------------------------------------------------------------ iconos (los de la web)
ICONOS = {
    "caja": '<path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z"/><path d="M3 7.5 12 12l9-4.5M12 12v9"/>',
    "alerta": '<path d="M12 3.5 2.5 20h19z"/><path d="M12 10v4.5M12 17.2v.3"/>',
    "euro": '<path d="M17.5 6.6A7 7 0 1 0 17.5 17.4"/><path d="M4 10.3h9.5M4 13.7h9.5"/>',
    "monedas": '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v6c0 1.7 3.1 3 7 3s7-1.3 7-3V6"/><path d="M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6"/>',
    "camion": '<path d="M2 6h11v9H2zM13 9h4l3 3v3h-7z"/><circle cx="6" cy="17.2" r="1.8"/><circle cx="16.5" cy="17.2" r="1.8"/>',
    "recibo": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    "sale": '<path d="M7 17 17 7M9 7h8v8"/>',
    "flecha": '<path d="M7 17 17 7M9 7h8v8"/>',
    "arriba": '<path d="M12 19V5M6 11l6-6 6 6"/>',
    "abajo": '<path d="M12 5v14M6 13l6 6 6-6"/>',
    "reloj": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.3"/>',
    "candado": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "bombilla": '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
    "grafico": '<path d="M4 19h16"/><path d="M6 15l4-4 3 3 5-6"/>',
    "check": '<path d="M5 12.5 10 17l9-10"/>',
    "reiniciar": '<path d="M4 12a8 8 0 1 0 2.4-5.7"/><path d="M4 4v4h4"/>',
    "fabrica": '<path d="M3 20V10l5 3V10l5 3V6h3V4h2v16z"/><path d="M7 17h2M11 17h2"/>',
    "distribuidor": '<path d="M3 20V9l9-5 9 5v11"/><path d="M7 20v-7h10v7M7 15.5h10M7 18h10"/>',
    "mayorista": '<path d="M3 20V10h18v10z"/><path d="M2 10l3-5h14l3 5"/><rect x="7" y="14" width="4" height="4"/><rect x="13" y="14" width="4" height="4"/>',
    "tienda": '<path d="M4 10v10h16V10"/><path d="M3 10l2-6h14l2 6"/><path d="M10 20v-5h4v5"/>',
}


def ico(n: str, tam: int = 16, color: str = "currentColor") -> str:
    return (f"<svg width='{tam}' height='{tam}' viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='1.8' "
            f"stroke-linecap='round' stroke-linejoin='round'>{ICONOS[n].replace(chr(34), chr(39))}</svg>")


PAPELES = ["tienda", "mayorista", "distribuidor", "fabrica"]
NOMBRE = {"tienda": "Tienda", "mayorista": "Mayorista", "distribuidor": "Distribuidor", "fabrica": "Fábrica"}
CLASE = {"tienda": "v", "mayorista": "g", "distribuidor": "i", "fabrica": "o"}
TXT = {
    "eres": {"tienda": "eres la tienda", "mayorista": "eres el mayorista", "distribuidor": "eres el distribuidor", "fabrica": "eres la fábrica"},
    "como": {"tienda": "como tienda", "mayorista": "como mayorista", "distribuidor": "como distribuidor", "fabrica": "como fábrica"},
    "provEl": {"tienda": "el mayorista", "mayorista": "el distribuidor", "distribuidor": "la fábrica", "fabrica": "producción"},
    "provElCap": {"tienda": "El mayorista", "mayorista": "El distribuidor", "distribuidor": "La fábrica", "fabrica": "Producción"},
    "provDe": {"tienda": "del mayorista", "mayorista": "del distribuidor", "distribuidor": "de la fábrica", "fabrica": "de producción"},
    "cliA": {"tienda": "a tus clientes", "mayorista": "a la tienda", "distribuidor": "al mayorista", "fabrica": "al distribuidor"},
    "cliDe": {"tienda": "de tus clientes", "mayorista": "de la tienda", "distribuidor": "del mayorista", "fabrica": "del distribuidor"},
    "tePidio": {"tienda": "te pidieron tus clientes", "mayorista": "te pidió la tienda", "distribuidor": "te pidió el mayorista", "fabrica": "te pidió el distribuidor"},
    "pregunta": {"tienda": "¿Cuántas cajas pides al mayorista?", "mayorista": "¿Cuántas cajas pides al distribuidor?",
                 "distribuidor": "¿Cuántas cajas pides a la fábrica?", "fabrica": "¿Cuántas cajas mandas fabricar?"},
    "desc": {"fabrica": "La más lejos del cliente", "distribuidor": "En medio de todo", "mayorista": "Sirves a la tienda", "tienda": "La única que ve al cliente"},
    "dific": {"fabrica": "Muy difícil", "distribuidor": "Difícil", "mayorista": "Media", "tienda": "Fácil"},
    "dificClase": {"fabrica": "mal", "distribuidor": "pe", "mayorista": "am", "tienda": "ok"},
}


def segun_papel(clave: str, var: str = "_p") -> D:
    t = TXT[clave] if clave in TXT else {p: clave for p in PAPELES}
    return D(f"SWITCH ( {var}, 0, {lit(t['tienda'])}, 1, {lit(t['mayorista'])}, 2, {lit(t['distribuidor'])}, {lit(t['fabrica'])} )")


def segun_papel_html(mapa: dict, var: str = "_p") -> D:
    return D(f"SWITCH ( {var}, 0, {lit(mapa['tienda'])}, 1, {lit(mapa['mayorista'])}, 2, {lit(mapa['distribuidor'])}, {lit(mapa['fabrica'])} )")


# ------------------------------------------------------------------ CSS (docs/css/estilo.css, en posiciones fijas)
CSS = """<style>
.lz{position:relative;width:1280px;height:720px;overflow:hidden;font-family:'Segoe UI Variable Text','Segoe UI',sans-serif;font-size:13px;line-height:1.35;color:#121318;background:linear-gradient(165deg,#C6CCD8 0%,#8E99AE 100%)}
.lz *{box-sizing:border-box}
.lz0{position:relative;box-sizing:border-box;overflow:hidden;font-family:'Segoe UI Variable Text','Segoe UI',sans-serif;font-size:13px;line-height:1.35;color:#121318}
.lz0 *{box-sizing:border-box}
.ab{position:absolute}
.pn{position:absolute;background:rgba(244,245,248,.93);border:1px solid rgba(255,255,255,.9);border-radius:22px;box-shadow:0 20px 50px -30px rgba(20,24,40,.45)}
.cr{border-radius:15px;color:#fff}
.nb{background:linear-gradient(140deg,#FF8B4E 0%,#FF5A1F 100%)}
.ds{font-family:'Segoe UI Variable Display','Segoe UI',sans-serif}
.mk{position:absolute;font-family:'Segoe UI Variable Display','Segoe UI',sans-serif;font-weight:700;font-size:20px;letter-spacing:-.025em}
.nv{position:absolute;display:flex;gap:2px;background:#fff;border:1px solid #ECEDF1;border-radius:12px;padding:4px}
.nv span{display:flex;align-items:center;gap:5px;padding:6px 13px;border-radius:9px;font-size:12.5px;white-space:nowrap}
.nv .on{background:#121318;color:#fff}
.nv .off{color:#A1A5AF}
.ib{position:absolute;width:32px;height:32px;border-radius:9px;background:#fff;border:1px solid #ECEDF1;display:flex;align-items:center;justify-content:center}
.av{position:absolute;width:32px;height:32px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff}
.h3{font-family:'Segoe UI Variable Display','Segoe UI',sans-serif;font-weight:600;font-size:15.5px;letter-spacing:-.005em}
.ch{font-size:11.5px;color:#6B7080}
.tl{position:absolute;width:30px;height:30px;border-radius:9px;display:flex;align-items:center;justify-content:center;color:#fff}
.g{background:#16A34A}.r{background:#EF4444}.o{background:#F97316}.i{background:#4F46E5}.v{background:#8B5CF6}
.kp{position:absolute;top:0;bottom:0;padding:12px 16px 10px}
.k{font-size:12.5px;color:#6B7080}
.vv{font-family:'Segoe UI Variable Display','Segoe UI',sans-serif;font-weight:600;font-size:27px;letter-spacing:-.02em;line-height:1.05;margin-top:7px}
.mi{border:1px solid #ECEDF1;border-radius:12px;padding:6px 10px;background:#fff;margin-bottom:6px}
.mi .vn{font-family:'Segoe UI Variable Display','Segoe UI',sans-serif;font-weight:600;font-size:16px}
.fl{display:flex;justify-content:space-between;align-items:center}
.es{display:inline-flex;align-items:center;gap:4px;height:22px;padding:0 8px;border-radius:999px;font-size:11.5px;font-weight:600;white-space:nowrap}
.es.ok{background:#E7F6EC;color:#15803D}.es.mal{background:#FDECEC;color:#DC2626}.es.pe{background:#FFF2E8;color:#EA580C;border:1px dashed #EA580C}.es.am{background:#FEF5E1;color:#B45309}.es.ac{background:#EAE9FD;color:#4F46E5}
.pr{background:#F4F5F7;border-radius:12px;padding:9px 10px 7px;margin-top:8px}
.pi{position:relative;height:22px;border-radius:8px;background:repeating-linear-gradient(135deg,#E6E8EC 0 2px,transparent 2px 7px),#fff}
.ll{position:absolute;left:0;top:0;bottom:0;border-radius:8px}
.mp{position:absolute;top:3px;height:16px;padding:0 5px;border-radius:5px;background:#fff;font-size:10px;font-weight:700;display:flex;align-items:center;transform:translateX(-100%);margin-left:-3px;box-shadow:0 0 0 1px rgba(0,0,0,.06);white-space:nowrap}
.sc{display:flex;justify-content:space-between;font-size:9.5px;color:#A1A5AF;margin-top:4px}
.bd{display:flex;justify-content:space-between;background:#F4F5F7;padding:4px 12px;font-size:11px;color:#6B7080}
.mv{display:flex;align-items:center;gap:10px;padding:5px 12px}
.rd{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;flex:none}
.mv .n{font-size:12.5px;font-weight:600}
.mv .t{font-size:10.5px;color:#6B7080}
.mv .dr{margin-left:auto;text-align:right;display:flex;flex-direction:column;align-items:flex-end;gap:2px}
.ct{font-family:'Segoe UI Variable Display','Segoe UI',sans-serif;font-weight:600;font-size:13px}
.pa{display:inline-flex;align-items:center;gap:6px;height:28px;padding:0 10px;border-radius:8px;background:rgba(255,255,255,.2);border:1px solid rgba(255,255,255,.35);font-size:12px}
.tx{font-family:'Segoe UI Variable Display','Segoe UI',sans-serif;font-weight:500;letter-spacing:-.01em}
.sg{display:flex;gap:6px}.sg i{flex:1;height:3px;border-radius:2px;background:rgba(255,255,255,.35)}.sg i.on{background:#fff}
.c1{background:linear-gradient(120deg,#FF8B4E,#FF5A1F)}.c0{background:linear-gradient(120deg,#C9CDD6,#AEB3BF)}.c2{background:linear-gradient(120deg,#6A62F2,#3A31D3)}
.gr{font-family:'Segoe UI Variable Display','Segoe UI',sans-serif;font-weight:600;font-size:34px;letter-spacing:-.03em;line-height:1;margin-top:8px}
.mu{position:absolute;left:50%;bottom:-1px;width:38px;height:9px;margin-left:-19px;border-radius:6px 6px 0 0;background:#4F46E5}
.cb{display:flex;align-items:flex-end;justify-content:space-between}
.cb i{display:block;width:7px;border-radius:2px;background:#4F46E5}
.cb i.f{background:#ECEDF1}
.cb i.a{background:transparent;outline:1.5px dashed #4F46E5;outline-offset:-1.5px}
.cb.ok i{background:#16A34A}
.pl{display:inline-flex;align-items:center;gap:6px;height:30px;padding:0 11px;border-radius:9px;background:#fff;border:1px solid #ECEDF1;font-size:12.5px;white-space:nowrap}
.fila{display:flex;align-items:center;gap:11px;padding:10px 12px;border-top:1px solid #ECEDF1}
.rm{width:18px;height:18px;border-radius:50%;border:1.5px solid #A1A5AF;display:inline-flex;align-items:center;justify-content:center;margin-left:6px}
.rm.on{border-color:#4F46E5;background:#4F46E5}.rm.on i{width:6px;height:6px;border-radius:50%;background:#fff}
.ol{list-style:none;margin:0;padding:0}
.ol li{display:flex;gap:10px;padding:8px 0;border-top:1px solid #ECEDF1;font-size:13.5px;line-height:1.45}
.ol li:first-child{border-top:0;padding-top:0}
.ol b.nn{flex:none;width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:#EAE9FD;color:#4F46E5;font-size:12px}
svg text{font-family:'Segoe UI Variable Text','Segoe UI',sans-serif}
</style>"""

CIRCULOS = ("<svg class='ab' style='left:0;top:0' width='100%' height='100%' viewBox='0 0 300 220' preserveAspectRatio='none'>"
            "<circle cx='40' cy='0' r='70' fill='none' stroke='rgba(255,255,255,.18)'/><circle cx='40' cy='0' r='120' fill='none' stroke='rgba(255,255,255,.12)'/>"
            "<circle cx='270' cy='160' r='90' fill='none' stroke='rgba(255,255,255,.14)'/><circle cx='270' cy='160' r='140' fill='none' stroke='rgba(255,255,255,.08)'/></svg>")


def fondo_paneles(lateral: bool = True) -> str:
    s = "<div class='lz'><div class='pn' style='left:20px;top:20px;width:920px;height:680px'></div>"
    if lateral:
        s += "<div class='pn' style='left:956px;top:20px;width:304px;height:680px'></div>"
    return s


def cabecera(activa: str, avatar: bool = True, nueva: bool = True) -> list:
    """Marca, navegación y acciones (encima van botones nativos transparentes)."""
    def item(clave, texto):
        if clave == activa:
            return f"<span class='on'>{texto}</span>"
        return f"<span>{texto}</span>"
    partes = ["<div class='mk' style='left:38px;top:34px'>Bullwhip</div>",
              "<div class='nv' style='left:318px;top:30px'>", item("partida", "Partida"), item("reglas", "Cómo se juega"),
              item("analisis", "Análisis"), "</div>"]
    if nueva:
        partes.append(f"<div class='ib' style='left:848px;top:32px' title='Nueva partida'>{ico('reiniciar', 15)}</div>")
    if avatar:
        partes += ["<div class='av ", segun_papel_html(CLASE), "' style='left:888px;top:32px'>",
                   segun_papel_html({p: ico(p, 17) for p in PAPELES}), "</div>"]
    return partes


# ------------------------------------------------------------------ una tarjeta = un visual = una medida
def vars_necesarias(variables: list[str], expr: str) -> list[str]:
    """Las VAR de la lista que usa la expresión (y las que usan esas), en su orden: cada tarjeta calcula solo lo suyo."""
    sitio = {}
    for i, t in enumerate(variables):
        m = re.match(r"VAR (_\w+) =", t)
        if m:
            sitio[m.group(1)] = i
    usadas, pendientes = set(), [expr]
    while pendientes:
        for nombre in re.findall(r"(?<![\w@])_[A-Za-z]\w*", pendientes.pop()):
            if nombre in sitio and nombre not in usadas:
                usadas.add(nombre)
                pendientes.append(variables[sitio[nombre]])
    return [variables[i] for i in sorted(sitio[n] for n in usadas)]


def css_para(texto: str) -> str:
    """Las reglas de CSS cuyas clases salen en el texto de la tarjeta (su HTML y sus VAR); las demás sobran."""
    fichas = set(re.findall(r"[A-Za-z][\w-]*", texto))
    reglas = []
    for regla in CSS.removeprefix("<style>").removesuffix("</style>").replace("\n", "").split("}"):
        if regla.strip() and all(c in fichas for c in re.findall(r"\.([A-Za-z][\w-]*)", regla.split("{", 1)[0])):
            reglas.append(regla + "}")
    return "<style>" + "".join(reglas) + "</style>"


def tarjeta(pagina, visual, nombre, caja, variables, contenido, descripcion, estilo="blanca", clases="", raiz="",
            sombra=False):
    """La medida HTML de una tarjeta y su sitio en la página (TARJETAS).

    El contenedor nativo del visual pone el fondo y un borde de 1 px con las esquinas redondeadas, así que el HTML
    ocupa lo de dentro (2 px menos de ancho y de alto). estilo="fondo" es el fondo de la página: sin caja, a 1280 × 720,
    y el contenido trae su propio <div class='lz'>."""
    _, _, ancho, alto = caja
    if estilo == "fondo":
        cuerpo = [contenido]
    else:
        cuerpo = ["<div class='lz0", (" ", clases) if clases else "", f"' style='width:{ancho - 2}px;height:{alto - 2}px;{raiz}'>",
                  contenido, "</div>"]
    sin_css = html(*cuerpo)
    usadas = vars_necesarias(variables, sin_css)
    ret = html(css_para(sin_css + "\n".join(usadas)), *cuerpo)
    medida(nombre, ("\n".join(usadas) + "\nRETURN\n" + ret) if usadas else ret, f"1 · HTML\\{CARPETA[pagina]}",
           descripcion=descripcion)
    TARJETAS.append(Tarjeta(pagina, visual, nombre, caja, estilo, sombra))


def kpi(etiqueta, valor, sub, clase, icono, cortar=True):
    """Contenido de una tarjeta de indicador: etiqueta, cifra, una línea debajo y el icono arriba a la derecha."""
    corte = " style='white-space:nowrap;overflow:hidden;text-overflow:ellipsis'" if cortar else ""
    return [f"<div class='kp' style='left:0;right:0'><div class='k'>{etiqueta}</div><div class='vv'>", valor,
            f"</div><div class='ch'{corte}>", sub,
            f"</div><div class='tl {clase}' style='right:14px;top:12px'>{ico(icono)}</div></div>"]


def pedidos_del_jugador() -> str:
    """Tabla de 24 filas ([Value] = semana, [@pe] = pedido) con lo elegido en los teclados, sin la simulación."""
    ramas = ", ".join(f"{w}, COALESCE ( SELECTEDVALUE ( 'Pedido S{w:02d}'[Cajas] ), 0 )" for w in range(1, T + 1))
    return f"ADDCOLUMNS ( GENERATESERIES ( 1, {T}, 1 ), \"@pe\", SWITCH ( [Value], {ramas} ) )"


# ------------------------------------------------------------------ medidas del motor
def medidas_motor():
    for p, nombre in enumerate(PAPELES_DAX):
        medida(f"Simulación · {nombre}", simulacion(ESC, p), "0 · Motor",
               descripcion=f"La cadena entera con el jugador como {nombre.lower()} (traducción de motor.py): "
                           "stock, pendientes, servido y pedido de cada semana y eslabón, en un texto «v|v|…».",
               oculta=True)
    medida("Simulación", simulacion_selector(), "0 · Motor",
           descripcion="La simulación del papel elegido; las páginas la leen con PATHITEM.", oculta=True)
    medida("Semana actual", "SELECTEDVALUE ( 'Página'[Semana], 1 )", "0 · Motor", "0",
           "La semana de la página (cada página de la partida filtra su semana).")
    ramas = ", ".join(f"{w}, SELECTEDVALUE ( 'Pedido S{w:02d}'[Cajas] )" for w in range(1, T + 1))
    medida("Pedido de la semana", f"SWITCH ( [Semana actual], {ramas} )", "0 · Motor", "0",
           "Lo que ha elegido el jugador en el teclado de la semana de la página (en blanco si aún no ha elegido).")
    vacias = " && ".join(f"ISBLANK ( SELECTEDVALUE ( 'Pedido S{w:02d}'[Cajas] ) )" for w in range(1, T + 1))
    primera = ", ".join(f"ISBLANK ( SELECTEDVALUE ( 'Pedido S{w:02d}'[Cajas] ) ), {w}" for w in range(1, T + 1))
    medida("Semana en juego", f"IF ( {vacias}, 0, SWITCH ( TRUE (), {primera}, {T + 1} ) )", "0 · Motor", "0",
           "La primera semana sin pedido (0 si la partida no ha empezado; 25 si ya ha terminado).")


def medidas_botones():
    medida("Destino pedir", f"""
VAR _k = [Semana actual]
VAR _o = [Pedido de la semana]
RETURN IF ( ISBLANK ( _o ), BLANK (), IF ( _k = {T}, "resultado", "semana" & FORMAT ( _k + 1, "00" ) ) )""",
           "2 · Botones", descripcion="Página a la que lleva «Pedir»: la semana siguiente o el resultado; en blanco (botón apagado) si no ha elegido.")
    medida("Texto pedir", f"""
VAR _o = [Pedido de la semana]
VAR _f = {PAPEL_ELEGIDO} = 3
RETURN IF ( ISBLANK ( _o ), "Elige tu pedido", IF ( _f, "Fabricar ", "Pedir " ) & _o & IF ( _o = 1, " caja", " cajas" ) )""",
           "2 · Botones", descripcion="Rótulo del botón «Pedir» de cada semana.")
    medida("Texto jugar", '"Jugar " & ' + segun_papel("como", PAPEL_ELEGIDO), "2 · Botones",
           descripcion="Rótulo del botón de empezar.")
    medida("Destino volver", f"""
VAR _w = [Semana en juego]
RETURN SWITCH ( TRUE (), _w = 0, "inicio", _w > {T}, "resultado", "semana" & FORMAT ( _w, "00" ) )""",
           "2 · Botones", descripcion="Vuelve a la semana en juego (o al inicio o al resultado).")


# ------------------------------------------------------------------ la página de cada semana
def html_juego():
    v = [
        "VAR _s = [Simulación]",
        f"VAR _p = {PAPEL_ELEGIDO}",
        "VAR _k = [Semana actual]",
        "VAR _pend = [Pedido de la semana]",
        f"VAR _mios = {pedidos_del_jugador()}",
        f"VAR _serie = {serie_jugador(ESC['demanda'], costes=(ESC['coste_stock'], ESC['coste_pendiente']))}",
        "VAR _fk = FILTER ( _serie, [Value] = _k )",
        "VAR _fa = FILTER ( _serie, [Value] = _k - 1 )",
        "VAR _fb = FILTER ( _serie, [Value] = _k - 2 )",
        "VAR _st = MAXX ( _fk, [@st] )", "VAR _pd = MAXX ( _fk, [@pd] )", "VAR _co = MAXX ( _fk, [@co] )",
        "VAR _ll = MAXX ( _fk, [@ll] )", "VAR _en = MAXX ( _fk, [@en] )", "VAR _sv = MAXX ( _fk, [@sv] )",
        "VAR _ca = MAXX ( _fk, [@ca] )", "VAR _cb = MAXX ( _fk, [@cb] )", "VAR _te = MAXX ( _fk, [@te] )",
        "VAR _llA = MAXX ( _fa, [@ll] )", "VAR _enA = MAXX ( _fa, [@en] )", "VAR _svA = MAXX ( _fa, [@sv] )",
        "VAR _pdA = MAXX ( _fa, [@pd] )", "VAR _pdB = COALESCE ( MAXX ( _fb, [@pd] ), 0 )",
        "VAR _hasta = FILTER ( _serie, [Value] <= _k )",
        "VAR _coAc = SUMX ( _hasta, [@co] )", "VAR _svAc = SUMX ( _hasta, [@sv] )", "VAR _enAc = SUMX ( _hasta, [@en] )",
        "VAR _media = ROUND ( AVERAGEX ( FILTER ( _serie, [Value] > _k - 4 && [Value] <= _k ), [@en] ), 0 )",
        "VAR _med1 = MAX ( 1, _media )",
        "VAR _total = _ca + _cb + _te",
        "VAR _debia = _sv + _pd",
        "VAR _pct = IF ( _enAc > 0, ROUND ( _svAc / _enAc * 100, 0 ), 100 )",
        f"VAR _pp = ROUND ( _k / {T} * 100, 0 )",
    ]
    # --- código de barras de tus pedidos (lo elegido en los teclados: no necesita la simulación)
    v += [
        "VAR _maxPe = MAX ( 24, MAXX ( FILTER ( _mios, [Value] < _k ), [@pe] ) )",
        "VAR _codigo = CONCATENATEX ( _mios, IF ( [Value] < _k, \"<i style='height:\" & FORMAT ( MAX ( 3, [@pe] / _maxPe * 32 ), \"0\", \"en-US\" ) & \"px' title='S\" & [Value] & \": \" & [@pe] & \"'></i>\", "
        "IF ( [Value] = _k, \"<i class='a' style='height:32px'></i>\", \"<i class='f' style='height:4px'></i>\" ) ), \"\", [Value], ASC )",
    ]
    # --- saldo de cajas
    v += [
        "VAR _neto = SELECTCOLUMNS ( _hasta, \"@w\", [Value], \"@v\", [@st] - [@pd] )",
        "VAR _mn = MIN ( 0, MINX ( _neto, [@v] ) )",
        "VAR _mx = MAX ( 1, MAXX ( _neto, [@v] ) )",
        "VAR _br = MAX ( 4, _mx - _mn ) / 4",
        "VAR _pot = POWER ( 10, INT ( LOG10 ( _br ) ) )",
        "VAR _paso = SWITCH ( TRUE (), _pot >= _br, _pot, 2 * _pot >= _br, 2 * _pot, 2.5 * _pot >= _br, 2.5 * _pot, 5 * _pot >= _br, 5 * _pot, 10 * _pot )",
        "VAR _vmin = INT ( _mn / _paso ) * _paso",
        "VAR _vmax = - INT ( - ( _mx * 1.15 / _paso ) ) * _paso",
        "VAR _x0 = 30", "VAR _x1 = 336", "VAR _y0 = 26", "VAR _y1 = 140",
        "VAR _yCero = _y0 + _vmax / ( _vmax - _vmin ) * ( _y1 - _y0 )",
        "VAR _xK = IF ( _k = 1, ( _x0 + _x1 ) / 2, _x1 )",
        "VAR _netoK = _st - _pd",
        "VAR _yK = _y0 + ( _vmax - _netoK ) / ( _vmax - _vmin ) * ( _y1 - _y0 )",
        "VAR _pts = CONCATENATEX ( _neto, FORMAT ( IF ( _k = 1, ( _x0 + _x1 ) / 2, _x0 + ( [@w] - 1 ) * ( _x1 - _x0 ) / ( _k - 1 ) ), \"0.0\", \"en-US\" ) & \",\" & "
        "FORMAT ( _y0 + ( _vmax - [@v] ) / ( _vmax - _vmin ) * ( _y1 - _y0 ), \"0.0\", \"en-US\" ), \" \", [@w], ASC )",
        "VAR _rejilla = CONCATENATEX ( GENERATESERIES ( _vmin, _vmax, _paso ), VAR _yy = _y0 + ( _vmax - [Value] ) / ( _vmax - _vmin ) * ( _y1 - _y0 ) RETURN "
        "\"<line x1='30' x2='336' y1='\" & FORMAT ( _yy, \"0.0\", \"en-US\" ) & \"' y2='\" & FORMAT ( _yy, \"0.0\", \"en-US\" ) & \"' stroke='\" & IF ( [Value] = 0, \"#A1A5AF' stroke-dasharray='3 3\", \"#ECEDF1\" ) & \"'/>\" & "
        "\"<text x='24' y='\" & FORMAT ( _yy + 3.5, \"0.0\", \"en-US\" ) & \"' text-anchor='end' font-size='9.5' fill='#A1A5AF'>\" & FORMAT ( [Value], \"0\" ) & \"</text>\", \"\", [Value], ASC )",
        "VAR _cada = IF ( _k > 16, 3, IF ( _k > 10, 2, 1 ) )",
        "VAR _ejeX = CONCATENATEX ( FILTER ( _neto, [@w] = _k || MOD ( _k - [@w], _cada ) = 0 ), \"<text x='\" & FORMAT ( IF ( _k = 1, ( _x0 + _x1 ) / 2, _x0 + ( [@w] - 1 ) * ( _x1 - _x0 ) / ( _k - 1 ) ), \"0.0\", \"en-US\" ) & \"' y='155' text-anchor='middle' font-size='9.5' \" & IF ( [@w] = _k, \"font-weight='700' fill='#121318'\", \"fill='#A1A5AF'\" ) & \">S\" & [@w] & \"</text>\", \"\", [@w], ASC )",
        "VAR _offCero = FORMAT ( MAX ( 0, MIN ( 1, ( _yCero - _y0 ) / ( _y1 - _y0 ) ) ), \"0.000\", \"en-US\" )",
        "VAR _etq = _netoK & \" cajas\"",
        "VAR _anchoP = MAX ( 34, LEN ( _etq ) * 6.2 + 12 )",
        "VAR _px = MIN ( MAX ( _xK - _anchoP / 2, _x0 ), _x1 - _anchoP + 8 )",
        "VAR _py = MAX ( 2, _yK - 30 )",
        "VAR _colK = IF ( _netoK < 0, \"#EF4444\", \"#4F46E5\" )",
        "VAR _saldo = \"<svg width='350' height='160' viewBox='0 0 350 160'><defs>\" & "
        "\"<linearGradient id='gS' gradientUnits='userSpaceOnUse' x1='0' y1='26' x2='0' y2='140'><stop offset='0' stop-color='#4F46E5' stop-opacity='.42'/><stop offset='\" & _offCero & \"' stop-color='#4F46E5' stop-opacity='.04'/>"
        "<stop offset='\" & _offCero & \"' stop-color='#EF4444' stop-opacity='.05'/><stop offset='1' stop-color='#EF4444' stop-opacity='.38'/></linearGradient>\" & "
        "\"<linearGradient id='gC' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#4F46E5' stop-opacity='.24'/><stop offset='1' stop-color='#4F46E5' stop-opacity='.04'/></linearGradient></defs>\" & "
        "_rejilla & \"<rect x='\" & FORMAT ( _xK - 11, \"0.0\", \"en-US\" ) & \"' y='8' width='22' height='132' rx='11' fill='url(#gC)'/>\" & "
        "IF ( _k > 1, \"<polygon points='\" & _pts & \" \" & FORMAT ( _xK, \"0.0\", \"en-US\" ) & \",\" & FORMAT ( _yCero, \"0.0\", \"en-US\" ) & \" \" & FORMAT ( _x0, \"0.0\", \"en-US\" ) & \",\" & FORMAT ( _yCero, \"0.0\", \"en-US\" ) & \"' fill='url(#gS)'/>\" & "
        "\"<polyline points='\" & _pts & \"' fill='none' stroke='#4F46E5' stroke-width='2.2' stroke-linejoin='round'/>\" ) & "
        "\"<circle cx='\" & FORMAT ( _xK, \"0.0\", \"en-US\" ) & \"' cy='\" & FORMAT ( _yK, \"0.0\", \"en-US\" ) & \"' r='4.2' fill='#fff' stroke='\" & _colK & \"' stroke-width='2.2'/>\" & "
        "\"<rect x='\" & FORMAT ( _px, \"0.0\", \"en-US\" ) & \"' y='\" & FORMAT ( _py, \"0.0\", \"en-US\" ) & \"' width='\" & FORMAT ( _anchoP, \"0.0\", \"en-US\" ) & \"' height='20' rx='7' fill='\" & _colK & \"'/>\" & "
        "\"<text x='\" & FORMAT ( _px + _anchoP / 2, \"0.0\", \"en-US\" ) & \"' y='\" & FORMAT ( _py + 13.8, \"0.0\", \"en-US\" ) & \"' text-anchor='middle' font-size='10.5' font-weight='700' fill='#fff'>\" & _etq & \"</text>\" & _ejeX & \"</svg>\"",
    ]
    # --- ¿amplificas?
    v += [
        "VAR _amp = ADDCOLUMNS ( FILTER ( _serie, [Value] >= MAX ( 1, _k - 3 ) && [Value] <= _k ), \"@o\", IF ( [Value] = _k, _pend, [@pe] ), \"@q\", [@en] )",
        "VAR _na = COUNTROWS ( _amp )",
        "VAR _vmA = MAX ( 12, MAXX ( _amp, MAX ( COALESCE ( [@o], 0 ), [@q] ) ) ) * 1.12",
        "VAR _aB = MIN ( 52, ( 252 - 12 * ( _na - 1 ) - 4 ) / _na )",
        "VAR _xA = ( 252 - ( _na * _aB + ( _na - 1 ) * 12 ) ) / 2",
        "VAR _barras = CONCATENATEX ( _amp, VAR _i = [Value] - MAX ( 1, _k - 3 ) VAR _x = _xA + _i * ( _aB + 12 ) VAR _act = [Value] = _k "
        "VAR _sin = ISBLANK ( [@o] ) VAR _h = MAX ( 18, COALESCE ( [@o], 0 ) / _vmA * 118 ) VAR _y = 148 - _h VAR _yp = 148 - [@q] / _vmA * 118 "
        "VAR _pc = IF ( [@q] > 0 && NOT _sin, ROUND ( ( [@o] / [@q] - 1 ) * 100, 0 ) ) "
        "VAR _txtPc = IF ( ISBLANK ( _pc ), \"—\", IF ( _pc > 0, \"+\", \"\" ) & _pc & \" %\" ) "
        "VAR _col = IF ( _act && NOT _sin, \"#fff\", \"#121318\" ) "
        "RETURN \"<rect x='\" & FORMAT ( _x, \"0.0\", \"en-US\" ) & \"' y='\" & FORMAT ( _y, \"0.0\", \"en-US\" ) & \"' width='\" & FORMAT ( _aB, \"0.0\", \"en-US\" ) & \"' height='\" & FORMAT ( _h, \"0.0\", \"en-US\" ) & \"' rx='10' \" & "
        "IF ( _act, IF ( _sin, \"fill='#fff' stroke='#4F46E5' stroke-dasharray='4 3'\", \"fill='url(#gA)'\" ), \"fill='#EAE9FD'\" ) & \"/>\" & "
        "\"<line x1='\" & FORMAT ( _x + 5, \"0.0\", \"en-US\" ) & \"' x2='\" & FORMAT ( _x + _aB - 5, \"0.0\", \"en-US\" ) & \"' y1='\" & FORMAT ( _yp, \"0.0\", \"en-US\" ) & \"' y2='\" & FORMAT ( _yp, \"0.0\", \"en-US\" ) & \"' stroke='\" & IF ( _act && NOT _sin, \"#fff\", \"#121318\" ) & \"' stroke-width='1.5' stroke-dasharray='3 2' opacity='\" & IF ( _act, \".9\", \".45\" ) & \"'/>\" & "
        "IF ( _h >= 36 && NOT _sin, \"<text x='\" & FORMAT ( _x + _aB / 2, \"0.0\", \"en-US\" ) & \"' y='\" & FORMAT ( _y + 16, \"0.0\", \"en-US\" ) & \"' text-anchor='middle' font-size='10' font-weight='700' fill='\" & _col & \"' stroke='\" & IF ( _act, \"#3A31D3\", \"#EAE9FD\" ) & \"' stroke-width='3' paint-order='stroke'>\" & _txtPc & \"</text>\" ) & "
        "\"<text x='\" & FORMAT ( _x + _aB / 2, \"0.0\", \"en-US\" ) & \"' y='141' text-anchor='middle' font-size='11' font-weight='600' fill='\" & IF ( _sin, \"#4F46E5\", _col ) & \"'>\" & IF ( _sin, \"?\", [@o] ) & \"</text>\" & "
        "\"<text x='\" & FORMAT ( _x + _aB / 2, \"0.0\", \"en-US\" ) & \"' y='162' text-anchor='middle' font-size='9.5' \" & IF ( _act, \"font-weight='700' fill='#121318'\", \"fill='#A1A5AF'\" ) & \">S\" & [Value] & \"</text>\", \"\", [Value], ASC )",
        "VAR _xs = _xA + ( _na - 1 ) * ( _aB + 12 ) + _aB / 2",
        "VAR _tp = \"Te piden \" & _en",
        "VAR _aP = LEN ( _tp ) * 6 + 16",
        "VAR _pxA = MIN ( MAX ( _xs - _aP / 2, 0 ), 252 - _aP )",
        "VAR _ypA = 148 - _en / _vmA * 118",
        "VAR _amplif = \"<svg width='252' height='168' viewBox='0 0 252 168'><defs><linearGradient id='gA' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#6A62F2'/><stop offset='1' stop-color='#3A31D3'/></linearGradient></defs>\" & _barras & "
        "\"<rect x='\" & FORMAT ( _pxA, \"0.0\", \"en-US\" ) & \"' y='2' width='\" & FORMAT ( _aP, \"0.0\", \"en-US\" ) & \"' height='20' rx='7' fill='#121318'/>\" & "
        "\"<text x='\" & FORMAT ( _pxA + _aP / 2, \"0.0\", \"en-US\" ) & \"' y='15.5' text-anchor='middle' font-size='10.5' font-weight='700' fill='#fff'>\" & _tp & \"</text>\" & "
        "\"<line x1='\" & FORMAT ( _xs, \"0.0\", \"en-US\" ) & \"' x2='\" & FORMAT ( _xs, \"0.0\", \"en-US\" ) & \"' y1='22' y2='\" & FORMAT ( MAX ( 24, _ypA - 2 ), \"0.0\", \"en-US\" ) & \"' stroke='#121318' stroke-dasharray='2 2' opacity='.6'/></svg>\"",
    ]
    # --- textos según el papel
    for clave in ("eres", "provEl", "provElCap", "provDe", "cliA", "cliDe", "tePidio", "pregunta"):
        v.append(f"VAR _t{clave} = {segun_papel(clave)}")
    # --- aviso
    v += [
        "VAR _aviso = SWITCH ( TRUE (), "
        f"_k >= {T - 2}, {lit('Lo que pidas a partir de ahora ya no llegará antes del final.')}, "
        f"_pd > 0, \"Debes \" & _pd & \" cajas \" & _tcliA & \": cada una cuesta <b>3 € a la semana</b>.\", "
        "_te > 0, _tprovElCap & \" se ha quedado corto: <b>aún te debe \" & _te & \" cajas</b>.\", "
        "_k > 2 && _st > 2.5 * _med1, \"Tienes stock para \" & INT ( _st / _med1 ) & \" semanas: <b>cada caja parada cuesta 1 € a la semana</b>.\", "
        f"_k = 1, {lit('Todo está en calma. <b>Cada caja en tu almacén cuesta 1 € a la semana.</b>')}, "
        "\"Lo que pidas hoy llega en la <b>semana \" & ( _k + 3 ) & \"</b>\" & IF ( _p = 3, \".\", \", si \" & _tprovEl & \" tiene.\" ) )",
        f"VAR _avisoIco = IF ( _k >= {T - 2} || _pd > 0 || _te > 0, {lit(ico('alerta', 13))}, {lit(ico('bombilla', 13))} )",
    ]

    def mini(valor, delta, etiqueta):
        return ["<div class='mi'><div class='fl'><span class='vn'>", valor, "</span>", delta, "</span></div><div class='ch'>", etiqueta, "</div></div>"]

    def delta(ahora, antes, clase):
        return D(f"IF ( ISBLANK ( {antes} ), \"<span>\", IF ( {ahora} = {antes}, \"<span class='es ac'>=\", "
                 f"\"<span class='es {clase}'>\" & IF ( {ahora} > {antes}, {lit(ico('arriba', 11))} & \"+\", {lit(ico('abajo', 11))} ) & ( {ahora} - {antes} ) ) )")

    def progreso(titulo, num, den, unidad, pct, fondo):
        return [f"<div class='pr'><div class='fl' style='font-size:12.5px;margin-bottom:7px'><span>{titulo}</span><span><b class='ds'>", num,
                "</b> <span class='ch'>/ ", den, f" {unidad}</span></span></div><div class='pi'><span class='ll' style='width:", pct,
                f"%;background:{fondo}'></span><span class='mp' style='left:", pct, "%;", D(f"IF ( {pct} < 14, \"transform:none;margin-left:3px\", \"\" )"),
                "'>", pct, " %</span></div><div class='sc'><span>0</span><span>20</span><span>40</span><span>60</span><span>80</span><span>100</span></div></div>"]

    def bloque_semana(w, ll, en, sv, pd, pd_antes):
        return [
            "<div class='bd'><span>Semana ", D(w), "</span><span>3 movimientos</span></div>",
            f"<div class='mv'><span class='rd' style='background:#E7F6EC;color:#15803D'>{ico('camion')}</span><span><div class='n'>Llegada ", D("_tprovDe"),
            "</div><div class='t'>", D(f"IF ( {w} - 3 >= 1, \"lo pediste en la semana \" & ( {w} - 3 ), \"camión de antes de empezar\" )"),
            "</div></span><span class='dr'><span class='ct' style='color:#15803D'>+", D(ll), "</span></span></div>",
            f"<div class='mv'><span class='rd' style='background:#FEF5E1;color:#B45309'>{ico('recibo')}</span><span><div class='n'>Pedido ", D("_tcliDe"),
            "</div><div class='t'>", D(f"IF ( {pd_antes} > 0, {en} & \" nuevas + \" & {pd_antes} & \" pendientes\", {en} & \" nuevas\" )"),
            "</div></span><span class='dr'><span class='ct'>", D(f"{en} + {pd_antes}"), "</span></span></div>",
            f"<div class='mv'><span class='rd' style='background:#EAE9FD;color:#4F46E5'>{ico('sale')}</span><span><div class='n'>Envío ", D("_tcliA"),
            "</div><div class='t'>", D(f"IF ( {pd} > 0, \"no había más stock\", \"servido entero\" )"),
            "</div></span><span class='dr'><span class='ct'>−", D(sv), "</span>",
            D(f"IF ( {pd} > 0, \"<span class='es pe'>Faltan \" & {pd} & \"</span>\", {lit(chr(60) + 'span class=' + chr(39) + 'es ok' + chr(39) + '>' + ico('check', 11) + 'Completo</span>')} )"),
            "</span></div>"]

    J = "juego"
    flecha = f"<span style='color:#6B7080'>{ico('flecha', 15)}</span>"
    # fondo: paneles, cabecera, título, tus pedidos, el rótulo del panel lateral y el plazo
    tarjeta(J, "fondo", "HTML · Juego · Fondo", (0, 0, 1280, 720), v, [
        fondo_paneles(), cabecera("partida"),
        "<div class='ab ds' style='left:38px;top:80px;font-size:23px;letter-spacing:-.015em'>Semana ", n0("_k"), f" de {T} ",
        "<span style='font-size:15px;color:#6B7080'>· ", D("_teres"), "</span></div>",
        "<div class='ab ch' style='left:606px;top:94px'>tus pedidos</div>",
        "<div class='ab cb' style='left:676px;top:78px;width:246px;height:32px'>", D("_codigo"), "</div>",
        f"<div class='ab h3' style='left:972px;top:34px;font-size:17px'>En camino hacia ti</div><div class='ab' style='left:1228px;top:36px;color:#6B7080'>{ico('flecha', 15)}</div>",
        f"<div class='ab ch' style='left:972px;top:330px;width:272px;display:flex;gap:6px'>{ico('info', 14)}<span>",
        D(f"IF ( _k + 3 > {T}, \"Lo que pidas ya no llegará antes del final de la partida.\", \"Lo que pidas hoy llega en la semana \" & ( _k + 3 ) & IF ( _p = 3, \".\", \", si \" & _tprovEl & \" tiene.\" ) )"),
        "</span></div></div>",
    ], "Fondo de la página de cada semana: paneles, marca, navegación, título, tus pedidos y el plazo de entrega. "
       "No usa la simulación.", estilo="fondo")
    # indicadores: cuatro tarjetas
    indicadores = [
        ("kpiStock", "En stock", kpi("En stock", n0("_st"), "cajas en tu almacén", "g", "caja")),
        ("kpiDebes", "Debes", kpi("Debes", n0("_pd"), D("\"cajas \" & _tcliA"), "r", "alerta")),
        ("kpiCosteSemana", "Coste de la semana", kpi("Coste de la semana", eur("_co"),
                                                     D("IF ( _pd > 0, _pd & \" × 3 € + \" & _st & \" × 1 €\", _st & \" cajas × 1 €\" )"), "o", "euro")),
        ("kpiCosteAcumulado", "Coste acumulado", kpi("Coste acumulado", eur("_coAc"),
                                                     D("IF ( _k = 1, \"en 1 semana\", \"en \" & _k & \" semanas\" )"), "i", "monedas")),
    ]
    for i, (visual, nombre, piezas) in enumerate(indicadores):
        tarjeta(J, visual, f"HTML · Juego · {nombre}", (38 + i * 224, 122, 212, 88), v, piezas,
                f"Indicador «{nombre}» de la página de cada semana.")
    tarjeta(J, "saldo", "HTML · Juego · Saldo", (38, 222, 380, 216), v, [
        "<div class='fl'><span class='h3'>Saldo de cajas</span><span class='pl' style='height:26px'>stock menos lo que debes</span></div>"
        "<div style='margin-top:6px'>", D("_saldo"), "</div>",
    ], "Tarjeta «Saldo de cajas»: tu stock menos lo que debes, semana a semana.", raiz="padding:12px 13px")
    tarjeta(J, "estaSemana", "HTML · Juego · Esta semana", (430, 222, 236, 216), v, [
        "<div class='fl'><span class='h3'>Esta semana</span><span class='ch'>", D("IF ( _k > 1, \"frente a la \" & ( _k - 1 ), \"\" )"),
        "</span></div><div style='margin-top:9px'>",
        mini(n0("_ll"), delta("_ll", "_llA", "ok"), D("\"llegaron \" & _tprovDe")),
        mini(n0("_en"), delta("_en", "_enA", "am"), D("_ttePidio")),
        mini(n0("_sv"), D("IF ( _pd > 0, \"<span class='es mal'>faltan \" & _pd, \"<span class='es ok'>completo\" )"), D("\"enviaste, de \" & _debia")),
        "</div>",
    ], "Tarjeta «Esta semana»: lo que llegó, lo que te pidieron y lo que enviaste.", raiz="padding:12px")
    tarjeta(J, "servicio", "HTML · Juego · Tu servicio", (678, 222, 244, 216), v, [
        f"<div class='fl'><span class='h3'>Tu servicio</span>{flecha}</div>",
        progreso("Servido de lo pedido", n0("_svAc"), n0("_enAc"), "cajas", D("_pct"), "linear-gradient(90deg,#8BD17C,#16A34A)"),
        progreso("Partida", n0("_k"), str(T), "semanas", D("_pp"), "linear-gradient(90deg,#CFCBFA,#4F46E5)"),
    ], "Tarjeta «Tu servicio»: lo servido de lo pedido y lo que llevas de partida.", raiz="padding:12px")
    tarjeta(J, "movimientos", "HTML · Juego · Movimientos", (38, 450, 300, 232), v, [
        f"<div class='fl' style='padding:12px 14px 8px'><span class='h3'>Movimientos</span>{flecha}</div>",
        bloque_semana("_k", "_ll", "_en", "_sv", "_pd", "COALESCE ( _pdA, 0 )"),
        D(f"IF ( _k > 1, {html(*bloque_semana('( _k - 1 )', '_llA', '_enA', '_svA', '_pdA', '_pdB'))} )"),
    ], "Tarjeta «Movimientos»: llegadas, pedidos y envíos de esta semana y de la anterior.", raiz="border-radius:15px")
    tarjeta(J, "amplificas", "HTML · Juego · Amplificas", (350, 450, 280, 232), v, [
        f"<div class='fl'><span class='h3'>¿Amplificas?</span>{flecha}</div>"
        "<div class='ch' style='margin-top:2px'>tus pedidos frente a lo que te piden</div><div style='margin-top:2px'>", D("_amplif"), "</div>",
    ], "Tarjeta «¿Amplificas?»: tus últimos pedidos frente a lo que te pidieron.", raiz="padding:12px 13px")
    tarjeta(J, "aviso", "HTML · Juego · Aviso", (642, 450, 280, 232), v, [
        CIRCULOS, "<span class='pa' style='position:relative'>", D("_avisoIco"), "Aviso</span>",
        "<div class='tx ab' style='left:18px;right:18px;bottom:40px;font-size:18px;line-height:1.3'>", D("_aviso"), "</div>",
        "<div class='sg ab' style='left:18px;right:18px;bottom:18px'><i class='on'></i><i></i><i></i></div>",
    ], "Tarjeta «Aviso» (naranja): lo más importante de la semana.", estilo="naranja", clases="cr nb", raiz="padding:16px 18px")
    # en camino: dos tiras que asoman detrás de la tarjeta del total
    tarjeta(J, "teDebe", "HTML · Juego · Te debe", (972, 66, 272, 48), v, [
        "<div class='fl' style='font-size:12.5px;font-weight:600'><span>", D("IF ( _p = 3, \"Producción no falla\", \"Te debe \" & _tprovEl )"),
        "</span><b class='ds' style='font-size:15px'>", D("IF ( _p = 3, \"✓\", _te )"), "</b></div>",
    ], "Tira «Te debe» de lo que viene en camino: lo que tu proveedor aún no te ha servido (naranja si te debe algo).",
        estilo="gris", clases=["cr ", D("IF ( _p = 3 || _te = 0, \"c0\", \"c1\" )")], raiz="padding:8px 14px")
    tarjeta(J, "lleganEn2", "HTML · Juego · Llegan en 2 semanas", (972, 98, 272, 48), v, [
        "<div class='fl' style='font-size:12.5px;font-weight:600'><span>Llegan en 2 semanas</span><b class='ds' style='font-size:15px'>", n0("_cb"), "</b></div>",
    ], "Tira «Llegan en 2 semanas» de lo que viene en camino.", estilo="indigo", clases="cr c2", raiz="padding:8px 14px")
    tarjeta(J, "enCamino", "HTML · Juego · En camino", (972, 130, 272, 132), v, [
        "<div class='ch'>Lo que viene en total</div><div class='gr'>", n0("_total"),
        "<small style='font-size:14px;font-weight:500;letter-spacing:0;color:#6B7080;margin-left:4px'>cajas</small></div>",
        "<div style='font-size:12.5px;margin-top:10px'><b>", n0("_ca"), "</b> llegan la semana que viene</div><span class='mu'></span>",
    ], "Tarjeta «Lo que viene en total», delante de las dos tiras de lo que viene en camino.", sombra=True, raiz="padding:13px 16px")
    for visual, nombre, titulo, clase, icono, valor, x in (
            ("tePidieron", "Te pidieron", "Te pidieron", "o", "recibo", "_en", 972),
            ("media4", "Media 4 semanas", "Media 4 sem.", "i", "grafico", "_media", 1112)):
        tarjeta(J, visual, f"HTML · Juego · {nombre}", (x, 272, 132, 50), v, [
            f"<span class='tl {clase}' style='position:static'>{ico(icono)}</span><span><div class='ch'>{titulo}</div>"
            "<div class='ds' style='font-weight:600;font-size:17px;line-height:1.2'>", n0(valor), "</div></span>",
        ], f"Tarjeta pequeña «{titulo}» del panel lateral.", raiz="padding:0 10px;display:flex;gap:9px;align-items:center")
    tarjeta(J, "decision", "HTML · Juego · Decisión", (972, 362, 272, 276), v, [
        "<div class='ds' style='text-align:center;font-weight:600;font-size:14.5px'>", D("_tpregunta"), "</div>",
    ], "Tarjeta de la decisión: la pregunta (encima va el teclado nativo). No usa la simulación.", raiz="padding-top:9px")


# ------------------------------------------------------------------ inicio
def html_inicio():
    v = [f"VAR _p = {PAPEL_ELEGIDO}"]
    filas = []
    for orden, papel in enumerate(["fabrica", "distribuidor", "mayorista", "tienda"]):
        idx = PAPELES.index(papel)
        filas += [
            f"<div class='fila' style='height:57px{';border-top:0' if orden == 0 else ''}", D(f"IF ( _p = {idx}, \";background:#EAE9FD\", \"\" )"), "'>",
            f"<span class='tl {CLASE[papel]}' style='position:static;width:34px;height:34px'>{ico(papel)}</span>"
            f"<span style='flex:1'><div style='font-size:13.5px;font-weight:600'>{NOMBRE[papel]}</div><div class='ch'>{TXT['desc'][papel]}</div></span>"
            f"<span class='es {TXT['dificClase'][papel]}' style='border:0'>{TXT['dific'][papel]}</span>",
            D(f"IF ( _p = {idx}, \"<span class='rm on'><i></i></span>\", \"<span class='rm'></span>\" )"), "</div>"]
    I = "inicio"
    tarjeta(I, "fondo", "HTML · Inicio · Fondo", (0, 0, 1280, 720), v, [
        "<div class='lz'><div class='pn' style='left:120px;top:60px;width:1040px;height:600px'></div>",
        "<div class='mk' style='left:140px;top:76px'>Bullwhip</div>",
        "<div class='nv' style='left:470px;top:72px'><span class='off'>", ico("candado", 12), "Partida</span><span>Cómo se juega</span><span>Análisis</span></div>",
        "<div class='ab ds' style='left:140px;top:134px;font-size:34px;font-weight:600;letter-spacing:-.025em'>Elige tu papel</div>",
        f"<div class='ab' style='left:140px;top:178px;color:#6B7080;font-size:14px'>{T} semanas · unos 3 minutos</div>",
        f"<div class='ab' style='left:140px;top:414px;display:flex;gap:6px;flex-wrap:wrap;width:480px'><span class='pl'>{ico('reloj', 14, '#6B7080')}Lo que pides llega en 3 semanas</span>"
        f"<span class='pl'>{ico('euro', 14, '#6B7080')}Stock 1 € · Deber 3 €</span></div>",
        "<div class='ab ch' style='left:140px;top:462px;width:480px;font-size:13px;line-height:1.5'>Llevas un eslabón de la cadena y decides cuántas cajas pides cada semana. "
        "Los otros tres son bots. Al final ves tu coste frente a la mejor partida que ha encontrado el ordenador.</div>",
        "<div class='ab ch' style='left:660px;top:470px;width:480px;text-align:center'>Misma demanda para todos: tu resultado se puede comparar.</div>",
        f"<div class='ab ch' style='left:140px;top:612px;width:1000px;text-align:center'>Juega también en el móvil: <b style='color:#121318'>{REPO_WEB}</b></div>",
        "</div>",
    ], "Fondo de la página de inicio: panel, marca, navegación, título y textos.", estilo="fondo")
    tarjeta(I, "reto", "HTML · Inicio · El reto", (140, 210, 480, 190), v, [
        CIRCULOS, f"<span class='pa' style='position:relative'>{ico('bombilla', 13)}El reto</span>",
        "<div class='tx ab' style='left:18px;right:18px;bottom:18px;font-size:20px;line-height:1.3'>Una tienda vende 10 cajas a la semana. "
        "Un día empieza a vender 12. Nada más. <b>¿Qué puede salir mal?</b></div>",
    ], "Tarjeta «El reto» (naranja) del inicio.", estilo="naranja", clases="cr nb", raiz="padding:16px 18px")
    tarjeta(I, "papeles", "HTML · Inicio · Papeles", (660, 134, 480, 252), v, [
        "<div class='bd' style='height:22px;align-items:center'><span>De la fábrica al cliente</span><span>4 papeles</span></div>", *filas,
    ], "Tarjeta de los cuatro papeles (encima, un botón invisible por fila que fija el papel con su marcador).", raiz="border-radius:15px")


# ------------------------------------------------------------------ cómo se juega
def html_reglas():
    ciclo = [
        "<b>Llega el camión</b> que pediste hace 3 semanas, si tu proveedor tenía.",
        "<b>Llega el pedido de tu cliente.</b> En la tienda, lo que compran los clientes.",
        "<b>Sirves lo que puedes.</b> Lo que falta queda pendiente y lo sirves en cuanto puedas.",
        "<b>Pagas:</b> 1 € por caja en tu almacén y 3 € por caja que debes.",
        "<b>Haces tu pedido.</b> Tarda 1 semana en llegar a tu proveedor y su camión, 2 en llegar a ti.",
    ]
    lis = "".join(f"<li><b class='nn'>{i + 1}</b><span>{t}</span></li>" for i, t in enumerate(ciclo))
    R = "reglas"
    tarjeta(R, "fondo", "HTML · Reglas · Fondo", (0, 0, 1280, 720), [], [
        "<div class='lz'><div class='pn' style='left:120px;top:40px;width:1040px;height:640px'></div>",
        "<div class='mk' style='left:140px;top:56px'>Bullwhip</div>",
        "<div class='nv' style='left:470px;top:52px'><span>Partida</span><span class='on'>Cómo se juega</span><span>Análisis</span></div>",
        "<div class='ab ds' style='left:140px;top:110px;font-size:30px;font-weight:600;letter-spacing:-.02em'>Cómo se juega</div>",
        "<div class='ab' style='left:140px;top:156px;width:960px;color:#6B7080;font-size:15px'>Llevas un eslabón de una cadena de cuatro: fábrica, distribuidor, mayorista y tienda. "
        "Los otros tres son bots. Tu única decisión, cada semana: cuántas cajas pides.</div>",
        "</div>",
    ], "Fondo de «Cómo se juega»: panel, marca, navegación, título y entradilla.", estilo="fondo")
    tarjeta(R, "cadaSemana", "HTML · Reglas · Cada semana", (140, 206, 490, 372), [], [
        f"<div class='h3' style='margin-bottom:10px'>Cada semana, en este orden</div><ul class='ol'>{lis}</ul>",
    ], "Tarjeta «Cada semana, en este orden».", raiz="padding:16px 18px")
    for visual, y, alto, titulo, texto in (
            ("objetivo", 206, 112, "El objetivo", "Gastar lo menos posible en 24 semanas. Al final ves tu coste frente a la mejor partida que ha encontrado el ordenador y frente a un jugador típico."),
            ("queVes", 328, 118, "Qué ves", "Solo lo tuyo: tu stock, lo que debes, lo que te piden y lo que viene en camino. De los demás no sabes nada hasta el final, cuando se destapa toda la cadena."),
            ("bots", 456, 122, "Los bots", "Deciden como la mayoría de la gente en los experimentos publicados sobre este fenómeno (Sterman, 1989): corrigen a medias y se olvidan de parte de lo que ya viene en camino.")):
        tarjeta(R, visual, f"HTML · Reglas · {titulo}", (642, y, 498, alto), [], [
            f"<div class='h3' style='margin-bottom:8px'>{titulo}</div><div style='font-size:13.5px;line-height:1.5'>{texto}</div>",
        ], f"Tarjeta «{titulo}» de «Cómo se juega».", raiz="padding:16px 18px")


# ------------------------------------------------------------------ resultado
def html_resultado():
    dem = ", ".join(f"{{ {w}, {d} }}" for w, d in enumerate(ESC["demanda"], start=1))
    v = [
        "VAR _s = [Simulación]",
        f"VAR _p = {PAPEL_ELEGIDO}",
        f"VAR _mios = {pedidos_del_jugador()}",
        f"VAR _serie = {serie_jugador(ESC['demanda'], costes=(ESC['coste_stock'], ESC['coste_pendiente']))}",
        "VAR _coste = SUMX ( _serie, [@co] )",
        f"VAR _mejor = {segun_indice([REFERENCIAS[p][0] for p in range(4)])}",
        f"VAR _tipico = {segun_indice([REFERENCIAS[p][1] for p in range(4)])}",
        "VAR _nota = IF ( _coste <= _mejor, 100, MAX ( 0, ROUND ( 100 * ( _tipico - _coste ) / ( _tipico - _mejor ), 0 ) ) )",
        "VAR _compara = IF ( _coste < _tipico, \"mejor que el jugador típico\", IF ( _coste > _tipico, \"peor que el jugador típico\", \"igual que el jugador típico\" ) )",
        f"VAR _ped = {pedidos_cadena()}",
        f"VAR _dem = DATATABLE ( \"@w\", INTEGER, \"@v\", INTEGER, {{ {dem} }} )",
        "VAR _filas = UNION ( SELECTCOLUMNS ( _ped, \"@w\", [@w], \"@r\", 3 - [@e], \"@v\", [@v] ), SELECTCOLUMNS ( _dem, \"@w\", [@w], \"@r\", 4, \"@v\", [@v] ) )",
        "VAR _vmax = MAX ( 1, MAXX ( _filas, [@v] ) )",
        "VAR _rPapel = 3 - _p",
        # cadena destapada: 5 filas, de la fábrica (0) al cliente (4), misma escala
        "VAR _izq = 112", "VAR _anC = 532", "VAR _alC = 236", "VAR _pasoF = ( 236 - 18 - 16 ) / 5", "VAR _altoF = _pasoF * 1.45",
        "VAR _nombresF = DATATABLE ( \"@r\", INTEGER, \"@n\", STRING, { { 0, \"Fábrica\" }, { 1, \"Distribuidor\" }, { 2, \"Mayorista\" }, { 3, \"Tienda\" }, { 4, \"Cliente\" } } )",
        "VAR _cadena = CONCATENATEX ( _nombresF, VAR _r = [@r] VAR _base = 18 + ( _r + 1 ) * _pasoF "
        "VAR _pts = CONCATENATEX ( FILTER ( _filas, [@r] = _r ), FORMAT ( _izq + ( [@w] - 1 ) * ( _anC - _izq - 34 ) / 23, \"0.0\", \"en-US\" ) & \",\" & FORMAT ( _base - [@v] / _vmax * _altoF, \"0.0\", \"en-US\" ), \" \", [@w], ASC ) "
        "VAR _tu = _r = _rPapel VAR _fab = _r = 0 && NOT _tu VAR _cli = _r = 4 "
        "VAR _gr = IF ( _tu, \"gT\", IF ( _fab, \"gF\", IF ( _cli, \"gK\", \"gL\" ) ) ) "
        "VAR _trazo = IF ( _tu, \"#4F46E5\", IF ( _fab, \"#FF5A1F\", IF ( _cli, \"#6B7080\", \"#CFCBFA\" ) ) ) "
        "VAR _vals = FILTER ( _filas, [@r] = _r ) "
        "RETURN \"<line x1='112' x2='498' y1='\" & FORMAT ( _base, \"0.0\", \"en-US\" ) & \"' y2='\" & FORMAT ( _base, \"0.0\", \"en-US\" ) & \"' stroke='#ECEDF1'/>\" & "
        "\"<polygon points='\" & _pts & \" 498,\" & FORMAT ( _base, \"0.0\", \"en-US\" ) & \" 112,\" & FORMAT ( _base, \"0.0\", \"en-US\" ) & \"' fill='url(#\" & _gr & \")'/>\" & "
        "\"<polyline points='\" & _pts & \"' fill='none' stroke='\" & _trazo & \"' stroke-width='\" & IF ( _tu, \"2.6\", \"1.8\" ) & \"' stroke-linejoin='round'/>\" & "
        "\"<text x='0' y='\" & FORMAT ( _base - 4, \"0.0\", \"en-US\" ) & \"' font-size='12' font-weight='\" & IF ( _tu, \"700\", \"600\" ) & \"' fill='#121318'>\" & IF ( _tu, \"Tú · \" & [@n], [@n] ) & \"</text>\" & "
        "\"<text x='532' y='\" & FORMAT ( _base - 4, \"0.0\", \"en-US\" ) & \"' text-anchor='end' font-size='10.5' fill='#6B7080'>\" & MINX ( _vals, [@v] ) & \"–\" & MAXX ( _vals, [@v] ) & \"</text>\", \"\", [@r], ASC )",
        # pedido más alto de cada eslabón
        "VAR _maxC = MAXX ( _dem, [@v] )",
        "VAR _maxF = MAXX ( FILTER ( _filas, [@r] = 0 ), [@v] )",
        "VAR _semMaxF = MINX ( FILTER ( _filas, [@r] = 0 && [@v] = _maxF ), [@w] )",
        "VAR _minF = MINX ( FILTER ( _filas, [@r] = 0 && [@w] >= _semMaxF ), [@v] )",
        "VAR _ratio = _maxF / _maxC",
        "VAR _ratioTxt = IF ( ROUND ( _ratio, 1 ) = INT ( _ratio ), FORMAT ( _ratio, \"0\" ), FORMAT ( _ratio, \"0.0\", \"es-ES\" ) )",
        "VAR _barrasM = CONCATENATEX ( _nombresF, VAR _r = [@r] VAR _orden = 4 - _r VAR _m = MAXX ( FILTER ( _filas, [@r] = _r ), [@v] ) "
        "VAR _vm = MAXX ( _filas, [@v] ) * 1.05 VAR _x = 2 + _orden * ( 46 + 12 ) VAR _h = MAX ( 20, _m / _vm * 128 ) VAR _y = 146 - _h "
        "VAR _tu = _r = _rPapel VAR _fab = _r = 0 && NOT _tu "
        "VAR _fill = IF ( _fab, \"url(#gMF)\", IF ( _tu, \"url(#gMT)\", \"#EAE9FD\" ) ) VAR _col = IF ( _fab || _tu, \"#fff\", \"#121318\" ) "
        "RETURN \"<rect x='\" & _x & \"' y='\" & FORMAT ( _y, \"0.0\", \"en-US\" ) & \"' width='46' height='\" & FORMAT ( _h, \"0.0\", \"en-US\" ) & \"' rx='10' fill='\" & _fill & \"'/>\" & "
        "\"<text x='\" & ( _x + 23 ) & \"' y='\" & FORMAT ( _y + 17, \"0.0\", \"en-US\" ) & \"' text-anchor='middle' font-size='12' font-weight='700' fill='\" & _col & \"'>\" & _m & \"</text>\" & "
        "\"<text x='\" & ( _x + 23 ) & \"' y='162' text-anchor='middle' font-size='10' fill='\" & IF ( _tu, \"#121318' font-weight='700\", \"#6B7080\" ) & \"'>\" & IF ( _tu, \"Tú\", [@n] ) & \"</text>\", \"\", [@r], DESC )",
        # códigos de barras: tú (lo elegido en los teclados) y la mejor partida
        "VAR _mejorPed = SELECTCOLUMNS ( FILTER ( 'Mejor partida', 'Mejor partida'[Índice] = _p ), \"@w\", 'Mejor partida'[Semana], \"@v\", 'Mejor partida'[Pedido] )",
        "VAR _maxCod = MAX ( 24, MAX ( MAXX ( _mios, [@pe] ), MAXX ( _mejorPed, [@v] ) ) )",
        "VAR _codTu = CONCATENATEX ( _mios, \"<i style='height:\" & FORMAT ( MAX ( 3, [@pe] / _maxCod * 30 ), \"0\", \"en-US\" ) & \"px'></i>\", \"\", [Value], ASC )",
        "VAR _codMejor = CONCATENATEX ( _mejorPed, \"<i style='height:\" & FORMAT ( MAX ( 3, [@v] / _maxCod * 30 ), \"0\", \"en-US\" ) & \"px'></i>\", \"\", [@w], ASC )",
        "VAR _codBlanco = CONCATENATEX ( _mios, \"<i style='background:#fff;height:\" & FORMAT ( MAX ( 4, [@pe] / MAX ( 20, MAXX ( _mios, [@pe] ) ) * 44 ), \"0\", \"en-US\" ) & \"px'></i>\", \"\", [Value], ASC )",
        "VAR _maxB = MAX ( _coste, MAX ( _tipico, _mejor ) )",
        f"VAR _nombre = {segun_papel_html(NOMBRE)}",
    ]

    def barra(etiqueta, valor, fondo, negrita=False):
        return [f"<div style='margin-bottom:9px'><div class='fl' style='font-size:12px;margin-bottom:5px'><span{' style=' + chr(39) + 'font-weight:700' + chr(39) if negrita else ''}>{etiqueta}</span><b class='ds'>",
                eur(valor), "</b></div><div class='pi' style='height:16px;border-radius:6px'><span class='ll' style='border-radius:6px;width:",
                D(f"FORMAT ( MAX ( 2, {valor} / _maxB * 100 ), \"0.0\", \"en-US\" )"), f"%;background:{fondo}'></span></div></div>"]

    S = "resultado"
    tarjeta(S, "fondo", "HTML · Resultado · Fondo", (0, 0, 1280, 720), v, [
        fondo_paneles(), cabecera("partida", nueva=False),
        "<div class='ab ds' style='left:38px;top:80px;font-size:23px;letter-spacing:-.015em'>Fin <span style='font-size:15px;color:#6B7080'>· ", D("_nombre"), "</span></div>",
        f"<div class='ab pl' style='left:790px;top:80px'>{ico('reloj', 14, '#6B7080')}Semana {T} de {T}</div>",
        f"<div class='ab ch' style='left:972px;top:392px;width:272px;line-height:1.5'>Juega también en el móvil y comparte tu resultado: <b style='color:#121318'>{REPO_WEB}</b></div>",
        "</div>",
    ], "Fondo del resultado: paneles, marca, navegación, título y el enlace a la web. No usa la simulación.", estilo="fondo")
    indicadores = [
        ("kpiCoste", "Tu coste", kpi("Tu coste en 24 semanas", eur("_coste"), D("_compara"), "i", "monedas")),
        ("kpiNota", "Nota", kpi("Nota", [n0("_nota"), "<span style='font-size:15px;color:#6B7080'>/100</span>"],
                                "0 = jugador típico · 100 = mejor partida", "g", "check")),
        ("kpiMejor", "Mejor partida", kpi("Mejor partida", eur("_mejor"), "el ordenador, sabiendo el futuro", "o", "bombilla")),
        ("kpiTipico", "Jugador típico", kpi("Jugador típico", eur("_tipico"), "un bot en tu puesto", "r", "grafico")),
    ]
    for i, (visual, nombre, piezas) in enumerate(indicadores):
        tarjeta(S, visual, f"HTML · Resultado · {nombre}", (38 + i * 224, 122, 212, 88), v, piezas, f"Indicador «{nombre}» del resultado.")
    tarjeta(S, "cadena", "HTML · Resultado · La cadena", (38, 222, 560, 262), v, [
        "<div class='fl'><span class='h3'>La cadena, destapada</span><span class='ch'>pedidos de cada eslabón, semana a semana (misma escala)</span></div>"
        "<svg width='532' height='236' viewBox='0 0 532 236' style='margin-top:4px'><defs>"
        "<linearGradient id='gT' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#4F46E5' stop-opacity='.55'/><stop offset='1' stop-color='#4F46E5' stop-opacity='.04'/></linearGradient>"
        "<linearGradient id='gF' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#FF5A1F' stop-opacity='.55'/><stop offset='1' stop-color='#FF5A1F' stop-opacity='.04'/></linearGradient>"
        "<linearGradient id='gK' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#A1A5AF' stop-opacity='.5'/><stop offset='1' stop-color='#A1A5AF' stop-opacity='.04'/></linearGradient>"
        "<linearGradient id='gL' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#CFCBFA' stop-opacity='.5'/><stop offset='1' stop-color='#CFCBFA' stop-opacity='.04'/></linearGradient>"
        "</defs>", D("_cadena"), "</svg>",
    ], "Tarjeta «La cadena, destapada»: los pedidos de los cinco eslabones, semana a semana.", raiz="padding:12px 13px")
    tarjeta(S, "pedidoMasAlto", "HTML · Resultado · Pedido más alto", (610, 222, 312, 262), v, [
        "<div class='h3'>Pedido más alto de cada eslabón</div>"
        "<svg width='284' height='170' viewBox='0 0 284 170' style='margin-top:34px'><defs>"
        "<linearGradient id='gMF' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#FF8B4E'/><stop offset='1' stop-color='#FF5A1F'/></linearGradient>"
        "<linearGradient id='gMT' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#6A62F2'/><stop offset='1' stop-color='#3A31D3'/></linearGradient></defs>",
        D("_barrasM"), "<text x='282' y='10' text-anchor='end' font-size='10.5' font-weight='700' fill='#DC2626'>×", D("_ratioTxt"), " el cliente</text></svg>",
    ], "Tarjeta «Pedido más alto de cada eslabón».", raiz="padding:12px 13px")
    tarjeta(S, "referencias", "HTML · Resultado · Referencias", (38, 496, 290, 186), v, [
        "<div class='h3' style='margin-bottom:10px'>Frente a las referencias</div>",
        barra("Mejor partida", "_mejor", "linear-gradient(90deg,#8BD17C,#16A34A)"),
        barra("Tú", "_coste", "linear-gradient(90deg,#CFCBFA,#4F46E5)", True),
        barra("Jugador típico", "_tipico", "linear-gradient(90deg,#D9DCE2,#A1A5AF)"),
    ], "Tarjeta «Frente a las referencias»: tu coste, el de la mejor partida y el del jugador típico.", raiz="padding:12px 14px")
    tarjeta(S, "tusPedidos", "HTML · Resultado · Tus pedidos", (340, 496, 290, 186), v, [
        "<div class='h3'>Tus pedidos frente a la mejor partida</div>"
        "<div style='display:flex;align-items:flex-end;gap:8px;margin-top:10px'><span class='ch' style='width:40px'>Tú</span><div class='cb' style='flex:1;height:30px'>", D("_codTu"), "</div></div>"
        "<div style='display:flex;align-items:flex-end;gap:8px;margin-top:6px'><span class='ch' style='width:40px'>Mejor</span><div class='cb ok' style='flex:1;height:30px'>", D("_codMejor"), "</div></div>"
        "<div style='font-size:12.5px;font-weight:600;margin-top:10px;line-height:1.35'>La clave: no reacciones de más y cuenta lo que ya viene en camino antes de pedir.</div>",
    ], "Tarjeta «Tus pedidos frente a la mejor partida». No usa la simulación.", raiz="padding:12px 14px")
    tarjeta(S, "moraleja", "HTML · Resultado · Moraleja", (642, 496, 280, 186), v, [
        CIRCULOS, f"<span class='pa' style='position:relative'>{ico('bombilla', 13)}La cadena, destapada</span>",
        "<div class='tx ab' style='left:18px;right:18px;bottom:22px;font-size:17px;line-height:1.3'>El cliente nunca pidió más de ", D("_maxC"),
        " cajas. <b>La fábrica llegó a pedir ", D("_maxF"), "… y luego solo ", D("_minF"), ".</b></div>",
    ], "Tarjeta de la moraleja (naranja): lo que pidió el cliente frente a lo que llegó a pedir la fábrica.",
        estilo="naranja", clases="cr nb", raiz="padding:16px 18px")
    tarjeta(S, "compartir", "HTML · Resultado · Compartir", (972, 36, 272, 340), v, [
        CIRCULOS,
        "<div style='position:relative' class='mk'>Bullwhip</div><div style='position:relative;margin-top:8px'><span class='pa'>El juego del efecto látigo</span></div>",
        "<div class='ab' style='left:20px;top:150px'><div style='font-size:13px;opacity:.9'>", D("_nombre"), f" · {T} semanas</div>",
        "<div class='ds' style='font-weight:650;font-size:52px;letter-spacing:-.04em;line-height:1'>", eur("_coste"), "</div>",
        "<div style='font-size:13px;margin-top:6px'>Nota ", n0("_nota"), "/100 · la mejor partida: ", eur("_mejor"), "</div></div>",
        "<div class='ab cb' style='left:20px;right:20px;bottom:44px;height:44px'>", D("_codBlanco"), "</div>",
        "<div class='ab' style='left:20px;bottom:18px;font-size:12px;opacity:.9'>Mis 24 pedidos · ¿lo haces mejor?</div>",
    ], "Tarjeta para compartir (naranja): tu coste, tu nota y tus 24 pedidos.", estilo="naranja", clases="cr nb", raiz="padding:20px")


# ------------------------------------------------------------------ análisis (cabecera e indicadores)
def html_analisis():
    v = [
        "VAR _esc = SELECTEDVALUE ( 'Escenarios'[Escenario], \"Reto oficial\" )",
        "VAR _t = FILTER ( ALL ( 'Escenarios' ), 'Escenarios'[Escenario] = _esc )",
        "VAR _fab = FILTER ( _t, 'Escenarios'[Eslabón] = \"Fábrica\" )",
        "VAR _cli = FILTER ( _t, 'Escenarios'[Eslabón] = \"Cliente\" )",
        "VAR _ampl = DIVIDE ( VARX.P ( _fab, 'Escenarios'[Pedido] ), VARX.P ( _cli, 'Escenarios'[Pedido] ) )",
        "VAR _maxF = MAXX ( _fab, 'Escenarios'[Pedido] )",
        "VAR _coste = SUMX ( FILTER ( _t, 'Escenarios'[Eslabón] <> \"Cliente\" ), 'Escenarios'[Coste] )",
        "VAR _pend = SUMX ( FILTER ( _t, 'Escenarios'[Eslabón] <> \"Cliente\" ), 'Escenarios'[Pendientes] )",
    ]
    A = "analisis"
    tarjeta(A, "fondo", "HTML · Análisis · Fondo", (0, 0, 1280, 720), v, [
        "<div class='lz'><div class='pn' style='left:20px;top:20px;width:1240px;height:680px'></div>",
        "<div class='mk' style='left:38px;top:34px'>Bullwhip</div>",
        "<div class='nv' style='left:478px;top:30px'><span>Partida</span><span>Cómo se juega</span><span class='on'>Análisis</span></div>",
        "<div class='ab ds' style='left:38px;top:80px;font-size:23px;letter-spacing:-.015em'>El efecto látigo, por escenarios "
        "<span style='font-size:15px;color:#6B7080'>· todos los eslabones son bots</span></div>",
        "</div>",
    ], "Fondo del análisis: panel, marca, navegación y título.", estilo="fondo")
    indicadores = [
        ("kpiAmplificacion", "Amplificación", kpi("Amplificación en la fábrica", [D("FORMAT ( _ampl, \"0.0\", \"es-ES\" )"), "<span style='font-size:15px;color:#6B7080'> ×</span>"],
                                                   "varianza de sus pedidos ÷ la de la demanda", "o", "grafico", cortar=False)),
        ("kpiPedidoMax", "Pedido más alto", kpi("Pedido más alto de la fábrica", n0("_maxF"),
                                                D("\"cajas; el cliente, como mucho \" & MAXX ( _cli, 'Escenarios'[Pedido] )"), "r", "fabrica", cortar=False)),
        ("kpiCosteCadena", "Coste de la cadena", kpi("Coste de la cadena", eur("_coste"), "los cuatro eslabones en 24 semanas", "i", "monedas", cortar=False)),
        ("kpiPendientes", "Cajas pendientes", kpi("Cajas pendientes", n0("_pend"), "suma semana a semana de lo que se debe", "g", "caja", cortar=False)),
    ]
    for i, (visual, nombre, piezas) in enumerate(indicadores):
        tarjeta(A, visual, f"HTML · Análisis · {nombre}", (38 + i * 304, 176, 292, 88), v, piezas,
                f"Indicador «{nombre}» del escenario elegido.")
    medida("Pedido (escenario)", "SUM ( 'Escenarios'[Pedido] )", "3 · Análisis", "0")
    medida("Coste (escenario)", "IF ( SELECTEDVALUE ( 'Escenarios'[Eslabón] ) = \"Cliente\", BLANK (), SUM ( 'Escenarios'[Coste] ) )", "3 · Análisis", "0 €")


# ------------------------------------------------------------------ el grupo de cálculo Papel
GRUPO_PAPEL: dict[str, str] = {}   # papel → expresión de su elemento en el grupo de cálculo Papel


def variantes_por_papel():
    """Una versión por papel de cada tarjeta que simula, con [Simulación · <papel>] en vez de [Simulación].

    [Simulación] es un SWITCH de los cuatro papeles, e IF y SWITCH preparan también las ramas que no toman: en Power BI
    Desktop (diciembre de 2026), una tarjeta a través de él tardaba 1,1–1,25 s, y con su papel directo, 0,5–0,6 s; cada
    semana tiene 15. El grupo de cálculo Papel cambia la medida de cada visual por la de su papel antes de calcularla,
    así que Power BI solo prepara la cadena de ese papel. Las referencias anidadas no las cambia (lo dice el motor:
    un elemento del grupo se aplica a la medida del visual, no a las que esta usa): por eso hacen falta las versiones."""
    GRUPO_PAPEL.clear()
    por_nombre = {m.nombre: m for m in MEDIDAS}
    simulan = [t for t in TARJETAS if "[Simulación]" in por_nombre[t.medida].expr]
    for nombre in PAPELES_DAX:
        ramas = [f"ISSELECTEDMEASURE ( [Simulación] ), [Simulación · {nombre}]"]
        for t in simulan:
            medida(f"{t.medida} · {nombre}", por_nombre[t.medida].expr.replace("[Simulación]", f"[Simulación · {nombre}]"),
                   f"1 · HTML\\{CARPETA[t.pagina]}\\Por papel\\{nombre}", oculta=True,
                   descripcion=f"«{t.medida}» con el jugador como {nombre.lower()}. La usa el grupo de cálculo Papel.")
            ramas.append(f"ISSELECTEDMEASURE ( [{t.medida}] ), [{t.medida} · {nombre}]")
        GRUPO_PAPEL[nombre] = "SWITCH (\n    TRUE (),\n" + "".join(f"    {r},\n" for r in ramas) + "    SELECTEDMEASURE ()\n)"


def construir():
    MEDIDAS.clear()
    TARJETAS.clear()
    medidas_motor()
    medidas_botones()
    html_juego()
    html_inicio()
    html_reglas()
    html_resultado()
    html_analisis()
    variantes_por_papel()
    return MEDIDAS


if __name__ == "__main__":
    for m in construir():
        print(f"{m.carpeta:14} {m.nombre:24} {len(m.expr) / 1024:6.1f} KB")
