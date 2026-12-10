# Prj4_Bullwhip · notas técnicas

Piezas que generan el juego: el motor de referencia, la mejor partida, los datos de la web (`../docs/`) y el informe `../Prj4_Bullwhip.pbip`. Para la visión general, ver el [README principal](../README.md); para cambiarlo con un agente de IA, la [guía para agentes](../AGENTS.md).

## Regenerar

Con Python 3.11 o posterior. Cada script encuentra sus rutas solo, así que se puede lanzar desde cualquier carpeta:

```
python herramientas/mejor_partida.py [--segundos 45] [--procesos 24]   # necesita numpy y numba
python herramientas/generar_web.py                                      # → docs/js/escenario.js
python powerbi/construir_pbip.py                                        # → modelo e informe
python powerbi/validar_pbir.py                                          # esquemas de Microsoft (jsonschema, referencing)
python herramientas/imagen_og.py                                        # → docs/og.png
python herramientas/servir.py [puerto]                                  # la web en http://127.0.0.1:8790
```

`construir_pbip.py` reescribe el modelo y las páginas enteros: lánzalo con Power BI Desktop cerrado, porque si Desktop guarda después, pisa lo escrito. En el informe no hay nada hecho a mano.

## El motor

`motor/motor.py` es la fuente de verdad, y `motor/escenario.json`, el reto. Cada semana, en este orden:

1. Llega el camión que salió hace 2 semanas (`plazo_camion`).
2. Llega el pedido del cliente: a la tienda, la demanda de esa semana; a los demás, lo que pidió su cliente la semana anterior.
3. Cada eslabón sirve `min(stock, pendientes + pedido nuevo)`. Lo que no sirve queda pendiente. Lo servido sale en camión hacia su cliente. La fábrica recibe entero lo que pidió a producción, con el mismo plazo que los demás.
4. Coste: `stock × 1 € + pendientes × 3 €`.
5. Cada eslabón pide: el jugador, lo que quiera (de 0 a 99 en la web y de 0 a 48 en Power BI); los bots, con su regla.

Al empezar, cada eslabón tiene 12 cajas, dos camiones en ruta de 10 y un pedido de 10 en el correo.

**Los bots** siguen una regla de anclaje y ajuste, el tipo de regla con el que Sterman (1989) describe a los participantes de su experimento. Los parámetros son propios:

```
previsión = previsión + 0,4 × (lo que le piden − previsión)
pedido    = previsión + 0,35 × (12 − (stock − pendientes)) + 0,35 × 0,3 × (2 × previsión − en camino)
```

«En camino» son los camiones en ruta más lo que le debe su proveedor. El pedido se redondea con `floor(x + 0,5)` y nunca baja de 0. Lo que falta en camino pesa solo un 30 % de lo que pesa el hueco del stock, así que piden de más cuando el stock baja y dejan de pedir cuando llega todo junto: ahí nace el latigazo.

**Variantes** para la página de análisis (el reto oficial no las usa): otro plazo de camión, con un camión inicial por semana de plazo, y `bot.prevision_con_demanda`, con la que los bots prevén con la venta real de la tienda en vez de con lo que les piden.

## La mejor partida

`herramientas/mejor_partida.py` busca, para cada papel, la secuencia de 24 pedidos de menor coste sabiendo la demanda y cómo deciden los bots:
- una simulación compilada con numba, de unos microsegundos por partida;
- búsqueda local iterada con 24 arranques en paralelo (45 s por papel): cambia el pedido de una semana, mueve cajas de una semana a otra, perturba al azar y vuelve a mejorar;
- entre partidas de igual coste, se queda con la que más se parece a «pedir lo que te piden», para que se lea bien (lo que se pide en las tres últimas semanas ya no cambia el coste);
- al final vuelve a jugar cada secuencia con `motor.py` y comprueba el coste.

Resultado: 53 € (tienda), 63 € (mayorista), 61 € (distribuidor) y 38 € (fábrica), en `motor/mejor_partida.json`. Como programa lineal entero (HiGHS), en 4 minutos no bajó de 300 € en la tienda, así que no hay demostración de óptimo: el juego dice «la mejor partida que ha encontrado el ordenador» y celebra que alguien la bata.

## La web

`docs/` es una web estática sin librerías ni compilación, con módulos de JavaScript:

