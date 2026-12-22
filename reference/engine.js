/* 银幕观察 · 2026 春节档七日 — 口径与布局引擎（纯函数，无 DOM / 无外部依赖）
 *
 * 口径（与 brief.md §4 一致）：
 *   平均票价 = round(当日票房(万元) × 10000 ÷ 观影人次, 1)   —— 撤档/零票房留空
 *   上座率   = round(观影人次 ÷ (排片场次 × 100 座) × 100, 1) = round(人次 ÷ 场次, 1)
 *   当日名次 = 当日票房 > 0 的影片降序；同票房并列同名次、后续跳号；撤档不参与
 *   当日份额 = 最大余数法保留 1 位小数，合计恒为 100.0
 *   累计票房 = 该影片截至当日的票房之和（撤档后保持不变）
 *   加权均价 = 档期总票房 × 10000 ÷ 总人次；加权上座率 = 总人次 ÷ (总场次 × 100) × 100
 *
 * 布局：layout(model, state, W, H, opts) 返回 56 个「影片×日」标记的目标几何与
 * 各视图的装饰（选中日色带、日榜行标签、撤档占位、份额段标签），供 live 渲染与 SVG 导出共用。
 */
(function (global) {
  'use strict';

  var VIEWS = ['race', 'trend', 'share', 'value', 'bump'];
  var VIEW_LABELS = { race: '日榜', trend: '走势', share: '份额', value: '价座', bump: '名次' };
  var VIEW_SUBTITLES = {
    race: '当日票房排名',
    trend: '七日票房曲线',
    share: '当日票房份额',
    value: '均价 × 上座率',
    bump: '每日名次变化'
  };
  var VIEW_HINTS = {
    race: '同一比例尺 0–9,000 万元；切换日期看条形长度与名次重排',
    trend: '同一比例尺 0–9,000 万元；竖带标出当前日期',
    share: '100% 堆叠，段序按档期累计票房降序；最大余数法保留 1 位小数',
    value: '气泡面积 ∝ 当日票房；虚线为档期加权均价与加权上座率',
    bump: '纵轴为当日名次（1 在顶部）；并列同名次落在同一高度'
  };
  var FILM_COLORS = {
    f1: '#E8B04B', f2: '#5EC8B0', f3: '#F28C8C', f4: '#7FA8F0',
    f5: '#A98BE8', f6: '#9BD36A', f7: '#F0A35E', f8: '#E58BC4'
  };
  var DURATION = 600;
  var COMPACT_BREAKPOINT = 700;
  var EXPORT_W = 1200;
  var EXPORT_H = 840;
  var Y_MAX = 9000;
  var PRICE_MIN = 36;
  var PRICE_MAX = 56;
  var OCC_MIN = 14;
  var OCC_MAX = 48;
  var STORY_TITLE = '七日银幕 · 2026 春节档票房解剖';
  var STORY_BRAND = '银幕观察 SCREEN OBSERVER';

  function round1(x) {
    return Math.round((x + Number.EPSILON) * 10) / 10;
  }
  function fmtWan(x) {
    return Number(x).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  }
  function fmtInt(n) {
    return Number(n).toLocaleString('en-US');
  }
  function fmtPct(x) {
    return Number(x).toFixed(1) + '%';
  }
  function fmtPrice(x) {
    return x == null ? '—' : Number(x).toFixed(1);
  }
  function fmtOcc(x) {
    return Number(x).toFixed(1);
  }

  function buildModel(data) {
    var films = (data.films || []).map(function (f) {
      return Object.assign({}, f, { color: FILM_COLORS[f.id] || '#cccccc' });
    });
    var days = ((data.days || (data.meta && data.meta.days) || [])).slice().sort(function (a, b) { return a.day - b.day; });
    var filmById = {};
    var filmOrder = [];
    films.forEach(function (f) { filmById[f.id] = f; filmOrder.push(f.id); });
    var dayByNum = {};
    days.forEach(function (d) { dayByNum[d.day] = d; });

    var rawByDay = {};
    days.forEach(function (d) { rawByDay[d.day] = []; });
    (data.rows || []).forEach(function (r) {
      if (rawByDay[r.day]) rawByDay[r.day].push(r);
    });

    var cum = {};
    films.forEach(function (f) { cum[f.id] = 0; });
    var rows = [];
    var byDay = {};
    var rowByKey = {};

    days.forEach(function (d) {
      var list = rawByDay[d.day].map(function (r) {
        return {
          film_id: r.film_id,
          day: r.day,
          gross_wan: r.gross_wan,
          screenings: r.screenings,
          audience: r.audience,
          film: filmById[r.film_id],
          dayInfo: d,
          key: r.film_id + '-d' + r.day
        };
      });
      var total = round1(list.reduce(function (s, r) { return s + r.gross_wan; }, 0));

      // 名次：竞争排名（同票房并列同名次、后续跳号）
      var active = list.filter(function (r) { return r.gross_wan > 0; })
        .sort(function (a, b) { return b.gross_wan - a.gross_wan || a.film_id.localeCompare(b.film_id); });
      var prevGross = null;
      var prevRank = 0;
      active.forEach(function (r, i) {
        if (prevGross !== null && r.gross_wan === prevGross) {
          r.rank = prevRank;
        } else {
          r.rank = i + 1;
          prevGross = r.gross_wan;
          prevRank = i + 1;
        }
      });
      list.forEach(function (r) { if (r.rank === undefined) r.rank = null; });

      // 份额：最大余数法（整数运算，合计恒为 100.0）
      var totalTenths = Math.round(total * 10);
      var units = {};
      var frac = {};
      list.forEach(function (r) {
        var g = Math.round(r.gross_wan * 10);
        if (totalTenths > 0 && g > 0) {
          units[r.film_id] = Math.floor(g * 1000 / totalTenths);
          frac[r.film_id] = (g * 1000) % totalTenths;
        } else {
          units[r.film_id] = 0;
          frac[r.film_id] = -1;
        }
      });
      var used = list.reduce(function (s, r) { return s + units[r.film_id]; }, 0);
      var remain = 1000 - used;
      var order = list.filter(function (r) { return r.gross_wan > 0; }).sort(function (a, b) {
        return (frac[b.film_id] - frac[a.film_id]) ||
          (b.gross_wan - a.gross_wan) ||
          a.film_id.localeCompare(b.film_id);
      });
      for (var i = 0; i < remain; i += 1) {
        if (order[i]) units[order[i].film_id] += 1;
      }

      list.forEach(function (r) {
        var fid = r.film_id;
        r.price = r.gross_wan > 0 ? round1(r.gross_wan * 10000 / r.audience) : null;
        r.occupancy = r.gross_wan > 0 ? round1(r.audience / r.screenings) : 0;
        r.share = units[fid] / 10;
        cum[fid] = round1(cum[fid] + r.gross_wan);
        r.cum_wan = cum[fid];
        rowByKey[r.key] = r;
        rows.push(r);
      });
      // 行序：已开画按名次（并列按 film_id），撤档置后
      byDay[d.day] = list.slice().sort(function (a, b) {
        if (a.rank == null && b.rank == null) return a.film_id.localeCompare(b.film_id);
        if (a.rank == null) return 1;
        if (b.rank == null) return -1;
        return a.rank - b.rank || a.film_id.localeCompare(b.film_id);
      });
    });

    // 档期累计排序（图例与份额堆叠顺序）
    var cumOrder = films.map(function (f) { return { id: f.id, cum: cum[f.id] }; })
      .sort(function (a, b) { return b.cum - a.cum || a.id.localeCompare(b.id); });
    var legendOrder = cumOrder.map(function (x) { return x.id; });
    var cumRank = {};
    legendOrder.forEach(function (id, i) { cumRank[id] = i + 1; });

    var totalGross = round1(rows.reduce(function (s, r) { return s + r.gross_wan; }, 0));
    var totalAudience = rows.reduce(function (s, r) { return s + r.audience; }, 0);
    var totalScreenings = rows.reduce(function (s, r) { return s + r.screenings; }, 0);
    var avgPrice = round1(totalGross * 10000 / totalAudience);
    var avgOcc = round1(totalAudience / totalScreenings);

    var peak = rows.slice().sort(function (a, b) {
      return b.gross_wan - a.gross_wan || a.day - b.day || a.film_id.localeCompare(b.film_id);
    })[0];
    var championId = legendOrder[0];
    var withdrawnFilm = films.filter(function (f) { return /撤档/.test(f.note || ''); })[0] || null;
    var withdrawn = null;
    if (withdrawnFilm) {
      var wrows = rows.filter(function (r) { return r.film_id === withdrawnFilm.id; });
      var lastActive = wrows.filter(function (r) { return r.gross_wan > 0; }).sort(function (a, b) { return b.day - a.day; })[0];
      withdrawn = {
        film: withdrawnFilm,
        afterDay: lastActive ? lastActive.day : 0,
        cum: cum[withdrawnFilm.id],
        note: withdrawnFilm.note || '撤档'
      };
    }

    var dayTotals = {};
    days.forEach(function (d) {
      var list = rows.filter(function (r) { return r.day === d.day; });
      dayTotals[d.day] = {
        gross: round1(list.reduce(function (s, r) { return s + r.gross_wan; }, 0)),
        audience: list.reduce(function (s, r) { return s + r.audience; }, 0),
        screenings: list.reduce(function (s, r) { return s + r.screenings; }, 0),
        active: list.filter(function (r) { return r.gross_wan > 0; }).length
      };
    });

    return {
      meta: data.meta || {},
      films: films,
      filmById: filmById,
      filmOrder: filmOrder,
      days: days,
      dayByNum: dayByNum,
      rows: rows,
      byDay: byDay,
      rowByKey: rowByKey,
      legendOrder: legendOrder,
      cumRank: cumRank,
      totals: {
        gross: totalGross,
        audience: totalAudience,
        screenings: totalScreenings,
        price: avgPrice,
        occupancy: avgOcc,
        byDay: dayTotals
      },
      peak: peak,
      champion: filmById[championId],
      withdrawn: withdrawn,
      activeByDay: (function () {
        var out = {};
        days.forEach(function (d) {
          out[d.day] = rows.filter(function (r) { return r.day === d.day && r.gross_wan > 0; })
            .sort(function (a, b) { return b.gross_wan - a.gross_wan || a.film_id.localeCompare(b.film_id); });
        });
        return out;
      })()
    };
  }

  /* 单部影片档案（选中时侧栏展示；未选中时展示档期冠军） */
  function filmSummary(model, filmId) {
    var film = model.filmById[filmId];
    if (!film) return null;
    var list = model.rows.filter(function (r) { return r.film_id === filmId; });
    var active = list.filter(function (r) { return r.gross_wan > 0; });
    var best = active.slice().sort(function (a, b) { return b.gross_wan - a.gross_wan || a.day - b.day; })[0];
    var prices = active.map(function (r) { return r.price; });
    var occs = active.map(function (r) { return r.occupancy; });
    return {
      film: film,
      cum: list[list.length - 1].cum_wan,
      cumRank: model.cumRank[filmId],
      bestDay: best ? best.dayInfo : null,
      bestGross: best ? best.gross_wan : 0,
      activeDays: active.length,
      priceMin: Math.min.apply(null, prices),
      priceMax: Math.max.apply(null, prices),
      occMin: Math.min.apply(null, occs),
      occMax: Math.max.apply(null, occs),
      withdrawn: !!(model.withdrawn && model.withdrawn.film.id === filmId)
    };
  }

  /* 视图切换时的「看点」文案：全部数字来自 model（可被 oracle 复算）。 */
  function insight(model, state) {
    var day = state.day;
    var d = model.dayByNum[day];
    var active = model.activeByDay[day];
    var total = model.totals.byDay[day].gross;
    var rows = model.byDay[day];
    var f5 = model.withdrawn ? model.rowByKey[model.withdrawn.film.id + '-d' + day] : null;
    var top = active[0];
    var second = active[1];

    // 并列组（同日同票房 ≥ 2 部）
    var groups = [];
    var seen = {};
    active.forEach(function (r) {
      if (seen[r.gross_wan]) return;
      var same = active.filter(function (x) { return x.gross_wan === r.gross_wan; });
      if (same.length > 1) {
        seen[r.gross_wan] = true;
        groups.push({ gross: r.gross_wan, rank: r.rank, films: same });
      }
    });
    function tieNote() {
      if (!groups.length) return '';
      return groups.map(function (g) {
        var names = g.films.map(function (x) { return '《' + x.film.title + '》'; });
        return names.join('与') + '并列第 ' + g.rank + '（各 ' + fmtWan(g.gross) + ' 万元）';
      }).join('；') + '。';
    }
    function statusNote() {
      if (model.withdrawn && day > model.withdrawn.afterDay) {
        return '《' + model.withdrawn.film.title + '》已撤档，当日 ' + active.length + ' 部影片参与排名。';
      }
      return '当日 ' + active.length + ' 部影片全部开画。';
    }

    if (state.view === 'race') {
      return d.label + '《' + top.film.title + '》以 ' + fmtWan(top.gross_wan) + ' 万元领跑，占当日 ' +
        fmtPct(top.share) + '；《' + second.film.title + '》' + fmtWan(second.gross_wan) + ' 万元次之。' +
        tieNote() + statusNote();
    }
    if (state.view === 'trend') {
      var champion = model.filmById[model.legendOrder[0]];
      var first = model.totals.byDay[1];
      var last = model.totals.byDay[model.days.length];
      var move = last.gross < first.gross ? '回落至' : '升至';
      var lastDayNum = model.days[model.days.length - 1].day;
      var championCum = model.rowByKey[champion.id + '-d' + lastDayNum].cum_wan;
      var base = '《' + champion.title + '》七日累计 ' + fmtWan(championCum) +
        ' 万元居首；' + model.dayByNum[model.peak.day].label + ' ' + fmtWan(model.peak.gross_wan) + ' 万元为档期单日最高。' +
        '大盘从' + model.dayByNum[1].label + '的 ' + fmtWan(first.gross) + ' 万元' + move + model.dayByNum[model.days.length].label + '的 ' + fmtWan(last.gross) + ' 万元。';
      var prev = day > 1 ? model.totals.byDay[day - 1] : null;
      var cur = '当前' + d.label + '大盘 ' + fmtWan(total) + ' 万元';
      if (prev) {
        var delta = round1(total - prev.gross);
        cur += '，较' + model.dayByNum[day - 1].label + (delta >= 0 ? '增加 ' : '减少 ') + fmtWan(Math.abs(delta)) + ' 万元。';
      } else {
        cur += '（档期首日）。';
      }
      return base + cur;
    }
    if (state.view === 'share') {
      var baseShare = d.label + '《' + top.film.title + '》份额 ' + fmtPct(top.share) + '，占当日票房 ' + fmtWan(top.gross_wan) + ' 万元；《' + second.film.title + '》' + fmtPct(second.share) + '。';
      var tail;
      if (model.withdrawn && day > model.withdrawn.afterDay) {
        tail = '《' + model.withdrawn.film.title + '》撤档后份额为 0。';
      } else if (f5) {
        tail = '《' + f5.film.title + '》份额 ' + fmtPct(f5.share) + '。';
      } else {
        tail = '';
      }
      return baseShare + tieNote() + tail + '当日份额合计 100.0%。';
    }
    if (state.view === 'value') {
      var hiPrice = active.slice().sort(function (a, b) {
        return b.price - a.price || b.gross_wan - a.gross_wan || a.film_id.localeCompare(b.film_id);
      })[0];
      var hiOcc = active.slice().sort(function (a, b) {
        return b.occupancy - a.occupancy || b.gross_wan - a.gross_wan || a.film_id.localeCompare(b.film_id);
      })[0];
      return d.label + '：均价最高《' + hiPrice.film.title + '》' + fmtPrice(hiPrice.price) + ' 元（上座率 ' + fmtOcc(hiPrice.occupancy) +
        '%）；上座率最高《' + hiOcc.film.title + '》' + fmtOcc(hiOcc.occupancy) + '%（均价 ' + fmtPrice(hiOcc.price) +
        ' 元）。档期加权均价 ' + fmtPrice(model.totals.price) + ' 元、加权上座率 ' + fmtOcc(model.totals.occupancy) + '%。';
    }
    if (state.view === 'bump') {
      var top3 = active.slice(0, 3).map(function (r) { return r.film.title; }).join('、');
      var mid;
      if (model.withdrawn && day > model.withdrawn.afterDay) {
        mid = '《' + model.withdrawn.film.title + '》' + model.dayByNum[model.withdrawn.afterDay].label + '后撤档，不参与当日排名；';
      } else if (f5) {
        mid = '《' + f5.film.title + '》当日第 ' + f5.rank + '；';
      } else {
        mid = '';
      }
      var leader = null;
      for (var i = 0; i < model.legendOrder.length; i += 1) {
        var fid = model.legendOrder[i];
        var allFirst = model.days.every(function (dd) {
          var r = model.rowByKey[fid + '-d' + dd.day];
          return r && r.rank === 1;
        });
        if (allFirst) { leader = model.filmById[fid]; break; }
      }
      var lead = leader ? '《' + leader.title + '》七日稳居第 1。' : '';
      return d.label + '前三：' + top3 + '；' + mid + tieNote() + lead;
    }
    return '';
  }

  function buildHash(state) {
    return '#view=' + state.view + '&day=' + state.day + (state.film ? '&film=' + state.film : '');
  }

  function parseHash(hash, model) {
    var out = { view: 'race', day: 1, film: '' };
    var h = String(hash || '').replace(/^#/, '');
    if (!h) return out;
    var params = {};
    h.split('&').forEach(function (p) {
      var i = p.indexOf('=');
      if (i > 0) {
        try {
          params[decodeURIComponent(p.slice(0, i))] = decodeURIComponent(p.slice(i + 1));
        } catch (e) { /* 忽略非法编码 */ }
      }
    });
    if (VIEWS.indexOf(params.view) >= 0) out.view = params.view;
    var d = Number(params.day);
    if (Number.isInteger(d) && d >= 1 && d <= 7) out.day = d;
    if (params.film && model && model.filmById[params.film]) out.film = params.film;
    return out;
  }

  /* 圆角矩形 / 圆 的统一路径：四个三次贝塞尔角；圆 = w=h=2r 的特例。 */
  function markPath(x, y, w, h, r) {
    if (!(w > 0) || !(h > 0)) return 'M0 0';
    var rr = Math.max(0, Math.min(r || 0, w / 2, h / 2));
    if (rr <= 0.01) {
      return 'M' + f(x) + ' ' + f(y) + 'H' + f(x + w) + 'V' + f(y + h) + 'H' + f(x) + 'Z';
    }
    var k = 0.5522847498307936 * rr;
    return 'M' + f(x + rr) + ' ' + f(y) +
      'H' + f(x + w - rr) +
      'C' + f(x + w - rr + k) + ' ' + f(y) + ' ' + f(x + w) + ' ' + f(y + rr - k) + ' ' + f(x + w) + ' ' + f(y + rr) +
      'V' + f(y + h - rr) +
      'C' + f(x + w) + ' ' + f(y + h - rr + k) + ' ' + f(x + w - rr + k) + ' ' + f(y + h) + ' ' + f(x + w - rr) + ' ' + f(y + h) +
      'H' + f(x + rr) +
      'C' + f(x + rr - k) + ' ' + f(y + h) + ' ' + f(x) + ' ' + f(y + h - rr + k) + ' ' + f(x) + ' ' + f(y + h - rr) +
      'V' + f(y + rr) +
      'C' + f(x) + ' ' + f(y + rr - k) + ' ' + f(x + rr - k) + ' ' + f(y) + ' ' + f(x + rr) + ' ' + f(y) + 'Z';
  }
  function f(n) {
    return (Math.round(n * 100) / 100).toString();
  }

  function defaultGeom() {
    var marks = {};
    return {
      marks: marks,
      band: { x: 0, y: 0, w: 0, h: 0, opacity: 0 },
      ghost: { x: 0, y: 0, w: 0, h: 0, opacity: 0, textX: 0, textY: 0 },
      raceLabels: {},
      lineOpacity: {},
      lineWidth: {},
      viewOpacity: {}
    };
  }

  /* 目标布局。opts: {compact, padTop, padBottom}
   * 返回的 marks 覆盖全部 56 个 key；band/ghost/raceLabels 始终完整；segLabels 仅 share 视图。 */
  function layout(model, state, W, H, opts) {
    opts = opts || {};
    var compact = !!opts.compact;
    var padTop = opts.padTop || 0;
    var padBottom = opts.padBottom || 0;
    var view = state.view;
    var day = state.day;
    var g = defaultGeom();
    var marks = g.marks;
    var keys = [];
    model.films.forEach(function (film) {
      model.days.forEach(function (d) { keys.push(film.id + '-d' + d.day); });
    });
    keys.forEach(function (k) {
      marks[k] = { x: 0, y: 0, w: 0, h: 0, r: 0, opacity: 0 };
    });

    // ---------- 日榜（始终计算：切换视图时行标签可原地淡出） ----------
    var rTop = padTop + (compact ? 44 : 64);
    var rBottom = H - padBottom - (compact ? 30 : 40);
    var rX0 = compact ? 84 : 120;
    var rX1 = W - (compact ? 54 : 84);
    var rRankX = compact ? 8 : 22;
    var rTitleX = compact ? 20 : 44;
    var rRowH = (rBottom - rTop) / 8;
    var rBarH = compact ? 20 : 28;
    var rActive = model.activeByDay[day];
    var raceOn = view === 'race';
    var rByFilm = {};
    rActive.forEach(function (row, idx) {
      var y = rTop + idx * rRowH + (rRowH - rBarH) / 2;
      var w = Math.max(2, row.gross_wan / Y_MAX * (rX1 - rX0));
      var vText = fmtWan(row.gross_wan) + ' 万';
      var estW = vText.length * (compact ? 6.4 : 7.4);
      var barEnd = rX0 + w;
      var outside = barEnd + (compact ? 5 : 10) + estW <= rX1 + 2;
      rByFilm[row.film_id] = {
        y: y, w: w, row: row, idx: idx,
        valueX: outside ? barEnd + (compact ? 5 : 10) : barEnd - (compact ? 6 : 8),
        valueAnchor: outside ? 'start' : 'end',
        valueInside: !outside
      };
      var key = row.film_id + '-d' + day;
      marks[key] = { x: rX0, y: y, w: w, h: rBarH, r: compact ? 3 : 4, opacity: raceOn ? 1 : 0 };
    });
    // 撤档占位（第 8 行）
    var gY = rTop + 7 * rRowH + (rRowH - rBarH) / 2;
    var ghostOn = raceOn && !!model.withdrawn && day > model.withdrawn.afterDay;
    g.ghost = {
      x: rX0, y: gY, w: compact ? 108 : 132, h: rBarH,
      opacity: ghostOn ? 1 : 0,
      textX: rX0 + (compact ? 9 : 13),
      textY: gY + rBarH / 2
    };
    // 日榜隐藏标记：已开画影片收拢到当日条形；撤档影片收拢到占位条
    model.films.forEach(function (film) {
      var fid = film.id;
      var info = rByFilm[fid];
      var park = info
        ? { x: rX0, y: info.y, w: info.w, h: rBarH, r: compact ? 3 : 4 }
        : { x: rX0, y: gY, w: compact ? 108 : 132, h: rBarH, r: compact ? 3 : 4 };
      model.days.forEach(function (d) {
        var key = fid + '-d' + d.day;
        if (d.day === day && info) return; // 当日可见条已写入
        marks[key] = { x: park.x, y: park.y, w: park.w, h: park.h, r: park.r, opacity: 0 };
      });
      g.raceLabels[fid] = {
        y: info ? info.y + rBarH / 2 : gY + rBarH / 2,
        valueX: info ? info.valueX : rX0 + (compact ? 9 : 13),
        valueAnchor: info ? info.valueAnchor : 'start',
        valueInside: info ? info.valueInside : false,
        rankX: rRankX,
        titleX: rTitleX,
        row: info ? info.idx + 1 : 8,
        opacity: raceOn && (info || ghostOn) ? 1 : 0
      };
    });
    g.axes = {
      view: 'race',
      plot: { x0: rX0, y0: rTop, x1: rX1, y1: rBottom },
      xTicks: [0, 3000, 6000, 9000].map(function (v) { return { v: v, x: rX0 + v / Y_MAX * (rX1 - rX0), label: fmtInt(v) }; })
    };

    // ---------- 走势 / 份额 / 价座 / 名次 ----------
    var cX0 = compact ? 44 : 62;
    var cX1 = W - (compact ? 16 : 28);
    var cTop = padTop + (compact ? 44 : 64);
    var cBottom = H - padBottom - (compact ? 34 : 44);
    var dayX = function (d) { return cX0 + (d - 1) / (model.days.length - 1) * (cX1 - cX0); };

    if (view === 'trend') {
      var tY0 = cTop;
      var tY1 = cBottom;
      var yG = function (v) { return tY1 - (v / Y_MAX) * (tY1 - tY0); };
      var rSel = compact ? 5.5 : 7;
      var rNorm = compact ? 3.5 : 4.5;
      model.rows.forEach(function (row) {
        var key = row.key;
        if (row.gross_wan <= 0) return;
        var r = row.day === day ? rSel : rNorm;
        var cx = dayX(row.day);
        var cy = yG(row.gross_wan);
        marks[key] = { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, r: r, opacity: 1 };
      });
      // 撤档零值标记收拢到该片最后一个有数据日
      var wd = model.withdrawn;
      if (wd) {
        var lastKey = wd.film.id + '-d' + wd.afterDay;
        var anchor = marks[lastKey] || { x: 0, y: 0, w: 0, h: 0, r: rNorm };
        model.days.forEach(function (d) {
          if (d.day <= wd.afterDay) return;
          marks[wd.film.id + '-d' + d.day] = { x: anchor.x, y: anchor.y, w: 2 * rNorm, h: 2 * rNorm, r: rNorm, opacity: 0 };
        });
      }
      var bw = compact ? 20 : 30;
      g.band = { x: dayX(day) - bw / 2, y: tY0, w: bw, h: tY1 - tY0, opacity: 1 };
      g.axes = {
        view: 'trend',
        plot: { x0: cX0, y0: tY0, x1: cX1, y1: tY1 },
        yTicks: [0, 3000, 6000, 9000].map(function (v) { return { v: v, y: yG(v), label: fmtInt(v) }; }),
        xTicks: model.days.map(function (d) { return { day: d.day, x: dayX(d.day), label: d.label }; })
      };
    } else if (view === 'share') {
      var sX0 = compact ? 46 : 62;
      var sX1 = W - (compact ? 14 : 24);
      var sTop = padTop + (compact ? 44 : 62);
      var sBottom = H - padBottom - (compact ? 34 : 44);
      var rowH = (sBottom - sTop) / model.days.length;
      var gap = compact ? 5 : 8;
      var barH = rowH - gap;
      var xS = function (p) { return sX0 + (p / 100) * (sX1 - sX0); };
      var order = model.legendOrder;
      var selRow = model.rowByKey[order[0] + '-d' + day];
      var segLabels = [];
      model.days.forEach(function (d) {
        var cumShare = 0;
        var rowY = sTop + (d.day - 1) * rowH + gap / 2;
        order.forEach(function (fid) {
          var row = model.rowByKey[fid + '-d' + d.day];
          var w = (row.share / 100) * (sX1 - sX0);
          var x = xS(cumShare);
          marks[fid + '-d' + d.day] = {
            x: x, y: rowY, w: w, h: barH, r: Math.min(2, w / 2),
            opacity: row.gross_wan > 0 ? 1 : 0
          };
          if (d.day === day && row.gross_wan > 0) {
            var thresh = compact ? 28 : 34;
            if (w >= thresh) {
              segLabels.push({
                film: fid, x: x + w / 2, y: rowY + barH / 2 + 4,
                text: fmtPct(row.share), key: fid + '-d' + d.day
              });
            }
          }
          cumShare += row.share;
        });
      });
      g.segLabels = segLabels;
      g.band = {
        x: compact ? 4 : 12, y: sTop + (day - 1) * rowH,
        w: W - (compact ? 8 : 24), h: rowH, opacity: 1
      };
      g.axes = {
        view: 'share',
        plot: { x0: sX0, y0: sTop, x1: sX1, y1: sBottom },
        xTicks: [0, 25, 50, 75, 100].map(function (v) { return { v: v, x: xS(v), label: v + '%' }; }),
        rows: model.days.map(function (d) {
          return { day: d.day, y: sTop + (d.day - 1) * rowH + rowH / 2, label: d.label };
        })
      };
    } else if (view === 'value') {
      var vX0 = compact ? 46 : 64;
      var vX1 = W - (compact ? 16 : 30);
      var vTop = padTop + (compact ? 44 : 64);
      var vBottom = H - padBottom - (compact ? 38 : 48);
      var xP = function (p) { return vX0 + ((p - PRICE_MIN) / (PRICE_MAX - PRICE_MIN)) * (vX1 - vX0); };
      var yO = function (o) { return vBottom - ((o - OCC_MIN) / (OCC_MAX - OCC_MIN)) * (vBottom - vTop); };
      var rMax = compact ? 10.5 : 15.5;
      var rMin = compact ? 2.2 : 2.8;
      var rB = function (gross) { return rMin + (rMax - rMin) * Math.sqrt(gross / Y_MAX); };
      var selFilm = state.film;
      model.rows.forEach(function (row) {
        if (row.gross_wan <= 0) return;
        var r = rB(row.gross_wan);
        var cx = xP(row.price);
        var cy = yO(row.occupancy);
        var op = (row.day === day || row.film_id === selFilm) ? 1 : 0.24;
        marks[row.key] = { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, r: r, opacity: op };
      });
      var wd2 = model.withdrawn;
      if (wd2) {
        var lastRow = model.rowByKey[wd2.film.id + '-d' + wd2.afterDay];
        var rr = rB(lastRow.gross_wan);
        var ax = xP(lastRow.price) - rr;
        var ay = yO(lastRow.occupancy) - rr;
        model.days.forEach(function (d) {
          if (d.day <= wd2.afterDay) return;
          marks[wd2.film.id + '-d' + d.day] = { x: ax, y: ay, w: 2 * rr, h: 2 * rr, r: rr, opacity: 0 };
        });
      }
      g.band = { x: 0, y: 0, w: 0, h: 0, opacity: 0 };
      g.axes = {
        view: 'value',
        plot: { x0: vX0, y0: vTop, x1: vX1, y1: vBottom },
        xTicks: [36, 40, 44, 48, 52, 56].map(function (v) { return { v: v, x: xP(v), label: String(v) }; }),
        yTicks: [15, 20, 25, 30, 35, 40, 45].map(function (v) { return { v: v, y: yO(v), label: String(v) }; }),
        avgPriceX: xP(model.totals.price),
        avgPriceLabel: '加权均价 ' + fmtPrice(model.totals.price) + ' 元',
        avgOccY: yO(model.totals.occupancy),
        avgOccLabel: '加权上座率 ' + fmtOcc(model.totals.occupancy) + '%'
      };
    } else if (view === 'bump') {
      var bY0 = padTop + (compact ? 40 : 58);
      var bY1 = H - padBottom - (compact ? 36 : 46);
      var yR = function (rk) { return bY0 + ((rk - 1) / 7) * (bY1 - bY0); };
      var rSel2 = compact ? 5.5 : 7;
      var rNorm2 = compact ? 3.5 : 4.5;
      model.rows.forEach(function (row) {
        if (row.rank == null) return;
        var r = row.day === day ? rSel2 : rNorm2;
        var cx = dayX(row.day);
        var cy = yR(row.rank);
        marks[row.key] = { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, r: r, opacity: 1 };
      });
      var wd3 = model.withdrawn;
      if (wd3) {
        var lastRankRow = model.rowByKey[wd3.film.id + '-d' + wd3.afterDay];
        var acx = dayX(wd3.afterDay);
        var acy = yR(lastRankRow.rank);
        model.days.forEach(function (d) {
          if (d.day <= wd3.afterDay) return;
          marks[wd3.film.id + '-d' + d.day] = { x: acx - rNorm2, y: acy - rNorm2, w: 2 * rNorm2, h: 2 * rNorm2, r: rNorm2, opacity: 0 };
        });
      }
      var bw2 = compact ? 20 : 30;
      g.band = { x: dayX(day) - bw2 / 2, y: bY0, w: bw2, h: bY1 - bY0, opacity: 1 };
      g.axes = {
        view: 'bump',
        plot: { x0: cX0, y0: bY0, x1: cX1, y1: bY1 },
        yTicks: model.films.map(function (_, i) { return { rank: i + 1, y: yR(i + 1), label: String(i + 1) }; }),
        xTicks: model.days.map(function (d) { return { day: d.day, x: dayX(d.day), label: d.label }; }),
        withdrawNote: wd3 ? {
          x: dayX(wd3.afterDay) + (compact ? 9 : 13),
          y: yR(8) - (compact ? 11 : 13),
          text: '《' + wd3.film.title + '》' + model.dayByNum[wd3.afterDay].label + '后撤档'
        } : null
      };
    }

    // 线条：走势与名次图显示；其余视图淡出。点集恒为「该片所有已开画日」。
    model.films.forEach(function (film) {
      var fid = film.id;
      g.lineOpacity[fid] = (view === 'trend' || view === 'bump') ? 1 : 0;
      g.lineWidth[fid] = state.film === fid ? 3.2 : 2.2;
    });

    // 视图静态层透明度
    VIEWS.forEach(function (v) { g.viewOpacity[v] = v === view ? 1 : 0; });

    g.W = W;
    g.H = H;
    g.compact = compact;
    g.padTop = padTop;
    g.padBottom = padBottom;
    g.view = view;
    g.day = day;
    g.axes = g.axes || { view: view, plot: { x0: 0, y0: 0, x1: 0, y1: 0 } };
    g.segLabels = g.segLabels || [];
    return g;
  }

  /* 影片已开画日（线条点集，按日升序） */
  function lineKeys(model, filmId) {
    return model.days.map(function (d) {
      var row = model.rowByKey[filmId + '-d' + d.day];
      return row && row.gross_wan > 0 ? row.key : null;
    }).filter(Boolean);
  }

  var api = {
    VIEWS: VIEWS,
    VIEW_LABELS: VIEW_LABELS,
    VIEW_SUBTITLES: VIEW_SUBTITLES,
    VIEW_HINTS: VIEW_HINTS,
    FILM_COLORS: FILM_COLORS,
    DURATION: DURATION,
    COMPACT_BREAKPOINT: COMPACT_BREAKPOINT,
    EXPORT_W: EXPORT_W,
    EXPORT_H: EXPORT_H,
    Y_MAX: Y_MAX,
    STORY_TITLE: STORY_TITLE,
    STORY_BRAND: STORY_BRAND,
    buildModel: buildModel,
    filmSummary: filmSummary,
    insight: insight,
    buildHash: buildHash,
    parseHash: parseHash,
    layout: layout,
    lineKeys: lineKeys,
    markPath: markPath,
    round1: round1,
    fmtWan: fmtWan,
    fmtInt: fmtInt,
    fmtPct: fmtPct,
    fmtPrice: fmtPrice,
    fmtOcc: fmtOcc
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  global.StoryEngine = api;
})(typeof window !== 'undefined' ? window : globalThis);
