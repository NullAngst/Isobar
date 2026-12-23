// SPC convective outlooks, days 1 to 8, on their own map.

import { state, api, on, el, openExternal, toast, esc } from './core.js';
import { createMap, applyBasemap, setBorders, locationMarker } from './basemap.js';
import { wallNow, dayShort, dateShort, instant, SPC_COLORS, spcDate, spcByDate } from './util.js';
import { uiIcon } from './icons.js';

const KINDS = {
  cat: 'Categorical',
  torn: 'Tornado',
  wind: 'Wind',
  hail: 'Hail',
  prob: 'Any severe',
};

const CAT_NAMES = {
  TSTM: 'General thunderstorms', MRGL: 'Marginal', SLGT: 'Slight', ENH: 'Enhanced', MDT: 'Moderate', HIGH: 'High',
};
const CAT_LEVEL = { TSTM: 0, MRGL: 1, SLGT: 2, ENH: 3, MDT: 4, HIGH: 5 };

// Fallbacks for files that leave out fill colors.
const PROB_COLORS = {
  torn: { '0.02': '#008b00', '0.05': '#8b4726', '0.10': '#ffc800', '0.15': '#ff0000', '0.30': '#ff00ff', '0.45': '#912cee', '0.60': '#104e8b' },
  other: { '0.05': '#8b4726', '0.15': '#ffc800', '0.30': '#ff0000', '0.45': '#ff00ff', '0.60': '#912cee' },
  ext: { '0.15': '#f2d147', '0.30': '#e5864e' },
};

let map = null;
let root = null;
let ui = {};
let layer = null;
let hatch = null;
let marker = null;
let day = 1;
let kind = 'cat';
let drawn = null;           // "day:kind" of the outlook on the map
const cache = new Map();

const kindsFor = (d) => (d <= 2 ? ['cat', 'torn', 'wind', 'hail'] : d === 3 ? ['cat', 'prob'] : ['prob']);

// Tabs follow the dates the outlooks cover, not SPC's day numbers, since the
// numbered files don't all update at once (see spcByDate). Each tab keeps the
// SPC day number of the outlook it shows, which is what the files are named by.
function tabList() {
  const days = state.spc && state.spc.length
    ? state.spc
    : Array.from({ length: 8 }, (_, i) => ({ day: i + 1 }));
  return spcByDate(days).map(({ date, entry }) => ({ d: entry.day, date, info: state.spc ? entry : null }));
}

function dayInfo(d) {
  return (state.spc && state.spc.find((e) => e.day === d)) || null;
}

function tabName(date) {
  const today = wallNow().toISOString().slice(0, 10);
  if (date === today) return 'Today';
  // The previous outlook day runs until 12Z, so it's still live overnight.
  if (date < today) return 'Overnight';
  return dayShort(new Date(`${date}T12:00:00Z`));
}

function dayName(d) {
  const info = dayInfo(d);
  return tabName(spcDate(info || { day: d }));
}

// Keep the selection on a tab that exists; the list changes as SPC updates.
function syncDay(list) {
  if (!list.length || list.some((t) => t.d === day)) return false;
  day = list[0].d;
  if (!kindsFor(day).includes(kind)) kind = kindsFor(day)[0];
  return true;
}

function labelText(label) {
  const up = label.toUpperCase();
  if (CAT_NAMES[up]) return CAT_NAMES[up];
  if (/^CIG\d$/.test(up)) return `Intensity level ${up.slice(3)}`;
  if (up.startsWith('SIGN') || up.startsWith('CIG')) return 'Significant';
  const n = Number(label);
  if (Number.isFinite(n)) return `${Math.round(n * 100)}%`;
  return label;
}

// Colors from the SPC files end up in style attributes, so only plain hex passes.
const HEX = /^#[0-9a-f]{3,8}$/i;

function colorFor(props, k) {
  if (props.fill && HEX.test(props.fill)) return props.fill;
  const up = props.label.toUpperCase();
  if (SPC_COLORS[up]) return SPC_COLORS[up];
  const table = day >= 4 || k === 'prob' ? PROB_COLORS.ext : k === 'torn' ? PROB_COLORS.torn : PROB_COLORS.other;
  return table[Number(props.label).toFixed(2)] || '#9aa6b2';
}

async function fetchOutlook(d, k) {
  const key = `${d}:${k}`;
  const hit = cache.get(key);
  if (hit && Date.now() - hit.at < 10 * 60 * 1000) return hit.data;
  const data = await api('/api/spc', { day: d, kind: k });
  cache.set(key, { at: Date.now(), data });
  return data;
}

function clearOutlook() {
  if (layer) map.removeLayer(layer);
  if (hatch) map.removeLayer(hatch);
  layer = null;
  hatch = null;
  drawn = null;
}