| Archivo | Qué hace |
|---|---|
| `js/motor.js` | El motor, traducido de `motor.py` línea a línea. |
| `js/escenario.js` | El reto y las referencias de cada papel. Lo genera `generar_web.py`: no se edita a mano. |
| `js/app.js` | Pantallas (inicio, partida, resultado y reglas), teclado, nota y partida guardada en `localStorage`. |
| `js/textos.js` | Todos los textos, en español y en inglés. |
| `js/graficos.js` | Gráficos en SVG: saldo de cajas, ¿amplificas?, tus pedidos, pedido más alto de cada eslabón y la cadena destapada. |
| `js/compartir.js` | Imagen de 1080 × 1350 con el resultado, menú de compartir del sistema, copiar el texto y descargar. |

Para hacer capturas sin tocar la partida guardada, la web acepta `?demo=2:11` (distribuidor en la semana 11, con los pedidos de un bot) y `?demo=resultado:2` (el resultado del distribuidor pidiendo lo que le piden). `herramientas/capturas.py` las hace con Microsoft Edge sin ventana.

## El informe de Power BI

### Jugar sin estado

DAX no guarda nada entre clics, pero los segmentadores sí. El juego se apoya en eso:
- **Tablas** (todas calculadas): `Página` (semanas 1 a 24), `Pedido S01` … `Pedido S24` (cajas de 0 a 48), `Mejor partida` y `Escenarios`. Esta última es la cadena de bots en los cinco escenarios, calculada en Python al generar el informe.
- **`Papel`** es un grupo de cálculo con los cuatro papeles, de la fábrica a la tienda, como en la lista de la portada. Lo guarda un segmentador oculto, sincronizado en todas las páginas. En la portada lo fijan cuatro botones invisibles, uno encima de cada fila de la lista, que aplican el marcador de su papel (`bmPapelFabrica` … `bmPapelTienda`), como el escenario de Torre Control. Un segmentador transparente encima de la lista no servía: sus cuatro casillas estaban en una fila, no una debajo de otra, y al pulsar marcaba otro papel o no cambiaba. Por qué es un grupo de cálculo, en el punto 4 de «Rendimiento».
- **Una página por semana** (`semana01` … `semana24`), que filtra su semana en `Página`.
- **El teclado** de cada semana es un segmentador de botones de 7 × 7, en cuadrícula (`layout.orientation` 0: el 2 es una fila) y con 2 px de margen en cada botón para que quepan dos cifras. Los 24 están en todas las páginas, ocultos menos el de la semana y sincronizados, así que lo elegido se conserva al cambiar de página. El teclado no filtra los visuales de su propia página (interacción «ninguna»): elegir un número solo cambia el rótulo de «Pedir».
- **«Pedir»** navega a `[Destino pedir]`: en blanco mientras no has elegido, lo que deja el botón apagado; luego, la semana siguiente o, en la 24, el resultado.
- **«Jugar como…»** aplica el marcador `bmNueva`, que solo afecta a los 24 teclados: los vacía y lleva a la semana 1.
- **`[Semana en juego]`** es la primera semana sin pedido (0 si no has empezado y 25 si has terminado). «Volver», desde las reglas o el análisis, lleva a ella.

### La simulación en DAX

`powerbi/dax.py` traduce `motor.py` literalmente, con el mismo orden de operaciones y el mismo redondeo, desenrollado para las 24 semanas:
- Cada eslabón y semana tiene una VAR para lo servido, el stock y lo pendiente; cada bot, además, una para la previsión y otra para el pedido. El pedido del jugador sale de su teclado.
- Hay una medida por papel (`[Simulación · Tienda]` …), con unas 450 VAR cada una, y `[Simulación]` elige la del papel con un SWITCH. Las tarjetas de las páginas no pasan por ese SWITCH: usan la simulación de su papel.
- La medida devuelve un texto `v|v|v…` con el stock, lo pendiente, lo servido y el pedido de cada semana y eslabón (384 valores). Las demás medidas lo leen con `PATHITEM`. Las llegadas, el pedido recibido, lo que viene en camino y el coste se deducen de esos cuatro.
- Los 24 pedidos entran como columnas de una tabla de una fila (`ROW`), y todo el cálculo va dentro de un `CONCATENATEX` sobre esa fila.

### Rendimiento: lo que se midió en Power BI Desktop

