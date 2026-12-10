# Guía para agentes de IA

Este repositorio es un juego del efecto látigo en dos versiones: una web estática (`docs/`) y un informe de Power BI (`Prj4_Bullwhip.pbip`). Las dos siguen las mismas reglas, las de `Prj4_Bullwhip/motor/motor.py`, y se comprueban contra él. Esta guía dice qué tocar para cada cambio, en qué orden y cómo comprobarlo. Para personas, el punto de entrada es el [README](README.md); los detalles, en las [notas técnicas](Prj4_Bullwhip/README.md).

## Regla de oro

**No edites a mano lo que se genera.** Cambia la fuente y vuelve a generar:

| Archivo generado | Lo genera | A partir de |
|---|---|---|
| `Prj4_Bullwhip/motor/mejor_partida.json` | `herramientas/mejor_partida.py` | `motor/escenario.json` y `motor/motor.py` |
| `docs/js/escenario.js` | `herramientas/generar_web.py` | `escenario.json` y `mejor_partida.json` |
| `Prj4_Bullwhip.SemanticModel/` y `Prj4_Bullwhip.Report/` (todo) | `powerbi/construir_pbip.py` | `powerbi/dax.py`, `powerbi/medidas.py`, `TemaBullwhip.json`, el motor y el escenario |
| `docs/og.png` y `herramientas/og.html` | `herramientas/imagen_og.py` | el motor |
| `pruebas/vectores.json` | `pruebas/generar_vectores.py` | el motor |

Lo que sí se edita a mano: `motor/`, `powerbi/dax.py`, `powerbi/medidas.py`, `powerbi/construir_pbip.py` y la web (`docs/index.html`, `docs/css/`, `docs/js/` salvo `escenario.js`).

**Power BI Desktop cerrado** al lanzar `construir_pbip.py`: si Desktop guarda después, pisa lo escrito.

## Qué tocar para cada cambio

- **Reglas del juego** (orden de la semana, costes, bots): `motor.py`, y lo mismo en `docs/js/motor.js` y en `powerbi/dax.py`. Las tres versiones tienen que dar lo mismo.
- **El reto** (demanda, stock inicial, camiones, costes, parámetros de los bots): solo `motor/escenario.json`. Después, por este orden: `mejor_partida.py`, `generar_web.py`, `construir_pbip.py` e `imagen_og.py`. La simulación en DAX supone camiones de 2 semanas: si cambias el plazo, hay que adaptar `dax.simulacion`.
- **Textos de la web:** `docs/js/textos.js`, en español y en inglés a la vez.
- **Textos y aspecto de Power BI:** las medidas HTML de `powerbi/medidas.py` y el tema `powerbi/TemaBullwhip.json`. Cada tarjeta es su propio visual: se crea con `tarjeta()`, que le da su medida y su sitio, y sus versiones por papel salen solas al generar.

## Trampas conocidas de DAX y Power BI

- Una cadena muy larga de `&` da «La consulta especificada es demasiado compleja»: concatena con `dax.concatenar_equilibrado`.
- Las VAR que dependen de segmentadores son lentas. Mantén una medida por papel y los 24 pedidos dentro del iterador de una fila (`ROW` + `CONCATENATEX`).
- IF y SWITCH también preparan las ramas que no toman.
- Un grupo de cálculo cambia la medida del visual, no las que esta usa. Por eso cada tarjeta que simula tiene una versión por papel y el grupo `Papel` elige la del papel jugado (`medidas.variantes_por_papel`). No vuelvas a juntar varias tarjetas en un visual.
- Para elegir algo que dibuja el HTML, pon botones invisibles con marcador encima (`construir_pbip.botones_papel`), no un segmentador transparente: no se ve si sus casillas caen debajo de lo dibujado, y el del papel marcaba otro papel o no cambiaba.
- En el segmentador de botones, `layout.orientation` es 0 = cuadrícula, 1 = una columna y 2 = una fila (esquema de temas de Microsoft). Con 2 en todos, el teclado de 7 × 7 salía en una fila de 49 botones y las casillas del papel, en fila. `construir_pbip.disposicion` lo elige según filas y columnas.
- No encadenes muchas medidas en una sola consulta `DEFINE` contra Desktop: tumbó su motor (msmdsrv). Una consulta por partida.
- HTML Content Secure limpia el HTML: nada de scripts ni `url()` externas. Literales DAX de 500 caracteres como mucho y números de SVG o CSS con `FORMAT(x, "0.0", "en-US")`.

## Cómo comprobarlo

```
python Prj4_Bullwhip/pruebas/generar_vectores.py
node Prj4_Bullwhip/pruebas/comprobar_motor.mjs             # web = motor
python Prj4_Bullwhip/pruebas/comprobar_dax_en_python.py    # DAX traducido = motor
python Prj4_Bullwhip/powerbi/validar_pbir.py               # esquemas del informe
```

Con el informe abierto en Power BI Desktop (pide permiso antes de abrirlo):

```
python Prj4_Bullwhip/pruebas/comprobar_dax.py <puerto>     # DAX de verdad = motor
python Prj4_Bullwhip/pruebas/comprobar_grupo_papel.py <puerto>   # cada tarjeta, igual a través del grupo Papel
python Prj4_Bullwhip/pruebas/medir_html.py <puerto>        # el turno de cada página y su HTML, para verlo en un navegador
```

Todas tienen que terminar con 0 diferencias. Para ver la web: `python Prj4_Bullwhip/herramientas/servir.py` y http://127.0.0.1:8790.
