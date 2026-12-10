# Latigazo · el juego del efecto látigo, en la web y dentro de Power BI

**Un juego de cadena de suministro. Llevas la tienda, el mayorista, el distribuidor o la fábrica y cada semana decides cuántas cajas pides. El cliente apenas cambia lo que compra, pero aguas arriba los pedidos se disparan y luego se hunden. Se juega en el navegador y también dentro de Power BI.**

Juego original con datos ficticios. Construido con IA (Claude) como compañero de desarrollo. Forma parte de una serie de proyectos con Power BI, tras [el almacén isométrico](https://github.com/santiagomoya1d-dotcom/powerbi-almacen-isometrico) y [la torre de control global](https://github.com/santiagomoya1d-dotcom/powerbi-torre-control-global).

**Juega en el navegador, sin instalar nada: [santiagomoya1d-dotcom.github.io/powerbi-latigazo](https://santiagomoya1d-dotcom.github.io/powerbi-latigazo/).** Funciona en el móvil y en el ordenador, en español y en inglés. Son 24 semanas, unos 3 minutos.

![Una partida en la semana 11, jugando como distribuidor: stock, lo que debes, el coste, el saldo de cajas, los movimientos de la semana, lo que viene en camino y el pedido que vas a hacer](docs/captura-latigazo.webp)

> **English summary.** Latigazo ("whiplash") is an original supply chain game about the bullwhip effect, playable in the browser and inside Power BI. You run one link of a four-link chain (store, wholesaler, distributor or factory) and the other three are bots. Every week you decide how many boxes to order, and what you order arrives three weeks later. Every box in stock costs €1 a week and every box you owe costs €3 a week. Customer demand moves from 10 to about 12 boxes a week and nothing else changes, yet with four bots the factory's orders swing between 0 and 30. At the end you see your cost against the best game the computer found (knowing future demand) and against a typical player (a bot in your seat), as a score from 0 to 100, and the whole chain is revealed. The web version is plain JavaScript with no libraries (about 110 KB), mobile first, in Spanish and English. The Power BI version runs the same game with native slicers, buttons and bookmarks plus HTML Content Secure, a Microsoft-certified visual: one page per week, a keypad slicer per week, and DAX that re-simulates the whole chain from your orders on every turn (about 1.2 to 2 s). Every card is a visual of its own, and the role is a calculation group, so Power BI only computes the chain of the role you play. An analysis page runs the all-bot chain in five scenarios: the official one, a shorter and a longer lead time, shared sales data and flat demand. Both versions are checked against the same Python reference engine and give the same values, week by week. The report is stored as code (PBIP / PBIR / TMDL) and is generated entirely by a Python script. AI agents get instructions in `AGENTS.md`.

![Tres pantallas en el móvil: elegir papel, una semana de la partida con el teclado para pedir y el resultado con la nota](docs/captura-movil.webp)

---

## Cómo se juega

- **La cadena:** fábrica → distribuidor → mayorista → tienda → cliente. Llevas un eslabón y los otros tres son bots. La fábrica pide a producción, que nunca falla.
- **Cada semana, en este orden:**
  1. llega el camión que pediste hace 3 semanas, si tu proveedor tenía;
  2. llega el pedido de tu cliente (en la tienda, lo que compran los clientes);
  3. sirves lo que puedes; lo que falta queda pendiente y lo sirves en cuanto puedas;
  4. pagas 1 € por caja en tu almacén y 3 € por caja que debes;
  5. haces tu pedido: tarda 1 semana en llegar a tu proveedor y su camión, 2 en llegar a ti.
- **Qué ves:** solo lo tuyo (tu stock, lo que debes, lo que te piden y lo que viene en camino). La cadena entera se destapa al final.
- **La demanda** es la misma para todos, para que las partidas se puedan comparar. El cliente compra unas 10 cajas a la semana y, desde la semana 5, entre 11 y 13 (12 de media).
- **El objetivo:** gastar lo menos posible en 24 semanas.

## La nota

Al final ves tu coste frente a dos referencias de tu mismo papel:
- **la mejor partida**, la de menor coste que ha encontrado el ordenador sabiendo de antemano la demanda y cómo deciden los bots (es la mejor encontrada, no una óptima demostrada);
- **el jugador típico**, que es un bot en tu puesto.

La nota va de 0 a 100: `100 × (típico − tu coste) ÷ (típico − mejor)`, sin bajar de 0 ni pasar de 100. Un 0 es jugar como el jugador típico (o peor) y un 100, igualar o batir la mejor partida.

| Papel | Dificultad | Mejor partida | Jugador típico | Pedir lo mismo que te piden |
|---|---|---:|---:|---:|
| Tienda | Fácil | 53 € | 257 € | 177 € · nota 39 |
| Mayorista | Media | 63 € | 243 € | 163 € · nota 44 |
| Distribuidor | Difícil | 61 € | 494 € | 339 € · nota 36 |
| Fábrica | Muy difícil | 38 € | 797 € | 646 € · nota 20 |

## El latigazo, en cifras

Con los cuatro eslabones en manos de los bots:

- El cliente pide entre 9 y 13 cajas a la semana. La tienda pide entre 9 y 14; el mayorista, entre 8 y 17; el distribuidor, entre 0 y 22, y la fábrica, entre 0 y 30.
- La variación de los pedidos (su varianza) frente a la del cliente se multiplica por 1,7 en la tienda, por 6,9 en el mayorista, por 41 en el distribuidor y por 92,5 en la fábrica.
- La fábrica, que pedía 10 cajas, llega a pedir 30 en las semanas 13 y 14. Después se pasa las 6 últimas semanas sin pedir nada.
- La cadena empieza con 48 cajas en stock, 12 por eslabón. En la semana 20 tiene 145, para un cliente que compra unas 12 a la semana.
- La cadena gasta 1.791 € en las 24 semanas.

La página «Análisis» del informe de Power BI repite la cadena de bots en cinco escenarios:

| Escenario | Pedidos de la fábrica | Variación frente al cliente | Coste de la cadena |
|---|---:|---:|---:|
| Reto oficial (camión de 2 semanas) | de 0 a 30 | ×92,5 | 1.791 € |
| Camión de 1 semana | de 7 a 20 | ×13,3 | 1.084 € |
| Camión de 3 semanas | de 0 a 46 | ×217,7 | 3.202 € |
| Venta real compartida | de 10 a 16 | ×3,8 | 975 € |
| Demanda sin cambios | 10 todas las semanas | — | 1.152 € |

- **Venta real compartida:** cada eslabón hace su previsión con lo que vende la tienda, en vez de con el pedido que le llega.
- **Demanda sin cambios:** el cliente compra siempre 10 cajas. Nadie se mueve y el coste es solo el del stock inicial (12 cajas × 4 eslabones × 24 semanas).

## Cómo está hecho

| Capa | Herramienta | Qué hace |
|---|---|---|
| Reglas | Python | `motor.py` es la fuente de verdad: la cadena, los bots y los costes. La web y el informe se comprueban contra él. |
| Bots | Anclaje y ajuste | Cada bot prevé con una media suavizada de lo que le piden, corrige a medias el hueco de stock y solo cuenta una parte de lo que ya viene en camino. Es el tipo de regla con el que Sterman (1989) describe las decisiones de los participantes de su experimento. Los parámetros son propios. |
| Mejor partida | Python con numba | Búsqueda local iterada sobre una simulación compilada, con 24 arranques en paralelo por papel. Es la mejor que se ha encontrado, no una óptima demostrada. |
| Web | JavaScript sin librerías, GitHub Pages | Unos 110 KB, pensada primero para el móvil, en español e inglés. Guarda la partida en el navegador y al final crea una imagen de 1080 × 1350 para compartir el resultado. |
| Power BI | DAX, segmentadores, botones y marcadores nativos, HTML Content Secure (visual certificado) | 28 páginas: inicio, una por semana, resultado, reglas y análisis. El teclado de cada semana es un segmentador de botones de 0 a 48. «Pedir» lleva a la página siguiente con un destino condicional y está apagado mientras no elijas. El papel se elige con cuatro botones, cada uno con su marcador, y «Jugar» es otro marcador, que vacía los teclados. DAX no guarda nada entre clics: cada página vuelve a simular las 24 semanas de la cadena con tus pedidos. Cada tarjeta es su propio visual con su medida, y el papel es un grupo de cálculo, para que Power BI solo calcule la cadena de tu papel. Cada turno tarda entre 1,2 s (semana 1) y unos 2 s (semana 24). |
| Informe como código | PBIP / PBIR / TMDL | Lo genera entero un script de Python: 28 tablas calculadas (no hay archivos de datos), un grupo de cálculo, 143 medidas y 1.223 objetos visuales. Se valida contra los esquemas JSON públicos de Microsoft. |
| Pruebas | Python y Node | La web da lo mismo que el motor en 53 partidas (46.056 valores). El DAX, traducido a Python, coincide en 44.928 valores. En Power BI Desktop, 40 partidas dan lo mismo que el motor. |
| Diseño | Tema claro | Panel esmerilado con tarjetas blancas, azulejos de color, gráficos con degradado y pastilla, una tarjeta naranja para lo importante y botón negro. Letra Segoe UI Variable (en Windows 11; en otros sistemas, la del sistema). |

Las decisiones de diseño del DAX, el rendimiento y las pruebas están en las [notas técnicas](Prj4_Latigazo/README.md).

## Jugar en Power BI

Necesitas Power BI Desktop para Windows (versión de agosto de 2026 o posterior) y conexión a internet al abrir el informe.

1. **Descarga o clona el repositorio y abre `Prj4_Latigazo.pbip`.** No hay datos que cargar ni que actualizar, porque todas las tablas son calculadas.
2. **Elige papel** en la lista de la página de inicio y pulsa «Jugar como…».
3. **Cada semana**, elige en el teclado cuántas cajas pides (de 0 a 48) y pulsa «Pedir». La página tarda entre 1,2 y 2 s en recalcular.
4. **Botones.** En Power BI Desktop, la lista de papeles, «Jugar como…», «Pedir» y el resto de botones se pulsan con **Ctrl + clic**; publicado en el servicio, con un clic normal. El teclado responde a un clic normal.
5. **Al final** ves el resultado con tu nota y la cadena destapada. Desde ahí se llega al análisis por escenarios.
6. **Objeto visual.** HTML Content Secure está certificado por Microsoft. Power BI lo descarga de AppSource al abrir el informe, así que también funciona donde el administrador solo permite visuales certificados. Si no se dibuja, revisa la conexión; en el trabajo, puede que tu organización bloquee los visuales de AppSource.

## Cambiar el reto y reconstruir

Todo el reto está en [`Prj4_Latigazo/motor/escenario.json`](Prj4_Latigazo/motor/escenario.json): la demanda, los plazos, los costes, el stock inicial y los parámetros de los bots. Después de cambiarlo, reconstruye con Python 3.11 o posterior (la mejor partida necesita `numba` y `numpy`; lo demás, solo la biblioteca estándar):

```
cd Prj4_Latigazo
python herramientas/mejor_partida.py      # la mejor partida de cada papel (unos minutos)
python herramientas/generar_web.py        # el reto y las referencias de la web
python powerbi/construir_pbip.py          # el informe entero (con Power BI Desktop cerrado)
python herramientas/imagen_og.py          # la imagen para los enlaces (usa Microsoft Edge sin ventana)
```

Para jugar a la web en local: `python herramientas/servir.py` y abre http://127.0.0.1:8790.

Para comprobar que todo sigue dando lo mismo (Node 18 o posterior para la web):

```
python pruebas/generar_vectores.py
node pruebas/comprobar_motor.mjs           # la web frente al motor
python pruebas/comprobar_dax_en_python.py  # el DAX, traducido a Python, frente al motor
python pruebas/comprobar_dax.py <puerto>   # el DAX de verdad, con el informe abierto en Power BI Desktop
python pruebas/comprobar_grupo_papel.py <puerto>   # cada tarjeta, igual a través del grupo de cálculo Papel
```

Si se lo pides a un agente de IA, [`AGENTS.md`](AGENTS.md) le dice qué tocar y cómo comprobarlo.

## Estructura

```
Prj4_Latigazo.pbip                  el juego en Power BI (ábrelo con Power BI Desktop)
Prj4_Latigazo.Report/               28 páginas en PBIR, los marcadores y el tema (lo genera construir_pbip.py)
Prj4_Latigazo.SemanticModel/        modelo en TMDL: 28 tablas calculadas, un grupo de cálculo y 143 medidas (también generado)
Prj4_Latigazo/
  motor/                            reglas de referencia (motor.py), reto (escenario.json) y mejor partida
  herramientas/                     mejor partida, datos de la web, servidor local, capturas e imagen para enlaces
  powerbi/                          generador del informe: simulación en DAX, medidas y HTML, tema
  pruebas/                          comprobaciones de la web y del DAX contra el motor
docs/                               la web (la publica GitHub Pages)
AGENTS.md                           guía para agentes de IA (CLAUDE.md la importa)
```

## Aviso

Latigazo es un juego original: las reglas, los textos, las cifras y el diseño son propios. Las cajas, los costes y la demanda son ficticios y no representan a ninguna empresa. Los bots siguen un tipo de regla descrito en la literatura, con parámetros propios; no reproducen datos de ningún experimento.

## Referencias

- Forrester, J. W. (1961). *Industrial Dynamics*. MIT Press.
- Sterman, J. D. (1989). «Modeling Managerial Behavior: Misperceptions of Feedback in a Dynamic Decision Making Experiment». *Management Science*, 35(3), 321–339.
- Lee, H. L., Padmanabhan, V. y Whang, S. (1997). «Information Distortion in a Supply Chain: The Bullwhip Effect». *Management Science*, 43(4), 546–558.
- Lee, H. L., Padmanabhan, V. y Whang, S. (1997). «The Bullwhip Effect in Supply Chains». *Sloan Management Review*, 38(3), 93–102.

## Créditos

- [HTML Content](https://github.com/dm-p/powerbi-visuals-html-content), de Daniel Marsh-Patrick (licencia MIT), en su edición certificada, HTML Content Secure.

## Licencia

Código, informe y textos: [MIT](LICENSE). HTML Content Secure no va en el repositorio: Power BI lo descarga de AppSource.

Autor: Santiago Moya.
