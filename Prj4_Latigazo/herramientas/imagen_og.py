"""Imagen para los enlaces (og:image, 1200 × 627) con la cadena del reto oficial, toda en bot.

Las cifras salen del motor de referencia, no a mano. Se dibuja como HTML y se captura con Edge sin ventana.
Uso: python imagen_og.py            → ../../docs/og.png  (y deja el HTML al lado de este script, en og.html)
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
from motor import Cadena, cargar_escenario  # noqa: E402
from capturas import captura  # noqa: E402

ANCHO, ALTO = 1200, 627
SALIDA = os.path.normpath(os.path.join(AQUI, "..", "..", "docs", "og.png"))
FUENTE_HTML = os.path.join(AQUI, "og.html")


def curva(pts):
    """La misma curva que la web (graficos.js): interpolación monótona de Fritsch–Carlson."""
    n = len(pts)
    dx = [pts[i + 1][0] - pts[i][0] for i in range(n - 1)]
    m = [(pts[i + 1][1] - pts[i][1]) / dx[i] for i in range(n - 1)]
    t = [m[0]] + [0.0] * (n - 1)
    for i in range(1, n - 1):
        t[i] = 0 if m[i - 1] * m[i] <= 0 else (m[i - 1] + m[i]) / 2
    t[n - 1] = m[n - 2]
    for i in range(n - 1):
        if m[i] == 0:
            t[i] = t[i + 1] = 0
            continue
        a, b = t[i] / m[i], t[i + 1] / m[i]
        s = a * a + b * b
        if s > 9:
            k = 3 / s ** 0.5
            t[i], t[i + 1] = k * a * m[i], k * b * m[i]
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(n - 1):
        h = dx[i] / 3
        d += (f"C{pts[i][0] + h:.1f},{pts[i][1] + t[i] * h:.1f} {pts[i + 1][0] - h:.1f},{pts[i + 1][1] - t[i + 1] * h:.1f} "
              f"{pts[i + 1][0]:.1f},{pts[i + 1][1]:.1f}")
    return d


def grafico_cadena(filas, ancho=468, alto=300, izq=100):
    """Pedidos de cada fila (fábrica arriba, cliente abajo) con la misma escala, como «La cadena, destapada»."""
    n, T = len(filas), len(filas[0]["valores"])
    vmax = max(max(f["valores"]) for f in filas)
    sup, inf = 36, 12          # arriba, sitio para el pico de la fábrica (las filas se solapan como en la web)
    paso = (alto - sup - inf) / n
    alto_fila = paso * 1.45
    X = lambda i: izq + i * (ancho - izq - 40) / (T - 1)  # noqa: E731
    s = [f'<svg viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}"><defs>']
    for k, f in enumerate(filas):
        s.append(f'<linearGradient id="g{k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{f["color"]}" '
                 f'stop-opacity="{f["opacidad"]}"/><stop offset="1" stop-color="{f["color"]}" stop-opacity=".04"/></linearGradient>')
    s.append("</defs>")
    for k, f in enumerate(filas):
        base = sup + (k + 1) * paso
        Y = lambda v: base - v / vmax * alto_fila  # noqa: E731
        linea = curva([(X(i), Y(v)) for i, v in enumerate(f["valores"])])
        s.append(f'<line x1="{izq}" x2="{ancho - 40}" y1="{base:.1f}" y2="{base:.1f}" stroke="#ECEDF1"/>')
        s.append(f'<path d="{linea}L{X(T - 1):.1f},{base:.1f}L{X(0):.1f},{base:.1f}Z" fill="url(#g{k})"/>')
        s.append(f'<path d="{linea}" fill="none" stroke="{f["trazo"]}" stroke-width="{f["grosor"]}" stroke-linejoin="round"/>')
        s.append(f'<text x="0" y="{base - 4:.1f}" font-size="14" font-weight="{f["peso"]}" fill="#121318">{f["etiqueta"]}</text>')
        mn, mx = min(f["valores"]), max(f["valores"])
        s.append(f'<text x="{ancho}" y="{base - 4:.1f}" text-anchor="end" font-size="12.5" fill="#6B7080">{mn}–{mx}</text>')
    s.append("</svg>")
    return "".join(s)


def html():
    esc = cargar_escenario()
    c = Cadena(esc, None)
    while not c.fin:
        c.pedir()
    ped = c.hist["pedido"]
    demanda = esc["demanda"]
    fab = ped[3]
    pico = max(fab)
    ceros_finales = len(fab) - len("".join("x" if v else "0" for v in fab).rstrip("0"))
    gris, medio, naranja = "#A1A5AF", "#CFCBFA", "#FF5A1F"
    filas = [
        {"etiqueta": "Fábrica", "valores": fab, "color": naranja, "trazo": naranja, "opacidad": .55, "grosor": 2.6, "peso": 700},
        {"etiqueta": "Distribuidor", "valores": ped[2], "color": medio, "trazo": "#A29BF5", "opacidad": .5, "grosor": 1.8, "peso": 600},
        {"etiqueta": "Mayorista", "valores": ped[1], "color": medio, "trazo": "#A29BF5", "opacidad": .5, "grosor": 1.8, "peso": 600},
        {"etiqueta": "Tienda", "valores": ped[0], "color": medio, "trazo": "#A29BF5", "opacidad": .5, "grosor": 1.8, "peso": 600},
        {"etiqueta": "Cliente", "valores": demanda, "color": gris, "trazo": "#6B7080", "opacidad": .5, "grosor": 1.8, "peso": 600},
    ]
    marca = ('<svg viewBox="0 0 64 64" width="46" height="46"><rect width="64" height="64" rx="16" fill="#121318"/>'
             '<path d="M10 40c6 0 6-6 11-6s6 12 12 12 8-24 14-24 5 10 7 10" fill="none" stroke="#FF7A35" stroke-width="6" '
             'stroke-linecap="round"/></svg>')
    juego = ('<svg viewBox="0 0 24 24" width="16" height="16"><path d="M8 5.5v13l10.5-6.5z" fill="#fff"/></svg>')
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Latigazo · imagen para enlaces</title>
<style>
*{{box-sizing:border-box;margin:0}}
html,body{{width:{ANCHO}px;height:{ALTO}px;overflow:hidden}}
body{{position:relative;font-family:'Segoe UI Variable Text','Segoe UI',sans-serif;color:#121318;
  background:linear-gradient(165deg,#C6CCD8 0%,#8E99AE 100%);-webkit-font-smoothing:antialiased}}
.d{{font-family:'Segoe UI Variable Display','Segoe UI',sans-serif}}
.panel{{position:absolute;left:28px;top:28px;width:1144px;height:571px;background:rgba(244,245,248,.93);
  border:1px solid rgba(255,255,255,.9);border-radius:26px;box-shadow:0 20px 50px -30px rgba(20,24,40,.45)}}
.marca{{position:absolute;left:64px;top:64px;display:flex;align-items:center;gap:13px;font-weight:700;font-size:27px;letter-spacing:-.025em}}
.titular{{position:absolute;left:64px;top:146px;width:520px;font-weight:700;font-size:66px;line-height:1.0;letter-spacing:-.035em}}
.texto{{position:absolute;left:64px;top:306px;width:480px;font-size:20px;line-height:1.45;color:#6B7080}}
.texto b{{color:#121318;font-weight:600}}
.pastillas{{position:absolute;left:64px;top:440px;display:flex;gap:10px}}
.p{{display:inline-flex;align-items:center;gap:9px;height:46px;padding:0 20px;border-radius:999px;font-size:16.5px;font-weight:600;
  background:#fff;border:1px solid #ECEDF1}}
.p.negra{{background:#121318;color:#fff;border-color:#121318;padding-left:16px}}
.pie{{position:absolute;left:64px;top:528px;font-size:14px;color:#6B7080}}
.tarjeta{{position:absolute;left:612px;top:60px;width:528px;height:507px;background:#fff;border:1px solid #ECEDF1;border-radius:22px;
  padding:24px 30px}}
.tt{{font-weight:700;font-size:19px;letter-spacing:-.01em}}
.ts{{font-size:13.5px;color:#6B7080;margin-top:3px}}
.graf{{margin-top:16px}}
.naranja{{position:absolute;left:22px;right:22px;bottom:22px;border-radius:18px;padding:16px 20px;color:#fff;font-size:17px;line-height:1.38;
  background:linear-gradient(135deg,#FF8B4E 0%,#FF5A1F 100%)}}
.naranja b{{font-weight:700}}
</style></head><body>
<div class="panel"></div>
<div class="marca d">{marca}Latigazo</div>
<div class="titular d">El juego del efecto látigo</div>
<div class="texto">Una tienda vende 10 cajas a la semana. Un día empieza a vender 12. <b>¿Qué puede salir mal?</b></div>
<div class="pastillas"><span class="p negra">{juego}Juega en el navegador</span><span class="p">También en Power BI</span></div>
<div class="pie">24 semanas · unos 3 minutos · hecho con IA, Power BI y diseño</div>
<div class="tarjeta">
  <div class="tt d">La cadena, destapada</div>
  <div class="ts">Pedidos de cada eslabón, semana a semana, con los cuatro en bot</div>
  <div class="graf">{grafico_cadena(filas)}</div>
  <div class="naranja">El cliente nunca pidió más de {max(demanda)} cajas. <b>La fábrica llegó a pedir {pico}… y después pasó
  {ceros_finales} semanas sin pedir nada.</b></div>
</div>
</body></html>"""


def main():
    with open(FUENTE_HTML, "w", encoding="utf-8", newline="\n") as f:
        f.write(html())
    url = "file:///" + FUENTE_HTML.replace("\\", "/")
    print(captura(url, ANCHO, ALTO, SALIDA))


if __name__ == "__main__":
    main()
