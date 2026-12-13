# 페이 돼요? — 사랑상품권 가맹점 찾기

가게 이름을 검색하면 그 가게가 속한 자치구 사랑상품권과 광역 서울사랑상품권
사용 가능 여부를 배지로 알려주는 정적 사이트입니다.
예정 도메인은 **paydoeyo.kr** (아직 구매 전)이며, Cloudflare Pages 무료 요금제 배포를 전제로 만들었습니다.

## 구성

```
paydoeyo/
├── site/                  # 배포 루트 (Cloudflare Pages에 이 폴더를 올림)
│   ├── index.html         # 메인 (검색 먼저)
│   ├── gu/<slug>/         # 구별 페이지 25개
│   ├── faq/ about/ guide/ privacy/
│   ├── data/<slug>.json   # 구별 가맹점 데이터 (검색 시 lazy load)
│   ├── assets/            # style.css, search.js
│   ├── sitemap.xml robots.txt _headers 404.html og-image.png favicon.svg
├── scripts/
│   ├── download_data.py   # 공공데이터 최신 파일 내려받기
│   └── build_site.py      # xlsx -> site/ 전체 생성
├── data/                  # 원본 xlsx 보관 (배포에 포함하지 않음)
└── README.md
```

## 데이터

- 출처: 서울 열린데이터광장 “서울사랑상품권 가맹점 현황”
  https://data.seoul.go.kr/dataList/OA-21099/F/1/datasetView.do (이용허락 제한 없음)
- 사용 파일: `서울사랑상품권 가맹점(26.8.10기준).xlsx` (2026. 8. 10. 기준)
- 원본 항목: 가맹점명, 서울페이업종명, 자치구명, 기본주소 (사업자번호 등은 원본에 없음)
- 정리 과정: 원본 508,825행 → 자치구 칸이 빈 행은 주소에서 구 복원(4,431건),
  서울 외 주소 157건 제외, 상호명+주소 중복 2,999건 제거 → **최종 505,669곳**
- 배포 데이터에는 상호명, 업종, 주소, 자치구만 넣었습니다.
- 검색은 구별 JSON 25개를 첫 검색 때 병렬로 불러옵니다(전체 약 38MB, gzip 기준 약 10MB).
  이후에는 브라우저 캐시(`_headers`의 Cache-Control)로 빠르게 동작합니다.
  구별 페이지에서는 해당 구 파일만 불러옵니다.

### 데이터 갱신 방법

```bash
cd ~/workspace/projects/paydoeyo
python3 scripts/download_data.py          # 최신 xlsx를 data/에 저장
python3 scripts/build_site.py "data/<새 파일명>.xlsx" <기준일 YYYY-MM-DD>
```

빌드가 끝나면 `site/`를 다시 배포하면 됩니다. 기준일은 파일명의 날짜를 확인해 넣으세요.

## Cloudflare Pages 배포 순서

권장안은 **Git 연결**입니다. 수정·데이터 갱신 때마다 자동 배포되고 되돌리기도 쉽습니다.
빠르게 한 번 올려보려면 Direct Upload도 가능합니다.

### 방법 A. Git 연결 (권장)

1. GitHub에 새 저장소를 만들고 이 프로젝트를 올립니다. (`data/`의 원본 xlsx는 용량이 크니 `.gitignore`로 빼도 됩니다.)
2. Cloudflare 대시보드 → Workers & Pages → Create → Pages → Connect to Git에서 저장소를 연결합니다.
3. 빌드 설정: Framework preset `None`, Build command 비움, **Build output directory `site`** 로 지정합니다.
   (저장소 루트가 이 폴더가 아니라면 output directory를 `projects/paydoeyo/site`처럼 실제 경로로 맞추세요.)
4. Deploy를 누르면 `*.pages.dev` 주소로 먼저 열립니다. 검색이 되는지 확인하세요.

### 방법 B. Direct Upload

1. Cloudflare 대시보드 → Workers & Pages → Create → Pages → Upload assets.
2. `site/` 폴더 **안의 파일들**을 드래그해 올립니다. (폴더 자체가 아니라 내용물)
3. 배포 후 `*.pages.dev` 주소로 확인합니다. 파일이 64개라 업로드 제한에 걸리지 않습니다.

## paydoeyo.kr 도메인 연결 순서

