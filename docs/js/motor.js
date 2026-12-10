// Motor de Bullwhip: las reglas del juego. Es una traducción literal de Prj4_Bullwhip/motor/motor.py
// (mismo orden de operaciones, mismo redondeo) y se comprueba contra él con Prj4_Bullwhip/pruebas/comprobar_motor.mjs.
//
// Eslabones: 0 tienda, 1 mayorista, 2 distribuidor, 3 fábrica. Cada semana, en este orden:
//   1. llega el camión que salió hace 2 semanas;
//   2. llega el pedido del cliente (a la tienda, la demanda; a los demás, lo que pidió su cliente la semana anterior);
//   3. cada eslabón sirve lo que puede y lo demás queda pendiente; la fábrica recibe de producción lo que pidió;
//   4. coste: stock × 1 € + pendientes × 3 €;
//   5. cada eslabón pide a su proveedor (el jugador, lo que quiera; los bots, con su regla).

export const N = 4;
export const PAPELES = ['tienda', 'mayorista', 'distribuidor', 'fabrica'];

export const redondear = x => Math.floor(x + 0.5);

export class Cadena {
  constructor(esc, papel = null) {
    this.esc = esc;
    this.papel = papel;
    this.T = esc.semanas;
    this.t = 0;
    this.stock = Array(N).fill(esc.stock_inicial);
    this.pend = Array(N).fill(0);
    this.camiones = Array.from({ length: N }, () => [...esc.camiones_iniciales]);
    this.correo = Array(N).fill(esc.pedido_inicial);
    this.prevision = Array(N).fill(esc.bot.prevision_inicial);
    this.costeTotal = Array(N).fill(0);
    this.entrante = Array(N).fill(0);
    this.fin = false;
    this.hist = {};
    for (const k of ['llega', 'entrante', 'servido', 'stock', 'pend', 'coste', 'enCamino', 'teDebe', 'pedido']) {
      this.hist[k] = Array.from({ length: N }, () => []);
    }
    this._procesarSemana();
  }

  // Lo que pasa en la semana antes de decidir.
  _procesarSemana() {
    const e = this.esc;
    this.t += 1;
    const llega = this.camiones.map(c => c.shift());
    for (let i = 0; i < N; i++) this.stock[i] += llega[i];
    const entrante = [e.demanda[this.t - 1]];
    for (let i = 1; i < N; i++) entrante.push(this.correo[i - 1]);
    const servido = Array(N).fill(0);
    for (let i = 0; i < N; i++) {
      const quiere = this.pend[i] + entrante[i];
      const s = Math.min(this.stock[i], quiere);
      servido[i] = s;
      this.stock[i] -= s;
      this.pend[i] = quiere - s;
    }
    for (let i = 1; i < N; i++) this.camiones[i - 1].push(servido[i]);
    this.camiones[N - 1].push(this.correo[N - 1]);   // producción sirve entero lo que pidió la fábrica
    this.entrante = entrante;
    const h = this.hist;
    for (let i = 0; i < N; i++) {
      const coste = this.stock[i] * e.coste_stock + this.pend[i] * e.coste_pendiente;
      this.costeTotal[i] += coste;
      h.llega[i].push(llega[i]);
      h.entrante[i].push(entrante[i]);
      h.servido[i].push(servido[i]);
      h.stock[i].push(this.stock[i]);
      h.pend[i].push(this.pend[i]);
      h.coste[i].push(coste);
      h.enCamino[i].push(this.enCamino(i));
      h.teDebe[i].push(i + 1 < N ? this.pend[i + 1] : 0);
    }
  }

  // Lo pedido y aún no recibido: camiones en ruta + lo que su proveedor le debe.
  enCamino(i) {
    return this.camiones[i][0] + this.camiones[i][1] + (i + 1 < N ? this.pend[i + 1] : 0);
  }

  // Regla de los bots: previsión suavizada + parte del hueco de stock + parte menor de lo que falta en camino.
  pedidoBot(i) {
    const b = this.esc.bot;
    const prev = this.prevision[i] + b.suavizado * (this.entrante[i] - this.prevision[i]);
    this.prevision[i] = prev;
    const neto = this.stock[i] - this.pend[i];
    const a = b.ajuste_stock, be = b.peso_camino, s = b.stock_objetivo;
    const o = prev + a * (s - neto) + a * be * (2 * prev - this.enCamino(i));
    return Math.max(0, redondear(o));
  }

  // La decisión de la semana actual. Devuelve la propia cadena.
  pedir(pedidoJugador = null) {
    if (this.fin) throw new Error('La partida ya ha terminado');
    const nuevos = [];
    for (let i = 0; i < N; i++) {
      let o;
      if (i === this.papel) {
        o = Math.trunc(Number(pedidoJugador));
        if (!(o >= 0 && o <= this.esc.pedido_maximo)) throw new Error(`Pedido fuera de rango: ${pedidoJugador}`);
      } else {
        o = this.pedidoBot(i);
      }
      nuevos.push(o);
      this.hist.pedido[i].push(o);
    }
    this.correo = nuevos;
    if (this.t === this.T) this.fin = true;
    else this._procesarSemana();
    return this;
  }

  // Pedidos que ya ha hecho el jugador (para guardar y reanudar la partida).
  pedidosJugador() {
    return this.papel === null ? [] : [...this.hist.pedido[this.papel]];
  }

  static desdePedidos(esc, papel, pedidos) {
    const c = new Cadena(esc, papel);
    for (const o of pedidos) { if (c.fin) break; c.pedir(o); }
    return c;
  }
}

// Partida completa con los pedidos del jugador (uno por semana).
export function jugar(esc, papel, pedidos) {
  const c = new Cadena(esc, papel);
  for (let t = 0; t < esc.semanas; t++) c.pedir(papel === null ? null : pedidos[t]);
  return c;
}

// Partida completa con una regla del jugador: regla(cadena, papel) -> pedido.
export function jugarRegla(esc, papel, regla) {
  const c = new Cadena(esc, papel);
  while (!c.fin) c.pedir(papel === null ? null : regla(c, papel));
  return c;
}

export const reglaBot = (c, i) => c.pedidoBot(i);
export const reglaPasar = (c, i) => c.entrante[i];
