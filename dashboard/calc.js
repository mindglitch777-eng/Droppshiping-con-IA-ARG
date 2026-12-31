// Misma cuenta que adi/profit.py. Si cambiás una, cambiá la otra: tests/test_profit.py y tests/test_system.py las compara.
{
const D = {sale_price:0,shipping_charged:0,product_cost:0,shipping_cost:0,supplier_fee_pct:0,supplier_fee_fixed:0,
  store_fee_pct:0,payment_fee_pct:0,payment_fee_fixed:0,tax_pct:0,other_per_order:0,return_rate:0,return_shipping:0,
  product_recovered_pct:0,refund_rate:0,fixed_monthly:0,target_margin_pct:0,cac:0,orders_month:0};
const up = x => Math.ceil(+x.toFixed(9));
function perOrder(input) {
  const p = {...D, ...input}, f = k => p[k] / 100;
  for (const k in p) if (!Number.isFinite(p[k]) || p[k] < 0) throw Error(k + ' debe ser un número mayor o igual a 0');
  if (p.return_rate + p.refund_rate > 100) throw Error('Devoluciones y reembolsos suman más de 100 %');
  const rev = p.sale_price + p.shipping_charged, gross = rev - p.product_cost - p.shipping_cost;
  const supplier_fee = p.product_cost * f('supplier_fee_pct') + p.supplier_fee_fixed, store_fee = rev * f('store_fee_pct');
  const payment_fee = rev * f('payment_fee_pct') + p.payment_fee_fixed, tax = rev * f('tax_pct');
  const refunded = rev * (1 - f('tax_pct'));
  const returns = f('return_rate') * (refunded + p.return_shipping - p.product_cost * f('product_recovered_pct'));
  const refunds = f('refund_rate') * refunded;
  const contribution = gross - supplier_fee - store_fee - payment_fee - tax - returns - refunds - p.other_per_order;
  const a = (1 - f('tax_pct')) * (1 - f('return_rate') - f('refund_rate')) - f('store_fee_pct') - f('payment_fee_pct');
  const b = a * rev - contribution;
  const target_cac = Math.max(contribution - rev*f('target_margin_pct'),0), fixed_share = p.orders_month ? p.fixed_monthly/p.orders_month : 0;
  const net = contribution - p.cac - fixed_share;
  return {revenue:rev, gross_margin:gross, gross_margin_pct: rev ? 100*gross/rev : null, supplier_fee, store_fee, payment_fee, tax,
    returns, refunds, other:p.other_per_order, contribution, contribution_pct: rev ? 100*contribution/rev : null,
    max_cac:Math.max(contribution,0), target_cac, fixed_share, net_profit:net, net_margin_pct: rev ? 100*net/rev : null,
    break_even_roas: contribution > 0 ? rev/contribution : null, target_roas: target_cac > 0 ? rev/target_cac : null,
    break_even_price: a > 0 ? Math.max(b/a - p.shipping_charged,0) : null,
    break_even_orders: contribution > 0 ? up(p.fixed_monthly/contribution) : null,
    monthly_profit_per_100: 100*contribution - p.fixed_monthly};
}
function workingCapital(o) {
  const {orders, sale_price, supplier_cost, net_payout, payout_days, orders_per_day=1, extra_delay_days=0, cancel_pct=0,
    refund_pct=0, refund_day=10, reserve_pct=0, reserve_days=90, round_up=false} = o;
  if (!(orders >= 1) || !(orders_per_day > 0)) throw Error('Pedidos y pedidos por día deben ser positivos');
  const count = q => round_up ? Math.min(orders, up(orders*q/100)) : orders*q/100;
  const sc = count(cancel_pct)/orders, sr = count(refund_pct)/orders, flows = new Map();
  if (sc + sr > 1) throw Error('Cancelaciones y reembolsos superan los pedidos');
  const add = (d, x) => flows.set(d, (flows.get(d) || 0) + x);
  for (let i = 0; i < orders; i++) {
    const day = Math.floor(i / orders_per_day), paid = net_payout*(1-sc), due = day + payout_days + extra_delay_days;
    add(day, -supplier_cost); add(due, paid*(1-reserve_pct/100));
    if (reserve_pct) add(due + reserve_days, paid*reserve_pct/100);
    if (sr) add(day + refund_day, -sale_price*sr);
  }
  let cash = 0, low = 0, low_day = 0; const series = [];
  for (const day of [...flows.keys()].sort((x,y) => x-y)) {
    cash += flows.get(day); series.push([day, cash]);
    if (cash < low - 1e-9) { low = cash; low_day = day; }
  }
  const i = series.findIndex(([d], j) => d >= low_day && series.slice(j).every(x => x[1] >= -1e-9));
  return {orders, capital_needed:-low, peak_day:low_day, recovered_day: i < 0 ? null : series[i][0], final_cash:cash, series};
}
// Misma regla que verdict() en adi/scoring.py, para probar otros pesos sin recalcular la base
function verdict(comps, pens, rules, weights) {
  const sum = Object.values(weights).reduce((a, b) => a + b, 0);
  if (!(sum > 0) || Object.values(weights).some(w => !(w >= 0))) throw Error('Los pesos deben ser positivos y sumar más de 0');
  let raw = 0, coverage = 0, soft = 0;
  for (const k in weights) { const w = 100 * weights[k] / sum, c = comps[k]; raw += w*(c.valor || 0); coverage += w*c.cobertura; soft += w*c.blandura; }
  const data = +(rules.penal_datos_max * soft / 100).toFixed(1);
  const total = Math.max(0, +(raw - pens.reduce((a, x) => a + x.puntos, 0) - data).toFixed(1));
  let cls = 'EN OBSERVACION';
  if (rules.pierde_plata) cls = 'DESCARTADO';
  else if (coverage < rules.cobertura_minima || rules.sin_margen || rules.sin_demanda) cls = 'DATOS INSUFICIENTES';
  else if (total < 35) cls = 'DESCARTADO';
  else if (total >= 70 && !rules.bloqueado) cls = 'APROBADO';
  else if (total >= 50 && !rules.sin_proveedor && !rules.precio_dudoso) cls = 'CANDIDATO';
  return {total, raw, coverage, data, cls};
}
globalThis.Calc = {perOrder, workingCapital, verdict};
}