1. 도메인 등록 업체에서 **paydoeyo.kr**을 본인 명의로 구매합니다. (결제·명의라 직접 해야 합니다.)
2. Cloudflare 대시보드에 paydoeyo.kr을 사이트(zone)로 추가하고, 안내되는 네임서버 2개를
   등록 업체 설정에서 바꿉니다. 반영까지 수 분~수 시간이 걸릴 수 있습니다.
3. Pages 프로젝트 → Custom domains → Set up a domain에서 `paydoeyo.kr`을 추가합니다.
   HTTPS 인증서는 자동으로 발급됩니다.
4. `www.paydoeyo.kr`도 추가하거나, www를 paydoeyo.kr로 리다이렉트하도록 설정합니다.
5. 배포 전 체크: `site/about/index.html`의 문의 이메일을 실제 주소로 교체하세요.
   (빌드 스크립트 `scripts/build_site.py`의 소개 페이지 부분에서 고친 뒤 다시 빌드하는 게 좋습니다.)

## 구글 서치콘솔 등록

1. https://search.google.com/search-console 에서 paydoeyo.kr을 도메인 속성으로 추가합니다.
2. 안내되는 TXT 레코드를 Cloudflare DNS에 넣어 소유권을 확인합니다.
3. Sitemaps 메뉴에 `sitemap.xml`을 제출합니다.
4. URL 검사로 메인 페이지와 구별 페이지 몇 개가 색인되는지 확인합니다.

## 애드센스 신청 전 체크리스트

- [ ] paydoeyo.kr 연결 완료, HTTPS 정상 접속
- [ ] 소개·문의 페이지에 실제 문의 이메일 입력
- [ ] 개인정보처리방침 페이지 확인 (쿠키·광고 고지 포함됨)
- [ ] 구별 페이지 25개, FAQ, 이용 안내 등 읽을거리 확인
- [ ] 모바일에서 검색·결과 카드·지도 링크 동작 확인
- [ ] 애드센스 계정 가입 후 사이트 추가, 검토 요청 (본인 계정이라 직접 해야 합니다)

### 광고 코드와 ads.txt 넣는 법 (승인 후)

1. 애드센스에서 광고 단위를 만들면 코드 조각을 줍니다.
   메인 페이지와 구별 페이지 HTML의 `<!-- AdSense: ... -->` 주석 위치
   (`<div class="ad-slot"></div>` 자리)에 그 코드를 넣으세요.
   빌드 스크립트에서 해당 위치를 고쳐 다시 빌드하면 모든 페이지에 반영됩니다.
2. 애드센스가 안내하는 `ads.txt` 한 줄(게시자 ID 포함)을
   `site/ads.txt` 파일로 만들어 배포하세요. 주소는 `https://paydoeyo.kr/ads.txt`가 됩니다.
   게시자 ID는 본인 계정에서 발급받은 것만 쓰세요.

## 누가 무엇을 하나요?

| 단계 | 담당 |
|---|---|
| 사이트 제작·수정, 데이터 갱신, 배포 파일 준비 | 리쿠가 대신 가능 |
| Cloudflare 계정 가입, GitHub 저장소 연결 승인 | 본인 (계정·인증) |
| paydoeyo.kr 구매·결제 | 본인 (명의·결제) |
| 네임서버 변경, 도메인 연결 클릭 | 본인 계정에서 진행, 순서는 이 문서대로 |
| 서치콘솔·애드센스 신청 | 본인 계정 (본인 인증·수익 계좌) |

## 검증 기록 (2026-12-13)

- 로컬 정적 서버로 메인·구별 페이지·FAQ 등 사이트맵 URL 30개 전부 200 응답 확인
- 내부 링크 32개 깨진 링크 없음
- 검색 로직 테스트: “약국” 6,238곳, “프랭크버거 중앙대점” 2곳,
  없는 이름은 결과 없음 안내 표시, 동대문구 페이지 내 “약국” 297곳
- 파일 64개, 총 약 39MB, 가장 큰 파일 3.7MB로 Cloudflare Pages 무료 제한
  (파일당 25MiB, 20,000개) 안에 있음
- 헤드리스 브라우저 스크린샷은 실행 환경 제한으로 찍지 못했습니다.
  배포 후 실제 휴대폰에서 한 번 확인하세요.
