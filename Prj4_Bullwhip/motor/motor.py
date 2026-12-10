"""Motor de referencia de Bullwhip: las reglas del juego en Python.

Es la fuente de verdad. La web (docs/js/motor.js) y el informe de Power BI (DAX) siguen estas mismas reglas
y se comprueban contra lo que da este archivo (Prj4_Bullwhip/pruebas).

La cadena tiene cuatro eslabones: 0 tienda, 1 mayorista, 2 distribuidor, 3 fábrica.
Cada semana, en este orden:
  1. Llega el camión que salió hace `plazo_camion` semanas.
  2. Llega el pedido del cliente: a la tienda, la demanda de esa semana; a los demás, lo que pidió su cliente
     la semana anterior.
  3. Cada eslabón sirve lo que puede: min(stock, pendientes + pedido nuevo). Lo que no sirve queda pendiente.
     Lo servido sale en camión hacia su cliente. La fábrica recibe de producción, entero, lo que pidió la semana
     anterior (mismo plazo que los demás: llega 3 semanas después de pedirlo).
  4. Coste: stock * coste_stock + pendientes * coste_pendiente.
  5. Cada eslabón pide a su proveedor: el jugador lo que quiera; los bots, con su regla.

Regla de los bots (anclaje y ajuste, como en Sterman 1989): previsión suavizada de lo que les piden, más una parte
del hueco hasta su stock objetivo, más una parte aún menor de lo que falta en camino (el objetivo de lo que viene en
camino es plazo_camion × previsión). Redondeo floor(x + 0.5) y nunca por debajo de cero.

Variantes para la página de análisis del informe (el reto oficial no las usa):
- plazo_camion distinto de 2 (camiones_iniciales lleva un camión por semana de plazo);
- bot.prevision_con_demanda = true: los bots prevén con la venta real de la tienda en vez de con lo que les piden.

Solo biblioteca estándar.
"""
import json
import math
import os

RUTA_ESCENARIO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "escenario.json")
N = 4
NOMBRES = ["Tienda", "Mayorista", "Distribuidor", "Fábrica"]


def cargar_escenario(ruta=RUTA_ESCENARIO):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def redondear(x):
    return int(math.floor(x + 0.5))


class Cadena:
    """Una partida. `papel` es el eslabón del jugador (0–3) o None si los cuatro son bots."""

    def __init__(self, esc, papel=None):
        self.esc = esc
        self.papel = papel
        self.T = esc["semanas"]
        self.L = len(esc["camiones_iniciales"])
        assert self.L == esc["plazo_camion"], "camiones_iniciales tiene que llevar un camión por semana de plazo"
        self.t = 0
        self.stock = [esc["stock_inicial"]] * N
        self.pend = [0] * N
        self.camiones = [list(esc["camiones_iniciales"]) for _ in range(N)]
        self.correo = [esc["pedido_inicial"]] * N          # pedidos de la semana anterior, aún sin recibir
        self.prevision = [float(esc["bot"]["prevision_inicial"])] * N
        self.coste_total = [0] * N
        self.fin = False
        campos = ("llega", "entrante", "servido", "stock", "pend", "coste", "en_camino", "te_debe", "pedido")
        self.hist = {k: [[] for _ in range(N)] for k in campos}
        self._procesar_semana()

    # --- lo que pasa en la semana antes de decidir
    def _procesar_semana(self):
        e = self.esc
        self.t += 1
        llega = [self.camiones[i].pop(0) for i in range(N)]
        for i in range(N):
            self.stock[i] += llega[i]
        entrante = [e["demanda"][self.t - 1]] + [self.correo[i - 1] for i in range(1, N)]
        servido = [0] * N
        for i in range(N):
            quiere = self.pend[i] + entrante[i]
            s = min(self.stock[i], quiere)
            servido[i] = s
            self.stock[i] -= s
            self.pend[i] = quiere - s
        for i in range(1, N):
            self.camiones[i - 1].append(servido[i])
        self.camiones[N - 1].append(self.correo[N - 1])  # producción sirve entero lo que pidió la fábrica
        self.entrante = entrante
        for i in range(N):
            coste = self.stock[i] * e["coste_stock"] + self.pend[i] * e["coste_pendiente"]
            self.coste_total[i] += coste
            h = self.hist
            h["llega"][i].append(llega[i])
            h["entrante"][i].append(entrante[i])
            h["servido"][i].append(servido[i])
            h["stock"][i].append(self.stock[i])
            h["pend"][i].append(self.pend[i])
            h["coste"][i].append(coste)
            h["en_camino"][i].append(self.en_camino(i))
            h["te_debe"][i].append(self.pend[i + 1] if i + 1 < N else 0)

    def en_camino(self, i):
        """Lo pedido y aún no recibido: camiones en ruta + lo que su proveedor le debe."""
        return sum(self.camiones[i]) + (self.pend[i + 1] if i + 1 < N else 0)

    def pedido_bot(self, i):
        b = self.esc["bot"]
        senal = self.entrante[0] if b.get("prevision_con_demanda") else self.entrante[i]
        prev = self.prevision[i] + b["suavizado"] * (senal - self.prevision[i])
        self.prevision[i] = prev
        neto = self.stock[i] - self.pend[i]
        a, be, s = b["ajuste_stock"], b["peso_camino"], b["stock_objetivo"]
        o = prev + a * (s - neto) + a * be * (self.L * prev - self.en_camino(i))
        return max(0, redondear(o))

    # --- la decisión de la semana
    def pedir(self, pedido_jugador=None):
        if self.fin:
            raise RuntimeError("La partida ya ha terminado")
        nuevos = []
        for i in range(N):
            if i == self.papel:
                o = int(pedido_jugador)
                if o < 0 or o > self.esc["pedido_maximo"]:
                    raise ValueError(f"Pedido fuera de rango: {o}")
            else:
                o = self.pedido_bot(i)
            nuevos.append(o)
            self.hist["pedido"][i].append(o)
        self.correo = nuevos
        if self.t == self.T:
            self.fin = True
        else:
            self._procesar_semana()


def jugar(esc, papel, pedidos):
    """Partida completa con una lista de pedidos del jugador (uno por semana)."""
    c = Cadena(esc, papel)
    for t in range(esc["semanas"]):
        c.pedir(pedidos[t] if papel is not None else None)
    return c


def jugar_regla(esc, papel, regla):
    """Partida completa con una regla del jugador: regla(cadena, papel) -> pedido."""
    c = Cadena(esc, papel)
    while not c.fin:
        c.pedir(regla(c, papel) if papel is not None else None)
    return c


def regla_bot(c, i):
    """El «jugador típico»: la misma regla que los bots, en el puesto del jugador."""
    return c.pedido_bot(i)


def regla_pasar(c, i):
    """Pedir exactamente lo que te piden."""
    return c.entrante[i]
