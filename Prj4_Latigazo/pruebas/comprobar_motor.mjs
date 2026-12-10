// Comprueba que el motor de la web (docs/js/motor.js) da lo mismo que el de referencia en Python, semana a semana.
// Uso: node comprobar_motor.mjs   (antes: python generar_vectores.py)
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { Cadena, jugar } from '../../docs/js/motor.js';

const aqui = dirname(fileURLToPath(import.meta.url));
const { escenario, casos } = JSON.parse(readFileSync(join(aqui, 'vectores.json'), 'utf8'));
const mapa = { llega: 'llega', entrante: 'entrante', servido: 'servido', stock: 'stock', pend: 'pend', coste: 'coste',
               en_camino: 'enCamino', te_debe: 'teDebe', pedido: 'pedido' };
let valores = 0, fallos = 0;
for (const caso of casos) {
  const c = jugar(escenario, caso.papel, caso.pedidos);
  for (const [py, js] of Object.entries(mapa)) {
    for (let i = 0; i < 4; i++) {
      const esperado = caso.hist[py][i], obtenido = c.hist[js][i];
      for (let t = 0; t < esperado.length; t++) {
        valores++;
        if (esperado[t] !== obtenido[t]) {
          fallos++;
          if (fallos <= 10) console.log(`✗ ${caso.nombre} · ${py}[${i}][semana ${t + 1}]: esperado ${esperado[t]}, sale ${obtenido[t]}`);
        }
      }
    }
  }
  for (let i = 0; i < 4; i++) {
    valores++;
    if (caso.coste_total[i] !== c.costeTotal[i]) { fallos++; console.log(`✗ ${caso.nombre} · coste total ${i}`); }
  }
  // reanudar a mitad de partida da lo mismo
  if (caso.papel !== null) {
    const r = Cadena.desdePedidos(escenario, caso.papel, caso.pedidos.slice(0, 11));
    valores++;
    if (r.hist.stock[caso.papel][10] !== caso.hist.stock[caso.papel][10]) { fallos++; console.log(`✗ ${caso.nombre} · reanudar`); }
  }
}
console.log(`${casos.length} partidas, ${valores} valores comparados, ${fallos} distintos`);
process.exit(fallos ? 1 : 0);
