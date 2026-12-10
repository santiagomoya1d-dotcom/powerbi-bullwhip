// Latigazo · la web. Pantallas: inicio (elegir papel), reglas, partida y resultado.
// Todo el estado de la partida son los pedidos del jugador: se guardan en el navegador y la partida se rehace con el motor.
import { Cadena, PAPELES } from './motor.js';
import { ESCENARIO, REFERENCIAS } from './escenario.js';
import { TEXTOS } from './textos.js';
import * as G from './graficos.js';
import { compartir, copiar, descargarImagen, urlJuego } from './compartir.js';

const REPO = 'https://github.com/santiagomoya1d-dotcom/powerbi-latigazo';
const PREFIJO = 'latigazo.v1.';
const pantalla = document.getElementById('pantalla');
const pie = document.getElementById('pie');
const escritorio = matchMedia('(min-width: 1100px)');
const sinMovimiento = matchMedia('(prefers-reduced-motion: reduce)');

// ---------- guardado en el navegador ----------
const guardado = {
  leer(k, def) { try { const v = localStorage.getItem(PREFIJO + k); return v === null ? def : JSON.parse(v); } catch { return def; } },
  escribir(k, v) { try { localStorage.setItem(PREFIJO + k, JSON.stringify(v)); } catch { /* modo privado */ } },
  borrar(k) { try { localStorage.removeItem(PREFIJO + k); } catch { /* nada */ } }
};

const estado = {
  idioma: 'es',
  papelElegido: guardado.leer('papel', 2),
  cadena: null,
  pedido: ESCENARIO.pedido_inicial,
  ruta: 'inicio',
  vieneDe: 'inicio',
  antes: null,        // vista de la semana anterior, para animar las cifras
  nuevaBarra: false,
  revelar: false
};
let T_ = TEXTOS.es;

// ---------- utilidades ----------
const suma = a => a.reduce((x, y) => x + y, 0);
const fmtNum = n => new Intl.NumberFormat(T_.lang === 'es' ? 'es-ES' : 'en-GB').format(n);
const euros = n => new Intl.NumberFormat(T_.lang === 'es' ? 'es-ES' : 'en-GB', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 }).format(n);
const dec1 = n => new Intl.NumberFormat(T_.lang === 'es' ? 'es-ES' : 'en-GB', { maximumFractionDigits: 1 }).format(n);
const pre = () => (T_.lang === 'es' ? 'S' : 'W');
const limitar = v => Math.max(0, Math.min(ESCENARIO.pedido_maximo, Math.round(Number(v) || 0)));
const clave = () => PAPELES[estado.cadena.papel];

