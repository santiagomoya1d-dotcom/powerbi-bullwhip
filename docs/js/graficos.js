// Gráficos de la web en SVG (sin librerías). Cada función devuelve el marcado como texto.

let contador = 0;
const id = base => `${base}${++contador}`;
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

// Curva suave que pasa por todos los puntos sin pasarse (interpolación monótona de Fritsch–Carlson).
export function curva(pts) {
  const n = pts.length;
  if (n === 1) return `M${pts[0][0]},${pts[0][1]}`;
  const dx = [], m = [];
  for (let i = 0; i < n - 1; i++) { dx[i] = pts[i + 1][0] - pts[i][0]; m[i] = (pts[i + 1][1] - pts[i][1]) / dx[i]; }
  const t = [m[0]];
  for (let i = 1; i < n - 1; i++) t[i] = m[i - 1] * m[i] <= 0 ? 0 : (m[i - 1] + m[i]) / 2;
  t[n - 1] = m[n - 2];
  for (let i = 0; i < n - 1; i++) {
    if (m[i] === 0) { t[i] = t[i + 1] = 0; continue; }
    const a = t[i] / m[i], b = t[i + 1] / m[i], s = a * a + b * b;
    if (s > 9) { const k = 3 / Math.sqrt(s); t[i] = k * a * m[i]; t[i + 1] = k * b * m[i]; }
  }
  let d = `M${pts[0][0].toFixed(1)},${pts[0][1].toFixed(1)}`;
  for (let i = 0; i < n - 1; i++) {
    const h = dx[i] / 3;
    d += `C${(pts[i][0] + h).toFixed(1)},${(pts[i][1] + t[i] * h).toFixed(1)} ${(pts[i + 1][0] - h).toFixed(1)},${(pts[i + 1][1] - t[i + 1] * h).toFixed(1)} ${pts[i + 1][0].toFixed(1)},${pts[i + 1][1].toFixed(1)}`;
  }
  return d;
}

function pasoEje(rango) {
  const bruto = rango / 4;
  const pot = Math.pow(10, Math.floor(Math.log10(bruto)));
  for (const k of [1, 2, 2.5, 5, 10]) if (k * pot >= bruto) return k * pot;
  return 10 * pot;
}