async function draw() {
  const d = day;
  const k = kind;
  const key = `${d}:${k}`;
  if (drawn !== key) ui.status.textContent = 'Loading outlook';
  let o;
  try {
    o = await fetchOutlook(d, k);
  } catch (err) {
    if (d !== day || k !== kind) return;
    // A failed refresh keeps the outlook on screen. A failed switch clears it,
    // or the last day's areas would sit under this day's tab.
    if (drawn !== key) {
      clearOutlook();
      ui.legend.hidden = true;
      ui.status.textContent = 'This outlook did not load';
      renderSummary();
    }
    toast(`Outlook not available: ${err.message}`);
    return;
  }
  if (d !== day || k !== kind) return;
  clearOutlook();
  drawn = key;

  layer = L.geoJSON({ type: 'FeatureCollection', features: o.features }, {
    pane: 'outlook',
    style: (f) => {
      const color = colorFor(f.properties, k);
      return { color: HEX.test(f.properties.stroke || '') ? f.properties.stroke : color, weight: 1.4, opacity: 0.95, fillColor: color, fillOpacity: 0.42 };
    },
    onEachFeature: (f, lyr) => lyr.bindTooltip(esc(labelText(f.properties.label)), { sticky: true, className: 'iso-tip' }),
  }).addTo(map);

  hatch = o.intensity && o.intensity.length
    ? L.geoJSON({ type: 'FeatureCollection', features: o.intensity }, {
      pane: 'outlook',
      interactive: false,
      style: () => ({ color: '#111', weight: 1, opacity: 0.8, dashArray: '4 3', fillColor: 'url(#spc-hatch)', fillOpacity: 1 }),
    }).addTo(map)
    : null;

  ui.status.replaceChildren(o.features.length
    ? `Valid ${instant(o.valid, true)} to ${instant(o.expire, true)}`
    : 'No areas outlined for this day');
  const issued = o.issue ? new Date(o.issue).getTime() : NaN;
  if (!Number.isNaN(issued)) {
    // Each outlook is reissued at least daily, so past 30 hours SPC's file is lagging.
    const old = Date.now() - issued > 30 * 3600000;
    ui.status.append(el('br'), el('span', { class: old ? 'stale' : '' },
      `Issued ${instant(o.issue, true)}${old ? ', over a day old' : ''}`));
  }
  renderLegend(o, k);
  renderSummary();
}

function renderLegend(o, k) {
  const box = ui.legend;
  box.replaceChildren();
  const seen = new Map();
  for (const f of o.features) {
    if (!seen.has(f.properties.label)) seen.set(f.properties.label, colorFor(f.properties, k));
  }
  const entries = [...seen.entries()].sort((a, b) => sortKey(a[0]) - sortKey(b[0]));
  for (const [label, color] of entries) {
    box.append(el('div', { class: 'key-row' }, el('span', { class: 'swatch', style: `background:${color}` }), labelText(label)));
  }
  if (o.intensity && o.intensity.length) {
    box.append(el('div', { class: 'key-row' }, el('span', { class: 'swatch swatch-hatch' }), 'Significant or higher intensity'));
  }
  box.hidden = !box.childElementCount;
}

function sortKey(label) {
  const up = label.toUpperCase();
  if (up in CAT_LEVEL) return CAT_LEVEL[up];
  return Number(label) || 0;
}

function renderTabs() {
  const list = tabList();
  const moved = syncDay(list);
  ui.days.replaceChildren(...list.map(({ d, date, info }) => {
    const cat = info && info.category;
    const prob = info && info.probs && info.probs.prob;
    let dot = null;
    if (cat && cat.level >= 1) dot = SPC_COLORS[cat.label];
    else if (d >= 4 && prob && prob.pct >= 15) dot = PROB_COLORS.ext[prob.pct >= 30 ? '0.30' : '0.15'];
    return el('button', {
      class: 'day-tab', 'aria-pressed': String(d === day), title: `SPC Day ${d} outlook`,
      onclick: () => { day = d; if (!kindsFor(d).includes(kind)) kind = kindsFor(d)[0]; renderTabs(); draw(); },
    },
    el('span', { class: 'day-tab-name' }, tabName(date)),
    el('span', { class: 'day-tab-date' }, dateShort(new Date(`${date}T12:00:00Z`))),
    dot ? el('span', { class: 'day-tab-dot', style: `background:${dot}` }) : el('span', { class: 'day-tab-dot none' }));
  }));
  ui.kinds.replaceChildren(...kindsFor(day).map((k) => el('button', {
    'aria-pressed': String(k === kind),
    onclick: () => { kind = k; renderTabs(); draw(); },
  }, KINDS[k])));
  ui.kinds.hidden = kindsFor(day).length < 2;
  return moved;
}

function headLabel() {
  if (!ui.headText) return;
  const name = dayName(day);
  const info = dayInfo(day);
  const cat = info && info.category;
  ui.headText.textContent = cat
    ? `${name}: ${cat.level === 0 ? 'thunderstorms' : `${cat.name.toLowerCase()} risk`}`
    : `${name}: SPC outlook`;
}

