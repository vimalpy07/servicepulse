(() => {
'use strict';
const $ = id => document.getElementById(id);
const service = $('service'), start = $('start'), end = $('end');
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
function button(label, action, cls) {
  const b = el('button',label,cls);
  b.onclick = action;
  return b;
}
function icon(path) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox','0 0 24 24');
  svg.setAttribute('aria-hidden','true');
  const p = document.createElementNS(ns,'path');
  p.setAttribute('d',path);
  svg.append(p);
  return svg;
}
const fmt = options => {
  const nf = new Intl.NumberFormat('en-US',options);
  return n => Number.isFinite(n) ? nf.format(n) : '—';
};
const num = fmt(), compact = fmt({notation:'compact', maximumFractionDigits:2});
const usd = fmt({style:'currency',currency:'USD'});
const fixed = digits => fmt({minimumFractionDigits:digits,maximumFractionDigits:digits});
const pct = (n,d=4) => Number.isFinite(n) ? fixed(d)(n)+'%' : '—';
const ms = n => Number.isFinite(n) ? num(n)+' ms' : '—';
const date = s => new Date(s+'T00:00:00Z');
const dates = new Intl.DateTimeFormat('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});
const period = r => dates.formatRange(date(r.start_date),date(r.end_date));
const short = s => date(s).toLocaleDateString('en-US',{month:'short',day:'numeric',timeZone:'UTC'});
const metrics = [
  ['requests','Daily requests','#40ddc5',num],
  ['error_rate_pct','Weighted error rate','#ff9690',pct],
  ['p95_ms','Daily p95 latency','#b59aff',ms]
];
let charts = [], active, timer, data, bounds;
let sortKey = 'status', direction = -1;

async function api(path,signal) {
  const response = await fetch('/api/'+path,{signal});
  if (!response.ok) throw Error();
  const json = await response.json();
  if (!json || typeof json !== 'object') throw Error();
  return json;
}
function clear() {
  charts.forEach(c => c.destroy());
  charts = [];
  $('results').hidden = true;
  $('coverage').textContent = '';
  $('range').textContent = '';
}
function message(text, label, action) {
  $('state').replaceChildren(text);
  if (label) $('state').append(button(label,action));
}
function reset() {
  service.value = '';
  start.value = bounds.start_date;
  end.value = bounds.end_date;
  update();
}
function select(name) {
  service.value = name;
  service.focus();
  window.scrollTo(0,0);
  update();
}
function update() {
  active?.abort();
  clearTimeout(timer);
  clear();
  if (!start.validity.valid || !end.validity.valid)
    return message('Choose both dates within the historical dataset.','Reset filters',reset);
  if (start.value > end.value)
    return message('Start date must be on or before end date.','Reset filters',reset);
  message('Loading dashboard…');
  active = new AbortController();
  timer = setTimeout(() => load(active.signal),150);
}
async function load(signal) {
  const params = new URLSearchParams({start_date:start.value,end_date:end.value});
  if (service.value) params.set('service',service.value);
  try {
    const d = await api('dashboard?'+params,signal);
    if (signal.aborted) return;
    if (![d.services,d.trends,d.insights].every(Array.isArray) ||
        !Number.isInteger(d.kpis.observations) || !d.coverage ||
        d.filters.service !== (service.value || null) ||
        d.filters.start_date !== start.value || d.filters.end_date !== end.value) throw Error();
    data = d;
    $('range').textContent = (d.filters.service || d.services.length+' services')+' · '+period(d.filters);
    const c = d.coverage;
    $('coverage').textContent = 'Selected period · '+num(c.observations)+' of '+num(c.expected_observations)+
      ' observations ('+pct(c.coverage_pct,2)+') · '+num(c.latency_observations)+' latency values · '+num(c.cost_observations)+' cost values';
    if (!d.kpis.observations)
      return message('No observations match the selected filters.','Reset filters',reset);
    message('');
    $('results').hidden = false;
    cards(d);
    alerts(d);
    trends(d);
    table();
  } catch {
    if (signal.aborted) return;
    clear();
    message('Unable to load dashboard data. Check the connection and try again.','Retry',update);
  }
}
async function init() {
  message('Loading dashboard…');
  try {
    const info = await api('services');
    bounds = info.available_range;
    $('period').textContent = period(bounds);
    if (!info.services.length) throw Error();
    service.replaceChildren(new Option('All services',''),...info.services.map(s => new Option(s,s)));
    for (const input of [start,end]) {
      input.min = bounds.start_date;
      input.max = bounds.end_date;
    }
    $('controls').disabled = false;
    reset();
  } catch {
    message('Unable to load reporting filters.','Retry',init);
  }
}

function chart(parent,rows,key,tone,format,mini=false) {
  const box = el('div',null,mini?'spark':'plot');
  const canvas = el('canvas');
  canvas.setAttribute('aria-hidden','true');
  box.append(canvas);
  parent.append(box);
  const values = rows.map(r => r[key]);
  const ticks = {color:'#acbdd2',font:{size:11},maxTicksLimit:6};
  const gradient = canvas.getContext('2d').createLinearGradient(0,0,0,mini?62:210);
  gradient.addColorStop(0,tone+'45');
  gradient.addColorStop(1,tone+'02');
  charts.push(new Chart(canvas,{
    type:'line',
    data:{labels:rows.map(r => short(r.date)),datasets:[{
      data:values,borderColor:tone,borderWidth:mini?1.6:2.2,pointBackgroundColor:tone,
      pointRadius:values.filter(Number.isFinite).length===1?3:mini?0:2,
      pointHoverRadius:5,fill:true,backgroundColor:gradient,spanGaps:false,tension:0
    }]},
    options:{responsive:true,maintainAspectRatio:false,animation:false,
      events:mini?[]:undefined,interaction:{mode:'index',intersect:false},
      plugins:{legend:{display:false},tooltip:{enabled:!mini,displayColors:false,
        callbacks:{label:ctx => format(ctx.raw)}}},
      scales:{
        x:{display:!mini,grid:{display:false},ticks:{...ticks,maxRotation:0}},
        y:{display:!mini,grid:{color:'#28364a'},ticks:{...ticks,callback:v =>
          key==='requests'?compact(v):key==='error_rate_pct'?num(v)+'%':num(v)+' ms'}}
      }}
  }));
}
function cards(d) {
  const k = d.kpis;
  const items = [
    ['Total requests',compact(k.requests),num(k.requests)+' requests','requests','#40ddc5','M3 17h4l4-12 4 15 3-9h4'],
    ['Weighted error rate',pct(k.error_rate_pct,3),num(k.errors)+' total errors','error_rate_pct','#ff9690','M12 8v5m0 3v.2M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0'],
    ['Validated cost',usd(k.cost_usd),num(k.cost_observations)+' of '+num(k.observations)+' observations have valid costs','cost_usd','#b59aff','M12 2v20M18 6H9a3 3 0 0 0 0 6h6a3 3 0 0 1 0 6H6']
  ];
  $('cards').replaceChildren();
  for (const [title,value,detail,key,tone,path] of items) {
    const card = el('article',null,'card');
    card.style.setProperty('--tone',tone);
    const label = el('div',null,'metric');
    label.append(icon(path),title);
    card.append(label,el('strong',value),el('small',detail));
    $('cards').append(card);
    chart(card,d.trends,key,tone,num,true);
  }
}
function trends(d) {
  const fields = metrics.slice(0,d.filters.service?3:2);
  $('charts').replaceChildren();
  const grid = el('table');
  grid.append(el('caption','Daily measurements for '+period(d.filters)+' · — means unavailable'));
  const head = grid.createTHead().insertRow();
  for (const label of ['Date',...fields.map(f=>f[1]),'Validated cost']) head.append(el('th',label));
  const body = grid.createTBody();
  for (const r of d.trends) {
    const row = body.insertRow();
    row.append(el('td',short(r.date)));
    for (const [key,,,format] of fields) row.append(el('td',format(r[key])));
    row.append(el('td',usd(r.cost_usd)));
  }
  $('daily').replaceChildren(grid);
  for (const [key,title,tone,format] of fields) {
    const panel = el('article',null,'panel');
    panel.style.setProperty('--tone',tone);
    panel.append(el('h3',title,'chartTitle'));
    $('charts').append(panel);
    const values = d.trends.map(r=>r[key]).filter(Number.isFinite);
    if (!values.length) panel.append(el('p','No observations for this metric.'));
    else {
      chart(panel,d.trends,key,tone,format);
      panel.append(el('p','Daily range '+format(Math.min(...values))+' to '+format(Math.max(...values))+'. See View daily data for details.','sr'));
    }
  }
}
function insufficient(s) {
  return !s.comparison_available;
}
function alerts(d) {
  const area = $('alerts');
  area.replaceChildren();
  if (!d.insights.length) {
    const note = el('div',d.services.every(insufficient) ? '' : 'No degradation detected under the configured comparison rules.','panel');
    if (d.services.some(insufficient)) note.append(el('div','Insufficient comparison data for one or more services. Each metric needs five usable days per week and a nonzero baseline.','warn'));
    area.append(note);
  }
  for (const s of d.services) {
    const items = d.insights.filter(a=>a.service===s.service);
    if (!items.length) continue;
    const alert = el('article',null,'alert');
    const head = el('div',null,'alertHead');
    head.append(icon('M12 3 1 21h22ZM12 9v5m0 3v.2'),el('h2',s.service),el('span','Degrading','badge'),s.regions.join(', '));
    if (!d.filters.service) head.append(button('Investigate service →',()=>select(s.service)));
    const dates = items[0].comparison_dates;
    const list = el('div',null,'metrics');
    for (const a of items) {
      const errors = a.metric==='error_rate_pct';
      const format = errors?pct:ms;
      const item = el('div',null,'change');
      item.append(el('span',errors?'Weighted error rate':'Median daily p95'),
        el('b',format(a.previous)+' → '+format(a.recent)));
      if (Number.isFinite(a.relative_change_pct)) item.append(el('span','↑ '+pct(a.relative_change_pct,2),'delta'));
      if (Number.isFinite(a.absolute_change)) {
        const difference = el('small','+'+(errors?fixed(3)(a.absolute_change):ms(a.absolute_change)));
        if (errors) {
          const unit = el('abbr','pp');
          unit.title = 'percentage points';
          unit.setAttribute('aria-label',unit.title);
          difference.append(' ',unit);
        }
        item.append(difference);
      }
      item.append(el('p',a.suggested_investigation));
      list.append(item);
    }
    alert.append(head,el('div',period(dates.previous)+' → '+period(dates.recent),'comparison'),list);
    area.append(alert);
  }
}
const columns = [
  ['service','Service'],['regions','Region'],['requests','Requests'],
  ['error_rate_pct','Weighted error rate'],['median_daily_p95_ms','Median daily p95'],
  ['cost_usd','Validated cost'],['coverage_pct','Coverage'],['status','Status']
];
function table() {
  const headers = $('headers');
  headers.replaceChildren();
  for (const [key,title] of columns) {
    const selected = key===sortKey;
    const th = el('th');
    th.scope = 'col';
    if (selected) th.setAttribute('aria-sort',direction===1?'ascending':'descending');
    th.append(button(title+(selected?(direction===1?' ↑':' ↓'):' ↕'),()=>{
      direction = selected?-direction:['service','regions'].includes(key)?1:-1;
      sortKey = key;
      table();
      $('headers').querySelector('[aria-sort] button').focus({preventScroll:true});
    }));
    headers.append(th);
  }
  const bad = s => s.degradation_metrics.length>0;
  const value = s => sortKey==='status'?Number(bad(s)):sortKey==='regions'?s.regions.join(', '):s[sortKey];
  const sorted = [...data.services].sort((a,b)=>{
    const x=value(a), y=value(b);
    if (x==null || y==null) return Number(x==null)-Number(y==null);
    const result = typeof x==='string'?x.localeCompare(y):x-y;
    return direction*result || (b.error_rate_pct??-1)-(a.error_rate_pct??-1);
  });
  $('body').replaceChildren();
  for (const s of sorted) {
    const tr = el('tr');
    const name = el('td');
    name.append(button(s.service,()=>select(s.service),'link'));
    tr.append(name);
    for (const v of [s.regions.join(', ')||'—',num(s.requests),pct(s.error_rate_pct),
      ms(s.median_daily_p95_ms),usd(s.cost_usd),s.observations+' / '+s.expected_observations])
      tr.append(el('td',v));
    tr.append(bad(s)?el('td','▲ Degrading','bad'):insufficient(s)?
      el('td','Insufficient comparison data','warn'):el('td','No degradation detected'));
    $('body').append(tr);
  }
}
async function quality() {
  const panel = $('quality');
  panel.textContent = 'Loading dataset findings…';
  try {
    const q = await api('data-quality');
    const details = el('details');
    details.append(el('summary','Review cleaning decisions'));
    const list = el('ul');
    for (const i of q.issues) list.append(el('li',short(i.date)+' · '+i.service+' — '+i.reason+' · '+i.action));
    for (const i of q.missing_service_dates) list.append(el('li',short(i.date)+' · '+i.service+' — Missing observation, left unavailable.'));
    details.append(list,el('p','Missing days remain gaps. Unavailable fields affect only their own measurements. Negative costs may represent credits, but their meaning is unverified.'));
    const counts = [q.duplicates_removed,q.quarantined_count,q.missing_latency_count,q.invalid_cost_count,q.missing_service_dates.length];
    if (![...counts,q.raw_count,q.accepted_count].every(Number.isInteger) || typeof q.synthetic!=='boolean') throw Error();
    $('dataset').textContent = q.synthetic ? 'Synthetic dataset' : 'Local dataset';
    if (q.synthetic) $('period').title = 'Deterministic synthetic demonstration data, not real traffic';
    const label = (q.synthetic ? 'Synthetic dataset' : 'Local dataset')+' · '+num(q.accepted_count)+' accepted from '+num(q.raw_count)+' records';
    const source = q.synthetic ? [el('p','Synthetic demonstration data generated locally. It does not describe real traffic.')] : [];
    panel.replaceChildren(el('b',label),...source,
      el('p',['Duplicates removed','Quarantined','Missing latency','Invalid costs','Missing service-days'].map((v,i)=>v+' '+counts[i]).join('  ·  ')),details);
  } catch {
    $('dataset').textContent = 'Dataset source unavailable';
    panel.replaceChildren('Dataset findings unavailable. ',button('Retry data quality',quality,'link'));
  }
}
$('toggle').onclick = () => {
  const hidden = $('daily').hidden = !$('daily').hidden;
  $('toggle').setAttribute('aria-expanded',String(!hidden));
  $('toggle').textContent = hidden?'View daily data':'Hide daily data';
};
$('reset').onclick = reset;
for (const input of [service,start,end]) input.onchange = update;
init();
quality();
api('health').then(h => { if(h.status!=='ok') throw Error(); })
  .catch(()=> $('period').append(' · Health check unavailable'));
})();
