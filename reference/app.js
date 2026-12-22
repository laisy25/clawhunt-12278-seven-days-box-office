/* 银幕观察 · 2026 春节档七日 — 交互、连续变形过渡、导出与无障碍
 *
 * 设计要点：
 *   - 56 个「影片×日」标记是唯一的图元；五种视图只改变它们的目标几何（条形 / 点 / 份额段 / 气泡 / 名次点）。
 *   - 切换视图或日期时，从当前插值状态连续过渡到目标布局（600ms，easeOutCubic）；中途再次切换会从当前帧重入。
 *   - 线条的 d 每帧由当前标记中心重算：走势↔名次切换时折线随标记连续变形。
 *   - prefers-reduced-motion: reduce 时切换瞬时完成（0ms），播放仍逐步推进。
 */
(function () {
  'use strict';

  var E = window.StoryEngine;
  var SVGNS = 'http://www.w3.org/2000/svg';
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  var C = {
    bg: '#0b0d12',
    text: '#f3efe6',
    muted: '#9aa3b5',
    gold: '#e8b04b',
    band: 'rgba(232,176,75,0.09)',
    bandStroke: 'rgba(232,176,75,0.24)',
    ghostFill: 'rgba(255,255,255,0.045)',
    ghostStroke: 'rgba(255,255,255,0.22)',
    ghostText: '#b9a06a'
  };
  var FONT_BODY = "'Noto Sans SC','Microsoft YaHei','PingFang SC','Hiragino Sans GB','Segoe UI',sans-serif";
  var FONT_DISPLAY = "'Noto Serif SC','Songti SC','STSong','SimSun','Source Han Serif SC',serif";
  var FONT_NUM = "'Bahnschrift','DIN Alternate','Segoe UI',system-ui,sans-serif";

  var model = null;
  var state = { view: 'race', day: 1, film: '' };
  var reduced = false;
  var playing = false;
  var speed = 1;
  var timer = null;
  var W = 960;
  var H = 440;
  var compact = false;
  var layoutsByView = {};
  var cur = null;
  var anim = null;
  var animating = false;
  var toastTimer = null;
  var markEls = {};
  var lineEls = {};
  var raceLabelEls = {};
  var legendEls = {};
  var tabEls = {};
  var dayEls = {};
  var dom = {};

  function f(n) { return (Math.round(n * 100) / 100).toString(); }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  /* ------------------------------ 初始化 ------------------------------ */

  function init() {
    model = E.buildModel(window.STORY_DATA);
    state = E.parseHash(location.hash, model);
    reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    cacheDom();
    buildMarks();
    buildLines();
    buildBand();
    buildGhost();
    buildRaceLabels();
    buildSegLabelHost();
    buildLegend();
    buildTable();
    fillKpis();
    measureAndRebuild();
    bindEvents();
    applyStateChrome();
    updatePlayButton();
    updateLive();
    document.body.dataset.ready = 'true';
  }

  function cacheDom() {
    dom.wrap = $('[data-testid="chart-wrap"]');
    dom.svg = $('#chart');
    dom.staticHost = $('#static-layers');
    dom.bandLayer = $('#band-layer');
    dom.lineLayer = $('#line-layer');
    dom.markLayer = $('#mark-layer');
    dom.labelLayer = $('#label-layer');
    dom.tooltip = $('[data-testid="tooltip"]');
    dom.title = $('[data-testid="chart-title"]');
    dom.eyebrow = $('[data-testid="view-eyebrow"]');
    dom.subtitle = $('[data-testid="view-subtitle"]');
    dom.hint = $('[data-testid="view-hint"]');
    dom.insight = $('[data-testid="insight"]');
    dom.live = $('[data-testid="live-status"]');
    dom.legend = $('[data-testid="legend"]');
    dom.filmDetail = $('[data-testid="film-detail"]');
    dom.filmChip = $('[data-testid="film-chip"]');
    dom.play = $('[data-testid="play-toggle"]');
    dom.speed = $('[data-testid="speed-select"]');
    dom.linkStatus = $('[data-testid="link-status"]');
    dom.toast = $('[data-testid="toast"]');
    dom.tableToggle = $('[data-testid="table-toggle"]');
    dom.tableWrap = $('[data-testid="data-table-wrap"]');
    dom.tableBody = $('[data-testid="table-body"]');
    dom.chartDesc = $('#chart-desc');
    dom.staticLayers = {};
    $$('[data-testid="view-tab"]').forEach(function (el) { tabEls[el.dataset.view] = el; });
    $$('[data-testid="day-btn"]').forEach(function (el) { dayEls[Number(el.dataset.day)] = el; });
  }

  /* ------------------------------ 静态层与图元 ------------------------------ */

  function staticMarkup(view, axes, opts) {
    var compact = !!opts.compact;
    var exp = !!opts.exportMode;
    var fs = exp ? 13 : (compact ? 10.5 : 11);
    var fsT = exp ? 12.5 : (compact ? 10 : 10.5);
    var muted = '#8f98ab';
    var grid = 'rgba(255,255,255,0.075)';
    var p = axes.plot;
    var out = [];
    function line(x1, y1, x2, y2, stroke, dash) {
      out.push('<line x1="' + f(x1) + '" y1="' + f(y1) + '" x2="' + f(x2) + '" y2="' + f(y2) + '" stroke="' + (stroke || grid) + '"' + (dash ? ' stroke-dasharray="' + dash + '"' : '') + '/>');
    }
    function text(x, y, s, o) {
      o = o || {};
      out.push('<text x="' + f(x) + '" y="' + f(y) + '" fill="' + (o.fill || muted) + '" font-size="' + (o.size || fsT) + '"' +
        (o.anchor ? ' text-anchor="' + o.anchor + '"' : '') + (o.weight ? ' font-weight="' + o.weight + '"' : '') +
        (o.opacity ? ' opacity="' + o.opacity + '"' : '') + '>' + esc(s) + '</text>');
    }
    if (view === 'race') {
      axes.xTicks.forEach(function (t) {
        line(t.x, p.y0, t.x, p.y1);
        text(t.x, p.y1 + (compact ? 14 : 18), t.label, { anchor: 'middle' });
      });
      text(p.x0, p.y0 - (compact ? 8 : 12), '当日票房（万元）', { size: fs });
    } else if (view === 'trend') {
      axes.yTicks.forEach(function (t) {
        line(p.x0, t.y, p.x1, t.y);
        text(p.x0 - 8, t.y + 4, t.label, { anchor: 'end' });
      });
      axes.xTicks.forEach(function (t) { text(t.x, p.y1 + (compact ? 16 : 20), t.label, { anchor: 'middle' }); });
      text(p.x0, p.y0 - (compact ? 8 : 12), '当日票房（万元）', { size: fs });
    } else if (view === 'share') {
      axes.xTicks.forEach(function (t) {
        line(t.x, p.y0, t.x, p.y1);
        text(t.x, p.y1 + (compact ? 14 : 18), t.label, { anchor: 'middle' });
      });
      axes.rows.forEach(function (r) { text(p.x0 - 8, r.y + 4, r.label, { anchor: 'end' }); });
      text(p.x0, p.y0 - (compact ? 8 : 12), '当日票房份额（%）', { size: fs });
    } else if (view === 'value') {
      axes.xTicks.forEach(function (t) {
        line(t.x, p.y0, t.x, p.y1);
        text(t.x, p.y1 + (compact ? 14 : 18), t.label, { anchor: 'middle' });
      });
      axes.yTicks.forEach(function (t) {
        line(p.x0, t.y, p.x1, t.y);
        text(p.x0 - 8, t.y + 4, t.label, { anchor: 'end' });
      });
      line(axes.avgPriceX, p.y0, axes.avgPriceX, p.y1, 'rgba(232,176,75,0.55)', '5 5');
      line(p.x0, axes.avgOccY, p.x1, axes.avgOccY, 'rgba(232,176,75,0.55)', '5 5');
      text(axes.avgPriceX + 6, p.y0 + (compact ? 12 : 14), axes.avgPriceLabel, { fill: C.gold, size: fsT });
      text(p.x0 + 6, axes.avgOccY - 6, axes.avgOccLabel, { fill: C.gold, size: fsT });
      var qfs = exp ? 11.5 : (compact ? 9 : 10);
      text(p.x0 + 8, p.y0 + (compact ? 14 : 18), '低价高座', { opacity: '0.55', size: qfs });
      text(p.x1 - 8, p.y0 + (compact ? 14 : 18), '高价高座', { opacity: '0.55', size: qfs, anchor: 'end' });
      text(p.x0 + 8, p.y1 - 7, '低价低座', { opacity: '0.55', size: qfs });
      text(p.x1 - 8, p.y1 - 7, '高价低座', { opacity: '0.55', size: qfs, anchor: 'end' });
      text((p.x0 + p.x1) / 2, p.y1 + (compact ? 30 : 34), '平均票价（元）', { anchor: 'middle', size: fs });
      text(p.x0, p.y0 - (compact ? 8 : 12), '上座率（%）', { size: fs });
    } else if (view === 'bump') {
      axes.yTicks.forEach(function (t) {
        line(p.x0, t.y, p.x1, t.y);
        text(p.x0 - 8, t.y + 4, t.label, { anchor: 'end' });
      });
      axes.xTicks.forEach(function (t) { text(t.x, p.y1 + (compact ? 16 : 20), t.label, { anchor: 'middle' }); });
      text(p.x0, p.y0 - (compact ? 8 : 12), '当日名次（1 = 冠军）', { size: fs });
      if (axes.withdrawNote) {
        text(axes.withdrawNote.x, axes.withdrawNote.y, axes.withdrawNote.text, { size: compact ? 9.5 : 10.5, fill: C.ghostText });
      }
    }
    return out.join('');
  }

  function buildStaticLayers() {
    dom.staticHost.innerHTML = '';
    dom.staticLayers = {};
    E.VIEWS.forEach(function (v) {
      var g = document.createElementNS(SVGNS, 'g');
      g.setAttribute('class', 'static-layer');
      g.setAttribute('data-view', v);
      g.setAttribute('data-testid', 'static-' + v);
      g.innerHTML = staticMarkup(v, layoutsByView[v].axes, { compact: compact, exportMode: false });
      dom.staticHost.appendChild(g);
      dom.staticLayers[v] = g;
    });
  }

  function buildMarks() {
    dom.markLayer.innerHTML = '';
    markEls = {};
    model.films.forEach(function (film) {
      model.days.forEach(function (d) {
        var key = film.id + '-d' + d.day;
        var el = document.createElementNS(SVGNS, 'path');
        el.setAttribute('class', 'mark');
        el.setAttribute('data-testid', 'mark');
        el.setAttribute('data-film', film.id);
        el.setAttribute('data-day', String(d.day));
        el.setAttribute('data-key', key);
        el.setAttribute('fill', film.color);
        el.setAttribute('stroke', 'none');
        el.setAttribute('stroke-width', '0');
        el.setAttribute('aria-hidden', 'true');
        el.addEventListener('pointerenter', onMarkEnter);
        el.addEventListener('pointermove', onMarkMove);
        el.addEventListener('pointerleave', onMarkLeave);
        el.addEventListener('click', onMarkClick);
        dom.markLayer.appendChild(el);
        markEls[key] = el;
      });
    });
  }

  function buildLines() {
    dom.lineLayer.innerHTML = '';
    lineEls = {};
    model.films.forEach(function (film) {
      var el = document.createElementNS(SVGNS, 'path');
      el.setAttribute('class', 'film-line');
      el.setAttribute('data-testid', 'film-line');
      el.setAttribute('data-film', film.id);
      el.setAttribute('fill', 'none');
      el.setAttribute('stroke', film.color);
      el.setAttribute('stroke-linecap', 'round');
      el.setAttribute('stroke-linejoin', 'round');
      el.setAttribute('aria-hidden', 'true');
      dom.lineLayer.appendChild(el);
      lineEls[film.id] = el;
    });
  }

  function buildBand() {
    dom.bandLayer.innerHTML = '';
    var rect = document.createElementNS(SVGNS, 'rect');
    rect.setAttribute('class', 'day-band');
    rect.setAttribute('data-testid', 'day-band');
    rect.setAttribute('rx', '10');
    rect.setAttribute('fill', C.band);
    rect.setAttribute('stroke', C.bandStroke);
    rect.setAttribute('stroke-width', '1');
    rect.setAttribute('aria-hidden', 'true');
    dom.bandLayer.appendChild(rect);
    dom.band = rect;
  }

  function buildGhost() {
    var g = document.createElementNS(SVGNS, 'g');
    g.setAttribute('class', 'withdrawn-ghost');
    g.setAttribute('data-testid', 'withdrawn-ghost');
    g.setAttribute('aria-hidden', 'true');
    var rect = document.createElementNS(SVGNS, 'rect');
    rect.setAttribute('rx', '4');
    rect.setAttribute('fill', C.ghostFill);
    rect.setAttribute('stroke', C.ghostStroke);
    rect.setAttribute('stroke-width', '1');
    rect.setAttribute('stroke-dasharray', '5 5');
    var text = document.createElementNS(SVGNS, 'text');
    text.setAttribute('fill', C.ghostText);
    text.setAttribute('class', 'ghost-text');
    text.textContent = model.withdrawn ? '《' + model.withdrawn.film.title + '》已撤档' : '';
    g.appendChild(rect);
    g.appendChild(text);
    dom.labelLayer.appendChild(g);
    dom.ghost = { g: g, rect: rect, text: text };
  }

  function buildRaceLabels() {
    raceLabelEls = {};
    model.films.forEach(function (film) {
      var g = document.createElementNS(SVGNS, 'g');
      g.setAttribute('class', 'race-label');
      g.setAttribute('data-testid', 'race-label');
      g.setAttribute('data-film', film.id);
      g.setAttribute('aria-hidden', 'true');
      var rank = document.createElementNS(SVGNS, 'text');
      rank.setAttribute('class', 'rl-rank');
      rank.setAttribute('text-anchor', 'start');
      var title = document.createElementNS(SVGNS, 'text');
      title.setAttribute('class', 'rl-title');
      title.setAttribute('text-anchor', 'start');
      title.textContent = film.title;
      var value = document.createElementNS(SVGNS, 'text');
      value.setAttribute('class', 'rl-value');
      value.setAttribute('text-anchor', 'start');
      g.appendChild(rank);
      g.appendChild(title);
      g.appendChild(value);
      dom.labelLayer.appendChild(g);
      raceLabelEls[film.id] = { g: g, rank: rank, title: title, value: value };
    });
  }

  function buildSegLabelHost() {
    var g = document.createElementNS(SVGNS, 'g');
    g.setAttribute('id', 'seg-labels');
    g.setAttribute('data-testid', 'seg-labels');
    g.setAttribute('aria-hidden', 'true');
    dom.labelLayer.appendChild(g);
    dom.segHost = g;
  }

  function buildLegend() {
    dom.legend.innerHTML = '';
    legendEls = {};
    model.legendOrder.forEach(function (fid) {
      var film = model.filmById[fid];
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'legend-item';
      btn.setAttribute('data-testid', 'legend-item');
      btn.setAttribute('data-film', fid);
      btn.setAttribute('aria-pressed', 'false');
      btn.innerHTML = '<span class="swatch c-' + fid + '" aria-hidden="true"></span><span class="legend-name">' + esc(film.title) + '</span>';
      btn.title = '《' + film.title + '》· 累计 ' + E.fmtWan(model.rowByKey[fid + '-d' + model.days[model.days.length - 1].day].cum_wan) + ' 万元';
      btn.addEventListener('click', function () { toggleFilm(fid); });
      dom.legend.appendChild(btn);
      legendEls[fid] = btn;
    });
  }

  function buildTable() {
    var rows = [];
    model.days.forEach(function (d) {
      model.byDay[d.day].forEach(function (row) {
        var rank = row.rank == null ? '撤档' : String(row.rank);
        rows.push('<tr data-film="' + row.film_id + '" data-day="' + d.day + '" data-rank="' + (row.rank == null ? '' : row.rank) + '"' +
          (row.gross_wan > 0 ? '' : ' class="is-withdrawn"') + '>' +
          '<td>' + d.date + '</td><td>' + d.weekday + '</td><td>' + rank + '</td>' +
          '<td class="td-title"><span class="swatch c-' + row.film_id + '" aria-hidden="true"></span>' + esc(row.film.title) + '</td>' +
          '<td>' + esc(row.film.genre) + '</td><td>' + row.film.rating.toFixed(1) + '</td>' +
          '<td class="num">' + E.fmtWan(row.gross_wan) + '</td><td class="num">' + E.fmtPct(row.share) + '</td>' +
          '<td class="num">' + E.fmtInt(row.screenings) + '</td><td class="num">' + E.fmtInt(row.audience) + '</td>' +
          '<td class="num">' + E.fmtPrice(row.price) + '</td><td class="num">' + E.fmtOcc(row.occupancy) + '</td>' +
          '<td class="num">' + E.fmtWan(row.cum_wan) + '</td></tr>');
      });
    });
    dom.tableBody.innerHTML = rows.join('');
  }

  function fillKpis() {
    var t = model.totals;
    var lastDay = model.days[model.days.length - 1].day;
    var champ = model.filmById[model.legendOrder[0]];
    var champCum = model.rowByKey[champ.id + '-d' + lastDay].cum_wan;
    $('[data-testid="kpi-total-gross"]').textContent = E.fmtWan(t.gross);
    $('[data-testid="kpi-total-gross-sub"]').textContent = '≈ ' + (t.gross / 10000).toFixed(2) + ' 亿元';
    $('[data-testid="kpi-audience"]').textContent = E.fmtInt(t.audience);
    $('[data-testid="kpi-audience-sub"]').textContent = '≈ ' + (t.audience / 10000).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' 万人次';
    $('[data-testid="kpi-avg-price"]').textContent = E.fmtPrice(t.price);
    $('[data-testid="kpi-peak"]').textContent = E.fmtWan(model.peak.gross_wan);
    $('[data-testid="kpi-peak-sub"]').textContent = model.peak.dayInfo.label + ' · 《' + model.peak.film.title + '》';
    $('[data-testid="kpi-champion"]').textContent = '《' + champ.title + '》';
    $('[data-testid="kpi-champion-sub"]').textContent = '累计 ' + E.fmtWan(champCum) + ' 万元';
    if (model.withdrawn) {
      $('[data-testid="kpi-withdrawn"]').textContent = '《' + model.withdrawn.film.title + '》';
      $('[data-testid="kpi-withdrawn-sub"]').textContent = model.dayByNum[model.withdrawn.afterDay].label + '后撤档 · 累计 ' + E.fmtWan(model.withdrawn.cum) + ' 万元';
    } else {
      $('[data-testid="kpi-withdrawn"]').textContent = '无';
      $('[data-testid="kpi-withdrawn-sub"]').textContent = '—';
    }
  }

  /* ------------------------------ 布局与动画 ------------------------------ */

  function measureAndRebuild() {
    if (anim && anim.raf) cancelAnimationFrame(anim.raf);
    anim = null;
    animating = false;
    document.body.dataset.animating = 'false';
    var w = Math.round(dom.wrap.clientWidth || 960);
    if (w < 280) w = 280;
    W = w;
    compact = W < E.COMPACT_BREAKPOINT;
    H = compact ? 380 : 440;
    dom.svg.setAttribute('width', W);
    dom.svg.setAttribute('height', H);
    dom.svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    layoutsByView = {};
    E.VIEWS.forEach(function (v) {
      layoutsByView[v] = E.layout(model, { view: v, day: state.day, film: state.film }, W, H, { compact: compact });
    });
    buildStaticLayers();
    var target = computeLayout();
    cur = cloneAnim(target);
    applyCur();
    updateSegLabels(target);
    updateRaceLabelText(target);
  }

  function computeLayout() {
    return E.layout(model, state, W, H, { compact: compact });
  }

  function cloneAnim(layout) {
    var out = { marks: {}, band: {}, ghost: {}, raceLabels: {}, lineOpacity: {}, lineWidth: {}, viewOpacity: {} };
    Object.keys(layout.marks).forEach(function (k) {
      var m = layout.marks[k];
      out.marks[k] = { x: m.x, y: m.y, w: m.w, h: m.h, r: m.r, opacity: m.opacity };
    });
    out.band = { x: layout.band.x, y: layout.band.y, w: layout.band.w, h: layout.band.h, opacity: layout.band.opacity };
    out.ghost = { x: layout.ghost.x, y: layout.ghost.y, w: layout.ghost.w, h: layout.ghost.h, opacity: layout.ghost.opacity, textX: layout.ghost.textX, textY: layout.ghost.textY };
    Object.keys(layout.raceLabels).forEach(function (fid) {
      var r = layout.raceLabels[fid];
      out.raceLabels[fid] = {
        y: r.y, valueX: r.valueX, opacity: r.opacity, rankX: r.rankX, titleX: r.titleX, row: r.row,
        valueAnchor: r.valueAnchor, valueInside: r.valueInside
      };
    });
    Object.keys(layout.lineOpacity).forEach(function (fid) {
      out.lineOpacity[fid] = layout.lineOpacity[fid];
      out.lineWidth[fid] = layout.lineWidth[fid];
    });
    E.VIEWS.forEach(function (v) { out.viewOpacity[v] = layout.viewOpacity[v]; });
    return out;
  }

  function lerp(a, b, t) { return a + (b - a) * t; }

  function lerpAnim(a, b, t) {
    var out = { marks: {}, band: {}, ghost: {}, raceLabels: {}, lineOpacity: {}, lineWidth: {}, viewOpacity: {} };
    Object.keys(b.marks).forEach(function (k) {
      var m0 = a.marks[k] || b.marks[k];
      var m1 = b.marks[k];
      out.marks[k] = {
        x: lerp(m0.x, m1.x, t), y: lerp(m0.y, m1.y, t), w: lerp(m0.w, m1.w, t),
        h: lerp(m0.h, m1.h, t), r: lerp(m0.r, m1.r, t), opacity: lerp(m0.opacity, m1.opacity, t)
      };
    });
    ['x', 'y', 'w', 'h', 'opacity', 'textX', 'textY'].forEach(function (k) {
      out.ghost[k] = lerp(a.ghost[k], b.ghost[k], t);
    });
    ['x', 'y', 'w', 'h', 'opacity'].forEach(function (k) {
      out.band[k] = lerp(a.band[k], b.band[k], t);
    });
    Object.keys(b.raceLabels).forEach(function (fid) {
      var r0 = a.raceLabels[fid] || b.raceLabels[fid];
      var r1 = b.raceLabels[fid];
      out.raceLabels[fid] = {
        y: lerp(r0.y, r1.y, t), valueX: lerp(r0.valueX, r1.valueX, t), opacity: lerp(r0.opacity, r1.opacity, t),
        rankX: r1.rankX, titleX: r1.titleX, row: r1.row,
        valueAnchor: r1.valueAnchor, valueInside: r1.valueInside
      };
    });
    Object.keys(b.lineOpacity).forEach(function (fid) {
      out.lineOpacity[fid] = lerp(a.lineOpacity[fid], b.lineOpacity[fid], t);
      out.lineWidth[fid] = lerp(a.lineWidth[fid], b.lineWidth[fid], t);
    });
    E.VIEWS.forEach(function (v) { out.viewOpacity[v] = lerp(a.viewOpacity[v], b.viewOpacity[v], t); });
    return out;
  }

  function applyCur() {
    var c = cur;
    if (!c) return;
    E.VIEWS.forEach(function (v) {
      var g = dom.staticLayers[v];
      if (g) g.setAttribute('opacity', f(c.viewOpacity[v]));
    });
    Object.keys(markEls).forEach(function (key) {
      var el = markEls[key];
      var m = c.marks[key];
      if (!m) return;
      var filmId = key.split('-d')[0];
      var sel = state.film === filmId;
      el.setAttribute('d', E.markPath(m.x, m.y, m.w, m.h, m.r));
      el.setAttribute('opacity', f(m.opacity));
      el.setAttribute('data-x', f(m.x));
      el.setAttribute('data-y', f(m.y));
      el.setAttribute('data-w', f(m.w));
      el.setAttribute('data-h', f(m.h));
      el.setAttribute('data-r', f(m.r));
      el.setAttribute('data-cx', f(m.x + m.w / 2));
      el.setAttribute('data-cy', f(m.y + m.h / 2));
      el.setAttribute('data-opacity', f(m.opacity));
      el.setAttribute('data-visible', m.opacity > 0.01 ? 'true' : 'false');
      el.setAttribute('data-selected', sel ? 'true' : 'false');
      el.setAttribute('stroke', sel ? '#ffffff' : 'none');
      el.setAttribute('stroke-width', sel ? '1.8' : '0');
    });
    model.films.forEach(function (film) {
      var el = lineEls[film.id];
      if (!el) return;
      var keys = E.lineKeys(model, film.id);
      var pts = keys.map(function (k) {
        var m = c.marks[k];
        return { x: m.x + m.w / 2, y: m.y + m.h / 2 };
      });
      el.setAttribute('d', pts.length ? 'M' + pts.map(function (p) { return f(p.x) + ' ' + f(p.y); }).join(' L ') : '');
      el.setAttribute('opacity', f(c.lineOpacity[film.id]));
      el.setAttribute('stroke-width', f(c.lineWidth[film.id]));
      el.setAttribute('data-visible', c.lineOpacity[film.id] > 0.5 ? 'true' : 'false');
      el.setAttribute('data-points', String(keys.length));
    });
    if (dom.band) {
      dom.band.setAttribute('x', f(c.band.x));
      dom.band.setAttribute('y', f(c.band.y));
      dom.band.setAttribute('width', f(c.band.w));
      dom.band.setAttribute('height', f(c.band.h));
      dom.band.setAttribute('opacity', f(c.band.opacity));
      dom.band.setAttribute('data-opacity', f(c.band.opacity));
    }
    if (dom.ghost) {
      dom.ghost.g.setAttribute('opacity', f(c.ghost.opacity));
      dom.ghost.g.setAttribute('data-visible', c.ghost.opacity > 0.5 ? 'true' : 'false');
      dom.ghost.rect.setAttribute('x', f(c.ghost.x));
      dom.ghost.rect.setAttribute('y', f(c.ghost.y));
      dom.ghost.rect.setAttribute('width', f(c.ghost.w));
      dom.ghost.rect.setAttribute('height', f(c.ghost.h));
      dom.ghost.text.setAttribute('x', f(c.ghost.textX));
      dom.ghost.text.setAttribute('y', f(c.ghost.textY + 4.2));
    }
    model.films.forEach(function (film) {
      var refs = raceLabelEls[film.id];
      var rl = c.raceLabels[film.id];
      if (!refs || !rl) return;
      refs.g.setAttribute('transform', 'translate(0,' + f(rl.y) + ')');
      refs.g.setAttribute('opacity', f(rl.opacity));
      refs.g.setAttribute('data-visible', rl.opacity > 0.5 ? 'true' : 'false');
      refs.rank.setAttribute('x', f(rl.rankX));
      refs.rank.setAttribute('y', '4.5');
      refs.title.setAttribute('x', f(rl.titleX));
      refs.title.setAttribute('y', '5');
      refs.value.setAttribute('x', f(rl.valueX));
      refs.value.setAttribute('y', '4.2');
      refs.value.setAttribute('text-anchor', rl.valueAnchor || 'start');
      refs.value.setAttribute('fill', rl.valueInside ? '#14110a' : C.text);
    });
  }

  function updateRaceLabelText(layout) {
    var day = layout && layout.day != null ? layout.day : state.day;
    model.films.forEach(function (film) {
      var refs = raceLabelEls[film.id];
      if (!refs) return;
      var row = model.rowByKey[film.id + '-d' + day];
      if (row && row.gross_wan > 0) {
        refs.rank.textContent = String(row.rank);
        refs.value.textContent = E.fmtWan(row.gross_wan) + ' 万';
      } else {
        refs.rank.textContent = '';
        refs.value.textContent = '';
      }
    });
  }

  function updateSegLabels(layout) {
    if (!dom.segHost) return;
    dom.segHost.innerHTML = '';
    var labels = (layout && layout.segLabels) || [];
    labels.forEach(function (s) {
      var t = document.createElementNS(SVGNS, 'text');
      t.setAttribute('class', 'seg-label');
      t.setAttribute('data-testid', 'seg-label');
      t.setAttribute('data-film', s.film);
      t.setAttribute('data-key', s.key);
      t.setAttribute('x', f(s.x));
      t.setAttribute('y', f(s.y));
      t.setAttribute('text-anchor', 'middle');
      t.setAttribute('fill', '#0b0d12');
      t.setAttribute('font-size', compact ? '9.5' : '10.5');
      t.setAttribute('font-weight', '700');
      t.setAttribute('aria-hidden', 'true');
      t.textContent = s.text;
      dom.segHost.appendChild(t);
    });
  }

  function startAnim(from, to, duration, target) {
    if (anim && anim.raf) cancelAnimationFrame(anim.raf);
    anim = null;
    if (duration <= 0) {
      cur = to;
      animating = false;
      document.body.dataset.animating = 'false';
      applyCur();
      updateSegLabels(target);
      updateRaceLabelText(target);
      updateLive();
      return;
    }
    animating = true;
    document.body.dataset.animating = 'true';
    var t0 = (window.performance && performance.now) ? performance.now() : Date.now();
    function frame(now) {
      var t = Math.min(1, Math.max(0, (now - t0) / duration));
      var e = 1 - Math.pow(1 - t, 3);
      cur = lerpAnim(from, to, e);
      applyCur();
      if (t < 1) {
        anim.raf = requestAnimationFrame(frame);
      } else {
        cur = to;
        anim = null;
        animating = false;
        document.body.dataset.animating = 'false';
        applyCur();
        updateSegLabels(target);
        updateRaceLabelText(target);
        updateLive();
      }
    }
    anim = { raf: requestAnimationFrame(frame) };
  }

  function setState(patch, opts) {
    opts = opts || {};
    var prev = state;
    var next = Object.assign({}, state, patch);
    if (next.view === prev.view && next.day === prev.day && next.film === prev.film) return;
    state = next;
    applyStateChrome();
    if (playing && !opts.fromPlay && (next.day !== prev.day || next.view !== prev.view)) rescheduleTick();
    var target = computeLayout();
    var targetAnim = cloneAnim(target);
    var fromAnim = cloneAnim(cur);
    var duration = reduced ? 0 : (opts.duration != null ? opts.duration : E.DURATION);
    if (next.view === 'race' && prev.view !== 'race') updateRaceLabelText(target);
    startAnim(fromAnim, targetAnim, duration, target);
  }

  /* ------------------------------ 文案与状态 ------------------------------ */

  function applyStateChrome() {
    document.body.dataset.view = state.view;
    document.body.dataset.day = String(state.day);
    document.body.dataset.film = state.film || '';
    E.VIEWS.forEach(function (v) {
      var el = tabEls[v];
      if (!el) return;
      var on = v === state.view;
      el.setAttribute('aria-selected', on ? 'true' : 'false');
      el.setAttribute('tabindex', on ? '0' : '-1');
      el.classList.toggle('is-active', on);
    });
    model.days.forEach(function (d) {
      var el = dayEls[d.day];
      if (!el) return;
      var on = d.day === state.day;
      el.setAttribute('aria-checked', on ? 'true' : 'false');
      el.setAttribute('tabindex', on ? '0' : '-1');
      el.classList.toggle('is-active', on);
    });
    updateLegend();
    updateReadouts();
    updateHash();
  }

  function updateLegend() {
    model.legendOrder.forEach(function (fid) {
      var el = legendEls[fid];
      if (!el) return;
      var on = state.film === fid;
      el.setAttribute('aria-pressed', on ? 'true' : 'false');
      el.classList.toggle('is-active', on);
    });
  }

  function updateReadouts() {
    var d = model.dayByNum[state.day];
    var idx = E.VIEWS.indexOf(state.view);
    dom.eyebrow.textContent = '视图 ' + (idx + 1) + ' / 5';
    dom.title.textContent = E.VIEW_LABELS[state.view] + ' · ' + d.label + '（' + d.short + '）';
    dom.subtitle.textContent = E.VIEW_SUBTITLES[state.view];
    dom.hint.textContent = E.VIEW_HINTS[state.view];
    var text = E.insight(model, state);
    dom.insight.textContent = text;
    if (dom.chartDesc) dom.chartDesc.textContent = '当前：' + E.VIEW_LABELS[state.view] + '，' + d.label + '（' + d.date + '）。' + text;
    updateFilmDetail();
  }

  function updateFilmDetail() {
    var fid = state.film || model.legendOrder[0];
    var s = E.filmSummary(model, fid);
    if (!s) return;
    dom.filmDetail.dataset.film = fid;
    dom.filmChip.textContent = state.film ? '已选中' : '档期冠军';
    var html = '<div class="film-head"><span class="film-swatch c-' + fid + '" aria-hidden="true"></span>' +
      '<b>《' + esc(s.film.title) + '》</b><span class="film-genre">' + esc(s.film.genre) + ' · ' + s.film.rating.toFixed(1) + ' 分</span></div>' +
      '<p class="film-tagline">“' + esc(s.film.tagline) + '”</p>' +
      '<dl class="film-stats">' +
      '<div><dt>档期累计</dt><dd>' + E.fmtWan(s.cum) + ' 万元</dd></div>' +
      '<div><dt>累计名次</dt><dd>第 ' + s.cumRank + ' 名</dd></div>' +
      '<div><dt>最高单日</dt><dd>' + (s.bestDay ? s.bestDay.label + ' ' + E.fmtWan(s.bestGross) + ' 万元' : '—') + '</dd></div>' +
      '<div><dt>均价区间</dt><dd>' + s.priceMin.toFixed(1) + '–' + s.priceMax.toFixed(1) + ' 元</dd></div>' +
      '<div><dt>上座率区间</dt><dd>' + s.occMin.toFixed(1) + '–' + s.occMax.toFixed(1) + '%</dd></div>' +
      '<div><dt>开画天数</dt><dd>' + s.activeDays + ' 天' + (s.withdrawn ? '（' + esc(model.dayByNum[model.withdrawn.afterDay].label) + '后撤档）' : '') + '</dd></div>' +
      '</dl>' +
      '<p class="film-note">导演：' + esc(s.film.director) + (s.withdrawn ? ' · ' + esc(s.film.note) : '') + '</p>';
    dom.filmDetail.innerHTML = html;
  }

  function updateLive() {
    if (!dom.live) return;
    var d = model.dayByNum[state.day];
    var text = '当前：' + E.VIEW_LABELS[state.view] + ' · ' + d.label + '（' + d.short + '）' + (state.film ? ' · 已选中《' + model.filmById[state.film].title + '》' : '');
    dom.live.textContent = text;
  }

  function updateHash() {
    var h = E.buildHash(state);
    if (location.hash !== h) {
      try { history.replaceState(null, '', h); } catch (e) { location.hash = h; }
    }
  }

  function setStatus(msg) {
    if (dom.linkStatus) dom.linkStatus.textContent = msg;
  }

  function showToast(msg) {
    if (!dom.toast) return;
    dom.toast.textContent = msg;
    dom.toast.hidden = false;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { dom.toast.hidden = true; toastTimer = null; }, 2000);
  }

  /* ------------------------------ 交互 ------------------------------ */

  function toggleFilm(fid) {
    setState({ film: state.film === fid ? '' : fid }, { duration: reduced ? 0 : 260 });
  }

  function setDay(day) {
    var n = model.days.length;
    var d = ((day - 1 + n) % n) + 1;
    if (d === state.day) return;
    setState({ day: d }, { duration: reduced ? 0 : E.DURATION });
  }

  function setView(view) {
    if (view === state.view) return;
    setState({ view: view }, { duration: reduced ? 0 : E.DURATION });
  }

  function updatePlayButton() {
    if (!dom.play) return;
    dom.play.textContent = playing ? '⏸ 暂停' : '▶ 播放';
    dom.play.setAttribute('aria-pressed', playing ? 'true' : 'false');
    dom.play.classList.toggle('is-playing', playing);
    document.body.dataset.playing = playing ? 'true' : 'false';
  }

  function clearTick() {
    if (timer) { clearTimeout(timer); timer = null; }
  }

  function scheduleTick() {
    clearTick();
    if (!playing) return;
    var interval = reduced ? 1200 : Math.round(1400 / speed);
    timer = setTimeout(function () {
      timer = null;
      if (!playing) return;
      var nextDay = (state.day % model.days.length) + 1;
      setState({ day: nextDay }, { duration: reduced ? 0 : E.DURATION, fromPlay: true });
      scheduleTick();
    }, interval);
  }

  function rescheduleTick() {
    if (playing) scheduleTick();
  }

  function togglePlay() {
    playing = !playing;
    updatePlayButton();
    if (playing) scheduleTick(); else clearTick();
  }

  function onMarkEnter(ev) { showTooltip(ev.currentTarget.dataset.key, ev); }
  function onMarkMove(ev) { positionTooltip(ev); }
  function onMarkLeave() { hideTooltip(); }
  function onMarkClick(ev) {
    ev.stopPropagation();
    var key = ev.currentTarget.dataset.key;
    var row = model.rowByKey[key];
    if (!row || row.gross_wan <= 0) return;
    hideTooltip();
    if (state.film === row.film_id && state.day === row.day) {
      setState({ film: '' }, { duration: reduced ? 0 : 240 });
    } else {
      setState({ film: row.film_id, day: row.day }, { duration: reduced ? 0 : 280 });
    }
  }

  function tooltipHtml(key) {
    var row = model.rowByKey[key];
    if (!row) return '';
    var d = row.dayInfo;
    return '<b>《' + esc(row.film.title) + '》</b> · ' + d.label + '（' + d.short + '）<br>' +
      '当日票房 <b>' + E.fmtWan(row.gross_wan) + ' 万元</b> · 份额 ' + E.fmtPct(row.share) + ' · 名次 ' + (row.rank == null ? '—' : '#' + row.rank) + '<br>' +
      '均价 ' + E.fmtPrice(row.price) + ' 元 · 上座率 ' + E.fmtOcc(row.occupancy) + '% · 累计 ' + E.fmtWan(row.cum_wan) + ' 万元';
  }

  function showTooltip(key, ev) {
    if (!dom.tooltip) return;
    var html = tooltipHtml(key);
    if (!html) return;
    dom.tooltip.innerHTML = html;
    dom.tooltip.hidden = false;
    positionTooltip(ev);
  }

  function positionTooltip(ev) {
    if (!dom.tooltip || dom.tooltip.hidden) return;
    var rect = dom.wrap.getBoundingClientRect();
    var tw = dom.tooltip.offsetWidth || 220;
    var th = dom.tooltip.offsetHeight || 70;
    var x = ev.clientX - rect.left + 14;
    var y = ev.clientY - rect.top + 14;
    x = Math.max(6, Math.min(x, rect.width - tw - 6));
    y = Math.max(6, Math.min(y, rect.height - th - 6));
    dom.tooltip.style.left = x + 'px';
    dom.tooltip.style.top = y + 'px';
  }

  function hideTooltip() {
    if (dom.tooltip) dom.tooltip.hidden = true;
  }

  function copyLink() {
    var url = location.href;
    function ok() { setStatus('链接已复制：' + url); showToast('链接已复制'); }
    function fail() { setStatus('复制失败，请手动复制地址栏链接'); showToast('复制失败，请手动复制地址栏链接'); }
    function fallback() {
      try {
        var ta = document.createElement('textarea');
        ta.value = url;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.left = '-9999px';
        ta.style.top = '0';
        document.body.appendChild(ta);
        ta.select();
        var okc = false;
        try { okc = document.execCommand('copy'); } catch (e) { okc = false; }
        document.body.removeChild(ta);
        if (okc) ok(); else fail();
      } catch (e) { fail(); }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(ok, fallback);
    } else {
      fallback();
    }
  }

  function download(filename, text, mime) {
    var blob = new Blob([text], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
  }

  function csvCell(v) {
    return '"' + String(v).replace(/"/g, '""') + '"';
  }

  function buildCsv() {
    var cols = ['影片', '类型', '评分', '日期', '星期', '当日票房(万元)', '排片场次', '观影人次', '平均票价(元)', '上座率(%)', '当日份额(%)', '当日名次', '累计票房(万元)'];
    var lines = [cols.map(csvCell).join(',')];
    model.days.forEach(function (d) {
      model.byDay[d.day].forEach(function (row) {
        var cells = [
          row.film.title,
          row.film.genre,
          row.film.rating.toFixed(1),
          d.date,
          d.weekday,
          row.gross_wan.toFixed(1),
          String(row.screenings),
          String(row.audience),
          row.price == null ? '' : row.price.toFixed(1),
          row.occupancy.toFixed(1),
          row.share.toFixed(1),
          row.rank == null ? '' : String(row.rank),
          row.cum_wan.toFixed(1)
        ];
        lines.push(cells.map(csvCell).join(','));
      });
    });
    return '\uFEFF' + lines.join('\r\n') + '\r\n';
  }

  function buildExportSvg() {
    var EW = E.EXPORT_W;
    var EH = E.EXPORT_H;
    var lay = E.layout(model, state, EW, EH, { compact: false, padTop: 112, padBottom: 72 });
    var d = model.dayByNum[state.day];
    var out = [];
    out.push('<?xml version="1.0" encoding="UTF-8"?>');
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + EW + '" height="' + EH + '" viewBox="0 0 ' + EW + ' ' + EH + '" role="img" aria-labelledby="exp-title exp-desc">');
    out.push('<title id="exp-title">' + esc(E.STORY_TITLE + ' · ' + E.VIEW_LABELS[state.view] + ' · ' + d.label) + '</title>');
    out.push('<desc id="exp-desc">' + esc('银幕观察虚构 2026 春节档：8 部影片 × 7 天。' + E.VIEW_SUBTITLES[state.view] + '。' + E.insight(model, state)) + '</desc>');
    out.push('<rect width="' + EW + '" height="' + EH + '" fill="' + C.bg + '"/>');
    out.push('<g font-family="' + FONT_BODY + '" fill="' + C.text + '">');
    out.push('<text x="40" y="44" fill="' + C.gold + '" font-size="13" letter-spacing="2">' + esc(E.STORY_BRAND) + '</text>');
    out.push('<text x="40" y="86" fill="' + C.text + '" font-size="32" font-family="' + FONT_DISPLAY + '" font-weight="700">' + esc(E.STORY_TITLE) + '</text>');
    out.push('<text x="40" y="112" fill="' + C.muted + '" font-size="13">' + esc(E.VIEW_LABELS[state.view] + ' · ' + d.label + '（' + d.short + '）｜' + E.VIEW_SUBTITLES[state.view] + '｜' + E.VIEW_HINTS[state.view]) + '</text>');
    out.push('<text x="1160" y="44" fill="' + C.muted + '" font-size="12" text-anchor="end">8 部影片 × 7 天 · 单位：万元</text>');
    out.push('<line x1="40" y1="128" x2="1160" y2="128" stroke="rgba(232,176,75,0.35)"/>');
    // 选中日色带（在网格与文字之下）
    if (lay.band.opacity > 0.001) {
      out.push('<rect x="' + f(lay.band.x) + '" y="' + f(lay.band.y) + '" width="' + f(lay.band.w) + '" height="' + f(lay.band.h) + '" rx="10" fill="' + C.band + '" stroke="' + C.bandStroke + '" stroke-width="1" opacity="' + f(lay.band.opacity) + '"/>');
    }
    // 静态层（坐标轴、网格、参考线、象限）
    out.push(staticMarkup(state.view, lay.axes, { compact: false, exportMode: true }));
    // 撤档占位
    if (lay.ghost.opacity > 0.001) {
      out.push('<g opacity="' + f(lay.ghost.opacity) + '"><rect x="' + f(lay.ghost.x) + '" y="' + f(lay.ghost.y) + '" width="' + f(lay.ghost.w) + '" height="' + f(lay.ghost.h) + '" rx="4" fill="' + C.ghostFill + '" stroke="' + C.ghostStroke + '" stroke-width="1" stroke-dasharray="5 5"/><text x="' + f(lay.ghost.textX) + '" y="' + f(lay.ghost.textY + 4.2) + '" fill="' + C.ghostText + '" font-size="12.5">' + esc(model.withdrawn ? '《' + model.withdrawn.film.title + '》已撤档' : '') + '</text></g>');
    }
    // 线条（仅走势/名次）
    model.films.forEach(function (film) {
      if (lay.lineOpacity[film.id] <= 0.001) return;
      var keys = E.lineKeys(model, film.id);
      var pts = keys.map(function (k) { var m = lay.marks[k]; return { x: m.x + m.w / 2, y: m.y + m.h / 2 }; });
      out.push('<path d="' + (pts.length ? 'M' + pts.map(function (p) { return f(p.x) + ' ' + f(p.y); }).join(' L ') : '') + '" fill="none" stroke="' + film.color + '" stroke-width="' + f(lay.lineWidth[film.id]) + '" stroke-linecap="round" stroke-linejoin="round" opacity="' + f(lay.lineOpacity[film.id]) + '" data-testid="film-line" data-film="' + film.id + '" data-points="' + keys.length + '"/>');
    });
    // 标记
    Object.keys(lay.marks).forEach(function (key) {
      var m = lay.marks[key];
      if (m.opacity <= 0.001) return;
      var filmId = key.split('-d')[0];
      var film = model.filmById[filmId];
      var sel = state.film === filmId;
      out.push('<path d="' + E.markPath(m.x, m.y, m.w, m.h, m.r) + '" fill="' + film.color + '" opacity="' + f(m.opacity) + '"' +
        (sel ? ' stroke="#ffffff" stroke-width="1.8"' : '') +
        ' data-testid="mark" data-film="' + filmId + '" data-day="' + key.split('-d')[1] + '" data-x="' + f(m.x) + '" data-y="' + f(m.y) + '" data-w="' + f(m.w) + '" data-h="' + f(m.h) + '" data-r="' + f(m.r) + '"/>');
    });
    // 日榜行标签
    if (state.view === 'race') {
      model.films.forEach(function (film) {
        var rl = lay.raceLabels[film.id];
        var row = model.rowByKey[film.id + '-d' + state.day];
        if (!rl || rl.opacity <= 0.001 || !row || row.gross_wan <= 0) return;
        var vAnchor = rl.valueAnchor || 'start';
        out.push('<g opacity="' + f(rl.opacity) + '"><text x="' + f(rl.rankX) + '" y="' + f(rl.y + 5) + '" fill="' + C.gold + '" font-size="14" font-weight="700" font-family="' + FONT_NUM + '">' + row.rank + '</text>' +
          '<text x="' + f(rl.titleX) + '" y="' + f(rl.y + 5.5) + '" fill="' + C.text + '" font-size="14.5">' + esc(film.title) + '</text>' +
          '<text x="' + f(rl.valueX) + '" y="' + f(rl.y + 4.8) + '" text-anchor="' + vAnchor + '" fill="' + (rl.valueInside ? '#14110a' : C.text) + '" font-size="14" font-family="' + FONT_NUM + '">' + esc(E.fmtWan(row.gross_wan) + ' 万') + '</text></g>');
      });
    }
    // 份额段标签
    if (state.view === 'share') {
      lay.segLabels.forEach(function (s) {
        out.push('<text x="' + f(s.x) + '" y="' + f(s.y) + '" text-anchor="middle" fill="#0b0d12" font-size="12" font-weight="700">' + esc(s.text) + '</text>');
      });
    }
    // 图例
    out.push('<g font-size="12">');
    model.legendOrder.forEach(function (fid, i) {
      var film = model.filmById[fid];
      var x = 40 + i * 140;
      out.push('<circle cx="' + x + '" cy="792" r="5.5" fill="' + film.color + '"/><text x="' + (x + 12) + '" y="796" fill="' + C.text + '">' + esc(film.title) + '</text>');
    });
    out.push('</g>');
    out.push('<text x="40" y="826" fill="' + C.muted + '" font-size="10.5">数据：银幕观察虚构春节档样本 · 8 部影片 × 7 天 · 单位：万元 · 全部内容为虚构合成，仅用于出题与评测</text>');
    out.push('<text x="1160" y="826" fill="' + C.muted + '" font-size="10.5" text-anchor="end">MIT · 银幕观察 SCREEN OBSERVER</text>');
    out.push('</g>');
    out.push('</svg>');
    return out.join('\n');
  }

  function exportSvg() {
    var name = 'silver-screen-2026-' + state.view + '-d' + state.day + '.svg';
    download(name, buildExportSvg(), 'image/svg+xml;charset=utf-8');
    setStatus('已导出当前视图：' + name);
    showToast('已导出 ' + name);
  }

  function exportCsv() {
    var name = 'silver-screen-2026-box-office.csv';
    download(name, buildCsv(), 'text/csv;charset=utf-8');
    setStatus('已导出数据表：' + name);
    showToast('已导出 ' + name);
  }

  function bindEvents() {
    // 视图 tablist
    Object.keys(tabEls).forEach(function (v) {
      tabEls[v].addEventListener('click', function () { setView(v); });
    });
    var tabsEl = $('[data-testid="view-tabs"]');
    tabsEl.addEventListener('keydown', function (ev) {
      var t = ev.target.closest ? ev.target.closest('[role="tab"]') : null;
      if (!t) return;
      var idx = E.VIEWS.indexOf(t.dataset.view);
      var next = null;
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') next = (idx + 1) % E.VIEWS.length;
      else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') next = (idx - 1 + E.VIEWS.length) % E.VIEWS.length;
      else if (ev.key === 'Home') next = 0;
      else if (ev.key === 'End') next = E.VIEWS.length - 1;
      if (next == null) return;
      ev.preventDefault();
      var v = E.VIEWS[next];
      setView(v);
      if (tabEls[v]) tabEls[v].focus();
    });

    // 日期 radiogroup
    model.days.forEach(function (d) {
      dayEls[d.day].addEventListener('click', function () { setDay(d.day); });
    });
    var dayGroup = $('[data-testid="day-group"]');
    dayGroup.addEventListener('keydown', function (ev) {
      var t = ev.target.closest ? ev.target.closest('[role="radio"]') : null;
      if (!t) return;
      var curDay = Number(t.dataset.day);
      var n = model.days.length;
      var next = null;
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') next = (curDay % n) + 1;
      else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') next = ((curDay - 2 + n) % n) + 1;
      else if (ev.key === 'Home') next = 1;
      else if (ev.key === 'End') next = n;
      if (next == null) return;
      ev.preventDefault();
      setDay(next);
      if (dayEls[next]) dayEls[next].focus();
    });

    // 播放与速度
    dom.play.addEventListener('click', togglePlay);
    dom.speed.addEventListener('change', function () {
      speed = Number(dom.speed.value) || 1;
      if (playing) scheduleTick();
    });

    // 数据表
    dom.tableToggle.addEventListener('click', function () {
      var open = dom.tableWrap.hidden;
      dom.tableWrap.hidden = !open;
      dom.tableToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      dom.tableToggle.textContent = open ? '收起数据表' : '展开数据表';
    });

    // 导出与复制
    $('[data-testid="export-svg"]').addEventListener('click', exportSvg);
    $('[data-testid="export-csv"]').addEventListener('click', exportCsv);
    $('[data-testid="copy-link"]').addEventListener('click', copyLink);

    // 全局键盘
    document.addEventListener('keydown', onGlobalKey);

    // hash 深链
    window.addEventListener('hashchange', function () {
      var parsed = E.parseHash(location.hash, model);
      if (parsed.view !== state.view || parsed.day !== state.day || parsed.film !== state.film) {
        setState(parsed, { fromHash: true });
      } else {
        updateHash();
      }
    });

    // 视口变化：重新测量并瞬时重排（不触发过渡）
    var resizeRaf = null;
    function onResize() {
      if (resizeRaf) cancelAnimationFrame(resizeRaf);
      resizeRaf = requestAnimationFrame(function () {
        resizeRaf = null;
        var w = Math.round(dom.wrap.clientWidth || 960);
        if (w < 280) w = 280;
        var c = w < E.COMPACT_BREAKPOINT;
        if (w === W && c === compact) return;
        measureAndRebuild();
      });
    }
    if (window.ResizeObserver) {
      var ro = new ResizeObserver(onResize);
      ro.observe(dom.wrap);
    }
    window.addEventListener('resize', onResize);

    // 减少动态偏好变化
    if (window.matchMedia) {
      var mq = window.matchMedia('(prefers-reduced-motion: reduce)');
      var onChange = function (ev) { reduced = ev.matches; };
      if (mq.addEventListener) mq.addEventListener('change', onChange);
      else if (mq.addListener) mq.addListener(onChange);
    }
  }

  function onGlobalKey(ev) {
    if (ev.defaultPrevented || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    var t = ev.target;
    if (ev.key === 'Escape') {
      hideTooltip();
      if (state.film) setState({ film: '' }, { duration: reduced ? 0 : 240 });
      return;
    }
    if (t && t.closest && t.closest('button, a, input, select, textarea, [role="tab"], [role="radio"], [contenteditable="true"]')) return;
    var k = ev.key;
    if (k === ' ' || k === 'Spacebar') {
      ev.preventDefault();
      togglePlay();
      return;
    }
    if (k === 'ArrowLeft') { ev.preventDefault(); setDay(state.day - 1); return; }
    if (k === 'ArrowRight') { ev.preventDefault(); setDay(state.day + 1); return; }
    if (k === 'p' || k === 'P') { ev.preventDefault(); togglePlay(); return; }
    if (k >= '1' && k <= '5') {
      ev.preventDefault();
      setView(E.VIEWS[Number(k) - 1]);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