// Saldo de cajas (stock − lo que debes) semana a semana, con la semana actual resaltada.
export function saldo(neto, { ancho = 350, alto = 160, etiquetaActual = v => v, pre = 'S' } = {}) {
  const n = neto.length;
  const minimo = Math.min(0, ...neto), maximo = Math.max(1, ...neto);
  const paso = pasoEje(Math.max(4, maximo - minimo));
  const vmin = Math.floor(minimo / paso) * paso - (minimo < 0 ? 0 : 0);
  const vmax = Math.ceil((maximo * 1.15) / paso) * paso;
  const x0 = 30, x1 = ancho - 14, y0 = 26, y1 = alto - 20;
  const X = i => n === 1 ? (x0 + x1) / 2 : x0 + i * (x1 - x0) / (n - 1);
  const Y = v => y0 + (vmax - v) / (vmax - vmin) * (y1 - y0);
  const gp = id('gp'), gn = id('gn'), gc = id('gc'), ca = id('ca'), cb = id('cb');
  let s = `<svg class="grafico" viewBox="0 0 ${ancho} ${alto}" role="img">`;
  s += `<defs>
    <linearGradient id="${gp}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--acento);stop-opacity:.42"/><stop offset="1" style="stop-color:var(--acento);stop-opacity:.03"/></linearGradient>
    <linearGradient id="${gn}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--mal);stop-opacity:.05"/><stop offset="1" style="stop-color:var(--mal);stop-opacity:.38"/></linearGradient>
    <linearGradient id="${gc}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--acento);stop-opacity:.24"/><stop offset="1" style="stop-color:var(--acento);stop-opacity:.04"/></linearGradient>
    <clipPath id="${ca}"><rect x="0" y="0" width="${ancho}" height="${Y(0)}"/></clipPath>
    <clipPath id="${cb}"><rect x="0" y="${Y(0)}" width="${ancho}" height="${alto}"/></clipPath>
  </defs>`;
  for (let v = vmin; v <= vmax + 1e-9; v += paso) {
    const cero = Math.abs(v) < 1e-9;
    s += `<line x1="${x0}" x2="${x1}" y1="${Y(v)}" y2="${Y(v)}" style="stroke:${cero ? 'var(--gris2)' : 'var(--borde)'}" ${cero ? 'stroke-dasharray="3 3"' : ''}/>`;
    s += `<text x="${x0 - 6}" y="${Y(v) + 3.5}" text-anchor="end" font-size="9.5" style="fill:var(--gris2)">${Math.round(v)}</text>`;
  }
  const xa = X(n - 1);
  s += `<rect x="${xa - 11}" y="${y0 - 18}" width="22" height="${y1 - y0 + 18}" rx="11" fill="url(#${gc})"/>`;
  const pts = neto.map((v, i) => [X(i), Y(v)]);
  if (n > 1) {
    const linea = curva(pts);
    const area = `${linea}L${xa},${Y(0)}L${X(0)},${Y(0)}Z`;
    s += `<path d="${area}" fill="url(#${gp})" clip-path="url(#${ca})"/>`;
    s += `<path d="${area}" fill="url(#${gn})" clip-path="url(#${cb})"/>`;
    s += `<path d="${linea}" fill="none" style="stroke:var(--acento)" stroke-width="2.2" stroke-linejoin="round"/>`;
  }
  const ult = neto[n - 1], neg = ult < 0;
  s += `<circle cx="${xa}" cy="${Y(ult)}" r="4.2" style="fill:var(--tarjeta);stroke:${neg ? 'var(--mal)' : 'var(--acento)'}" stroke-width="2.2"/>`;
  const etiqueta = esc(etiquetaActual(ult));
  const anchoP = Math.max(34, etiqueta.length * 6.2 + 12);
  let px = xa - anchoP / 2; px = Math.min(Math.max(px, x0), x1 - anchoP + 8);
  const py = Math.max(2, Y(ult) - 30);
  s += `<rect x="${px}" y="${py}" width="${anchoP}" height="20" rx="7" style="fill:${neg ? 'var(--mal)' : 'var(--acento)'}"/>`;
  s += `<text x="${px + anchoP / 2}" y="${py + 13.8}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#fff">${etiqueta}</text>`;
  const cadaCuanto = n > 16 ? 3 : n > 10 ? 2 : 1;
  neto.forEach((v, i) => {
    if (i !== n - 1 && (n - 1 - i) % cadaCuanto !== 0) return;
    s += `<text x="${X(i)}" y="${alto - 5}" text-anchor="middle" font-size="9.5" style="fill:${i === n - 1 ? 'var(--texto)' : 'var(--gris2)'}" font-weight="${i === n - 1 ? 700 : 400}">${pre}${i + 1}</text>`;
  });
  return s + '</svg>';
}

