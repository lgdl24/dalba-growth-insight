'use strict';

const officialProduct = 'https://dalba.co.kr/goods/goods_view.php?goodsNo=1000000043';
const oliveYoung = 'https://www.oliveyoung.co.kr/store/goods/getGoodsDetail.do?goodsNo=';
const offers = [
  { channel: '달바 자사몰', product: '달바 펩타이드 100mL', price: 29900, shipping: 2500, same: true, url: officialProduct },
  { channel: '올리브영', product: '달바 펩타이드 100mL', price: 23900, shipping: 0, same: true, url: oliveYoung + 'A000000259554' },
  { channel: '올리브영', product: '달바 100mL × 2 + 크림 10g', price: 33900, shipping: 0, same: false, url: oliveYoung + 'A000001004341' },
  { channel: '올리브영', product: '아누아 PDRN 수분 캡슐 미스트 100mL', price: 21500, shipping: 0, same: false, url: oliveYoung + 'A000000237449' },
];

const adWeeks = [
  [{ media: 'Google', cost: 1500000, views: 150000, clicks: 3000 }, { media: 'Meta', cost: 2100000, views: 250000, clicks: 5000 }],
  [{ media: 'Google', cost: 1600000, views: 165000, clicks: 3700 }, { media: 'Meta', cost: 2400000, views: 285000, clicks: 6300 }],
];
const funnel = { detail: 8000, stages: [['장바구니', 1040], ['결제 시작', 402], ['유효 구매', 200]] };
const cohorts = [{ assigned: 17000, buyers: 425, margin: 4760000 }, { assigned: 17000, buyers: 510, margin: 4539000 }];
const allowedMarginDrop = 10;
const $ = (id) => document.getElementById(id);
const localNumber = new Intl.NumberFormat('ko-KR');
const won = (value) => localNumber.format(value) + '원';
const pct = (ratio) => (ratio * 100).toFixed(2) + '%';
const signed = (num) => (num > 0 ? '+' : num < 0 ? '−' : '') + localNumber.format(Math.abs(num));

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function row(heading, cells) {
  const line = document.createElement('tr');
  const label = element('th', heading);
  label.scope = 'row';
  line.append(label);
  for (const value of cells) line.append(element('td', value));
  return line;
}

function marketMetrics() {
  const [direct, retail] = offers.filter(offer => offer.same).map(offer => offer.price + offer.shipping);
  const figures = [['자사몰 단품 예상가', direct], ['올리브영 단품 예상가', retail], ['동일 단품 격차', direct - retail]];
  $('market-metrics').replaceChildren(...figures.map(([name, amount]) => {
    const group = document.createElement('div');
    group.className = 'fig';
    const answer = document.createElement('dd');
    answer.append(element('b', won(amount)));
    group.append(element('dt', name), answer);
    return group;
  }));
}

function showOffers(scope) {
  const shown = offers.filter(offer => scope === 'all' || offer.same === (scope === 'same'));
  $('offer-rows').replaceChildren(...shown.map(offer => {
    const line = row(offer.channel, [won(offer.price), offer.shipping ? won(offer.shipping) : '무료', won(offer.price + offer.shipping)]);
    line.firstChild.append(element('small', offer.product));
    const source = element('a', '상품 페이지');
    source.href = offer.url;
    source.setAttribute('aria-label', offer.channel + ' ' + offer.product + ' 상품 페이지');
    line.insertCell().append(source);
    return line;
  }));
}

function showAds(media) {
  const totals = adWeeks.map(week => week.filter(channel => media === 'all' || channel.media === media)
    .reduce((sum, ad) => ({ cost: sum.cost + ad.cost, views: sum.views + ad.views, clicks: sum.clicks + ad.clicks }), { cost: 0, views: 0, clicks: 0 }));
  const metrics = [
    ['광고비', (item) => won(item.cost)],
    ['노출', (item) => localNumber.format(item.views)],
    ['링크 클릭', (item) => localNumber.format(item.clicks)],
    ['링크 CTR', (item) => item.views ? pct(item.clicks / item.views) : '—'],
    ['링크 CPC', (item) => item.clicks ? won(Math.round(item.cost / item.clicks)) : '—'],
  ];
  $('ad-rows').replaceChildren(...metrics.map(([name, format]) => row(name, totals.map(format))));
}

