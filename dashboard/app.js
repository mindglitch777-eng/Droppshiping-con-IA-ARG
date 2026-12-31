{
const $ = (s, r = document) => r.querySelector(s), main = $('#main');
const esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const link = (u, t) => /^https?:\/\//.test(u || '') ? `<a class="src" href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(t)}</a>` : '';
const nf = (x, d = 0) => x == null || !Number.isFinite(x) ? 'sin dato' : x.toLocaleString('es-AR', {maximumFractionDigits: d, minimumFractionDigits: d});
const money = (x, c) => x == null ? 'sin dato' : `${x < 0 ? '-' : ''}${c === 'USD' ? 'USD\u00a0' : '$\u00a0'}${nf(Math.abs(x), c === 'USD' ? 2 : 0)}`;
const MK = {AR: 'Argentina', US: 'Estados Unidos'};
const ST = {CONFIRMADO: 'Dato confirmado', DECLARACION_PROVEEDOR: 'Lo dice el proveedor', ESTIMACION: 'Estimación', HIPOTESIS: 'Hipótesis', DESCONOCIDO: 'Desconocido'};
const STC = {CONFIRMADO: 'e1', DECLARACION_PROVEEDOR: 'e2', ESTIMACION: 'e3', HIPOTESIS: 'e4', DESCONOCIDO: 'e5'};
const VL = ['', 'No investigado', 'Información encontrada', 'Información confirmada', 'Condiciones verificadas', 'Prueba operativa completada', 'Aprobado para evaluación comercial'];
const CL = {APROBADO: ['good', '✓ Aprobado'], CANDIDATO: ['warn', '◐ Candidato'], 'EN OBSERVACION': ['neu', '○ En observación'], 'DATOS INSUFICIENTES': ['neu', '… Faltan datos'], DESCARTADO: ['bad', '✕ Descartado']};
const COMP = {demanda: 'Demanda', viral: 'Potencial viral', rentabilidad: 'Rentabilidad', proveedor: 'Proveedor', competencia: 'Competencia', logistica: 'Logística', branding: 'Marca'};
const F = {description: 'Descripción', problem: 'Problema que resuelve', sale_price: 'Precio de venta', equivalent_price: 'Equivalente más barato', supplier_price: 'Precio del proveedor', shipping_cost: 'Envío por pedido',
  competitors: 'Competidores', demand: 'Demanda', trend: 'Tendencia', trends: 'Tendencias', interest_evidence: 'Evidencia de interés', visual_demo: 'Demostración visual', content_potential: 'Potencial de contenido',
  return_risk: 'Riesgo de devolución', branding: 'Marca propia', website: 'Sitio', warehouse_location: 'Depósito', categories: 'Categorías', catalog: 'Catálogo', costs: 'Costos', min_order: 'Pedido mínimo',
  subscription: 'Suscripción mensual', commissions: 'Comisiones', shipping: 'Envíos', processing_time: 'Procesamiento', delivery_time: 'Entrega', tracking: 'Tracking', packaging: 'Embalaje', white_label: 'Marca blanca',
  returns: 'Devoluciones', warranty: 'Garantía', integrations: 'Integraciones', api: 'API', order_automation: 'Pedidos automáticos', eligibility: 'Requisitos', problems: 'Problemas del consumidor',
  popular_products: 'Productos populares', competition: 'Competencia', saturation: 'Saturación', avg_price: 'Precio medio', differentiation: 'Diferenciación', viral_potential: 'Potencial viral', expansion: 'Ampliación',
  demand_signal: 'Señal de demanda', purchase_intent: 'Intención de compra', formats: 'Formatos', top_hooks: 'Ganchos', weight_g: 'Peso (g)', sale_price_observations: 'Precios vistos', payment_fee_pct: 'Comisión de cobro'};
const label = k => F[k] || (k[0].toUpperCase() + k.slice(1).replace(/_/g, ' '));
const SEC = [['overview', 'Resumen'], ['markets', 'Mercados'], ['niches', 'Nichos'], ['products', 'Productos'], ['suppliers', 'Proveedores'],
  ['content', 'Contenido'], ['profitability', 'Rentabilidad'], ['opportunities', 'Oportunidades'], ['reports', 'Informes']];
let D, UI = {};
try { UI = JSON.parse(localStorage.getItem('adi-ui') || '{}') || {}; } catch {}
const save = () => { try { localStorage.setItem('adi-ui', JSON.stringify(UI)); } catch {} };

const fv = (f, k) => !f || f.s === 'DESCONOCIDO' ? null : f.n != null ? (f.c ? money(f.n, f.c) : nf(f.n, f.n % 1 ? 2 : 0)) : f.b != null && f.v == null ? (f.b ? 'Sí' : 'No') : f.v;
const tag = c => { const [k, t] = CL[c] || ['neu', 'Sin puntaje']; return `<span class="tag ${k}">${t}</span>`; };
const median = a => { a = a.filter(Number.isFinite).sort((x, y) => x - y); return a.length ? (a[(a.length - 1) >> 1] + a[a.length >> 1]) / 2 : null; };
const nicheName = (id, m) => (D.niches.find(n => n.id === id && n.market === m) || D.niches.find(n => n.id === id) || {}).name || id || 'Sin nicho';
const applyWeights = () => { for (const p of D.products) { const s = p.score0; if (!s) continue; p.score = s; if (!UI.weights) continue;
  const d = s.detail, v = Calc.verdict(d.componentes, d.fijas, d.reglas, UI.weights), sum = Object.values(UI.weights).reduce((a, b) => a + b, 0);
  const comp = Object.fromEntries(Object.entries(d.componentes).map(([k, c]) => { const w = 100 * UI.weights[k] / sum; return [k, {...c, maximo: +w.toFixed(1), puntos: +(w * (c.valor || 0)).toFixed(1)}]; }));
  p.score = {...s, total: v.total, raw: v.raw, coverage: v.coverage, classification: v.cls, detail: {...d, componentes: comp, penalizaciones: v.data ? [...d.fijas, {motivo: 'Falta de datos o evidencia floja', puntos: v.data, porque: `cobertura de señales ${nf(v.coverage)} %`}] : d.fijas}}; } };
const ranked = () => D.products.filter(p => p.score).sort((a, b) => b.score.total - a.score.total);
const eco = p => p.score?.detail.economia;
const SOFT = e => ['ESTIMACION', 'HIPOTESIS'].includes(e.evidence);
const none = what => `<div class="empty"><h3 style="margin-top:0">Todavía no hay ${what}</h3><p>La investigación está en curso. Acá solo se muestran datos con fuente, así que esta sección queda vacía hasta que lleguen.</p></div>`;
const bars = (rows, max) => `<div class="bars">${rows.map(r => `<${r.href ? `a href="${esc(r.href)}"` : 'div'} title="${esc(r.tip || '')}"><span>${esc(r.t)}</span><span class="num">${esc(r.shown ?? r.n)}</span><i><u style="width:${Math.max(0, Math.min(100, 100 * r.n / max))}%"></u></i></${r.href ? 'a' : 'div'}>`).join('')}</div>`;
const tableOf = (head, rows, cls = 'stack') => `<table class="${cls}"><thead><tr>${head.map(h => `<th class="${h[1] || ''}">${esc(h[0])}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, i) => `<td class="${head[i][1] || ''}" data-l="${esc(head[i][0])}">${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
const linkify = t => esc(t).replace(/\((https?:\/\/[^\s)]+)\)/g, '(<a href="$1" target="_blank" rel="noopener noreferrer">ver</a>)').replace(/; /g, ';<br>');
const provenance = f => `<span class="st">${ST[f.s]}${f.a ? ', ' + esc(f.a) : ''}${f.u ? ' · ' + link(f.u, 'fuente') : ''}</span>`;
const factTable = facts => tableOf([['Campo'], ['Dato']], Object.entries(facts).map(([k, f]) => [esc(label(k)),
  `<div>${k === 'website' && f.v ? link(f.v, f.v) || esc(f.v) : k.endsWith('_observations') ? linkify(fv(f, k) ?? 'Sin dato') : esc(fv(f, k) ?? 'Sin dato')}${f.l ? ` <small>(nivel ${f.l} de 5)</small>` : ''}${f.o ? `<br><small>${esc(f.o)}</small>` : ''}${provenance(f)}</div>`]), 'facts');
const selectEl = (id, name, opts) => `<label>${name}<select id="${id}">${opts.map(([v, t]) => `<option value="${esc(v)}"${(UI[id] || '') === v ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select></label>`;
const markets = [['', 'Los dos'], ['AR', 'Argentina'], ['US', 'Estados Unidos']];
function wire(ids, fn) { for (const id of ids) $('#' + id).addEventListener('input', e => { UI[id] = e.target.value; UI.shown = 0; save(); fn(); }); fn(); }

function evidence() {
  const n = {}; let total = 0;
  for (const e of [...D.products, ...D.suppliers, ...D.niches]) for (const f of Object.values(e.facts)) { n[f.s] = (n[f.s] || 0) + 1; total++; }
  if (!total) return '';
  const ks = Object.keys(ST).filter(k => n[k]);
  return `<h2>Qué tan firme es la evidencia</h2><p>${nf(total)} datos relevados, según su respaldo.</p>
  <div class="seg" role="img" aria-label="${ks.map(k => `${ST[k]}: ${n[k]}`).join(', ')}">${ks.map(k => `<i style="flex:${n[k]};background:var(--${STC[k]})" title="${ST[k]}: ${n[k]}"></i>`).join('')}</div>
  <ul class="key">${ks.map(k => `<li><i style="background:var(--${STC[k]})"></i>${ST[k]}: <b>${nf(n[k])}</b> (${nf(100 * n[k] / total)} %)</li>`).join('')}</ul>`;
}
// Junta por motivo lo que frena a cada producto (pendientes) y lo que le resta puntos (riesgos)
const tally = (rows, key) => { const m = new Map(); for (const [p, x] of rows) { const t = key(x); m.set(t, [...(m.get(t) || []), p]); } return [...m].sort((a, b) => b[1].length - a[1].length); };
function pending() {
  const l = ranked().filter(p => p.score.classification !== 'DESCARTADO'); if (!l.length) return '';
  const item = ([t, ps]) => `<li><details><summary>${esc(t[0].toUpperCase() + t.slice(1))}: ${ps.length}</summary>${ps.slice(0, 40).map(p => `<a href="#${esc(p.id)}">${esc(p.name)}</a>`).join('<br>')}</details></li>`;
  const todo = tally(l.flatMap(p => p.score.detail.bloqueos.map(b => [p, b])), b => b), risk = tally(l.flatMap(p => p.score.detail.penalizaciones.map(x => [p, x])), x => x.motivo);
  return `<h2>Riesgos y pendientes</h2><p class="mute">Cantidad de productos no descartados en cada caso.</p><div class="two"><section><h3>Qué falta investigar</h3><ul>${todo.map(item).join('') || '<li>Nada pendiente</li>'}</ul></section><section><h3>Riesgos detectados</h3><ul>${risk.map(item).join('') || '<li>Ninguno</li>'}</ul></section></div>`;
}
const V = {};
V.overview = () => {
  const r = ranked(), top = r[0], cnt = c => r.filter(p => p.score.classification === c).length;
  const bad = D.issues.filter(i => i.severity === 'error');
  main.innerHTML = `<h1>${top && top.score.classification !== 'DATOS INSUFICIENTES' ? (D.headline ? esc(D.headline) : cnt('APROBADO') ? `${esc(top.name)} encabeza el ranking con ${nf(top.score.total, 1)} puntos` : 'Todavía no hay un producto para elegir') : 'La investigación está en curso'}</h1>
  <p class="lead">${top ? `${cnt('APROBADO') ? `${cnt('APROBADO')} productos aprobados.` : 'Ningún producto está aprobado todavía: para eso hay que verificar condiciones directamente con el proveedor.'}` : 'El panel se llena solo a medida que entran datos con fuente. Nada de lo que ves acá es de ejemplo.'}</p>
  <div class="figs">${[[D.products.length, 'productos investigados'], [D.suppliers.length, 'proveedores'], [new Set(D.niches.map(n => n.id)).size, 'nichos'], [D.videos.length, 'videos analizados'], [cnt('CANDIDATO') + cnt('APROBADO'), 'candidatos o aprobados']].map(([n, t]) => `<div><b>${nf(n)}</b><span>${t}</span></div>`).join('')}</div>
  <div class="two"><section>${r.length ? `<h2>Los diez mejores puntajes</h2>${bars(r.slice(0, 10).map(p => ({t: `${p.name} (${p.market === 'AR' ? 'Argentina' : 'EE. UU.'})`, n: p.score.total, shown: nf(p.score.total, 1), href: '#' + p.id})), 100)}` : none('productos')}</section>
  <section>${evidence()}${D.issues.length ? `<details><summary>${nf(D.issues.length)} observaciones de calidad de datos${bad.length ? `, ${bad.length} registros rechazados` : ''}</summary><ul>${D.issues.slice(0, 100).map(i => `<li><small>${esc(i.entity)}: ${esc(i.message)}</small></li>`).join('')}</ul></details>` : ''}</section></div>
  ${pending()}`;
};
V.markets = () => {
  const row = (t, fn) => [t, ...['AR', 'US'].map(m => { const x = fn(m); return x == null ? '<span class="mute">sin dato</span>' : esc(x); })];
  const P = m => D.products.filter(p => p.market === m), S = m => D.suppliers.filter(s => s.market === m);
  const E = m => P(m).map(eco).filter(e => e && !e.missing.length);
  const days = m => median(S(m).map(s => s.facts.delivery_time?.d1));
  const cur = m => D.config[m].currency;
  const par = {channel: 'Canal considerado', payment_fee_pct: 'Comisión de cobro (%)', payment_fee_fixed: 'Comisión fija de cobro', store_fee_pct: 'Comisión de la tienda (%)', tax_pct: 'Impuestos sobre la venta (%)', payout_days: 'Días hasta cobrar', fixed_monthly: 'Costo fijo mensual', return_rate: 'Devoluciones (%)', refund_rate: 'Reembolsos (%)'};
  main.innerHTML = `<h1>Argentina y Estados Unidos, lado a lado</h1>
  ${tableOf([['Indicador'], ['Argentina'], ['Estados Unidos']], [
    row('Productos investigados', m => nf(P(m).length)), row('Proveedores', m => nf(S(m).length)),
    row('Proveedores desde una unidad', m => S(m).length ? nf(S(m).filter(s => s.facts.min_order?.n <= 1).length) : null),
    row('Entrega máxima típica (mediana)', m => days(m) == null ? null : nf(days(m)) + ' días'),
    row('Precio de venta (mediana)', m => { const x = median(P(m).filter(p => p.facts.sale_price?.c === cur(m)).map(p => p.facts.sale_price.n)); return x == null ? null : money(x, cur(m)); }),
    row('Contribución por pedido (mediana)', m => E(m).length ? money(median(E(m).map(e => e.contribution)), cur(m)) : null),
    row('Contribución sobre la venta (mediana)', m => E(m).length ? nf(median(E(m).map(e => e.contribution_pct)), 1) + ' %' : null),
    row('Productos con cuenta completa', m => P(m).length ? `${E(m).length} de ${P(m).length}` : null),
    row('Mejor puntaje', m => { const x = ranked().find(p => p.market === m); return x ? `${nf(x.score.total, 1)}, ${x.name}` : null; })], '')}
  <h2>Comisiones, impuestos y supuestos de la calculadora</h2>
  <div class="two">${['AR', 'US'].map(m => `<section><h3>${MK[m]}</h3>${tableOf([['Parámetro'], ['Valor']], Object.entries(par).map(([k, t]) => { let p = D.config[m][k]; if (typeof p !== 'object' || !p) p = {value: p, status: p ? null : 'DESCONOCIDO'};
    return [t, `<div>${p.value == null ? 'Sin dato' : esc(typeof p.value === 'number' ? nf(p.value, p.value % 1 ? 2 : 0) : p.value)}${p.note ? `<br><small>${esc(p.note)}</small>` : ''}${p.status ? provenance({s: p.status, a: p.accessed, u: p.source_url}) : ''}</div>`]; }), 'facts')}</section>`).join('')}</div>`;
};
V.niches = () => {
  if (!D.niches.length) return main.innerHTML = '<h1>Comparación de nichos</h1>' + none('nichos');
  main.innerHTML = `<h1>Comparación de nichos</h1><p class="lead">Niveles de 1 a 5, donde 5 es mucho. En competencia y saturación conviene un número bajo.</p>
  <div class="filters">${selectEl('n_market', 'Mercado', markets)}${selectEl('n_sort', 'Ordenar por', [['', 'Mejor puntaje medio'], ['demand', 'Más demanda'], ['viral_potential', 'Más potencial viral'], ['competition', 'Menos competencia']])}</div><div id="out"></div>`;
  wire(['n_market', 'n_sort'], () => {
    const k = UI.n_sort, rows = D.niches.filter(n => !UI.n_market || n.market === UI.n_market).map(n => {
      const ps = D.products.filter(p => p.niche_id === n.id && p.market === n.market && p.score);
      return {n, c: ps.length, avg: ps.length ? ps.reduce((a, p) => a + p.score.total, 0) / ps.length : null}; });
    rows.sort((a, b) => k === 'competition' ? (a.n.facts[k]?.l ?? 9) - (b.n.facts[k]?.l ?? 9) : k ? (b.n.facts[k]?.l ?? 0) - (a.n.facts[k]?.l ?? 0) : (b.avg ?? -1) - (a.avg ?? -1));
    const L = (n, f) => n.facts[f]?.l ?? '–';
    $('#out').innerHTML = tableOf([['Nicho'], ['Mercado'], ['Demanda', 'num'], ['Competencia', 'num'], ['Saturación', 'num'], ['Viral', 'num'], ['Productos', 'num'], ['Puntaje medio', 'num']],
      rows.map(({n, c, avg}) => [`<a href="#${esc(n.id)}--${n.market.toLowerCase()}">${esc(n.name)}</a>`, MK[n.market], L(n, 'demand'), L(n, 'competition'), L(n, 'saturation'), L(n, 'viral_potential'), c, avg == null ? '–' : nf(avg, 1)]));
  });
};
function productRows(list, box) {
  const step = 40, draw = () => { const n = UI.shown || step;
    box.innerHTML = `<p class="mute">${nf(list.length)} productos</p><ul class="list">${list.slice(0, n).map(p => { const e = eco(p); return `<li><a class="row" href="#${esc(p.id)}"><span class="n">${p.score ? nf(p.score.total) : '–'}</span><span><strong>${esc(p.name)}</strong><small>${MK[p.market]} · ${esc(nicheName(p.niche_id, p.market))} · vende a ${esc(fv(p.facts.sale_price) ?? 'precio sin dato')}${e && !e.missing.length ? ` · ${e.contribution < 0 ? 'pierde' : 'deja'} ${money(Math.abs(e.contribution), e.currency)} (${nf(e.contribution_pct)} %${SOFT(e) ? ', estimado' : ''})` : ' · margen sin calcular'}</small>${p.score ? tag(p.score.classification) : ''}</span></a></li>`; }).join('')}</ul>${list.length > n ? '<p><button id="more" style="margin-top:16px">Ver más</button></p>' : ''}`;
    $('#more')?.addEventListener('click', () => { UI.shown = n + step; draw(); }); };
  draw();
}
V.products = () => {
  if (!D.products.length) return main.innerHTML = '<h1>Productos investigados</h1>' + none('productos');
  const ns = [...new Map(D.products.map(p => [p.niche_id || '', nicheName(p.niche_id, p.market)]))].filter(x => x[0]).sort((a, b) => a[1].localeCompare(b[1]));
  main.innerHTML = `<h1>Productos investigados</h1><div class="filters"><label>Buscar<input id="p_q" type="search" value="${esc(UI.p_q)}"></label>${selectEl('p_market', 'Mercado', markets)}${selectEl('p_niche', 'Nicho', [['', 'Todos'], ...ns])}${selectEl('p_class', 'Clasificación', [['', 'Todas'], ...Object.entries(CL).map(([k, v]) => [k, v[1].slice(2)])])}${selectEl('p_sort', 'Ordenar por', [['', 'Puntaje'], ['margin', 'Margen'], ['name', 'Nombre']])}</div><div id="out"></div>`;
  const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  wire(['p_q', 'p_market', 'p_niche', 'p_class', 'p_sort'], () => {
    const q = norm(UI.p_q || ''), m = p => eco(p)?.contribution_pct ?? -1e9;
    const l = D.products.filter(p => (!q || norm(p.name + ' ' + (p.facts.description?.v || '')).includes(q)) && (!UI.p_market || p.market === UI.p_market) && (!UI.p_niche || p.niche_id === UI.p_niche) && (!UI.p_class || p.score?.classification === UI.p_class));
    l.sort(UI.p_sort === 'name' ? (a, b) => a.name.localeCompare(b.name) : UI.p_sort === 'margin' ? (a, b) => m(b) - m(a) : (a, b) => (b.score?.total ?? 0) - (a.score?.total ?? 0));
    productRows(l, $('#out'));
  });
};
const idea = i => `<li><b>${esc(i.hook)}</b><br><small>${esc(i.format)}${i.duration_s ? `, ${nf(i.duration_s)} s` : ''}</small><br>${esc(i.development)}${i.demo ? `<br>Demostración: ${esc(i.demo)}` : ''}${i.cta ? `<br>Llamado: ${esc(i.cta)}` : ''}${i.resources ? `<br><small>Recursos: ${esc(i.resources)}</small>` : ''}</li>`;
const videoRow = v => [`${link(v.url, v.title || v.url)}<br><small>${esc(v.channel || '')} · ${esc(v.platform || '')}</small>`, v.views == null ? 'sin dato' : nf(v.views), esc(v.format || 'sin dato'), esc(v.hook || 'sin dato'), esc(v.comment_signals || 'sin dato')];
const vHead = [['Video'], ['Vistas', 'num'], ['Formato'], ['Gancho'], ['Señales en comentarios']];
function product(p) {
  const s = p.score, sup = D.suppliers.find(x => x.id === p.supplier_id), ideas = D.ideas.filter(i => i.product_id === p.id), vids = D.videos.filter(v => v.product_id === p.id), e = eco(p);
  main.innerHTML = `<p><a href="#products">Volver a productos</a></p><h1>${esc(p.name)}</h1><p class="lead">${MK[p.market]} · ${esc(nicheName(p.niche_id, p.market))} · ${sup ? `<a href="#${esc(sup.id)}">${esc(sup.name)}</a>` : p.supplier_id ? 'proveedor todavía sin cargar' : 'sin proveedor'}</p>
  ${s ? `<p><span class="big">${nf(s.total, 1)}</span> de 100 &nbsp; ${tag(s.classification)}</p><p class="mute">${nf(s.raw, 1)} puntos brutos menos ${nf(s.raw - s.total, 1)} de penalizaciones. Cobertura de datos: ${nf(s.coverage)} %.</p>
  ${s.detail.bloqueos.length ? `<div class="panel"><h3>Qué falta para aprobarlo</h3><ul>${s.detail.bloqueos.map(b => `<li>${esc(b)}</li>`).join('')}</ul></div>` : ''}
  <div class="two"><section><h2>De dónde sale el puntaje</h2>${Object.entries(s.detail.componentes).map(([k, c]) => `<details><summary>${COMP[k]}: ${nf(c.puntos, 1)} de ${c.maximo}</summary><ul>${c.senales.map(x => `<li>${esc(x.senal)}: ${x.valor == null ? 'sin dato' : `${nf(100 * x.valor)} %`}${x.dato != null ? ` <small>(${esc(x.dato)})</small>` : ''}${provenance({s: x.estado, a: x.fecha, u: x.fuente})}</li>`).join('')}</ul></details>`).join('')}
  <h3>Penalizaciones</h3><ul>${s.detail.penalizaciones.map(x => `<li>${esc(x.motivo)}: menos ${nf(x.puntos, 1)} <small>(${esc(x.porque)})</small></li>`).join('') || '<li>Ninguna</li>'}</ul></section>
  <section><h2>Cuenta por pedido</h2>${e.missing.length ? `<p>No se puede calcular. Falta: ${e.missing.map(x => esc(label(x).toLowerCase())).join(', ')}.</p>` : (SOFT(e) ? '<p class="warn">Margen estimado: al menos uno de los precios (venta, costo o envío) no está confirmado. Mirá la ficha de abajo.</p>' : '') + tableOf([['Concepto'], ['Importe', 'num']], breakdown(e, e.currency), '') + `<p style="margin-top:14px"><button id="tocalc">Abrir en la calculadora</button></p>`}</section></div>` : ''}
  <h2>Ficha con fuentes</h2>${factTable(p.facts)}
  ${Object.keys(p.signal).length ? `<h2>Señales en contenido</h2>${factTable(p.signal)}` : ''}
  ${vids.length ? `<h2>Videos relacionados</h2>${tableOf(vHead, vids.map(videoRow))}` : ''}
  <h2>Ideas de video</h2>${ideas.length ? `<ol>${ideas.map(idea).join('')}</ol>` : '<p>Todavía no hay ideas cargadas para este producto.</p>'}`;
  $('#tocalc')?.addEventListener('click', () => { UI.c_product = p.id; preset(p.id); location.hash = 'profitability'; });
}
function niche(n) {
  const l = ranked().filter(p => p.niche_id === n.id && p.market === n.market);
  main.innerHTML = `<p><a href="#niches">Volver a nichos</a></p><h1>${esc(n.name)}</h1><p class="lead">${MK[n.market]}</p>${factTable(n.facts)}<h2>Productos de este nicho</h2><div id="out"></div>`;
  productRows(l, $('#out'));
}
V.suppliers = () => {
  if (!D.suppliers.length) return main.innerHTML = '<h1>Proveedores</h1>' + none('proveedores');
  main.innerHTML = `<h1>Proveedores y su verificación</h1><p class="lead">Leer la web de un proveedor lo deja como máximo en nivel 2. Los niveles 4 a 6 piden confirmación directa y pedidos de prueba.</p>
  <div class="filters">${selectEl('s_market', 'Mercado', markets)}${selectEl('s_level', 'Nivel mínimo', [['', 'Cualquiera'], ...VL.slice(1).map((t, i) => [String(i + 1), `${i + 1}. ${t}`])])}${selectEl('s_one', 'Pedido mínimo', [['', 'Cualquiera'], ['1', 'Desde una unidad']])}</div><div id="out"></div>`;
  wire(['s_market', 's_level', 's_one'], () => {
    const l = D.suppliers.filter(s => (!UI.s_market || s.market === UI.s_market) && (!UI.s_level || s.verification_level >= +UI.s_level) && (!UI.s_one || s.facts.min_order?.n <= 1)).sort((a, b) => b.verification_level - a.verification_level || a.name.localeCompare(b.name));
    const g = (s, k) => esc(fv(s.facts[k]) ?? 'sin dato');
    $('#out').innerHTML = `<p class="mute">${l.length} proveedores</p>` + tableOf([['Proveedor'], ['Mercado'], ['Verificación'], ['Depósito'], ['Mínimo'], ['Suscripción'], ['Entrega'], ['Devoluciones']], l.map(s => [`<a href="#${esc(s.id)}">${esc(s.name)}</a>`, MK[s.market], `${s.verification_level}. ${VL[s.verification_level]}`, g(s, 'warehouse_location'), g(s, 'min_order'), g(s, 'subscription'), g(s, 'delivery_time'), g(s, 'returns')]));
  });
};
function supplier(s) {
  const l = ranked().filter(p => p.supplier_id === s.id);
  main.innerHTML = `<p><a href="#suppliers">Volver a proveedores</a></p><h1>${esc(s.name)}</h1><p class="lead">${MK[s.market]} · nivel ${s.verification_level} de 6: ${VL[s.verification_level].toLowerCase()}</p>${factTable(s.facts)}${l.length ? '<h2>Productos investigados</h2><div id="out"></div>' : ''}`;
  if (l.length) productRows(l, $('#out'));
}
V.content = () => {
  if (!D.videos.length && !D.ideas.length) return main.innerHTML = '<h1>Contenido con intención de compra</h1>' + none('videos analizados');
  const cnt = {}; for (const v of D.videos) if (v.format) cnt[v.format] = (cnt[v.format] || 0) + 1;
  const fm = Object.entries(cnt).sort((a, b) => b[1] - a[1]);
  const intent = D.products.filter(p => p.signal.purchase_intent?.l).sort((a, b) => b.signal.purchase_intent.l - a.signal.purchase_intent.l).slice(0, 10);
  const withIdeas = D.products.filter(p => D.ideas.some(i => i.product_id === p.id));
  main.innerHTML = `<h1>Contenido con intención de compra</h1><p class="lead">Muchas vistas no alcanzan. Importa si en los comentarios preguntan precio, link o dónde se compra.</p>
  <div class="two"><section>${fm.length ? `<h2>Formatos que más aparecen</h2>${bars(fm.slice(0, 10).map(([t, n]) => ({t, n, shown: `${n} videos`})), fm[0][1])}` : ''}</section><section>${intent.length ? `<h2>Donde más se pregunta por comprar</h2><p class="mute">Nivel de 1 a 5</p>${bars(intent.map(p => ({t: p.name, n: p.signal.purchase_intent.l, href: '#' + p.id, tip: p.signal.purchase_intent.v})), 5)}` : ''}</section></div>
  <h2>Ideas por producto</h2>${withIdeas.length ? `<label>Producto<select id="i_product">${withIdeas.map(p => `<option value="${esc(p.id)}"${UI.i_product === p.id ? ' selected' : ''}>${esc(p.name)} (${p.market})</option>`).join('')}</select></label><div id="ideas"></div>` : '<p>Todavía no hay ideas cargadas.</p>'}
  <h2>Videos analizados</h2><div class="filters"><label>Buscar en título, gancho o formato<input id="v_q" type="search" value="${esc(UI.v_q)}"></label></div><div id="out"></div>`;
  if (withIdeas.length) { const f = () => { $('#ideas').innerHTML = `<ol>${D.ideas.filter(i => i.product_id === $('#i_product').value).map(idea).join('')}</ol>`; }; $('#i_product').addEventListener('input', e => { UI.i_product = e.target.value; save(); f(); }); f(); }
  wire(['v_q'], function draw() { const q = (UI.v_q || '').toLowerCase(), n = UI.shown || 40, l = D.videos.filter(v => !q || [v.title, v.hook, v.format, v.channel].join(' ').toLowerCase().includes(q));
    $('#out').innerHTML = `<p class="mute">${nf(l.length)} videos</p>` + tableOf(vHead, l.slice(0, n).map(videoRow)) + (l.length > n ? '<p><button id="more" style="margin-top:16px">Ver más</button></p>' : ''); $('#more')?.addEventListener('click', () => { UI.shown = n + 40; draw(); }); });
};
const breakdown = (r, c) => [['Venta', r.revenue], ['Producto', -(r.product_cost ?? 0)], ['Envío', -(r.shipping_cost ?? 0)], ['Margen bruto', r.gross_margin, 1], ['Comisión del proveedor', -r.supplier_fee], ['Comisión de la tienda', -r.store_fee], ['Comisión de cobro', -r.payment_fee], ['Impuestos', -r.tax], ['Devoluciones esperadas', -r.returns], ['Reembolsos esperados', -r.refunds], ['Otros', -r.other], ['Te queda por pedido', r.contribution, 1]]
  .filter(x => x[2] || Math.abs(x[1]) > 1e-9).map(([t, n, b]) => b ? [`<b>${t}</b>`, `<b>${money(n, c)}</b>`] : [t, money(n, c)]);
const CF = [['sale_price', 'Precio de venta'], ['shipping_charged', 'Envío que paga el cliente'], ['product_cost', 'Costo del producto'], ['shipping_cost', 'Envío que pagás'], ['supplier_fee_pct', 'Comisión del proveedor (%)'], ['store_fee_pct', 'Comisión de la tienda (%)'], ['payment_fee_pct', 'Comisión de cobro (%)'], ['payment_fee_fixed', 'Comisión fija de cobro'], ['tax_pct', 'Impuestos sobre la venta (%)'], ['other_per_order', 'Otros gastos por pedido'], ['return_rate', 'Devoluciones (%)'], ['return_shipping', 'Costo de envío de vuelta'], ['product_recovered_pct', 'Costo recuperado al devolver (%)'], ['refund_rate', 'Reembolsos sin devolución (%)'], ['fixed_monthly', 'Costos fijos por mes'], ['target_margin_pct', 'Ganancia que querés (%)'], ['cac', 'Publicidad por pedido'], ['orders_month', 'Pedidos por mes, para repartir los fijos']];
const WF = [['payout_days', 'Días hasta que acredita la pasarela'], ['orders_per_day', 'Pedidos por día']];
function preset(id) {
  const p = D.products.find(x => x.id === id), m = p?.market || UI.c_market || 'AR', c = D.config[m], e = p && eco(p), g = k => c[k]?.value ?? 0;
  UI.c_market = m; UI.calc = Object.fromEntries(CF.map(([k]) => [k, 0]));
  Object.assign(UI.calc, {payment_fee_pct: g('payment_fee_pct'), payment_fee_fixed: g('payment_fee_fixed'), store_fee_pct: g('store_fee_pct'), tax_pct: g('tax_pct'), return_rate: g('return_rate'), refund_rate: g('refund_rate'), fixed_monthly: g('fixed_monthly'), payout_days: g('payout_days'), orders_per_day: 1});
  if (e && !e.missing.length) Object.assign(UI.calc, {sale_price: +e.sale_price.toFixed(2), product_cost: +e.product_cost.toFixed(2), shipping_cost: +e.shipping_cost.toFixed(2), return_shipping: +e.shipping_cost.toFixed(2)});
  save();
}
V.profitability = () => {
  if (!UI.calc) preset(ranked().find(p => !eco(p).missing.length)?.id || '');
  const ps = ranked().filter(p => !eco(p).missing.length);
  const field = ([k, t]) => `<label>${t}<input id="c_${k}" type="number" inputmode="decimal" min="0" step="any" value="${esc(UI.calc[k])}"></label>`;
  main.innerHTML = `<h1>Cuánto te queda por pedido</h1><p class="lead">Sin contar publicidad. Cambiá cualquier número y se recalcula.</p>
  <div class="filters"><label>Mercado<select id="c_market"><option value="AR"${UI.c_market === 'AR' ? ' selected' : ''}>Argentina (pesos)</option><option value="US"${UI.c_market === 'US' ? ' selected' : ''}>Estados Unidos (dólares)</option></select></label><label>Cargar un producto<select id="c_product"><option value="">${ps.length ? 'Elegir…' : 'Todavía no hay productos con precios completos'}</option>${ps.map(p => `<option value="${esc(p.id)}"${UI.c_product === p.id ? ' selected' : ''}>${esc(p.name)} (${p.market})</option>`).join('')}</select></label></div>
  <div class="two calc"><section><div class="fields">${CF.map(field).join('')}</div></section><section id="res" aria-live="polite"></section></div>
  <h2>Capital de trabajo</h2><p>El proveedor cobra cuando entra el pedido y la pasarela te acredita después. Esta es la plata que tenés que poner para cubrir ese hueco.</p><div class="fields">${WF.map(field).join('')}</div><div id="wc"></div>
  <h2>Impuestos</h2><p>El porcentaje de impuestos es una estimación hasta que lo valide un contador. Las fuentes de cada comisión están en <a href="#markets">Mercados</a>.</p>`;
  const calc = () => { const c = D.config[UI.c_market].currency, res = $('#res'), wc = $('#wc'), i = UI.calc;
    try {
      const r = Calc.perOrder(Object.fromEntries(CF.map(([k]) => [k, i[k]]))); Object.assign(r, {product_cost: i.product_cost, shipping_cost: i.shipping_cost});
      if (!r.revenue) { res.innerHTML = '<div class="panel"><p>Cargá un precio de venta para ver la cuenta.</p></div>'; wc.innerHTML = ''; return; }
      const miss = ['payment_fee_pct', 'tax_pct', 'payout_days'].filter(k => D.config[UI.c_market][k].value == null && !i[k]);
      res.innerHTML = `<div class="panel first"><p>Te queda por pedido</p><p class="big ${r.contribution > 0 ? 'good' : 'bad'}">${money(r.contribution, c)}</p><p>${nf(r.contribution_pct, 1)} % de la venta. ${r.contribution > 0 ? `Es también lo máximo que podrías gastar para conseguir un cliente sin perder.${i.target_margin_pct ? ` Para ganar ${nf(i.target_margin_pct)} %, el tope baja a ${money(r.target_cac, c)}.` : ''}` : 'Con estos números perdés plata en cada venta.'}</p>${miss.length ? `<p class="warn">Falta el dato investigado de: ${miss.map(k => ({payment_fee_pct: 'comisión de cobro', tax_pct: 'impuestos', payout_days: 'plazo de acreditación'}[k])).join(', ')}. Está en cero.</p>` : ''}</div>
      ${tableOf([['Concepto'], ['Importe', 'num']], [...breakdown(r, c), ['ROAS mínimo para no perder', r.break_even_roas == null ? 'imposible' : nf(r.break_even_roas, 2)], ...(i.target_margin_pct ? [['ROAS para el margen buscado', r.target_roas == null ? 'imposible' : nf(r.target_roas, 2)]] : []), ...(r.fixed_share ? [['Costos fijos por pedido', money(-r.fixed_share, c)]] : []), ...(i.cac ? [['Publicidad por pedido', money(-i.cac, c)]] : []), [i.cac && r.fixed_share ? '<b>Ganancia neta estimada</b>' : `<b>Ganancia neta estimada</b><br><small>Falta cargar ${[!i.cac && 'publicidad', !r.fixed_share && 'pedidos por mes'].filter(Boolean).join(' y ')}</small>`, `<b>${money(r.net_profit, c)} (${nf(r.net_margin_pct, 1)} %)</b>`], ['Precio mínimo para no perder', r.break_even_price == null ? 'imposible' : money(r.break_even_price, c)], ['Pedidos por mes para cubrir fijos', r.break_even_orders ?? 'nunca'], ['Ganancia con 100 pedidos por mes', money(r.monthly_profit_per_100, c)]], '')}`;
      const sc = i.product_cost * (1 + i.supplier_fee_pct / 100) + i.shipping_cost, np = r.revenue - r.store_fee - r.payment_fee - r.tax;
      const names = {base: 'Normal', demora: 'Acredita 14 días tarde', estres: 'Todo sale mal'}, base = {sale_price: r.revenue, supplier_cost: sc, net_payout: np, payout_days: i.payout_days, orders_per_day: i.orders_per_day};
      const run = (s, orders) => Calc.workingCapital({...base, orders, ...D.scenarios[s]}), S = Object.keys(D.scenarios);
      wc.innerHTML = tableOf([['Pedidos'], ...S.map(s => [names[s] || s, 'num'])], D.sizes.map(n => [n, ...S.map(s => money(run(s, n).capital_needed, c))]), '') +
        `<p class="mute" style="margin-top:10px">Supuestos de la simulación: ${S.map(s => { const x = D.scenarios[s]; return `${names[s] || s}: ${x.cancel_pct} % de cancelaciones y ${x.refund_pct} % de reembolsos${x.reserve_pct ? `, ${x.reserve_pct} % retenido 90 días` : ''}`; }).join('. ')}.</p><h3>Tu caja con 20 pedidos</h3><div id="chart"></div>`;
      chart($('#chart'), [['Normal', run('base', 20).series, '--slate'], ['Todo sale mal', run('estres', 20).series, '--red']], c);
    } catch (e) { res.innerHTML = `<div class="panel"><p class="bad">${esc(e.message)}</p></div>`; wc.innerHTML = ''; } };
  for (const [k] of [...CF, ...WF]) $('#c_' + k).addEventListener('input', e => { UI.calc[k] = e.target.value === '' ? 0 : +e.target.value; save(); calc(); });
  $('#c_market').addEventListener('change', e => { UI.c_market = e.target.value; UI.c_product = ''; preset(''); V.profitability(); });
  $('#c_product').addEventListener('change', e => { UI.c_product = e.target.value; preset(e.target.value); V.profitability(); });
  calc();
};
function chart(box, lines, c) {
  const W = box.clientWidth || 340, H = 230, L = 74, R = 12, T = 14, B = 26, end = Math.max(...lines.flatMap(l => l[1].map(p => p[0]))), all = [0, ...lines.flatMap(l => l[1].map(p => p[1]))];
  const lo = Math.min(...all), hi = Math.max(...all), x = d => L + (W - L - R) * d / (end || 1), y = v => T + (H - T - B) * (hi - v) / (hi - lo || 1);
  const path = s => { let d = `M${x(0)} ${y(0)}`; for (const [t, v] of s) d += `H${x(t)}V${y(v)}`; return d + `H${x(end)}`; };
  box.innerHTML = `<ul class="key">${lines.map(l => `<li><i style="background:var(${l[2]})"></i>${l[0]}</li>`).join('')}</ul><svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="Caja acumulada por día">${[hi, 0, lo].filter((v, i, a) => a.findIndex(z => Math.abs(y(z) - y(v)) < 16) === i).map(v => `<path d="M${L} ${y(v)}H${W - R}" stroke="var(${v ? '--rule' : '--mute'})"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${money(Math.round(v), c).replace(',00', '')}</text>`).join('')}${lines.map(l => `<path d="${path(l[1])}" fill="none" stroke="var(${l[2]})" stroke-width="2"/>`).join('')}<path id="cur" stroke="var(--ink)" d=""/><text x="${L}" y="${H - 6}">Día 0</text><text x="${W - R}" y="${H - 6}" text-anchor="end">Día ${end}</text></svg><p id="tip" class="mute">Tocá el gráfico para ver un día.</p>`;
  const at = (s, d) => s.reduce((a, p) => p[0] <= d ? p[1] : a, 0);
  $('svg', box).addEventListener('pointermove', e => { const b = $('svg', box).getBoundingClientRect(), d = Math.max(0, Math.min(end, Math.round((e.clientX - b.left - L) / (W - L - R) * end))); $('#cur').setAttribute('d', `M${x(d)} ${T}V${H - B}`); $('#tip').textContent = `Día ${d}: ` + lines.map(l => `${l[0].toLowerCase()} ${money(at(l[1], d), c)}`).join(', '); });
}
V.opportunities = () => {
  const r = ranked(); if (!r.length) return main.innerHTML = '<h1>Ranking de oportunidades</h1>' + none('productos puntuados');
  const cnt = c => r.filter(p => p.score.classification === c).length;
  main.innerHTML = `<h1>Ranking de oportunidades</h1><p class="lead">Aprobado exige proveedor con condiciones verificadas, margen calculado y 70 puntos o más.</p>
  <div class="figs">${Object.keys(CL).map(c => `<div><b>${cnt(c)}</b><span class="${CL[c][0]}">${CL[c][1]}</span></div>`).join('')}</div><div class="filters">${selectEl('o_market', 'Mercado', markets)}</div><div id="out"></div>
  <h2>Cómo se puntúa</h2><p>Cambiá los pesos para ver cómo se mueve el ranking. Se guardan solo en este navegador y se llevan a una suma de 100.</p>
  <div class="filters">${Object.entries(UI.weights || D.weights).map(([k, n]) => `<label>${COMP[k]}<input type="number" min="0" step="1" id="w_${k}" value="${+n.toFixed(1)}"></label>`).join('')}</div><p><button class="alt" id="w_reset">Volver a los pesos originales</button> <span id="w_msg" class="mute"></span></p><p>Después se resta por riesgo logístico, dependencia de un solo proveedor, saturación, devoluciones y datos flojos o faltantes.</p>
  ${D.brands.length ? `<h2>Propuestas de marca</h2>${D.brands.map(b => `<details open><summary>${esc(b.nombre)}</summary><p>${esc(b.posicionamiento)}</p>${tableOf([['Aspecto'], ['Propuesta']], Object.entries(b).filter(([k]) => !['nombre', 'posicionamiento'].includes(k)).map(([k, v]) => [esc(label(k)), esc(Array.isArray(v) ? v.join('; ') : v)]), 'facts')}</details>`).join('')}` : ''}`;
  for (const k in D.weights) $('#w_' + k).addEventListener('change', () => { const w = Object.fromEntries(Object.keys(D.weights).map(x => [x, +$('#w_' + x).value]));
    if (!Object.values(w).every(x => x >= 0) || !Object.values(w).some(x => x > 0)) { $('#w_msg').textContent = 'Los pesos no pueden ser negativos ni todos cero.'; return; }
    UI.weights = w; save(); applyWeights(); V.opportunities(); $('#w_' + k).focus(); });
  $('#w_reset').addEventListener('click', () => { delete UI.weights; save(); applyWeights(); V.opportunities(); });
  wire(['o_market'], () => productRows(r.filter(p => !UI.o_market || p.market === UI.o_market), $('#out')));
};
function md(src) {
  const inline = s => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>').replace(/(^|[\s(])(https?:\/\/[^\s<)|]+)/g, '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/(^|\W)[*_]([^*_\s][^*_]*)[*_](?=\W|$)/g, '$1<i>$2</i>');
  const L = src.replace(/\r/g, '').split('\n'), cells = l => l.trim().replace(/^\||\|$/g, '').split('|').map(c => inline(c.trim())); let o = '', i = 0;
  while (i < L.length) { const l = L[i]; let m;
    if (/^```/.test(l)) { let b = ''; while (++i < L.length && !/^```/.test(L[i])) b += L[i] + '\n'; i++; o += `<pre>${esc(b)}</pre>`; }
    else if (m = l.match(/^(#{1,6})\s+(.*)/)) { const n = Math.min(m[1].length, 4); o += `<h${n}>${inline(m[2])}</h${n}>`; i++; }
    else if (/^\s*\|/.test(l) && /^\s*\|?[\s:|-]+$/.test(L[i + 1] || '') && L[i + 1].includes('-')) { o += `<div class="scroll"><table><thead><tr>${cells(l).map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>`; i += 2; while (/^\s*\|/.test(L[i] || '')) o += `<tr>${cells(L[i++]).map(c => `<td>${c}</td>`).join('')}</tr>`; o += '</tbody></table></div>'; }
    else if (m = l.match(/^\s*([-*]|\d+[.)])\s+/)) { const t = /\d/.test(m[1]) ? 'ol' : 'ul', re = t === 'ol' ? /^\s*\d+[.)]\s+/ : /^\s*[-*]\s+/; o += `<${t}>`; while (re.test(L[i] || '')) o += `<li>${inline(L[i++].replace(re, ''))}</li>`; o += `</${t}>`; }
    else if (/^\s*(---+|\*\*\*+)\s*$/.test(l)) { o += '<hr>'; i++; }
    else if (!l.trim()) i++;
    else { let b = l; while (++i < L.length && L[i].trim() && !/^(#|```|\s*\||\s*[-*]\s|\s*\d+[.)]\s)/.test(L[i])) b += ' ' + L[i]; o += `<p>${inline(b.replace(/^>\s?/, ''))}</p>`; } }
  return o;
}
V.reports = () => {
  main.innerHTML = `<h1>Informes</h1>${D.reports.length ? `<ul class="list">${D.reports.map(r => `<li><a class="row" style="display:block" href="#informe-${esc(r.id.replace(/_/g, '-'))}"><strong>${esc(r.title)}</strong></a></li>`).join('')}</ul>` : none('informes')}
  ${D.local ? `<h2>Descargar tablas</h2><p>${['ranking', 'products', 'suppliers', 'niches', 'videos', 'content_ideas', 'price_history', 'issues'].map(k => `<a class="btn" style="margin:0 8px 8px 0" href="/csv/${k}.csv">${k}.csv</a>`).join('')}</p>` : ''}`;
};
function report(r) {
  main.innerHTML = `<p><a href="#reports">Volver a informes</a></p><p><button class="alt" id="copy">Copiar informe</button></p><article class="md">${md(r.md)}</article>`;
  $('#copy').addEventListener('click', async e => { try { await navigator.clipboard.writeText(r.md); e.target.textContent = 'Copiado'; } catch { e.target.textContent = 'No se pudo copiar'; } });
}
function route() {
  const h = decodeURIComponent(location.hash.slice(1)) || 'overview'; let cur = h;
  UI.shown = 0;
  const p = D.products.find(x => x.id === h), s = D.suppliers.find(x => x.id === h), n = D.niches.find(x => `${x.id}--${x.market.toLowerCase()}` === h), r = D.reports.find(x => 'informe-' + x.id.replace(/_/g, '-') === h);
  if (p) { product(p); cur = 'products'; } else if (s) { supplier(s); cur = 'suppliers'; } else if (n) { niche(n); cur = 'niches'; } else if (r) { report(r); cur = 'reports'; } else { cur = V[h] ? h : 'overview'; V[cur](); }
  $('#nav').innerHTML = SEC.map(([k, t]) => `<a href="#${k}"${k === cur ? ' aria-current="page"' : ''}>${t}</a>`).join('');
  const nav = $('#nav'), on = $('[aria-current]', nav); nav.scrollLeft = on.offsetLeft - nav.clientWidth / 2 + on.clientWidth / 2; scrollTo(0, 0);
}
fetch('data.json').then(r => { if (!r.ok) throw Error('HTTP ' + r.status); return r.json(); }).then(d => {
  D = d; if (UI.calc) for (const [k] of [...CF, ...WF]) UI.calc[k] ??= k === 'orders_per_day' ? 1 : 0;
  for (const p of D.products) p.score0 = p.score;
  const okW = w => w && Object.keys(D.weights).every(k => w[k] >= 0) && Object.values(w).some(x => x > 0); if (!okW(UI.weights)) delete UI.weights;
  applyWeights(); addEventListener('hashchange', route); route();
  $('#foot').textContent = `Actualizado: ${new Date(D.generated).toLocaleString('es-AR', {dateStyle: 'long', timeStyle: 'short', hour12: false})} h. Cada dato lleva su estado y su fuente. Este panel no compra, publica ni acepta pedidos.`;
}).catch(e => { main.innerHTML = `<h1>No se pudieron cargar los datos</h1><p>${esc(e.message)}. Si lo abriste como archivo suelto, usá <code>python3 -m adi dashboard</code>.</p>`; });
}
