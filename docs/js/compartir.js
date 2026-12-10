// Compartir el resultado: texto listo para pegar e imagen de 1080 × 1350 para los comentarios del post.

const FUENTE = '"Segoe UI Variable Display", "Segoe UI", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif';

export function urlJuego() {
  return location.origin + location.pathname;
}

// Imagen naranja con la marca, el papel, el coste, la nota y los 24 pedidos como código de barras.
export function dibujarImagen({ papel, coste, nota, pedidos, marca, subtitulo, pie }) {
  const W = 1080, H = 1350;
  const lienzo = document.createElement('canvas');
  lienzo.width = W; lienzo.height = H;
  const g = lienzo.getContext('2d');
  const fondo = g.createLinearGradient(0, 0, W, H);
  fondo.addColorStop(0, '#FF8B4E'); fondo.addColorStop(1, '#FF5A1F');
  g.fillStyle = fondo; g.fillRect(0, 0, W, H);
  g.strokeStyle = 'rgba(255,255,255,.18)'; g.lineWidth = 3;
  for (const [x, y, r, a] of [[990, 70, 290, .2], [990, 70, 480, .12], [60, 1300, 360, .14], [60, 1300, 560, .08]]) {
    g.strokeStyle = `rgba(255,255,255,${a})`; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.stroke();
  }
  g.fillStyle = '#fff'; g.textBaseline = 'alphabetic';
  g.font = `700 84px ${FUENTE}`; g.fillText('Bullwhip', 84, 168);
  // pastilla del subtítulo
  g.font = `500 34px ${FUENTE}`;
  const ws = g.measureText(subtitulo).width;
  redondeado(g, 84, 206, ws + 48, 64, 18, 'rgba(255,255,255,.2)', 'rgba(255,255,255,.4)');
  g.fillStyle = '#fff'; g.fillText(subtitulo, 108, 250);
  g.font = `500 40px ${FUENTE}`; g.globalAlpha = .9; g.fillText(papel, 84, 600); g.globalAlpha = 1;
  g.font = `650 230px ${FUENTE}`; g.fillText(coste, 74, 820);
  g.font = `500 44px ${FUENTE}`; g.fillText(nota, 84, 900);
  // código de barras
  const max = Math.max(20, ...pedidos), ancho = 26, hueco = 11, base = 1180, alto = 150;
  pedidos.forEach((v, i) => {
    const h = Math.max(14, v / max * alto);
    redondeado(g, 84 + i * (ancho + hueco), base - h, ancho, h, 6, '#fff');
  });
  g.font = `500 34px ${FUENTE}`; g.globalAlpha = .9; g.fillText(pie, 84, 1252); g.globalAlpha = 1;
  return lienzo;
}

function redondeado(g, x, y, w, h, r, relleno, borde) {
  g.beginPath();
  g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
  g.fillStyle = relleno; g.fill();
  if (borde) { g.strokeStyle = borde; g.lineWidth = 2; g.stroke(); }
}

const comoBlob = lienzo => new Promise(ok => lienzo.toBlob(ok, 'image/png'));

// Compartir con el menú del sistema (móvil); si no se puede, copia el texto y descarga la imagen.
export async function compartir({ texto, datosImagen, nombreArchivo, avisar, textos }) {
  const lienzo = dibujarImagen(datosImagen);
  const blob = await comoBlob(lienzo);
  const archivo = blob ? new File([blob], nombreArchivo, { type: 'image/png' }) : null;
  try {
    if (archivo && navigator.canShare && navigator.canShare({ files: [archivo] })) {
      await navigator.share({ files: [archivo], text: texto, title: 'Bullwhip' });
      return;
    }
    if (navigator.share) {
      await navigator.share({ text: texto, title: 'Bullwhip' });
      return;
    }
  } catch (e) {
    if (e && e.name === 'AbortError') return;     // la persona cerró el menú
  }
  await copiar(texto, avisar, textos);
  if (blob) descargar(blob, nombreArchivo);
}

export async function copiar(texto, avisar, textos) {
  try {
    await navigator.clipboard.writeText(texto);
  } catch {
    const area = document.createElement('textarea');
    area.value = texto; area.setAttribute('readonly', ''); area.style.position = 'fixed'; area.style.opacity = '0';
    document.body.appendChild(area); area.select();
    try { document.execCommand('copy'); } catch { /* sin portapapeles */ }
    area.remove();
  }
  if (avisar) avisar(textos.copiado);
}

export async function descargarImagen(datosImagen, nombreArchivo) {
  const blob = await comoBlob(dibujarImagen(datosImagen));
  if (blob) descargar(blob, nombreArchivo);
}

function descargar(blob, nombre) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = nombre;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}