function renderSummary() {
  headLabel();
  const box = ui.summary;
  box.replaceChildren();
  if (!state.loc) {
    box.append(el('p', { class: 'muted' }, 'Pick a location to see its risk.'));
    return;
  }
  if (state.data && !state.data.nws) {
    box.append(el('p', { class: 'muted' }, 'SPC outlooks cover the United States only.'));
    return;
  }
  const info = dayInfo(day);
  if (!info) {
    box.append(el('p', { class: 'muted' }, 'Checking your location'));
    return;
  }
  const cat = info.category;
  const head = cat
    ? (cat.level === 0 ? 'General thunderstorms' : `${cat.name} risk, level ${cat.level} of 5`)
    : (day <= 3 ? 'No severe risk outlined' : '');
  if (head) {
    box.append(el('div', { class: 'sum-head', style: cat ? `--risk:${SPC_COLORS[cat.label]}` : '' },
      el('span', { class: 'risk-dot' }), head));
  }
  const rows = [];
  for (const k of ['torn', 'wind', 'hail', 'prob']) {
    const p = info.probs && info.probs[k];
    if (!p) continue;
    const name = k === 'prob' ? (day >= 4 ? 'Severe storms' : 'Any severe') : KINDS[k];
    const text = p.pct ? `${p.pct}%${p.intensity ? ', significant' : ''}` : 'Under 2%';
    if (k === 'prob' && day >= 4 && !p.pct) {
      rows.push(el('div', { class: 'sum-row' }, el('span', {}, name), el('span', {}, 'Below 15%')));
    } else {
      rows.push(el('div', { class: 'sum-row' }, el('span', {}, name), el('span', {}, text)));
    }
  }
  if (rows.length) box.append(el('div', { class: 'sum-rows' }, ...rows));
  box.append(el('p', { class: 'muted small' }, 'Chance of severe weather within 25 miles of your location.'));
}

function spcLink() {
  if (day <= 3) return `https://www.spc.noaa.gov/products/outlook/day${day}otlk.html`;
  return 'https://www.spc.noaa.gov/products/exper/day4-8/';
}

// Zoom that fits the lower 48 in the current window.
const usZoom = () => (window.innerWidth < 640 ? 3 : 4);

export function initOutlooks(container) {
  root = container;
  const mapEl = el('div', { class: 'radar-map' });
  ui.days = el('div', { class: 'day-tabs', role: 'group', 'aria-label': 'Outlook day' });
  ui.kinds = el('div', { class: 'seg', role: 'group', 'aria-label': 'Outlook type' });
  ui.status = el('p', { class: 'hint' });
  ui.summary = el('div', { class: 'sum' });
  ui.legend = el('div', { class: 'float legend legend-keys' });

  ui.headText = el('span', {}, 'SPC outlooks');
  const head = el('button', {
    class: 'panel-head', 'aria-expanded': 'false',
    onclick: () => head.setAttribute('aria-expanded', String(panel.classList.toggle('open'))),
  }, ui.headText, el('span', { class: 'panel-chev', html: uiIcon('chevron', 16) }));
  const panel = el('div', { class: 'float panel-products panel-outlook collapsible' },
    head,
    el('h2', { class: 'panel-title' }, 'SPC outlooks'),
    ui.days, ui.kinds, ui.status, ui.summary,
    el('button', { class: 'link', onclick: () => openExternal(spcLink()) },
      'Read the SPC discussion ', el('span', { html: uiIcon('external', 14) })));
  const homeBtn = el('button', {
    class: 'float icon-btn btn-home', 'aria-label': 'Show the whole country', title: 'Show the whole country',
    html: uiIcon('locate', 20),
    onclick: () => map.setView([38.5, -96], usZoom()),
  });

  root.append(mapEl, panel, homeBtn, ui.legend);
  map = createMap(mapEl, { maxZoom: 9 });
  map.setView([38.5, -96], usZoom());
  setBorders(map, false);
  if (state.loc) marker = locationMarker([state.loc.lat, state.loc.lon]).addTo(map);

  on('location', () => {
    if (!map) return;
    if (marker) map.removeLayer(marker);
    marker = locationMarker([state.loc.lat, state.loc.lon]).addTo(map);
    renderSummary();
    renderTabs();
  });
  on('spc', () => {
    if (renderTabs() && root && !root.hidden) draw();
    renderSummary();
  });
  on('settings', (patch) => {
    if ('basemap' in patch || 'theme' in patch || 'carto_key' in patch) applyBasemap(map);
    if ('clock' in patch) draw();
  });
  renderTabs();
}

export function showOutlooks() {
  if (!map) return;
  setTimeout(() => {
    map.invalidateSize();
    renderTabs();
    renderSummary();
    draw();
  }, 30);
}
