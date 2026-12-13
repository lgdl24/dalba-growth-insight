"""달바 포트폴리오 v2 단일 원천. 사이트·엑셀·태블로·PDF가 이 숫자를 씀."""
import csv, json
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / 'data'  # 저장소 data/
OUT.mkdir(exist_ok=True)
OBS = '2026-12-13'
PREV, CUR = '11/30–12/6', '12/7–12/13'

ads = [  # 합성
    (PREV, 'Google', 'G-101', 1500000, 150000, 3000),
    (PREV, 'Meta', 'M-101', 2100000, 250000, 5000),
    (CUR, 'Google', 'G-101', 1600000, 165000, 3700),
    (CUR, 'Meta', 'M-101', 2400000, 285000, 6300),
]
funnel = {PREV: (6400, 1000, 410, 200), CUR: (8000, 1040, 402, 200)}  # 상세, 장바구니, 결제 시작, 유효 구매 (합성)

# 공개 관측 2026-12-13 KST. 정가=판매가 표시(취소선), 세일가=최적가 표시
offers = [
    dict(offer='올리브영 · 달바 단품', kind='동일 단품', channel='올리브영', product='퍼스트 스프레이 세럼 펩타이드 100mL', pid='A000000259554',
         list_price=29900, sale_price=23900, sale_period='2026-11-29~2026-12-30', shipping=0, free_ship=20000, reviews=6312,
         url='https://www.oliveyoung.co.kr/store/goods/getGoodsDetail.do?goodsNo=A000000259554'),
    dict(offer='자사몰 · 달바 단품', kind='동일 단품', channel='달바 자사몰', product='퍼스트 스프레이 세럼 펩타이드 100mL', pid='1000000043',
         list_price=29900, sale_price=29900, sale_period='', shipping=2500, free_ship=30000, reviews=35,
         url='https://dalba.co.kr/goods/goods_view.php?goodsNo=1000000043'),
    dict(offer='참고 · 올리브영 아누아 미스트', kind='참고 오퍼', channel='올리브영', product='아누아 PDRN 히알루론산 수분 캡슐 미스트 100mL', pid='A000000237449',
         list_price=35000, sale_price=21500, sale_period='2026-12-07~2026-12-29', shipping=0, free_ship=20000, reviews=5436,
         url='https://www.oliveyoung.co.kr/store/goods/getGoodsDetail.do?goodsNo=A000000237449'),
    dict(offer='참고 · 올리브영 어워즈 세트', kind='참고 오퍼', channel='올리브영', product='달바 100mL × 2 + 크림 10g 어워즈 한정기획', pid='A000001004341',
         list_price=59800, sale_price=33900, sale_period='2026-11-29~2027-01-31', shipping=0, free_ship=20000, reviews=None,
         url='https://www.oliveyoung.co.kr/store/goods/getGoodsDetail.do?goodsNo=A000001004341'),
]
for o in offers:
    o['discount'] = o['list_price'] - o['sale_price']
    o['pay'] = o['sale_price'] + o['shipping']
    o['pay_regular'] = o['list_price'] + (0 if o['list_price'] >= o['free_ship'] else o['shipping'])

def tot(week, i):
    return sum(r[i] for r in ads if r[0] == week)
k = {}
for w in (PREV, CUR):
    spend, imp, clk = tot(w, 3), tot(w, 4), tot(w, 5)
    d, cart, chk, buy = funnel[w]
    k[w] = dict(spend=spend, imp=imp, clk=clk, ctr=clk/imp, cpc=spend/clk, cart=cart/d, chk=chk/d, buy=buy/d, buys=buy, cpa=spend/buy, detail=d)

from decimal import Decimal, ROUND_HALF_UP
def r2(x): return Decimal(repr(x*100)).quantize(Decimal('0.01'), ROUND_HALF_UP)
def pct(x): return f'{r2(x)}%'
def pp(a, b): return f'{r2(b)-r2(a):+.2f}%p'.replace('-', '−')
def rel(a, b): return f'{(b/a-1)*100:+.1f}%'.replace('-', '−')
P, C = k[PREV], k[CUR]
kpis = [
    ('① 광고비', f"{C['spend']/10000:,.0f}만 원", rel(P['spend'], C['spend'])),
    ('② 링크 CPC', f"{C['cpc']:,.0f}원", rel(P['cpc'], C['cpc'])),
    ('③ 장바구니율', pct(C['cart']), pp(P['cart'], C['cart'])),
    ('④ 유효 구매율', pct(C['buy']), pp(P['buy'], C['buy'])),
    ('⑤ 구매 1건당 광고비 · 참고', f"{C['cpa']:,.0f}원", rel(P['cpa'], C['cpa'])),
]

def write(name, header, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

write('01_주간_광고.csv', ['기간', '매체', '캠페인', '광고비', '노출', '링크 클릭'], ads)
rows = []
for w, (d, cart, chk, buy) in funnel.items():
    for label, n in (('① 장바구니', cart), ('② 결제 시작', chk), ('③ 유효 구매', buy)):
        rows.append([w, label, n, d, round(n/d, 6)])
write('02_자사몰_퍼널.csv', ['기간', '퍼널 단계', '세션 수', '상세 세션', '상세 대비 도달률'], rows)
write('03_공개_판매조건.csv', ['판매 오퍼', '구분', '채널', '구성', '상품 ID', '정가', '세일 할인', '판매가', '세일 기간', '기본배송비', '무료배송 기준', '예상 결제액', '세일 종료 후 예상 결제액', '리뷰 수', '출처', '관측일'],
      [[o['offer'], o['kind'], o['channel'], o['product'], o['pid'], o['list_price'], o['discount'], o['sale_price'], o['sale_period'], o['shipping'], o['free_ship'], o['pay'], o['pay_regular'], o['reviews'] if o['reviews'] is not None else '', o['url'], OBS] for o in offers])
rows = []
for o in offers:
    rows += [r for r in ([o['offer'], '판매가', o['sale_price']], [o['offer'], '기본배송비', o['shipping']], [o['offer'], '세일로 빠진 금액', o['discount']]) if r[2]]
write('04_판매조건_분해.csv', ['판매 오퍼', '구성 요소', '금액'], rows)
rows = []
for name, cur, chg in kpis:
    rows += [[name, '이번 주 ' + CUR, cur], [name, '전주 대비', chg]]
write('05_주간_KPI.csv', ['지표', '구분', '값'], rows)
if __name__ == '__main__':
    for p in sorted(OUT.glob('*.csv')): print('==', p.name); print(p.read_text(encoding='utf-8-sig'))
    print({w: {kk: round(v, 4) for kk, v in d.items()} for w, d in k.items()})
