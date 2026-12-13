'use strict';

// 숫자는 scripts/facts.py가 만든 data/ CSV에서 읽는다. Tableau 통합문서도 같은 CSV를 쓴다.
const DATA = {
  ads: './data/01_주간_광고.csv',
  funnel: './data/02_자사몰_퍼널.csv',
  offers: './data/03_공개_판매조건.csv',
  kpi: './data/05_주간_KPI.csv',
};

// 실험 결과는 합성 예시. 엑셀 '실험 판정' 탭과 같은 값.
const cohorts = [
  { assigned: 17000, buyers: 425, margin: 4760000, multi: 170 },
  { assigned: 17000, buyers: 510, margin: 4539000, multi: 66 },
];
const allowedMarginDrop = 10;

const $ = (id) => document.getElementById(id);
const localNumber = new Intl.NumberFormat('ko-KR');
const won = (value) => localNumber.format(Math.round(value)) + '원';
const pct = (ratio, digits = 2) => (ratio * 100).toFixed(digits) + '%';
const signed = (num) => (num > 0 ? '+' : num < 0 ? '−' : '') + localNumber.format(Math.abs(num));
const signedFixed = (num, digits) => (num > 0 ? '+' : num < 0 ? '−' : '') + Math.abs(num).toFixed(digits);
const monthDay = (iso) => { const [, m, d] = iso.split('-').map(Number); return m + '/' + d; };

function parseCSV(text) {
  const rows = [];
  let row = [], field = '', quoted = false;
  text = text.replace(/^﻿/, '');
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { field += '"'; i++; }
      else if (c === '"') quoted = false;
      else field += c;
    } else if (c === '"') quoted = true;
    else if (c === ',') { row.push(field); field = ''; }
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++;
      row.push(field); field = '';
      if (row.some(cell => cell !== '')) rows.push(row);
      row = [];
    } else field += c;
  }
  if (field !== '' || row.length) { row.push(field); rows.push(row); }
  const [head, ...body] = rows;
  return body.map(cells => Object.fromEntries(head.map((key, j) => [key, cells[j] ?? ''])));
}

async function load(path) {
  const response = await fetch(path);
  if (!response.ok) throw Error(path + ' ' + response.status);
  return parseCSV(await response.text());
}

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function row(heading, cells) {
  const line = document.createElement('tr');
  const label = element('th', heading);
  label.scope = 'row';
  line.append(label);
  for (const value of cells) line.append(value instanceof Node ? wrap(value) : element('td', value));
  return line;
}

function wrap(node) {
  const cell = document.createElement('td');
  cell.append(node);
  return cell;
}

function withNote(main, note) {
  const span = document.createElement('span');
  span.append(document.createTextNode(main));
  if (note) span.append(element('small', note));
  return span;
}

/* 판매 조건 */
function showMarket(offers) {
  const n = (offer, key) => Number(offer[key] || 0);
  const direct = offers.find(o => o['채널'] === '달바 자사몰' && o['구분'] === '동일 단품');
  const retail = offers.find(o => o['채널'] === '올리브영' && o['구분'] === '동일 단품');
  const figures = [
    ['지금 동일 단품 격차', n(direct, '예상 결제액') - n(retail, '예상 결제액'), `자사몰 ${won(n(direct, '예상 결제액'))} · 올리브영 ${won(n(retail, '예상 결제액'))}`],
    ['그중 올리브영 한시 세일', n(retail, '세일 할인'), `${Math.floor(n(retail, '세일 할인') / n(retail, '정가') * 100)}% 세일 · ${monthDay(retail['세일 기간'].split('~')[1])} 종료`],
    ['세일 종료 후 남는 격차', n(direct, '세일 종료 후 예상 결제액') - n(retail, '세일 종료 후 예상 결제액'), '자사몰 단품 기본배송비'],
  ];
  $('market-metrics').replaceChildren(...figures.map(([name, amount, note]) => {
    const group = element('div', undefined, 'fig');
    const answer = document.createElement('dd');
    answer.append(element('b', won(amount)), element('small', note));
    group.append(element('dt', name), answer);
    return group;
  }));

  const show = (scope) => {
    const shown = offers.filter(o => scope === 'all' || (o['구분'] === '동일 단품') === (scope === 'same'))
      .sort((x, y) => (x['구분'] === y['구분'] ? (x['채널'] === '달바 자사몰' ? -1 : y['채널'] === '달바 자사몰' ? 1 : 0) : 0));
    $('offer-rows').replaceChildren(...shown.map(o => {
      const discount = n(o, '세일 할인');
      const end = o['세일 기간'] ? monthDay(o['세일 기간'].split('~')[1]) : '';
      const sale = discount ? withNote(won(n(o, '판매가')), `−${Math.floor(discount / n(o, '정가') * 100)}% · ~${end}`) : won(n(o, '판매가'));
      const ship = n(o, '기본배송비') ? withNote(won(n(o, '기본배송비')), `${localNumber.format(n(o, '무료배송 기준') / 10000)}만 원 이상 무료`) : withNote('무료', `${localNumber.format(n(o, '무료배송 기준') / 10000)}만 원 이상`);
      const after = /한정기획/.test(o['구성']) ? '한정 기획' : won(n(o, '세일 종료 후 예상 결제액'));
      const reviews = o['리뷰 수'] ? localNumber.format(Number(o['리뷰 수'])) : '미확인';
      const line = row(o['판매 오퍼'], [won(n(o, '정가')), sale, ship, won(n(o, '예상 결제액')), after, reviews]);
      line.firstChild.append(element('small', o['구성']));
      const source = element('a', '상품 페이지');
      source.href = o['출처'];
      source.setAttribute('aria-label', o['판매 오퍼'] + ' 상품 페이지');
      line.insertCell().append(source);
      return line;
    }));
  };
  show('all');
  $('offer-filter').addEventListener('change', (event) => show(event.target.value));
}