1. **«La consulta especificada es demasiado compleja».** Una primera versión con los cuatro papeles en una medida tenía 1.273 VAR. No fallaba por las VAR, sino por los unos 1.700 «&» seguidos del texto final. Se arregló concatenando en un árbol equilibrado.
2. **2,3 s por cálculo.** El coste venía de que las VAR dependían de segmentadores: la misma medida con constantes tardaba 20 ms.
3. **Papel fijo e iterador de una fila.** Con una medida por papel y los pedidos como columnas de una fila, el cálculo baja a 0,38 s, o 0,85 s a través del SWITCH. IF y SWITCH también preparan las ramas que no toman, así que el selector cuesta.
4. **Un visual por tarjeta y el papel como grupo de cálculo.** Cada tarjeta es su propio visual HTML con su medida, para poder moverla o cambiarla sin tocar las demás. La página de cada semana tiene 17, y 15 simulan la cadena. A través del SWITCH, cada una tardaba 1,1–1,25 s y el turno subía a 2,6–4 s. Por eso `Papel` es un grupo de cálculo: el papel elegido cambia la medida de cada tarjeta por su versión para ese papel (`… · Distribuidor`, en las carpetas «Por papel»), y Power BI solo prepara la cadena de ese papel. Cada tarjeta tarda 0,5–0,6 s y el turno, entre 1,2 s (semana 1) y unos 2 s (semana 24). El grupo cambia la medida del visual, no las que esta usa: por eso cada tarjeta tiene sus cuatro versiones (`medidas.variantes_por_papel`).
5. **Lo que no compensó.** Una sola simulación con el papel como dato tarda más del doble que la de papel fijo: el pedido del jugador deja de ser un dato suelto y toda la cadena queda enlazada. Cortar la cadena en tramos de 8 semanas ganaba como mucho un 15 %.
6. **Cuidado al probar.** Una consulta con 24 medidas encadenadas en `DEFINE` tumbó el motor de Desktop (msmdsrv). Las pruebas lanzan una consulta por partida.

### El HTML

Las páginas se dibujan con medidas que devuelven HTML y SVG para HTML Content Secure, la edición certificada del visual:
- Cada tarjeta es su propio visual HTML (`medidas.TARJETAS`). Su contenedor nativo pone el fondo, el borde de 1 px, las esquinas y la sombra, y el HTML, solo el contenido. Debajo, un visual de fondo por página dibuja el panel y la cabecera.
- La edición certificada limpia el HTML: solo admite las etiquetas y los atributos de su lista, y nada de `url()` externas ni scripts. El CSS va en un bloque `<style>` dentro de cada medida.
- El texto fijo va en literales DAX de 500 caracteres como mucho.
- Los números a la vista se escriben con `FORMAT(x, "0")`. Dentro de SVG o CSS, con `FORMAT(x, "0.0", "en-US")`, porque la coma decimal no vale ahí.
- Encima de las pastillas de navegación y de las filas de la lista de papeles que dibuja el HTML hay botones nativos transparentes.

## Pruebas

| Script | Qué comprueba | Hoy |
|---|---|---|
| `pruebas/generar_vectores.py` | Genera `vectores.json` con 53 partidas del motor: la de los cuatro bots, el jugador típico y «pedir lo que te piden» en cada papel, 40 al azar (también con pedidos extremos) y la mejor partida de cada papel. | — |
| `pruebas/comprobar_motor.mjs` | La web frente al motor, semana a semana y eslabón a eslabón. | 46.056 valores iguales |
| `pruebas/comprobar_dax_en_python.py` | El DAX traducido a Python (las VAR y las lecturas de las páginas), sin abrir Power BI. | 44.928 valores iguales |
| `pruebas/comprobar_dax.py <puerto>` | El DAX de verdad, en Power BI Desktop: una consulta por partida, con los pedidos aplicados con `TREATAS`. | 40 partidas iguales |
| `pruebas/comprobar_grupo_papel.py <puerto>` | El grupo de cálculo `Papel`: cada tarjeta que simula, a través del grupo frente a la tarjeta genérica (con el SWITCH), en las semanas 1, 11 y 24 y en el resultado, con los cuatro papeles. | 208 tarjetas iguales |
| `pruebas/medir_html.py <puerto> [carpeta] [repeticiones]` | Mide el turno (todas las medidas HTML de una página a la vez, como al dibujarla Desktop) y guarda cada página compuesta, para verla en el navegador sin capturar la pantalla. | 1,2–2 s por semana |
| `powerbi/validar_pbir.py` | Los JSON del informe frente a los esquemas públicos de Microsoft. | 0 errores |

`comprobar_dax.py` solo prueba las partidas con pedidos de 0 a 48, que es lo que permite el teclado del informe. El puerto de Desktop lo da DAX Studio o el servidor MCP de Power BI. `herramientas/consultar_dax.ps1` lanza las consultas con la biblioteca ADOMD que trae Desktop, sin tocar el informe.