function showFunnel() {
  $('funnel-rows').replaceChildren(...funnel.stages.map(([name, count]) => {
    const step = document.createElement('div');
    step.className = 'funnel-step';
    const labels = document.createElement('div');
    labels.className = 'funnel-label';
    const ratio = count / funnel.detail;
    labels.append(element('span', name), element('b', pct(ratio)));
    const meter = document.createElement('meter');
    meter.max = 1;
    meter.value = ratio;
    meter.setAttribute('aria-label', name + ' 도달률');
    step.append(labels, meter, element('small', localNumber.format(count) + ' / ' + localNumber.format(funnel.detail) + ' 세션'));
    return step;
  }));
}

function showTrial() {
  const [a, b] = cohorts.map(group => ({ ...group, rate: group.buyers / group.assigned, marginPerVisitor: group.margin / group.assigned }));
  const marginDiff = b.marginPerVisitor - a.marginPerVisitor;
  const rateDiff = b.rate - a.rate;
  $('test-rows').replaceChildren(
    row('전체 배정', [localNumber.format(a.assigned), localNumber.format(b.assigned), signed(b.assigned - a.assigned)]),
    row('유효 구매자율', [pct(a.rate), pct(b.rate), signed(Number((rateDiff * 100).toFixed(2))) + '%p']),
    row('방문자당 공헌이익', [won(a.marginPerVisitor), won(b.marginPerVisitor), signed(marginDiff) + '원']),
  );
  $('test-decision').textContent = marginDiff < -allowedMarginDrop
    ? '예시 판정 · 현행 유지. 구매율은 올랐지만 방문자당 공헌이익 하락 폭이 허용한 10원을 넘었습니다.'
    : '예시 판정 · 신뢰구간과 배정 품질 확인 후 적용 여부를 결정합니다.';
}

async function loadReview(file) {
  $('review-output').hidden = true;
  $('review-rows').replaceChildren();
  if (!file) {
    $('review-status').textContent = '등록된 리뷰 파일이 없습니다.';
    return;
  }
  try {
    if (file.size > KBeautyReviewImport.MAX_BYTES) throw Error('1MB 이하의 파일을 선택해 주세요.');
    const parsed = KBeautyReviewImport.parse(await file.text(), file.name);
    const reviews = parsed.rows.filter(review => /^(달바|d['’]?alba)$/i.test(review.brand));
    if (!reviews.length) throw Error('달바로 표시된 리뷰가 없습니다. 브랜드를 달바 또는 d’Alba로 확인해 주세요.');
    const summary = KBeautyReviewImport.summarize(reviews);
    $('review-rows').replaceChildren(...summary.groups.map(group => row(group.market + ' · ' + group.channel, [
      group.product, group.n, ...['긍정', '부정', '중립', '복합'].map(label => group.counts[label]),
    ])));
    const other = parsed.rows.length - reviews.length;
    $('review-status').textContent = '달바 리뷰 ' + summary.n + '건 · 중복 ' + parsed.duplicates + '건 제거 · 다른 브랜드 ' + other + '건 제외';
    $('review-output').hidden = false;
  } catch (error) {
    $('review-status').textContent = String(error.message);
  }
}

function downloadReviewTemplate() {
  const csv = '\uFEFFmarket,channel,product,review_date,text,brand,rating,label,prediction\r\n';
  const href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  const link = document.createElement('a');
  link.href = href;
  link.download = 'dalba-reviews-template.csv';
  link.click();
  setTimeout(() => URL.revokeObjectURL(href), 0);
}

marketMetrics();
showOffers('all');
showAds('all');
showFunnel();
showTrial();
$('offer-filter').addEventListener('change', (event) => showOffers(event.target.value));
$('media-filter').addEventListener('change', (event) => showAds(event.target.value));
$('review-file').addEventListener('change', (event) => loadReview(event.target.files[0]));
$('review-template').addEventListener('click', downloadReviewTemplate);