// ¿Amplificas? Tus pedidos de las últimas semanas frente a lo que te pidieron. La última barra es la de esta semana.
export function amplificas(semanas, { ancho = 252, alto = 170, etiquetaPiden = n => n, pre = 'S' } = {}) {
  const n = semanas.length;
  const vmax = Math.max(12, ...semanas.map(s => Math.max(s.pedido, s.piden))) * 1.12;
  const base = alto - 20, techo = 30, hueco = 12;
  const anchoBarra = Math.min(52, (ancho - hueco * (n - 1) - 4) / n);
  const total = n * anchoBarra + (n - 1) * hueco;
  const x0 = (ancho - total) / 2;
  const H = v => (v / vmax) * (base - techo);
  const g = id('ga');
  let s = `<svg class="grafico" viewBox="0 0 ${ancho} ${alto}" role="img"><defs><linearGradient id="${g}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--acento-a)"/><stop offset="1" style="stop-color:var(--acento-b)"/></linearGradient></defs>`;
  semanas.forEach((d, i) => {
    const x = x0 + i * (anchoBarra + hueco), h = Math.max(18, H(d.pedido)), y = base - h;
    const actual = i === n - 1;
    s += `<rect x="${x}" y="${y}" width="${anchoBarra}" height="${h}" rx="10" ${actual ? `fill="url(#${g})"` : 'style="fill:var(--acento-suave)"'}/>`;
    const pct = d.piden > 0 ? Math.round((d.pedido / d.piden - 1) * 100) : null;
    const textoPct = pct === null ? '—' : `${pct > 0 ? '+' : ''}${pct} %`;
    const color = actual ? '#fff' : 'var(--texto)';
    const halo = actual ? 'var(--acento-b)' : 'var(--acento-suave)';
    const yp = base - H(d.piden);
    s += `<line x1="${x + 5}" x2="${x + anchoBarra - 5}" y1="${yp}" y2="${yp}" style="stroke:${actual ? '#fff' : 'var(--texto)'}" stroke-width="1.5" stroke-dasharray="3 2" opacity="${actual ? .9 : .45}"/>`;
    if (h >= 36) s += `<text x="${x + anchoBarra / 2}" y="${y + 16}" text-anchor="middle" font-size="10" font-weight="700" style="fill:${color};stroke:${halo};stroke-width:3px;paint-order:stroke">${textoPct}</text>`;
    s += `<text x="${x + anchoBarra / 2}" y="${base - 7}" text-anchor="middle" font-size="11" font-weight="600" style="fill:${color}">${d.pedido}</text>`;
    s += `<text x="${x + anchoBarra / 2}" y="${base + 14}" text-anchor="middle" font-size="9.5" style="fill:${actual ? 'var(--texto)' : 'var(--gris2)'}" font-weight="${actual ? 700 : 400}">${pre}${d.semana}</text>`;
  });
  const ul = semanas[n - 1];
  const xs = x0 + (n - 1) * (anchoBarra + hueco) + anchoBarra / 2;
  const texto = esc(etiquetaPiden(ul.piden));
  const anchoP = texto.length * 6 + 16;
  const px = Math.min(Math.max(xs - anchoP / 2, 0), ancho - anchoP);
  s += `<rect x="${px}" y="2" width="${anchoP}" height="20" rx="7" style="fill:var(--texto)"/>`;
  s += `<text x="${px + anchoP / 2}" y="15.5" text-anchor="middle" font-size="10.5" font-weight="700" fill="#fff">${texto}</text>`;
  const yp = base - H(ul.piden);
  s += `<line x1="${xs}" x2="${xs}" y1="22" y2="${Math.max(24, yp - 2)}" style="stroke:var(--texto)" stroke-width="1" stroke-dasharray="2 2" opacity=".6"/>`;
  return s + '</svg>';
}

// Código de barras: una barra por semana con la altura del pedido.
export function codigo(pedidos, T, { maximo = null, actual = false, nueva = false, pre = 'S' } = {}) {
  const max = maximo ?? Math.max(20, ...pedidos);
  let s = '';
  for (let k = 0; k < T; k++) {
    if (k < pedidos.length) {
      const h = Math.max(8, Math.round(pedidos[k] / max * 100));
      s += `<i style="height:${h}%"${nueva && k === pedidos.length - 1 ? ' class="nueva"' : ''} title="${pre}${k + 1}: ${pedidos[k]}"></i>`;
    } else if (actual && k === pedidos.length) {
      s += '<i class="ahora" style="height:100%"></i>';
    } else {
      s += '<i class="futuro" style="height:10%"></i>';
    }
  }
  return s;
}