const ICONOS = {
  caja: '<path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z"/><path d="M3 7.5 12 12l9-4.5M12 12v9"/>',
  alerta: '<path d="M12 3.5 2.5 20h19z"/><path d="M12 10v4.5M12 17.2v.3"/>',
  euro: '<path d="M17.5 6.6A7 7 0 1 0 17.5 17.4"/><path d="M4 10.3h9.5M4 13.7h9.5"/>',
  monedas: '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v6c0 1.7 3.1 3 7 3s7-1.3 7-3V6"/><path d="M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6"/>',
  camion: '<path d="M2 6h11v9H2zM13 9h4l3 3v3h-7z"/><circle cx="6" cy="17.2" r="1.8"/><circle cx="16.5" cy="17.2" r="1.8"/>',
  recibo: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
  sale: '<path d="M7 17 17 7M9 7h8v8"/>',
  flecha: '<path d="M7 17 17 7M9 7h8v8"/>',
  arriba: '<path d="M12 19V5M6 11l6-6 6 6"/>',
  abajo: '<path d="M12 5v14M6 13l6 6 6-6"/>',
  reloj: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  ayuda: '<circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.5 2.5 0 0 1 4.8.9c0 1.8-2.4 2-2.4 3.7M12 17.2v.3"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.3"/>',
  candado: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  bombilla: '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
  grafico: '<path d="M4 19h16"/><path d="M6 15l4-4 3 3 5-6"/>',
  check: '<path d="M5 12.5 10 17l9-10"/>',
  atras: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
  reiniciar: '<path d="M4 12a8 8 0 1 0 2.4-5.7"/><path d="M4 4v4h4"/>',
  compartir: '<circle cx="18" cy="5.5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="18.5" r="2.5"/><path d="M8.3 10.8 15.7 6.7M8.3 13.2l7.4 4.1"/>',
  descargar: '<path d="M12 4v11M7 10.5 12 15.5l5-5"/><path d="M4.5 19.5h15"/>',
  copiar: '<rect x="8" y="8" width="12" height="12" rx="2.5"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
  fabrica: '<path d="M3 20V10l5 3V10l5 3V6h3V4h2v16z"/><path d="M7 17h2M11 17h2"/>',
  distribuidor: '<path d="M3 20V9l9-5 9 5v11"/><path d="M7 20v-7h10v7M7 15.5h10M7 18h10"/>',
  mayorista: '<path d="M3 20V10h18v10z"/><path d="M2 10l3-5h14l3 5"/><rect x="7" y="14" width="4" height="4"/><rect x="13" y="14" width="4" height="4"/>',
  tienda: '<path d="M4 10v10h16V10"/><path d="M3 10l2-6h14l2 6"/><path d="M10 20v-5h4v5"/>'
};
const ico = n => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONOS[n]}</svg>`;
const circulos = () => `<svg class="circulos" viewBox="0 0 300 220" preserveAspectRatio="none" aria-hidden="true"><circle cx="40" cy="0" r="70" fill="none" stroke="rgba(255,255,255,.18)"/><circle cx="40" cy="0" r="120" fill="none" stroke="rgba(255,255,255,.12)"/><circle cx="270" cy="160" r="90" fill="none" stroke="rgba(255,255,255,.14)"/><circle cx="270" cy="160" r="140" fill="none" stroke="rgba(255,255,255,.08)"/></svg>`;
const DIFICULTAD = { fabrica: 'mal', distribuidor: 'pend', mayorista: 'ambar', tienda: 'ok' };

// ---------- idioma ----------
function ponerIdioma(lang) {
  estado.idioma = lang === 'en' ? 'en' : 'es';
  T_ = TEXTOS[estado.idioma];
  document.documentElement.lang = estado.idioma;
  document.title = T_.titulo;
  guardado.escribir('idioma', estado.idioma);
}

// ---------- partida guardada ----------
function guardarPartida() {
  const c = estado.cadena;
  if (estado.demo) return;          // la partida de demostración no se guarda
  if (!c) { guardado.borrar('partida'); return; }
  guardado.escribir('partida', { papel: c.papel, pedidos: c.pedidosJugador() });
}

function cargarPartida() {
  const g = guardado.leer('partida', null);
  if (!g || typeof g.papel !== 'number' || !Array.isArray(g.pedidos)) return null;
  try { return Cadena.desdePedidos(ESCENARIO, g.papel, g.pedidos.map(limitar)); } catch { return null; }
}

function nuevaPartida(papel) {
  estado.demo = false;
  estado.cadena = new Cadena(ESCENARIO, papel);
  estado.pedido = ESCENARIO.pedido_inicial;
  estado.antes = null;
  estado.revelar = false;
  guardarPartida();
}

// ---------- rutas ----------
function ir(ruta) {
  if (location.hash !== '#' + ruta) location.hash = '#' + ruta;
  else pintar();
}

function rutaValida(r) {
  const c = estado.cadena;
  if (r === 'partida' && (!c || c.fin)) return c && c.fin ? 'resultado' : 'inicio';
  if (r === 'resultado' && (!c || !c.fin)) return c ? 'partida' : 'inicio';
  if (!['inicio', 'reglas', 'partida', 'resultado'].includes(r)) return 'inicio';
  return r;
}

addEventListener('hashchange', () => {
  const r = rutaValida(location.hash.slice(1));
  if (r !== estado.ruta && r !== 'reglas') estado.vieneDe = r;
  if (r === 'reglas' && estado.ruta !== 'reglas') estado.vieneDe = estado.ruta;
  estado.ruta = r;
  if (location.hash.slice(1) !== r) { history.replaceState(null, '', '#' + r); }
  pintar();
  window.scrollTo(0, 0);
});

// ---------- cabecera ----------
function cabecera(actual) {
  const c = estado.cadena;
  const enCurso = c && !c.fin, terminada = c && c.fin;
  const enlace = (r, texto, activo, bloqueado) =>
    `<a href="#${r}"${actual === r ? ' aria-current="page"' : ''}${bloqueado ? ' aria-disabled="true" tabindex="-1"' : ''}>${bloqueado ? ico('candado') : ''}${texto}</a>`;
  const avatar = enCurso || terminada ? `<span class="avatar t-${clave()}" title="${T_.papel[clave()]}">${ico(clave())}</span>` : '';
  return `<header class="cabecera">
    <a class="marca" href="#inicio">Latigazo</a>
    <nav class="nav" aria-label="Latigazo">
      ${enlace('partida', T_.nav.partida, true, !enCurso)}
      ${enlace('reglas', T_.nav.reglas, true, false)}
      ${enlace('resultado', T_.nav.resultado, true, !terminada)}
    </nav>
    <div class="acciones">
      <a class="icono-btn solo-movil" href="#reglas" aria-label="${T_.nav.reglas}">${ico('ayuda')}</a>
      <button class="icono-btn" data-accion="idioma" aria-label="${T_.otroIdiomaEtiqueta}" title="${T_.otroIdiomaEtiqueta}">${T_.otroIdioma}</button>
      ${enCurso ? `<button class="icono-btn" data-accion="nueva" aria-label="${T_.nueva}" title="${T_.nueva}">${ico('reiniciar')}</button>` : ''}
      ${avatar}
    </div>
  </header>`;
}

// ---------- inicio ----------
function pintarInicio() {
  const mejores = guardado.leer('mejores', {});
  const c = estado.cadena;
  const enCurso = c && !c.fin;
  const elegido = PAPELES[estado.papelElegido];
  const filas = [3, 2, 1, 0].map(p => {
    const k = PAPELES[p];
    const marcado = p === estado.papelElegido;
    return `<button class="mov" role="radio" aria-checked="${marcado}" data-accion="papel" data-papel="${p}">
      <span class="tile t-${k}">${ico(k)}</span>
      <span><div class="n">${T_.papel[k]}</div><div class="t">${T_.papelDesc[k]}</div>${mejores[k] !== undefined ? `<div class="mejor">${T_.tuMejor(euros(mejores[k]))}</div>` : ''}</span>
      <span style="display:flex;align-items:center"><span class="estado ${DIFICULTAD[k]}">${T_.dificultad[k]}</span><span class="radio-marca" aria-hidden="true"></span></span>
    </button>`;
  }).join('');
  pantalla.innerHTML = `<section class="panel inicio">
    ${cabecera('inicio')}
    <div class="cuerpo">
      <div>
        <h1>${T_.inicioTitulo}</h1>
        <div class="sub">${T_.inicioSub}</div>
        <div class="aviso reto">${circulos()}
          <span><span class="p">${ico('bombilla')}${T_.reto}</span></span>
          <div class="texto">${T_.retoTexto}</div>
        </div>
        <div class="pills"><span class="pill">${ico('reloj')}${T_.pillLlega}</span><span class="pill">${ico('euro')}${T_.pillCostes}</span></div>
      </div>
      <div>
        <div class="tarjeta papeles" role="radiogroup" aria-label="${T_.inicioTitulo}" style="overflow:hidden">
          <div class="banda"><span>${T_.cadenaBanda}</span><span>${T_.nPapeles}</span></div>
          ${filas}
        </div>
        <div class="acciones-inicio">
          ${enCurso ? `<button class="boton-blanco" data-accion="seguir">${T_.seguir(clave(), c.t)}</button>` : ''}
          <button class="boton-negro" data-accion="jugar">${T_.jugar(elegido)}</button>
          <div class="chico" style="text-align:center">${T_.mismaDemanda}</div>
        </div>
      </div>
    </div>
  </section>`;
}

// ---------- reglas ----------
function pintarReglas() {
  pantalla.innerHTML = `<section class="panel reglas">
    ${cabecera('reglas')}
    <h1>${T_.reglasTitulo}</h1>
    <p class="intro">${T_.reglasIntro}</p>
    <div class="rejilla">
      <div class="tarjeta"><h2>${T_.cicloTitulo}</h2><ol>${T_.ciclo.map(x => `<li><span>${x}</span></li>`).join('')}</ol></div>
      <div style="display:grid;gap:12px;align-content:start">
        <div class="tarjeta"><h2>${T_.objetivoTitulo}</h2><p>${T_.objetivo}</p></div>
        <div class="tarjeta"><h2>${T_.nieblaTitulo}</h2><p>${T_.niebla}</p></div>
        <div class="tarjeta"><h2>${T_.botsTitulo}</h2><p>${T_.bots}</p></div>
      </div>
    </div>
    <div class="volver-fila">
      <button class="boton-negro" data-accion="volver">${ico('atras')}${T_.volver}</button>
      ${!estado.cadena || estado.cadena.fin ? `<a class="boton-blanco" href="#inicio">${T_.empezar}</a>` : ''}
    </div>
  </section>`;
}

// ---------- partida ----------
function vista(c) {
  const p = c.papel, i = c.t - 1, h = c.hist;
  const ent = h.entrante[p];
  const ult4 = ent.slice(Math.max(0, ent.length - 4));
  return {
    t: c.t, T: c.T, k: PAPELES[p],
    stock: h.stock[p][i], debes: h.pend[p][i], costeSemana: h.coste[p][i], costeTotal: c.costeTotal[p],
    llegan: h.llega[p][i], lleganAntes: i > 0 ? h.llega[p][i - 1] : null,
    tePiden: ent[i], tePidenAntes: i > 0 ? ent[i - 1] : null,
    enviaste: h.servido[p][i], debias: h.servido[p][i] + h.pend[p][i],
    c1: c.camiones[p][0], c2: c.camiones[p][1], teDebe: h.teDebe[p][i],
    media: Math.round(suma(ult4) / ult4.length),
    pedidos: h.pedido[p].slice(),
    neto: h.stock[p].map((s, k) => s - h.pend[p][k]),
    servidoAcum: suma(h.servido[p]), pedidoAcum: suma(ent)
  };
}

function elegirAviso(v) {
  if (v.t >= v.T - 2) return { icono: 'alerta', html: T_.avisoFinal };
  if (v.debes > 0) return { icono: 'alerta', html: T_.avisoDebes(v.debes, v.k) };
  if (v.teDebe > 0) return { icono: 'alerta', html: T_.avisoTeDebe(v.teDebe, v.k) };
  if (v.t > 2 && v.stock > 2.5 * Math.max(1, v.media)) return { icono: 'bombilla', html: T_.avisoExceso(v.stock, Math.floor(v.stock / Math.max(1, v.media))) };
  if (v.t === 1) return { icono: 'bombilla', html: T_.avisoInicio };
  return { icono: 'bombilla', html: T_.avisoLlega(v.t + 3, v.k) };
}

// cifra que se anima desde el valor de la semana anterior
function cifra(valor, anterior, formato = 'num') {
  const texto = formato === 'euros' ? euros(valor) : fmtNum(valor);
  if (anterior === null || anterior === undefined || anterior === valor || sinMovimiento.matches) return `<span class="num">${texto}</span>`;
  return `<span class="num" data-desde="${anterior}" data-hasta="${valor}" data-formato="${formato}">${formato === 'euros' ? euros(anterior) : fmtNum(anterior)}</span>`;
}

function kpi(k, v, s, tile, icono) {
  return `<div class="kpi"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div><span class="tile ${tile}">${ico(icono)}</span></div>`;
}

function delta(ahora, antes, buena) {
  if (antes === null) return '';
  const d = ahora - antes;
  if (d === 0) return `<span class="d estado acento">=</span>`;
  return `<span class="d estado ${buena ? 'ok' : 'ambar'}">${ico(d > 0 ? 'arriba' : 'abajo')}${d > 0 ? '+' : ''}${d}</span>`;
}

function movimientosHTML(c, v) {
  const p = c.papel, h = c.hist;
  const semanas = [v.t, v.t - 1].filter(w => w >= 1);
  return semanas.map(w => {
    const k = w - 1;
    const pendAntes = k > 0 ? h.pend[p][k - 1] : 0;
    const faltan = h.pend[p][k];
    return `<div class="banda"><span>${T_.semana(w)}</span><span>${T_.nMovs(3)}</span></div>
      <div class="mov"><span class="redondo" style="background:var(--ok-suave);color:var(--ok-texto)">${ico('camion')}</span><span><div class="n">${T_.movLlegada(v.k)}</div><div class="t">${T_.movLlegadaSub(w - 3)}</div></span><span class="der"><span class="cant mas num">+${h.llega[p][k]}</span></span></div>
      <div class="mov"><span class="redondo" style="background:var(--ambar-suave);color:var(--ambar-texto)">${ico('recibo')}</span><span><div class="n">${T_.movPedido(v.k)}</div><div class="t">${T_.movPedidoSub(h.entrante[p][k], pendAntes)}</div></span><span class="der"><span class="cant num">${h.entrante[p][k] + pendAntes}</span></span></div>
      <div class="mov"><span class="redondo" style="background:var(--acento-suave);color:var(--acento)">${ico('sale')}</span><span><div class="n">${T_.movEnvio(v.k)}</div><div class="t">${T_.movEnvioSub(!faltan)}</div></span><span class="der"><span class="cant num">−${h.servido[p][k]}</span>${faltan ? `<span class="estado pend">${cap(T_.faltan(faltan))}</span>` : `<span class="estado ok">${ico('check')}${cap(T_.completo)}</span>`}</span></div>`;
  }).join('');
}

function amplificasDatos(c, v) {
  const p = c.papel, h = c.hist, out = [];
  for (let w = Math.max(1, v.t - 3); w <= v.t; w++) {
    if (w < v.t) out.push({ semana: w, pedido: h.pedido[p][w - 1], piden: h.entrante[p][w - 1] });
    else out.push({ semana: w, pedido: estado.pedido, piden: v.tePiden });
  }
  return out;
}

function amplificasSVG(c, v) {
  return G.amplificas(amplificasDatos(c, v), { ancho: 252, alto: 168, etiquetaPiden: n => T_.tePiden(n), pre: pre() });
}

function pilaHTML(v, alto = 206) {
  const produccion = v.k === 'fabrica';
  const total = v.c1 + v.c2 + v.teDebe;
  const paso = alto > 190 ? 34 : 30;
  return `<div class="pila" style="height:${alto}px">
    <div class="carta c1${produccion || v.teDebe === 0 ? ' cero' : ''}" style="top:0;height:${alto - 56}px"><span>${produccion ? T_.produccionAlDia : T_.teDebe(v.k)}</span><b class="num">${produccion ? '✓' : v.teDebe}</b></div>
    <div class="carta c2" style="top:${paso}px;height:${alto - 56}px"><span>${T_.llegan2}</span><b class="num">${v.c2}</b></div>
    <div class="frente${estado.nuevaBarra ? ' entra' : ''}" style="top:${paso * 2}px">
      <div class="chico">${T_.viene}</div>
      <div class="grande">${cifra(total, estado.antes?.total)}<small>${T_.cajas}</small></div>
      <div style="font-size:12.5px;margin-top:10px">${T_.lleganProxima(v.c1)}</div>
      <span class="muesca"></span>
    </div>
  </div>`;
}

function decisionHTML(v, conBoton) {
  const piden = v.tePiden;
  return `<p class="pregunta" id="pregunta">${T_.pregunta(v.k)}</p>
    <div class="paso">
      <button type="button" data-accion="menos" aria-label="${T_.menos}">−</button>
      <input id="pedido" type="text" inputmode="numeric" pattern="[0-9]*" maxlength="2" autocomplete="off" aria-labelledby="pregunta" value="${estado.pedido}">
      <button type="button" data-accion="mas" aria-label="${T_.mas}">+</button>
    </div>
    <div class="chips">
      <button type="button" class="chip" data-accion="sumar" data-delta="-5">−5</button>
      <button type="button" class="chip${estado.pedido === piden ? ' si' : ''}" data-accion="fijar" data-valor="${piden}" id="chip-piden">${T_.loQueTePiden(piden)}</button>
      <button type="button" class="chip" data-accion="sumar" data-delta="5">+5</button>
    </div>
    ${conBoton ? `<button class="boton-negro" data-accion="pedir" id="b-pedir" style="margin-top:10px">${T_.pedir(estado.pedido, v.k)}</button>` : ''}`;
}

function servicioHTML(v) {
  const pct = v.pedidoAcum ? Math.round(v.servidoAcum / v.pedidoAcum * 100) : 100;
  const pp = Math.round(v.t / v.T * 100);
  return `<div class="progreso" style="margin-top:9px">
      <div class="fila"><span>${T_.servido}</span><span><b class="num">${fmtNum(v.servidoAcum)}</b> <span class="gris">/ ${fmtNum(v.pedidoAcum)} ${T_.cajasUnidad}</span></span></div>
      <div class="pista"><span class="lleno" style="width:${pct}%;background:linear-gradient(90deg,#8BD17C,var(--ok))"></span><span class="marca-pct${pct < 14 ? ' fuera' : ''}" style="left:${pct}%">${pct} %</span></div>
      <div class="escala"><span>0</span><span>20</span><span>40</span><span>60</span><span>80</span><span>100</span></div>
    </div>
    <div class="progreso" style="margin-top:7px">
      <div class="fila"><span>${T_.progreso}</span><span><b class="num">${v.t}</b> <span class="gris">/ ${v.T} ${T_.semanasUnidad}</span></span></div>
      <div class="pista"><span class="lleno" style="width:${pp}%;background:linear-gradient(90deg,var(--acento-medio),var(--acento))"></span><span class="marca-pct${pp < 14 ? ' fuera' : ''}" style="left:${pp}%">${pp} %</span></div>
      <div class="escala"><span>0</span><span>20</span><span>40</span><span>60</span><span>80</span><span>100</span></div>
    </div>`;
}

function avisoHTML(v, grande) {
  const a = elegirAviso(v);
  return `<div class="aviso${grande ? ' aviso-grande' : ''}" role="status">${circulos()}
    <span><span class="p">${ico(a.icono)}${T_.aviso}</span></span>
    <div class="texto${estado.nuevaBarra ? ' entra' : ''}">${a.html}</div>
    ${grande ? '<div class="segmentos"><i class="on"></i><i></i><i></i></div>' : ''}
  </div>`;
}

function codigoHTML(v, alto = 40) {
  return `<div class="tit"><span class="chico">${T_.tusPedidos}</span><span class="chico num">${T_.deSemanas(v.pedidos.length, v.T)}</span></div>
    <div class="codigo" style="height:${alto}px;margin-top:8px">${G.codigo(v.pedidos, v.T, { maximo: Math.max(24, ...v.pedidos), actual: true, nueva: estado.nuevaBarra, pre: pre() })}</div>`;
}

function infoLlega(v) {
  return `<div class="info">${ico('info')}<span>${v.t + 3 > v.T ? T_.llegaTarde : T_.llegaEn(v.t + 3, v.k)}</span></div>`;
}

function pintarPartida() {
  const c = estado.cadena, v = vista(c), a = estado.antes || {};
  const saldoSVG = G.saldo(v.neto, { ancho: 350, alto: 160, etiquetaActual: n => `${n > 0 ? '' : ''}${fmtNum(n)} ${T_.cajas}`, pre: pre() });
  const minisSemana = `
    <div class="mini"><span class="v">${cifra(v.llegan, a.llegan)}</span>${delta(v.llegan, v.lleganAntes, true)}<span class="k">${T_.llegaronDe(v.k)}</span></div>
    <div class="mini"><span class="v">${cifra(v.tePiden, a.tePiden)}</span>${delta(v.tePiden, v.tePidenAntes, false)}<span class="k">${T_.tePidio[v.k]}</span></div>
    <div class="mini"><span class="v">${cifra(v.enviaste, a.enviaste)}</span><span class="d estado ${v.debes ? 'mal' : 'ok'}">${v.debes ? T_.faltan(v.debes) : T_.completo}</span><span class="k">${T_.enviasteDe(v.debias)}</span></div>`;
  if (escritorio.matches) {
    pantalla.innerHTML = `<div class="dos-paneles">
      <section class="panel principal">
        ${cabecera('partida')}
        <div class="titulo-fila">
          <h1>${T_.semanaDe(v.t, v.T)} <span>· ${T_.eresPapel[v.k]}</span></h1>
          <div class="pills"><span class="pill">${ico('reloj')}${T_.pillLlega}</span><span class="pill">${ico('euro')}${T_.pillCostes}</span></div>
        </div>
        <div class="tarjeta kpis cuatro">
          ${kpi(T_.enStock, cifra(v.stock, a.stock), T_.cajasAlmacen, 't-stock', 'caja')}
          ${kpi(T_.debes, cifra(v.debes, a.debes), T_.cajasA(v.k), 't-debes', 'alerta')}
          ${kpi(T_.costeSemana, cifra(v.costeSemana, a.costeSemana, 'euros'), T_.costeDetalle(v.stock, v.debes), 't-coste', 'euro')}
          ${kpi(T_.costeAcum, cifra(v.costeTotal, a.costeTotal, 'euros'), T_.enNSemanas(v.t), 't-total', 'monedas')}
        </div>
        <div class="fila-2">
          <div class="tarjeta"><div class="tit"><h3>${T_.saldo}</h3><span class="pill" style="min-height:26px">${T_.saldoAyuda}</span></div><div style="margin-top:6px">${saldoSVG}</div></div>
          <div class="tarjeta"><div class="tit"><h3>${T_.estaSemana}</h3>${v.t > 1 ? `<span class="chico">${T_.frenteA(v.t - 1)}</span>` : ''}</div><div style="display:grid;gap:6px;margin-top:9px">${minisSemana}</div></div>
          <div class="tarjeta"><div class="tit"><h3>${T_.servicio}</h3><span class="flechita">${ico('flecha')}</span></div>${servicioHTML(v)}</div>
        </div>
        <div class="fila-3">
          <div class="tarjeta movs-tarjeta"><div class="tit"><h3>${T_.movimientos}</h3><span class="flechita">${ico('flecha')}</span></div>${movimientosHTML(c, v)}</div>
          <div class="tarjeta"><div class="tit"><h3>${T_.amplificas}</h3><span class="flechita">${ico('flecha')}</span></div><div class="chico" style="margin-top:2px">${T_.amplificasAyuda}</div><div id="ampl" style="margin-top:2px">${amplificasSVG(c, v)}</div></div>
          ${avisoHTML(v, true)}
        </div>
      </section>
      <aside class="panel lateral" aria-label="${T_.pregunta(v.k)}">
        <div class="tit"><h2>${T_.enCamino}</h2><span class="flechita">${ico('flecha')}</span></div>
        ${pilaHTML(v)}
        <div class="minis">
          <div class="tarjeta"><span class="tile t-coste">${ico('recibo')}</span><span><div class="chico">${T_.tePidieron}</div><div class="v num">${v.tePiden}</div></span></div>
          <div class="tarjeta"><span class="tile t-total">${ico('grafico')}</span><span><div class="chico">${T_.media}</div><div class="v num">${v.media}</div></span></div>
        </div>
        ${infoLlega(v)}
        <div class="tarjeta decision">${decisionHTML(v, false)}</div>
        <button class="boton-negro" data-accion="pedir" id="b-pedir">${T_.pedir(estado.pedido, v.k)}</button>
        <div class="tarjeta" style="padding:10px 12px">${codigoHTML(v)}</div>
        <p class="chico" style="margin:0">${T_.teclado}</p>
      </aside>
    </div>`;
  } else {
    pantalla.innerHTML = `<div class="m-partida">
      ${cabecera('partida')}
      <div class="titulo-fila"><h1>${T_.semanaDe(v.t, v.T)} <span>· ${T_.eresPapel[v.k]}</span></h1></div>
      <div class="tarjeta kpis">
        ${kpi(T_.enStock, cifra(v.stock, a.stock), T_.cajasAlmacen, 't-stock', 'caja')}
        ${kpi(T_.debes, cifra(v.debes, a.debes), `${euros(v.costeSemana)} · ${T_.costeSemana.toLowerCase()}`, 't-debes', 'alerta')}
      </div>
      <div class="minis3">
        <div class="mini"><span class="v">${cifra(v.llegan, a.llegan)}</span><span class="k">${T_.llegaronDe(v.k).split(' ')[0]}</span></div>
        <div class="mini"><span class="v">${cifra(v.tePiden, a.tePiden)}</span><span class="k">${T_.tePidieron.toLowerCase()}</span></div>
        <div class="mini"><span class="v">${cifra(v.enviaste, a.enviaste)}</span><span class="k">${T_.enviasteDe(v.debias).split(',')[0]}</span></div>
      </div>
      ${avisoHTML(v, false)}
      <div class="tit" style="margin-top:14px"><h3>${T_.enCamino}</h3><span class="chico">${T_.costeAcum}: ${euros(v.costeTotal)}</span></div>
      ${pilaHTML(v, 176)}
      ${infoLlega(v)}
      <div class="tarjeta bloque"><div class="tit"><h3>${T_.amplificas}</h3><span class="chico">${T_.amplificasAyuda}</span></div><div id="ampl" style="margin-top:4px">${amplificasSVG(c, v)}</div></div>
      <div class="tarjeta bloque"><div class="tit"><h3>${T_.saldo}</h3><span class="chico">${T_.saldoAyuda}</span></div><div style="margin-top:6px">${saldoSVG}</div></div>
      <div class="tarjeta movs-tarjeta"><div class="tit"><h3>${T_.movimientos}</h3></div>${movimientosHTML(c, v)}</div>
      <div class="tarjeta bloque"><div class="tit"><h3>${T_.servicio}</h3></div>${servicioHTML(v)}</div>
      <div class="tarjeta bloque">${codigoHTML(v)}</div>
    </div>
    <div class="dock" aria-label="${T_.pregunta(v.k)}"><div class="dentro">${decisionHTML(v, true)}</div></div>`;
  }
  document.body.classList.toggle('con-dock', !escritorio.matches);
  animarCifras();
  estado.nuevaBarra = false;
}

function refrescarDecision() {
  const c = estado.cadena; if (!c || c.fin) return;
  const v = vista(c);
  const b = document.getElementById('b-pedir');
  if (b) b.textContent = T_.pedir(estado.pedido, v.k);
  const ch = document.getElementById('chip-piden');
  if (ch) ch.classList.toggle('si', estado.pedido === v.tePiden);
  const inp = document.getElementById('pedido');
  if (inp && document.activeElement !== inp) inp.value = estado.pedido;
  const amp = document.getElementById('ampl');
  if (amp) amp.innerHTML = amplificasSVG(c, v);
}

function cambiarPedido(nuevo) {
  estado.pedido = limitar(nuevo);
  const inp = document.getElementById('pedido');
  if (inp) inp.value = estado.pedido;
  refrescarDecision();
}

function pedir() {
  const c = estado.cadena;
  if (!c || c.fin) return;
  const v = vista(c);
  estado.antes = { stock: v.stock, debes: v.debes, costeSemana: v.costeSemana, costeTotal: v.costeTotal,
                   llegan: v.llegan, tePiden: v.tePiden, enviaste: v.enviaste, total: v.c1 + v.c2 + v.teDebe };
  c.pedir(estado.pedido);
  guardarPartida();
  if (c.fin) {
    const k = clave(), coste = c.costeTotal[c.papel];
    const mejores = guardado.leer('mejores', {});
    if (mejores[k] === undefined || coste < mejores[k]) { mejores[k] = coste; guardado.escribir('mejores', mejores); }
    estado.revelar = true;
    ir('resultado');
    return;
  }
  estado.nuevaBarra = true;
  pintarPartida();
  const b = document.getElementById('b-pedir');
  if (b && escritorio.matches) b.focus({ preventScroll: true });
}

// ---------- resultado ----------
function datosResultado(c) {
  const p = c.papel, k = PAPELES[p];
  const coste = c.costeTotal[p], mejor = REFERENCIAS.mejor.coste[p], tipico = REFERENCIAS.tipico.coste[p];
  const nota = coste <= mejor ? 100 : Math.max(0, Math.round(100 * (tipico - coste) / (tipico - mejor)));
  const pedidos = c.hist.pedido;
  const fab = pedidos[3];
  const maxF = Math.max(...fab), iMax = fab.indexOf(maxF);
  const minF = Math.min(...fab.slice(iMax));
  return { p, k, coste, mejor, tipico, nota, batido: coste < mejor, pedidos, maxC: Math.max(...ESCENARIO.demanda), maxF, minF };
}

function pintarResultado() {
  const c = estado.cadena, r = datosResultado(c);
  const comparaTipico = r.coste < r.tipico ? T_.mejorQueTipico : r.coste > r.tipico ? T_.peorQueTipico : T_.igualTipico;
  const filasCadena = [
    { etiqueta: T_.papel.fabrica, valores: r.pedidos[3], fabrica: true, tu: r.p === 3 },
    { etiqueta: T_.papel.distribuidor, valores: r.pedidos[2], tu: r.p === 2 },
    { etiqueta: T_.papel.mayorista, valores: r.pedidos[1], tu: r.p === 1 },
    { etiqueta: T_.papel.tienda, valores: r.pedidos[0], tu: r.p === 0 },
    { etiqueta: T_.cliente, valores: ESCENARIO.demanda, cliente: true }
  ].map(f => f.tu ? { ...f, etiqueta: escritorio.matches ? `${T_.tu} · ${f.etiqueta}` : T_.tu, fabrica: false } : f);
  const datosMax = [
    { etiqueta: T_.cliente, valor: r.maxC },
    { etiqueta: T_.papel.tienda, valor: Math.max(...r.pedidos[0]), tu: r.p === 0 },
    { etiqueta: T_.papel.mayorista, valor: Math.max(...r.pedidos[1]), tu: r.p === 1 },
    { etiqueta: T_.papel.distribuidor, valor: Math.max(...r.pedidos[2]), tu: r.p === 2 },
    { etiqueta: T_.papel.fabrica, valor: r.maxF, fabrica: r.p !== 3, tu: r.p === 3 }
  ].map(d => d.tu ? { ...d, etiqueta: T_.tu } : d);
  const maxBarra = Math.max(r.coste, r.tipico, r.mejor);
  const barra = (k, v, fondo, negrita) => `<div><div class="fila"><span${negrita ? ' style="font-weight:700"' : ''}>${k}</span><b class="num">${euros(v)}</b></div>
      <div class="pista"><span class="lleno" style="width:${Math.max(2, v / maxBarra * 100).toFixed(1)}%;background:${fondo}"></span></div></div>`;
  const refs = `<div class="refs">
      ${barra(T_.mejorPartida, r.mejor, 'linear-gradient(90deg,#8BD17C,var(--ok))')}
      ${barra(T_.tu, r.coste, 'linear-gradient(90deg,var(--acento-medio),var(--acento))', true)}
      ${barra(T_.tipico, r.tipico, 'linear-gradient(90deg,#D9DCE2,#A1A5AF)')}
    </div>
    <p class="chico" style="margin:10px 0 0">${comparaTipico}</p>`;
  const maxCod = Math.max(24, ...r.pedidos[r.p], ...REFERENCIAS.mejor.pedidos[r.p]);
  const codigos = `<div class="comparar-codigos">
      <div class="fila"><span>${T_.tusPedidosCorto}</span><div class="codigo">${G.codigo(r.pedidos[r.p], ESCENARIO.semanas, { maximo: maxCod, pre: pre() })}</div></div>
      <div class="fila"><span>${T_.mejorCorto}</span><div class="codigo mejor">${G.codigo(REFERENCIAS.mejor.pedidos[r.p], ESCENARIO.semanas, { maximo: maxCod, pre: pre() })}</div></div>
    </div>
    <p style="margin:10px 0 4px;font-size:13px;font-weight:600">${T_.clave}</p>
    <p class="chico" style="margin:0">${T_.mejorExplica}</p>`;
  const moraleja = `<div class="aviso aviso-grande">${circulos()}<span><span class="p">${ico('bombilla')}${T_.destapada}</span></span><div class="texto">${T_.moraleja(r.maxC, r.maxF, r.minF)}</div><div class="segmentos"><i class="on"></i><i class="on"></i><i class="on"></i></div></div>`;
  const tarjetaCompartir = `<div class="aviso tarjeta-compartir">${circulos()}
      <div style="position:relative"><div class="marca" style="font-size:26px;color:#fff">Latigazo</div><span class="p" style="margin-top:8px">${T_.subtitulo}</span></div>
      <div style="position:relative"><div style="font-size:13px;opacity:.9">${T_.imgPapel(r.k, ESCENARIO.semanas)}</div><div class="grande num">${euros(r.coste)}</div><div style="font-size:14px;margin-top:6px">${T_.imgNota(r.nota, euros(r.mejor))}</div></div>
      <div style="position:relative"><div class="codigo">${G.codigo(r.pedidos[r.p], ESCENARIO.semanas, { maximo: Math.max(20, ...r.pedidos[r.p]), pre: pre() })}</div><div style="font-size:12px;margin-top:8px;opacity:.9">${T_.imgPie}</div></div>
    </div>`;
  const acciones = `<button class="boton-negro" data-accion="compartir">${ico('compartir')}${T_.compartir}</button>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><button class="boton-blanco" data-accion="descargar" style="font-size:13.5px">${ico('descargar')}${T_.descargar}</button><button class="boton-blanco" data-accion="copiar" style="font-size:13.5px">${ico('copiar')}${T_.copiar}</button></div>
      <button class="boton-blanco" data-accion="otro-papel">${T_.otroPapel}</button>
      <button class="boton-blanco" data-accion="repetir">${ico('reiniciar')}${T_.repetir}</button>`;
  pantalla.innerHTML = `<div class="dos-paneles">
    <section class="panel principal">
      ${cabecera('resultado')}
      <div class="titulo-fila"><h1>${T_.fin} <span>· ${T_.papel[r.k]}</span></h1>
        <div class="pills"><span class="pill">${ico('reloj')}${T_.semanaDe(ESCENARIO.semanas, ESCENARIO.semanas)}</span></div></div>
      ${r.batido ? `<div class="batido">${T_.batido}</div>` : ''}
      <div class="tarjeta kpis cuatro res-kpis">
        ${kpi(T_.tuCoste, `<span class="num">${euros(r.coste)}</span>`, r.coste <= r.tipico ? T_.mejorQueTipicoCorto : T_.peorQueTipicoCorto, 't-total', 'monedas')}
        ${kpi(T_.notaEtiqueta, `<span class="num">${r.nota}<span style="font-size:15px;color:var(--gris)">/100</span></span>`, T_.notaAyuda, 't-stock', 'check')}
        ${kpi(T_.mejorPartida, `<span class="num">${euros(r.mejor)}</span>`, T_.mejorSub, 't-coste', 'bombilla')}
        ${kpi(T_.tipico, `<span class="num">${euros(r.tipico)}</span>`, T_.tipicoSub, 't-debes', 'grafico')}
      </div>
      <div class="solo-movil-grid" style="display:grid;gap:8px">${escritorio.matches ? '' : acciones}</div>
      <div class="res-fila">
        <div class="tarjeta"><div class="tit"><h3>${T_.destapada}</h3><span class="flechita">${ico('flecha')}</span></div><div class="chico" style="margin-top:2px">${T_.destapadaAyuda}</div><div style="margin-top:8px">${escritorio.matches ? G.cadena(filasCadena, { ancho: 560, alto: 250, izq: 112 }) : G.cadena(filasCadena, { ancho: 340, alto: 250, izq: 78 })}</div></div>
        <div class="tarjeta"><div class="tit"><h3>${T_.maximos}</h3></div><div style="margin-top:8px">${G.maximos(datosMax, { ancho: 306, alto: 170, revelar: estado.revelar && !sinMovimiento.matches, nota: T_.vecesCliente(dec1(r.maxF / r.maxC)) })}</div></div>
      </div>
      <div class="fila-3">
        <div class="tarjeta"><div class="tit"><h3>${T_.refs}</h3><span class="flechita">${ico('flecha')}</span></div>${refs}</div>
        <div class="tarjeta"><div class="tit"><h3>${T_.tusVsMejor}</h3></div>${codigos}</div>
        ${moraleja}
      </div>
    </section>
    <aside class="panel lateral">
      ${tarjetaCompartir}
      ${escritorio.matches ? acciones : ''}
    </aside>
  </div>`;
  estado.revelar = false;
}

function datosCompartir() {
  const c = estado.cadena, r = datosResultado(c);
  return {
    texto: T_.textoCompartir(r.k, euros(r.coste), r.nota, euros(r.tipico), euros(r.mejor), urlJuego()),
    datosImagen: { papel: T_.imgPapel(r.k, ESCENARIO.semanas), coste: euros(r.coste), nota: T_.imgNota(r.nota, euros(r.mejor)),
                   pedidos: r.pedidos[r.p], subtitulo: T_.subtitulo, pie: T_.imgPie },
    nombreArchivo: `latigazo-${r.k}-${r.coste}.png`
  };
}

// ---------- animación de cifras ----------
function animarCifras() {
  const nodos = pantalla.querySelectorAll('[data-desde]');
  if (!nodos.length) return;
  const t0 = performance.now(), dur = 420;
  const paso = ahora => {
    const f = Math.min(1, (ahora - t0) / dur), e = 1 - Math.pow(1 - f, 3);
    nodos.forEach(n => {
      const a = Number(n.dataset.desde), b = Number(n.dataset.hasta);
      const v = Math.round(a + (b - a) * e);
      n.textContent = n.dataset.formato === 'euros' ? euros(v) : fmtNum(v);
    });
    if (f < 1) requestAnimationFrame(paso);
  };
  requestAnimationFrame(paso);
}

// ---------- diálogo y aviso flotante ----------
function preguntar(texto, si, no) {
  return new Promise(ok => {
    const capa = document.createElement('div');
    capa.className = 'capa';
    capa.innerHTML = `<div class="dialogo" role="dialog" aria-modal="true" aria-labelledby="dlg-t"><p id="dlg-t">${texto}</p><div class="botones"><button class="boton-negro" data-r="1">${si}</button><button class="boton-blanco" data-r="0">${no}</button></div></div>`;
    const cerrar = r => { capa.remove(); document.removeEventListener('keydown', tecla, true); ok(r); };
    const tecla = e => { if (e.key === 'Escape') { e.stopPropagation(); cerrar(false); } };
    capa.addEventListener('click', e => { const b = e.target.closest('[data-r]'); if (b) cerrar(b.dataset.r === '1'); else if (e.target === capa) cerrar(false); });
    document.addEventListener('keydown', tecla, true);
    document.body.appendChild(capa);
    capa.querySelector('[data-r="0"]').focus();
  });
}

let temporizador;
function avisar(texto) {
  const f = document.getElementById('flotante');
  f.textContent = texto;
  f.classList.add('ve');
  clearTimeout(temporizador);
  temporizador = setTimeout(() => f.classList.remove('ve'), 2400);
}

// ---------- pintar ----------
function pintar() {
  const r = estado.ruta;
  document.body.classList.remove('con-dock');
  if (r === 'inicio') pintarInicio();
  else if (r === 'reglas') pintarReglas();
  else if (r === 'partida') pintarPartida();
  else if (r === 'resultado') pintarResultado();
  pie.innerHTML = `${T_.pie} · <a href="${REPO}">${T_.codigoGithub}</a>`;
}

// ---------- eventos ----------
pantalla.addEventListener('click', async e => {
  const b = e.target.closest('[data-accion]');
  if (!b) return;
  const accion = b.dataset.accion;
  if (accion === 'papel') {
    estado.papelElegido = Number(b.dataset.papel);
    guardado.escribir('papel', estado.papelElegido);
    pintarInicio();
    pantalla.querySelector(`[data-papel="${estado.papelElegido}"]`)?.focus();
  } else if (accion === 'jugar') {
    if (estado.cadena && !estado.cadena.fin) {
      const ok = await preguntar(T_.confirmar, T_.confirmarSi, T_.confirmarNo);
      if (!ok) return;
    }
    nuevaPartida(estado.papelElegido);
    ir('partida');
  } else if (accion === 'seguir') {
    ir('partida');
  } else if (accion === 'idioma') {
    ponerIdioma(estado.idioma === 'es' ? 'en' : 'es');
    pintar();
  } else if (accion === 'nueva') {
    const ok = await preguntar(T_.confirmar, T_.confirmarSi, T_.confirmarNo);
    if (!ok) return;
    estado.cadena = null; guardarPartida(); ir('inicio');
  } else if (accion === 'volver') {
    ir(rutaValida(estado.vieneDe === 'reglas' ? 'inicio' : estado.vieneDe));
  } else if (accion === 'menos' || accion === 'mas') {
    if (!b.dataset.repetido) cambiarPedido(estado.pedido + (accion === 'mas' ? 1 : -1));
    delete b.dataset.repetido;
  } else if (accion === 'sumar') {
    cambiarPedido(estado.pedido + Number(b.dataset.delta));
  } else if (accion === 'fijar') {
    cambiarPedido(Number(b.dataset.valor));
  } else if (accion === 'pedir') {
    pedir();
  } else if (accion === 'compartir') {
    compartir({ ...datosCompartir(), avisar, textos: T_ });
  } else if (accion === 'descargar') {
    const d = datosCompartir(); descargarImagen(d.datosImagen, d.nombreArchivo);
  } else if (accion === 'copiar') {
    copiar(datosCompartir().texto, avisar, T_);
  } else if (accion === 'otro-papel') {
    estado.cadena = null; guardarPartida(); ir('inicio');
  } else if (accion === 'repetir') {
    nuevaPartida(estado.cadena.papel); ir('partida');
  }
});

// mantener pulsado − / + para ir más rápido
let repeticion = null;
pantalla.addEventListener('pointerdown', e => {
  const b = e.target.closest('[data-accion="menos"],[data-accion="mas"]');
  if (!b) return;
  const d = b.dataset.accion === 'mas' ? 1 : -1;
  clearTimeout(repeticion?.espera); clearInterval(repeticion?.intervalo);
  repeticion = { espera: setTimeout(() => {
    b.dataset.repetido = '1';
    cambiarPedido(estado.pedido + d);
    repeticion.intervalo = setInterval(() => cambiarPedido(estado.pedido + d), 70);
  }, 380) };
});
for (const ev of ['pointerup', 'pointerleave', 'pointercancel']) {
  pantalla.addEventListener(ev, () => { if (repeticion) { clearTimeout(repeticion.espera); clearInterval(repeticion.intervalo); } });
}

pantalla.addEventListener('input', e => {
  if (e.target.id !== 'pedido') return;
  const limpio = e.target.value.replace(/\D/g, '').slice(0, 2);
  if (limpio !== e.target.value) e.target.value = limpio;
  if (limpio === '') return;
  estado.pedido = limitar(limpio);
  refrescarDecision();
});
pantalla.addEventListener('focusout', e => {
  if (e.target.id === 'pedido') { e.target.value = estado.pedido; }
});

document.addEventListener('keydown', e => {
  if (estado.ruta !== 'partida' || document.querySelector('.capa')) return;
  const activo = document.activeElement;
  const enCampo = activo && activo.id === 'pedido';
  const libre = !activo || activo === document.body || enCampo || activo.id === 'b-pedir';
  if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
    if (!libre) return;
    e.preventDefault();
    cambiarPedido(estado.pedido + (e.key === 'ArrowUp' ? 1 : -1) * (e.shiftKey ? 5 : 1));
  } else if (e.key === 'Enter' && (enCampo || activo === document.body || !activo)) {
    e.preventDefault();
    if (enCampo && activo.value !== '') estado.pedido = limitar(activo.value);
    pedir();
  }
});

escritorio.addEventListener('change', () => pintar());

// ---------- arranque ----------
// Partida de demostración para capturas, sin guardar nada: ?demo=2:11 (distribuidor en la semana 11, jugando como el
// jugador típico) o ?demo=resultado:2 (partida entera pidiendo lo que te piden). Papeles: 0 tienda … 3 fábrica.
function partidaDemo(valor) {
  const m = /^(resultado:)?([0-3])(?::(\d{1,2}))?$/.exec(valor || '');
  if (!m) return null;
  const papel = Number(m[2]);
  const c = new Cadena(ESCENARIO, papel);
  if (m[1]) { while (!c.fin) c.pedir(c.entrante[papel]); return c; }
  const semana = Math.max(1, Math.min(ESCENARIO.semanas, Number(m[3] || 1)));
  while (c.t < semana) c.pedir(c.pedidoBot(papel));
  return c;
}

function arrancar() {
  const parametros = new URLSearchParams(location.search);
  const q = parametros.get('lang');
  ponerIdioma(q || guardado.leer('idioma', 'es'));
  const demo = partidaDemo(parametros.get('demo'));
  estado.demo = Boolean(demo);
  estado.cadena = demo || cargarPartida();
  if (estado.cadena && estado.cadena.papel !== null) {
    const p = estado.cadena.pedidosJugador();
    estado.pedido = p.length ? p[p.length - 1] : ESCENARIO.pedido_inicial;
  }
  const pedida = location.hash.slice(1) || (estado.cadena && !estado.cadena.fin ? 'partida' : 'inicio');
  estado.ruta = rutaValida(pedida);
  if (location.hash.slice(1) !== estado.ruta) history.replaceState(null, '', '#' + estado.ruta);
  pintar();
  if (!estado.demo && estado.ruta === 'partida' && estado.cadena && estado.cadena.t > 1) avisar(T_.reanudada);
}

function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

arrancar();
