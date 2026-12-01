/* Venga tu Reino — biblioteca de días para reutilizar el contenido año tras año.

   La Iglesia no repite las lecturas por fecha, sino por DÍA LITÚRGICO:
   - entre semana en Adviento, Cuaresma y Pascua: el mismo cada año;
   - entre semana en el Tiempo Ordinario: la primera lectura alterna en años pares e impares (I y II);
   - domingos, solemnidades y fiestas: ciclo de tres años (A, B y C);
   - del 17 al 24 de diciembre, en el tiempo de Navidad y en las fiestas de santos (San Andrés, Guadalupe…): por fecha.
   Por eso cada día guardado se archiva en biblioteca/<clave>.json con lo que se puede reutilizar
   (lecturas, Evangelio y comentario, datos fijos de la Misa, Encuentro). Lo propio de cada año
   (celebración, rango, color, santo del día, persona y hecho del día) se escribe nuevo.
   El Catecismo en un año se archiva por números en biblioteca/catecismo/<desde>-<hasta>.json.

   Lo usa tareas/dias.js (comandos clave, reciclar y biblioteca; y escribir/completar guardan aquí solos). */
'use strict';
const fs = require('fs'), path = require('path');
const RAIZ = path.resolve(__dirname, '..');
const BIB = path.join(RAIZ, 'biblioteca');
let C = null; const cal = () => C || (C = require('./calendario-app.js'));
const slug = s => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

function clave(fecha) {
  const [y, m, d] = fecha.split('-').map(Number), t = new Date(y, m - 1, d, 12);
  const L = cal().liturgia(t), dow = t.getDay(), r = L.rango || '', mmdd = fecha.slice(5);
  const S = cal().santoDia(t, L);
  if (S && /Solemnidad|Fiesta/.test(S.r || '')) return 'santo-' + slug(S.n); /* fiesta de un santo en fecha fija: mismas lecturas cada año */
  if (L.tiempo === 'Adviento' && m === 12 && d >= 17 && dow !== 0 && !/Solemnidad|Fiesta/.test(r)) return 'adviento-' + mmdd;
  if (/Solemnidad|Fiesta/.test(r) || dow === 0) return slug(L.titulo) + '-ciclo-' + cal().cicloDom(t).toLowerCase();
  if (L.tiempo === 'Navidad') return 'navidad-' + mmdd;
  if (L.tiempo === 'Tiempo Ordinario') return slug(L.titulo) + '-ano-' + cal().cicloSem(t).toLowerCase();
  return slug(L.titulo);
}

const MISA_FIJA = ['segunda', 'gloria', 'credo', 'salmo', 'evangelioIntro', 'relato', 'homilia', 'fieles'];
function guardar(H) {
  if (!H || !H.fecha || !H.evangelio) return null;
  const k = clave(H.fecha), misa = {};
  MISA_FIJA.forEach(x => { if (H.misa && x in H.misa) misa[x] = H.misa[x]; });
  fs.mkdirSync(BIB, { recursive: true });
  fs.writeFileSync(path.join(BIB, k + '.json'), JSON.stringify({ clave: k, origen: H.fecha, celebracionOrigen: H.misa && H.misa.celebracion || H.titulo, lecturas: H.lecturas, evangelio: H.evangelio, misa, encuentro: H.encuentro }, null, 1) + '\n');
  if (H.catecismo && H.catecismo.desde) {
    fs.mkdirSync(path.join(BIB, 'catecismo'), { recursive: true });
    fs.writeFileSync(path.join(BIB, 'catecismo', H.catecismo.desde + '-' + H.catecismo.hasta + '.json'), JSON.stringify(H.catecismo, null, 1) + '\n');
  }
  return k;
}

function recuperar(fecha, plan) {
  const k = clave(fecha), f = path.join(BIB, k + '.json');
  if (!fs.existsSync(f)) return { clave: k, base: null };
  const B = JSON.parse(fs.readFileSync(f, 'utf8'));
  const base = { fecha, lecturas: B.lecturas, evangelio: B.evangelio, misa: Object.assign({}, B.misa), encuentro: B.encuentro };
  if (plan) { const c = path.join(BIB, 'catecismo', plan.desde + '-' + plan.hasta + '.json'); if (fs.existsSync(c)) base.catecismo = JSON.parse(fs.readFileSync(c, 'utf8')); }
  return { clave: k, base, origen: B.origen, celebracionOrigen: B.celebracionOrigen };
}

module.exports = { clave, guardar, recuperar, BIB };