// Pedido más alto de cada eslabón: del cliente a la fábrica (el latigazo resumido).
export function maximos(datos, { ancho = 306, alto = 160, revelar = false, nota = '' } = {}) {
  const n = datos.length, hueco = 12;
  const anchoBarra = (ancho - hueco * (n - 1) - 4) / n;
  const base = alto - 22, techo = 18;
  const vmax = Math.max(...datos.map(d => d.valor)) * 1.05;
  const gf = id('gf'), gt = id('gt');
  let s = `<svg class="grafico${revelar ? ' revela' : ''}" viewBox="0 0 ${ancho} ${alto}" role="img"><defs>
    <linearGradient id="${gf}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--aviso-a)"/><stop offset="1" style="stop-color:var(--aviso-b)"/></linearGradient>
    <linearGradient id="${gt}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--acento-a)"/><stop offset="1" style="stop-color:var(--acento-b)"/></linearGradient></defs>`;
  datos.forEach((d, i) => {
    const x = 2 + i * (anchoBarra + hueco), h = Math.max(20, d.valor / vmax * (base - techo)), y = base - h;
    const relleno = d.fabrica ? `url(#${gf})` : d.tu ? `url(#${gt})` : 'var(--acento-suave)';
    const color = d.fabrica || d.tu ? '#fff' : 'var(--texto)';
    s += `<rect class="barra-max" style="animation-delay:${i * 0.14}s;fill:${relleno}" x="${x}" y="${y}" width="${anchoBarra}" height="${h}" rx="10"/>`;
    s += `<text x="${x + anchoBarra / 2}" y="${y + 17}" text-anchor="middle" font-size="12" font-weight="700" style="fill:${color}">${d.valor}</text>`;
    s += `<text x="${x + anchoBarra / 2}" y="${base + 16}" text-anchor="middle" font-size="10" font-weight="${d.tu ? 700 : 400}" style="fill:${d.tu ? 'var(--texto)' : 'var(--gris)'}">${esc(d.etiqueta)}</text>`;
  });
  if (nota) s += `<text x="${ancho - 2}" y="11" text-anchor="end" font-size="10.5" font-weight="700" style="fill:var(--mal-texto)">${esc(nota)}</text>`;
  return s + '</svg>';
}

// La cadena destapada: pedidos de cada fila (de la fábrica arriba al cliente abajo), todas con la misma escala.
export function cadena(filas, { ancho = 560, alto = 250, izq = 92 } = {}) {
  const n = filas.length, T = filas[0].valores.length;
  const vmax = Math.max(...filas.flatMap(f => f.valores), 1);
  const sup = 18, inf = 16;
  const pasoFila = (alto - sup - inf) / n;
  const altoFila = pasoFila * 1.45;
  const X = i => izq + i * (ancho - izq - 34) / (T - 1);
  let s = `<svg class="grafico" viewBox="0 0 ${ancho} ${alto}" role="img"><defs>`;
  const gr = filas.map(() => id('gr'));
  filas.forEach((f, k) => {
    const color = f.fabrica ? 'var(--aviso-b)' : f.tu ? 'var(--acento)' : f.cliente ? 'var(--gris2)' : 'var(--acento-medio)';
    const opa = f.tu || f.fabrica ? .55 : .5;
    s += `<linearGradient id="${gr[k]}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:${color};stop-opacity:${opa}"/><stop offset="1" style="stop-color:${color};stop-opacity:.04"/></linearGradient>`;
  });
  s += '</defs>';
  filas.forEach((f, k) => {
    const base = sup + (k + 1) * pasoFila;
    const Y = v => base - (v / vmax) * altoFila;
    const linea = curva(f.valores.map((v, i) => [X(i), Y(v)]));
    const trazo = f.fabrica ? 'var(--aviso-b)' : f.tu ? 'var(--acento)' : f.cliente ? 'var(--gris)' : 'var(--acento-medio)';
    s += `<line x1="${izq}" x2="${ancho - 34}" y1="${base}" y2="${base}" style="stroke:var(--borde)"/>`;
    s += `<path d="${linea}L${X(T - 1)},${base}L${X(0)},${base}Z" fill="url(#${gr[k]})"/>`;
    s += `<path d="${linea}" fill="none" style="stroke:${trazo}" stroke-width="${f.tu ? 2.6 : 1.8}" stroke-linejoin="round"/>`;
    s += `<text x="0" y="${base - 4}" font-size="12" font-weight="${f.tu ? 700 : 600}" style="fill:var(--texto)">${esc(f.etiqueta)}</text>`;
    const mn = Math.min(...f.valores), mx = Math.max(...f.valores);
    s += `<text x="${ancho}" y="${base - 4}" text-anchor="end" font-size="10.5" style="fill:var(--gris)">${mn}–${mx}</text>`;
  });
  return s + '</svg>';
}