/* 주간 KPI · 광고 · 퍼널 */
function showKPI(rows) {
  const names = [...new Set(rows.map(r => r['지표']))];
  $('kpi-cards').replaceChildren(...names.map(name => {
    const [cur, change] = ['이번 주', '전주 대비'].map(prefix => rows.find(r => r['지표'] === name && r['구분'].startsWith(prefix)));
    const reference = name.includes('참고');
    const card = element('div', undefined, 'kpi' + (reference ? ' ref' : ''));
    card.append(element('span', name.replace(' · 참고', ''), 'k'), element('b', cur['값']), element('span', '전주 대비 ' + change['값'], 'chg'));
    if (reference) card.append(element('small', '공통 주문 귀속 전 참고값'));
    return card;
  }));
}

function showAds(ads) {
  const weeks = [...new Set(ads.map(r => r['기간']))];
  $('week-prev').textContent = '전주 ' + weeks[0];
  $('week-cur').textContent = '이번 주 ' + weeks[1];
  const render = (media) => {
    const totals = weeks.map(week => ads.filter(r => r['기간'] === week && (media === 'all' || r['매체'] === media))
      .reduce((sum, r) => ({ cost: sum.cost + Number(r['광고비']), views: sum.views + Number(r['노출']), clicks: sum.clicks + Number(r['링크 클릭']) }), { cost: 0, views: 0, clicks: 0 }));
    const metrics = [
      ['광고비', (t) => won(t.cost)],
      ['노출', (t) => localNumber.format(t.views)],
      ['링크 클릭', (t) => localNumber.format(t.clicks)],
      ['링크 CTR', (t) => t.views ? pct(t.clicks / t.views) : '—'],
      ['링크 CPC', (t) => t.clicks ? won(t.cost / t.clicks) : '—'],
    ];
    $('ad-rows').replaceChildren(...metrics.map(([name, format]) => row(name, totals.map(format))));
  };
  render('all');
  $('media-filter').addEventListener('change', (event) => render(event.target.value));
}

function showFunnel(funnel) {
  const stages = [...new Set(funnel.map(r => r['퍼널 단계']))];
  const max = Math.max(...funnel.map(r => Number(r['세션 수']) / Number(r['상세 세션'])));
  $('funnel-rows').replaceChildren(...stages.map(stage => {
    const step = element('div', undefined, 'funnel-step');
    step.append(element('span', stage.replace(/^[①②③]\s*/, ''), 'stage'));
    for (const r of funnel.filter(x => x['퍼널 단계'] === stage)) {
      const ratio = Number(r['세션 수']) / Number(r['상세 세션']);
      const line = element('div', undefined, 'funnel-line');
      const bar = element('span', undefined, 'bar');
      const fill = element('i');
      fill.style.width = (ratio / max * 100).toFixed(1) + '%';
      bar.append(fill);
      bar.setAttribute('role', 'img');
      bar.setAttribute('aria-label', `${r['기간']} ${stage} 도달률 ${pct(ratio)}`);
      line.title = localNumber.format(Number(r['세션 수'])) + ' / ' + localNumber.format(Number(r['상세 세션'])) + ' 세션';
      line.append(element('span', r['기간'], 'wk'), bar, element('b', pct(ratio)));
      step.append(line);
    }
    return step;
  }));
}

/* 실험 */
function showTrial() {
  const [a, b] = cohorts.map(g => ({ ...g, rate: g.buyers / g.assigned, perVisitor: g.margin / g.assigned, perBuyer: g.margin / g.buyers, multiShare: g.multi / g.buyers }));
  const marginDiff = b.perVisitor - a.perVisitor;
  const rateDiff = b.rate - a.rate;
  $('test-rows').replaceChildren(
    row('전체 배정', [localNumber.format(a.assigned), localNumber.format(b.assigned), signed(b.assigned - a.assigned)]),
    row('7일 유효 구매자율', [pct(a.rate), pct(b.rate), signedFixed(rateDiff * 100, 2) + '%p']),
    row('2개 이상 담은 구매자', [`${a.multi}명 (${pct(a.multiShare, 0)})`, `${b.multi}명 (${pct(b.multiShare, 0)})`, signed(b.multi - a.multi) + '명']),
    row('구매자당 공헌이익', [won(a.perBuyer), won(b.perBuyer), signed(Math.round(b.perBuyer - a.perBuyer)) + '원']),
    row('방문자당 공헌이익', [won(a.perVisitor), won(b.perVisitor), signed(Math.round(marginDiff)) + '원']),
  );
  $('test-decision').textContent = marginDiff < -allowedMarginDrop
    ? '예시 판정 · 현행 유지. 구매율은 올랐지만 방문자당 공헌이익 하락 폭이 허용한 10원을 넘었습니다. 다음 실험은 함께 담기를 되살리는 C안입니다.'
    : '예시 판정 · 신뢰구간과 배정 품질 확인 후 적용 여부를 결정합니다.';
}

function fail(id, error) {
  const target = $(id);
  if (target) target.replaceChildren(element('p', '데이터 파일을 불러오지 못했습니다. 로컬에서는 python3 -m http.server로 열어 주세요. (' + error.message + ')', 'fine'));
}

showTrial();
load(DATA.offers).then(showMarket).catch(error => fail('market-metrics', error));
load(DATA.kpi).then(showKPI).catch(error => fail('kpi-cards', error));
load(DATA.ads).then(showAds).catch(error => fail('ad-rows', error));
load(DATA.funnel).then(showFunnel).catch(error => fail('funnel-rows', error));
