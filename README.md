# 달바 그로스 인사이트

달바 퍼스트 스프레이 세럼 펩타이드 100mL를 대상으로 공개 판매 조건, 광고 주간 리뷰, 배송 포함 예상가 표시 실험과 다음 실험(C안)을 정리한 개인 프로젝트입니다.

- 공개 판매 조건은 2026-12-13 KST에 확인한 상품 페이지 4건입니다. 정가(취소선 표시가)와 세일가, 세일 기간을 나눠 적었습니다. 올리브영 달바 단품은 20% 세일(2026-11-29~12-30) 중이라, 지금 격차 8,500원 중 6,000원은 한시 세일이고 세일 종료 후 남는 격차는 자사몰 단품 기본배송비 2,500원입니다.
- Google·Meta 광고, 자사몰 퍼널과 A/B 결과는 합성 운영 예시입니다. 실제 캠페인 소재와 자사몰 광고 성과는 포함하지 않습니다.
- 원본 [K-Beauty Insight](https://github.com/lgdl24/kbeauty-insight) `b655e4b`의 사이트 스타일과 Pretendard를 복사해 사용했습니다. 리뷰 파일 업로드 기능은 이 프로젝트 범위 밖이라 v3에서 뺐습니다.
- 브리핑 배경은 [달바 자사몰 상품 사진](https://dalba.co.kr/goods/goods_view.php?goodsNo=1000000043)을 참고해 AI로 생성했습니다. Pretendard 라이선스는 `Pretendard-OFL.txt`에 있습니다.

## 숫자 한 곳에서 관리

| 경로 | 내용 |
| --- | --- |
| `scripts/facts.py` | 모든 숫자의 원천. 실행하면 `data/` CSV 5개를 다시 씁니다. |
| `data/01_주간_광고.csv` ~ `05_주간_KPI.csv` | 사이트(`dalba.js`)와 Tableau 통합문서가 같이 읽는 파일 |
| `scripts/build_tableau.py` | `data/` CSV로 Tableau 통합문서(.twbx)를 만듭니다. `scripts/dalba-authoring.twb`는 Tableau Desktop에서 저장한 빈 틀입니다. |
| `downloads/` | 포트폴리오 PDF, Tableau 통합문서, 엑셀 실습 파일 |
| `assets/tableau-dashboard.webp` | Tableau Desktop에서 연 대시보드 화면 |

```sh
python3 scripts/facts.py                                  # data/ 갱신
python3 scripts/build_tableau.py scripts data downloads   # downloads/달바_그로스_주간리뷰_v2.twbx 갱신 (lxml 필요)
python3 -m http.server 8000                               # 로컬 확인 (CSV를 fetch하므로 파일로 열면 안 됩니다)
```

엑셀 실습 파일은 같은 값을 원천 탭에 입력해 두었고, 수식으로 주간 리뷰와 실험 판정을 계산합니다. GitHub Pages의 배포 원천은 `main` 브랜치 루트입니다.
