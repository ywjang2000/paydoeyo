# 페이 돼요? — 사랑상품권 가맹점 찾기

가게 이름을 검색하면 그 가게가 속한 자치구 사랑상품권과 광역 서울사랑상품권
사용 가능 여부를 배지로 알려주는 정적 사이트입니다.

- 사이트: https://paydoeyo.pages.dev/

## 구성

```
site/            # 배포되는 정적 파일
├── index.html   # 메인 (가게 이름 검색)
├── gu/<slug>/   # 구별 페이지 25개
├── faq/ about/ guide/ privacy/
├── data/        # 구별 가맹점 데이터 (JSON)
└── assets/      # style.css, search.js
scripts/         # 데이터 내려받기·사이트 생성 스크립트
```

## 데이터

- 출처: 서울 열린데이터광장 “서울사랑상품권 가맹점 현황”
  https://data.seoul.go.kr/dataList/OA-21099/F/1/datasetView.do
- 기준일: 2026-08-10, 가맹점 505,669곳
- 실제 결제 가능 여부는 방문 전 서울페이플러스 앱에서 최종 확인하세요.

## 데이터 갱신

```bash
python3 scripts/download_data.py
python3 scripts/build_site.py "data/<새 파일명>.xlsx" <기준일 YYYY-MM-DD>
```
