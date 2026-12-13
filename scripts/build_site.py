#!/usr/bin/env python3
"""페이 돼요? 정적 사이트 생성기.

서울 열린데이터광장 '서울사랑상품권 가맹점 현황' xlsx를 읽어
site/ 아래에 Cloudflare Pages 배포용 정적 파일을 만든다.

사용법:
    python3 scripts/build_site.py [xlsx 경로] [데이터 기준일 YYYY-MM-DD]
기본값: data/merchants_20260810.xlsx, 2026-08-10
"""
import collections
import html
import json
import re
import shutil
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
BASE = "https://paydoeyo.pages.dev"
DATA_DATE = sys.argv[2] if len(sys.argv) > 2 else "2026-08-10"
DATA_DATE_KR = DATA_DATE.replace("-", ". ") + "."
XLSX = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "merchants_20260810.xlsx"

# (자치구명, URL slug, 상품권 이름 접두)
GU = [
    ("종로구", "jongno"), ("중구", "jung"), ("용산구", "yongsan"),
    ("성동구", "seongdong"), ("광진구", "gwangjin"), ("동대문구", "dongdaemun"),
    ("중랑구", "jungnang"), ("성북구", "seongbuk"), ("강북구", "gangbuk"),
    ("도봉구", "dobong"), ("노원구", "nowon"), ("은평구", "eunpyeong"),
    ("서대문구", "seodaemun"), ("마포구", "mapo"), ("양천구", "yangcheon"),
    ("강서구", "gangseo"), ("구로구", "guro"), ("금천구", "geumcheon"),
    ("영등포구", "yeongdeungpo"), ("동작구", "dongjak"), ("관악구", "gwanak"),
    ("서초구", "seocho"), ("강남구", "gangnam"), ("송파구", "songpa"),
    ("강동구", "gangdong"),
]
GU_NAMES = [g for g, _ in GU]
SLUG = dict(GU)


def voucher_name(gu: str) -> str:
    """동대문구 -> 동대문사랑상품권, 중구 -> 중구사랑상품권"""
    stem = gu if gu == "중구" else gu[:-1]
    return f"{stem}사랑상품권"


def load_records():
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = list(ws.iter_rows(values_only=True))
    header, data = rows[0], rows[1:]
    assert header[:4] == ("가맹점명", "서울페이업종명", "자치구명", "기본주소"), header
    records, seen = [], set()
    stats = {"raw": len(data), "recovered_gu": 0, "outside_seoul": 0, "duplicates": 0}
    for name, cat, gu, addr in data:
        name = (name or "").strip()
        cat = (cat or "기타").strip()
        addr = re.sub(r"\s+", " ", (addr or "").strip())
        if not name or not addr:
            continue
        if gu not in GU_NAMES:
            m = re.search(r"서울(?:특별시)?\s+(\S+구)\s", addr)
            if m and m.group(1) in GU_NAMES:
                gu = m.group(1)
                stats["recovered_gu"] += 1
            else:
                stats["outside_seoul"] += 1
                continue
        key = (name, addr)
        if key in seen:
            stats["duplicates"] += 1
            continue
        seen.add(key)
        # 주소에서 "서울특별시 ○○구 " / "서울 ○○구 " 접두 제거해 용량 절약
        short = re.sub(rf"^서울(?:특별시)?\s+{gu}\s+", "", addr)
        records.append({"name": name, "cat": cat, "gu": gu, "addr": short, "full": addr})
    return records, stats


def dong_of(rec) -> str:
    m = re.search(r"\(([^,()]+동)[,)]", rec["addr"])
    if m:
        return m.group(1)
    m = re.match(r"(\S+동)\s", rec["addr"])
    return m.group(1) if m else ""


CSS = """
:root{--green:#0a7a44;--green-dark:#075c33;--ink:#17211b;--muted:#5b6a61;--bg:#f3f7f4;--card:#fff;--line:#dde7df;--violet:#6b4fd8;--radius:16px}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:"Pretendard","Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif;background:var(--bg);color:var(--ink);line-height:1.65;word-break:keep-all}
a{color:var(--green-dark)}
.wrap{max-width:880px;margin:0 auto;padding:0 20px}
header.site{background:var(--green-dark);color:#fff}
header.site .wrap{display:flex;align-items:center;justify-content:space-between;gap:16px;padding-top:16px;padding-bottom:16px}
.logo{font-size:26px;font-weight:900;letter-spacing:-.02em;color:#fff;text-decoration:none;white-space:nowrap}
.logo em{font-style:normal;color:#8fe3b6}
nav.main{display:flex;gap:18px;font-size:15px;font-weight:600}
nav.main a{color:#e6f4ec;text-decoration:none;white-space:nowrap}
main{padding:44px 0 64px}
h1{font-size:clamp(30px,6vw,44px);line-height:1.25;letter-spacing:-.02em;margin:0 0 16px;text-wrap:balance}
h1 .hl{color:var(--green)}
h2{font-size:26px;letter-spacing:-.01em;margin:48px 0 14px}
h3{font-size:19px;margin:0}
.lead{color:var(--muted);font-size:17px;margin:0 0 28px;text-wrap:pretty}
.searchbox{display:flex;gap:8px;background:#fff;border:2px solid var(--ink);border-radius:20px;padding:8px;align-items:center}
.searchbox input{flex:1;min-width:0;border:0;outline:0;font-size:18px;padding:12px 10px;background:transparent;color:var(--ink)}
.searchbox button[type=submit]{background:var(--green);color:#fff;border:0;border-radius:14px;font-size:18px;font-weight:800;padding:14px 26px;cursor:pointer;white-space:nowrap}
.clear-btn{display:none;border:0;background:#eef3ef;color:var(--muted);width:36px;height:36px;border-radius:50%;font-size:18px;cursor:pointer;flex:none}
.clear-btn.show{display:block}
.hint{margin:24px 0 0;color:var(--muted);text-align:center;font-size:16px}
.hint span{display:block}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:40px 0 8px;text-align:center}
.stats .num{font-size:clamp(14px,4vw,30px);font-weight:900;letter-spacing:-.03em;white-space:nowrap}
.stats .label{color:var(--muted);font-size:13px;margin-top:2px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:24px;margin:16px 0}
.step{display:flex;flex-wrap:wrap;align-items:center;gap:12px}
.step .no{width:40px;height:40px;border-radius:50%;background:var(--ink);color:#fff;font-weight:900;display:flex;align-items:center;justify-content:center;font-size:18px;flex:none}
.step p{flex-basis:100%;margin:4px 0 0;color:var(--muted)}
.results{margin-top:32px}
.result-count{font-weight:800;font-size:18px;margin:0 0 6px}
.store{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:20px 22px;margin:14px 0}
.store h3{font-size:20px}
.store .meta{color:var(--muted);margin:4px 0 12px;font-size:15px}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px}
.badge{font-size:14px;font-weight:800;border-radius:999px;padding:6px 12px}
.badge.gu{background:#e3f2e8;color:var(--green-dark)}
.badge.wide{background:#ece8fb;color:var(--violet)}
.map-btn{display:inline-block;background:var(--ink);color:#fff!important;text-decoration:none;font-weight:700;border-radius:12px;padding:10px 18px;font-size:15px}
.more-btn{display:block;width:100%;padding:16px;border:1px solid var(--line);background:#fff;border-radius:14px;font-size:16px;font-weight:800;cursor:pointer;margin-top:16px}
.empty,.loading{background:#fff;border:1px dashed var(--line);border-radius:var(--radius);padding:28px 24px;color:var(--muted);text-align:center;margin-top:24px}
.progress{height:8px;background:#e3ece5;border-radius:99px;overflow:hidden;margin:14px 0 4px}
.progress i{display:block;height:100%;width:0;background:var(--green);transition:width .2s}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:var(--radius);overflow:hidden}
th,td{padding:12px 16px;text-align:left;border-bottom:1px solid var(--line);font-size:15px}
th{background:#eef5f0}
td.n,th.n{text-align:right;white-space:nowrap}
.bar{height:8px;background:#e3ece5;border-radius:99px;min-width:36px}
.bar i{display:block;height:100%;background:var(--green);border-radius:99px}
details{background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:18px 22px;margin:12px 0}
summary{font-weight:800;cursor:pointer;font-size:17px}
details p{color:var(--muted);margin:12px 0 4px}
.gu-links{display:flex;flex-wrap:wrap;gap:8px 14px;font-size:14px}
footer.site{background:#e9f0eb;color:var(--muted);padding:36px 0 48px;font-size:14px}
footer.site .brand{color:var(--ink);font-weight:900;font-size:17px;margin-bottom:10px}
footer.site a{color:var(--muted)}
.ad-slot{margin:36px 0;min-height:0}
@media(max-width:560px){main{padding-top:32px}th,td{padding:10px 10px;font-size:14px}.card{padding:20px}.searchbox button[type=submit]{padding:14px 18px}nav.main{gap:12px;font-size:14px}.logo{font-size:22px}}
"""

JS = r"""
(function(){
  var form=document.getElementById('search-form');
  if(!form) return;
  var input=document.getElementById('q');
  var clearBtn=document.getElementById('clear-btn');
  var box=document.getElementById('results');
  var onlyGu=form.getAttribute('data-gu')||'';
  var cache={}; var allLoaded=false; var lastResults=[]; var shown=0;
  var PAGE=50;
  function norm(s){return (s||'').toLowerCase().replace(/\s+/g,'');}
  function esc(s){return s.replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
  function fetchGu(slug){
    if(cache[slug]) return Promise.resolve(cache[slug]);
    return fetch('/data/'+slug+'.json').then(function(r){
      if(!r.ok) throw new Error(r.status);
      return r.json();
    }).then(function(d){cache[slug]=d;return d;});
  }
  function loadAll(onProgress){
    if(allLoaded) return Promise.resolve();
    var slugs=window.PAYDOEYO_GU.map(function(g){return g.slug;});
    if(onlyGu) slugs=[onlyGu];
    var done=0;
    return Promise.all(slugs.map(function(s){
      return fetchGu(s).then(function(){done++;onProgress(done,slugs.length);});
    })).then(function(){allLoaded=true;});
  }
  function search(q){
    var nq=norm(q); var out=[];
    window.PAYDOEYO_GU.forEach(function(g){
      if(onlyGu&&g.slug!==onlyGu) return;
      var d=cache[g.slug]; if(!d) return;
      for(var i=0;i<d.r.length;i++){
        var row=d.r[i]; var nn=norm(row[0]);
        var idx=nn.indexOf(nq);
        if(idx>=0){
          out.push({name:row[0],cat:d.c[row[1]],addr:row[2],gu:g.name,score:(idx===0?0:1)*1000+row[0].length});
        }
      }
    });
    out.sort(function(a,b){return a.score-b.score;});
    return out;
  }
  function card(r){
    var full='서울특별시 '+r.gu+' '+r.addr;
    var map='https://map.naver.com/p/search/'+encodeURIComponent(r.name+' '+full);
    return '<article class="store"><h3>'+esc(r.name)+'</h3>'
      +'<p class="meta">'+esc(r.cat)+' · '+esc(full)+'</p>'
      +'<div class="badges"><span class="badge gu">✓ '+esc(r.gu)+' 사랑상품권 가능</span>'
      +'<span class="badge wide">✓ 광역 서울사랑상품권 가능</span></div>'
      +'<a class="map-btn" href="'+map+'" target="_blank" rel="noopener">지도에서 보기</a></article>';
  }
  function render(q){
    shown=Math.min(PAGE,lastResults.length);
    if(!lastResults.length){
      box.innerHTML='<div class="empty"><strong>“'+esc(q)+'” 검색 결과가 없어요.</strong><br>'
        +'공공데이터 목록에서 확인되지 않은 가게예요. 가게 이름 일부만 입력해 다시 검색해 보세요.<br>'
        +'목록에 없다고 해서 꼭 못 쓰는 것은 아니니, 결제 전 서울페이플러스 앱에서 최종 확인하세요.</div>';
      return;
    }
    var html='<p class="result-count">검색 결과 '+lastResults.length.toLocaleString()+'곳</p>'
      +lastResults.slice(0,shown).map(card).join('');
    if(shown<lastResults.length) html+='<button class="more-btn" id="more-btn" type="button">더 보기 ('+shown.toLocaleString()+' / '+lastResults.length.toLocaleString()+')</button>';
    box.innerHTML=html;
    var more=document.getElementById('more-btn');
    if(more) more.addEventListener('click',function(){
      shown=Math.min(shown+PAGE,lastResults.length);
      var html2='<p class="result-count">검색 결과 '+lastResults.length.toLocaleString()+'곳</p>'
        +lastResults.slice(0,shown).map(card).join('');
      if(shown<lastResults.length) html2+='<button class="more-btn" id="more-btn" type="button">더 보기 ('+shown.toLocaleString()+' / '+lastResults.length.toLocaleString()+')</button>';
      box.innerHTML=html2;
      var m2=document.getElementById('more-btn');
      if(m2) m2.addEventListener('click',arguments.callee);
    });
  }
  function run(q){
    q=(q||'').trim();
    if(!q){box.innerHTML='';return;}
    if(!allLoaded){
      box.innerHTML='<div class="loading">가맹점 목록을 불러오는 중이에요. 처음 검색할 때만 잠시 걸려요.'
        +'<div class="progress"><i id="prog"></i></div><span id="prog-text"></span></div>';
    }
    loadAll(function(done,total){
      var bar=document.getElementById('prog'),txt=document.getElementById('prog-text');
      if(bar) bar.style.width=Math.round(done/total*100)+'%';
      if(txt) txt.textContent=done+' / '+total;
    }).then(function(){
      lastResults=search(q); render(q);
    }).catch(function(){
      box.innerHTML='<div class="empty">목록을 불러오지 못했어요. 인터넷 연결을 확인하고 다시 검색해 주세요.</div>';
    });
  }
  form.addEventListener('submit',function(e){e.preventDefault();run(input.value);});
  input.addEventListener('input',function(){clearBtn.classList.toggle('show',!!input.value);});
  clearBtn.addEventListener('click',function(){
    input.value='';clearBtn.classList.remove('show');box.innerHTML='';input.focus();
  });
  var params=new URLSearchParams(location.search);
  var initial=params.get('q');
  if(initial){input.value=initial;clearBtn.classList.add('show');run(initial);}
})();
"""

FAQS = [
    ("자치구 사랑상품권을 다른 구 가게에서 쓸 수 있나요?",
     "아니요. 자치구 사랑상품권은 그 상품권을 발행한 자치구 안의 가맹점에서만 쓸 수 있어요. "
     "예를 들어 어느 구의 상품권을 갖고 있다면, 다른 구에 있는 가게에서는 그 상품권으로 결제할 수 없습니다. "
     "검색 결과 카드의 초록 배지가 그 가게에서 쓸 수 있는 자치구 상품권을 알려줘요."),
    ("광역 서울사랑상품권은 어디서 쓸 수 있나요?",
     "광역 서울사랑상품권은 서울 전역의 서울사랑상품권 가맹점에서 쓸 수 있어요. "
     "이 사이트에 나오는 가게는 모두 광역 서울사랑상품권을 쓸 수 있는 가맹점으로, 보라 배지로 표시합니다."),
    ("검색했는데 가게가 안 나와요. 못 쓰는 건가요?",
     "꼭 그렇지는 않아요. 이 사이트는 서울시 공공데이터에 실린 가맹점만 보여줘요. "
     "데이터 기준일 이후에 새로 가맹한 가게나, 최근 결제 기록이 없어 목록에서 빠진 가게는 검색되지 않을 수 있어요. "
     "가게 이름 일부만 입력해 다시 찾아보고, 결제 전에는 서울페이플러스 앱의 가맹점 찾기에서 최종 확인하세요."),
    ("제로페이 가맹점이면 사랑상품권도 되나요?",
     "항상 그렇지는 않아요. 제로페이는 결제 방식이고, 사랑상품권은 쓸 수 있는 가맹점이 따로 정해져 있어요. "
     "제로페이 표시가 있어도 사랑상품권 가맹점이 아니면 상품권 결제가 안 될 수 있으니, 이 사이트나 서울페이플러스 앱에서 가맹점인지 확인하세요."),
    ("온라인 광역 서울사랑상품권도 이 가게들에서 쓸 수 있나요?",
     "아니요. 온라인 광역 서울사랑상품권은 오프라인 매장이 아니라 서울배달플러스 땡겨요, e서울사랑샵 같은 지정 온라인 플랫폼에서 쓰는 상품권이에요. "
     "이 사이트는 오프라인 가맹점 안내만 다룹니다."),
    ("데이터는 얼마나 자주 바뀌나요?",
     f"이 사이트는 서울 열린데이터광장의 “서울사랑상품권 가맹점 현황” 공공데이터({DATA_DATE_KR} 기준)를 바탕으로 해요. "
     "원본 데이터는 반기 단위로 갱신되며, 가맹점 정보는 그 사이에도 바뀔 수 있어요."),
]


def page(title, desc, path, body, extra_head=""):
    canonical = BASE + path
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="페이 돼요?">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}/og-image.svg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css">
{extra_head}
</head>
<body>
<header class="site"><div class="wrap">
<a class="logo" href="/">페이 <em>돼요?</em></a>
<nav class="main"><a href="/">가맹점 찾기</a><a href="/faq/">자주 묻는 질문</a></nav>
</div></header>
<main><div class="wrap">
{body}
</div></main>
<footer class="site"><div class="wrap">
<p class="brand">페이 돼요? · 사랑상품권 가맹점 찾기</p>
<p>이 사이트는 서울특별시 공식 사이트가 아닙니다.
<a href="https://data.seoul.go.kr/dataList/OA-21099/F/1/datasetView.do" target="_blank" rel="noopener">서울 열린데이터광장 “서울사랑상품권 가맹점 현황”</a>
공공데이터({DATA_DATE_KR} 기준)를 바탕으로 안내합니다.
가맹점 정보는 바뀔 수 있으니 결제 전 서울페이플러스 앱에서 최종 확인하세요.</p>
<p class="gu-links">{gu_footer_links()}</p>
<p><a href="/about/">소개·문의</a> · <a href="/guide/">이용 안내</a> · <a href="/privacy/">개인정보처리방침</a></p>
<p>paydoeyo.pages.dev</p>
</div></footer>
<script>window.PAYDOEYO_GU={json.dumps([{"name": g, "slug": s} for g, s in GU], ensure_ascii=False)};</script>
<script src="/assets/search.js" defer></script>
</body>
</html>
"""


def gu_footer_links():
    return " ".join(
        f'<a href="/gu/{slug}/">{voucher_name(gu)}</a>' for gu, slug in GU
    )


def search_form(gu_slug=""):
    attr = f' data-gu="{gu_slug}"' if gu_slug else ""
    return f"""<form class="searchbox" id="search-form"{attr} role="search">
<input id="q" type="search" placeholder="가게 이름 입력" autocomplete="off" aria-label="가게 이름">
<button class="clear-btn" id="clear-btn" type="button" aria-label="검색어 지우기">×</button>
<button type="submit">찾기</button>
</form>
<p class="hint"><span>상호명 전체를 입력하면 더 정확해요.</span><span>일부만 입력해도 검색할 수 있어요.</span></p>
<div class="results" id="results" aria-live="polite"></div>"""


def faq_html(items):
    return "\n".join(
        f"<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>"
        for q, a in items
    )


def main():
    records, stats = load_records()
    by_gu = collections.defaultdict(list)
    for r in records:
        by_gu[r["gu"]].append(r)
    total = len(records)
    print(stats, "total", total)

    if SITE.exists():
        shutil.rmtree(SITE)
    (SITE / "assets").mkdir(parents=True)
    (SITE / "data").mkdir()
    (SITE / "assets" / "style.css").write_text(CSS, encoding="utf-8")
    (SITE / "assets" / "search.js").write_text(JS, encoding="utf-8")

    # 구별 데이터 JSON (업종은 사전 인덱스로 압축)
    meta = {"date": DATA_DATE, "total": total, "gu": {}}
    for gu, slug in GU:
        recs = sorted(by_gu[gu], key=lambda r: r["name"])
        cats = sorted({r["cat"] for r in recs})
        cat_idx = {c: i for i, c in enumerate(cats)}
        payload = {"c": cats, "r": [[r["name"], cat_idx[r["cat"]], r["addr"]] for r in recs]}
        (SITE / "data" / f"{slug}.json").write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        meta["gu"][slug] = {"name": gu, "count": len(recs)}
    (SITE / "data" / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")

    # 메인
    body = f"""
<h1>이 가게, 사랑상품권 <span class="hl">돼요?</span></h1>
<p class="lead">가게 이름만 검색하면 자치구 사랑상품권과 광역 서울사랑상품권 중 어느 상품권을 쓸 수 있는지 바로 알려드려요.</p>
{search_form()}
<div class="stats">
<div><div class="num">{total:,}곳</div><div class="label">서울사랑상품권 가맹점</div></div>
<div><div class="num">25개 자치구</div><div class="label">구별 상품권 + 광역 상품권</div></div>
<div><div class="num">{DATA_DATE_KR} 기준</div><div class="label">서울시 공공데이터</div></div>
</div>
<!-- AdSense: 승인 후 이 위치에 광고 단위 코드를 삽입하세요 (README 참고) -->
<div class="ad-slot"></div>
<h2>이렇게 확인하세요</h2>
<p class="lead">상품권 종류마다 쓸 수 있는 범위가 달라요. 결과 카드의 배지로 한눈에 구분할 수 있습니다.</p>
<div class="card step"><span class="no">1</span><h3>가게 이름 검색</h3>
<p>맨 위 검색창에 가게 이름을 입력하세요. 서울 전체 가맹점에서 한 번에 찾아드려요.</p></div>
<div class="card step"><span class="no">2</span><h3>배지 확인</h3>
<p>초록 배지는 그 가게가 있는 구의 자치구 상품권, 보라 배지는 서울 전역에서 쓰는 광역 서울사랑상품권이 가능하다는 뜻이에요.</p></div>
<div class="card step"><span class="no">3</span><h3>내 상품권과 비교</h3>
<p>갖고 있는 상품권이 배지에 있으면 쓸 수 있어요. 자치구 상품권은 그 구 안에서만, 광역 상품권은 서울 전역에서 쓸 수 있습니다.</p></div>
<h2>자주 묻는 질문</h2>
{faq_html(FAQS[:4])}
<p><a href="/faq/">자주 묻는 질문 전체 보기</a></p>
"""
    schema = {
        "@context": "https://schema.org", "@type": "WebSite",
        "name": "페이 돼요? - 사랑상품권 가맹점 찾기", "url": BASE + "/",
        "potentialAction": {"@type": "SearchAction",
                            "target": BASE + "/?q={query}", "query-input": "required name=query"},
    }
    (SITE / "index.html").write_text(page(
        "사랑상품권 가맹점 찾기 | 페이 돼요?",
        f"가게 이름을 검색하면 자치구 사랑상품권과 광역 서울사랑상품권 중 어느 상품권을 쓸 수 있는지 알려드려요. 서울시 공공데이터 {DATA_DATE_KR} 기준 가맹점 {total:,}곳.",
        "/", body,
        f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'),
        encoding="utf-8")

    # 구별 페이지
    urls = ["/", "/faq/", "/about/", "/guide/", "/privacy/"]
    for gu, slug in GU:
        recs = by_gu[gu]
        vname = voucher_name(gu)
        dong_counts = collections.Counter(d for d in (dong_of(r) for r in recs) if d)
        cat_counts = collections.Counter(r["cat"] for r in recs)
        top_dong = dong_counts.most_common(15)
        top_cat = cat_counts.most_common(10)
        max_cat = top_cat[0][1] if top_cat else 1
        dong_rows = "\n".join(
            f"<tr><td>{html.escape(d)}</td><td class='n'>{n:,}곳</td></tr>" for d, n in top_dong)
        cat_rows = "\n".join(
            f"<tr><td>{html.escape(c)}</td><td><div class='bar'><i style='width:{round(n/max_cat*100)}%'></i></div></td>"
            f"<td class='n'>{n:,}곳</td></tr>" for c, n in top_cat)
        gu_faqs = [
            (f"{vname}은 어디서 쓸 수 있나요?",
             f"{vname}은 {gu} 안의 서울사랑상품권 가맹점에서 쓸 수 있어요. "
             f"이 페이지에서 {gu} 가맹점 {len(recs):,}곳을 검색할 수 있습니다."),
            (f"{vname}을 다른 구 가게에서 쓸 수 있나요?",
             f"아니요. {vname}은 {gu} 안에서만 쓸 수 있어요. 다른 구 가게에서는 광역 서울사랑상품권만 쓸 수 있습니다."),
            ("광역 서울사랑상품권도 이 가게들에서 쓸 수 있나요?",
             f"네. {gu} 가맹점은 {vname}과 광역 서울사랑상품권 모두 쓸 수 있어요."),
        ]
        body = f"""
<p><a href="/">← 전체 가맹점 찾기</a></p>
<h1>{vname} 사용처 및 가맹점 조회</h1>
<p class="lead">{gu}에서 {vname}을 쓸 수 있는 가맹점 {len(recs):,}곳을 모았어요.
가게 이름을 검색하면 {gu} 사랑상품권과 광역 서울사랑상품권 사용 가능 여부를 배지로 알려드려요.
데이터 기준일은 {DATA_DATE_KR}입니다.</p>
{search_form(slug)}
<div class="stats">
<div><div class="num">{len(recs):,}곳</div><div class="label">{gu} 가맹점</div></div>
<div><div class="num">{len(dong_counts)}개 동</div><div class="label">가맹점이 있는 동</div></div>
<div><div class="num">{DATA_DATE_KR} 기준</div><div class="label">서울시 공공데이터</div></div>
</div>
<!-- AdSense: 승인 후 이 위치에 광고 단위 코드를 삽입하세요 (README 참고) -->
<div class="ad-slot"></div>
<h2>{gu} 동별 가맹점 분포</h2>
<p class="lead">가맹점이 많은 동 순서예요. {top_dong[0][0] if top_dong else ''}에 가장 많아요.</p>
<table><tr><th>동</th><th class="n">가맹점 수</th></tr>{dong_rows}</table>
<h2>{gu} 업종별 가맹점 분포</h2>
<table><tr><th>업종</th><th>비중</th><th class="n">가맹점 수</th></tr>{cat_rows}</table>
<h2>{vname} 사용법</h2>
<div class="card">
<p><strong>1. 상품권 준비</strong> — 서울페이플러스 앱에서 {vname} 잔액을 확인하세요.</p>
<p><strong>2. 가맹점 확인</strong> — 이 페이지에서 가게 이름을 검색해 초록 배지({gu} 사랑상품권 가능)가 있는지 보세요.</p>
<p><strong>3. 결제</strong> — 가게에서 서울페이플러스 앱으로 QR·바코드를 찍어 결제하세요. 결제 전 앱에서 가맹점 여부를 최종 확인하면 더 정확해요.</p>
</div>
<h2>자주 묻는 질문</h2>
{faq_html(gu_faqs)}
"""
        breadcrumb = {
            "@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "페이 돼요?", "item": BASE + "/"},
                {"@type": "ListItem", "position": 2, "name": f"{vname} 사용처",
                 "item": f"{BASE}/gu/{slug}/"},
            ],
        }
        d = SITE / "gu" / slug
        d.mkdir(parents=True)
        (d / "index.html").write_text(page(
            f"{vname} 사용처 및 가맹점 조회 | 페이 돼요?",
            f"{gu} {vname} 사용처 가맹점 {len(recs):,}곳을 가게 이름으로 검색하세요. 광역 서울사랑상품권 사용 가능 여부도 함께 알려드려요. {DATA_DATE_KR} 기준.",
            f"/gu/{slug}/", body,
            f'<script type="application/ld+json">{json.dumps(breadcrumb, ensure_ascii=False)}</script>'),
            encoding="utf-8")
        urls.append(f"/gu/{slug}/")

    # FAQ
    faq_schema = {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQS],
    }
    body = f"""
<h1>자주 묻는 질문</h1>
<p class="lead">사랑상품권을 쓰기 전에 많이 헷갈리는 것들을 모았어요.</p>
{faq_html(FAQS)}
"""
    (SITE / "faq").mkdir()
    (SITE / "faq" / "index.html").write_text(page(
        "자주 묻는 질문 | 페이 돼요?",
        "자치구 사랑상품권과 광역 서울사랑상품권의 차이, 검색에 안 나오는 가게, 온라인 상품권 등 자주 묻는 질문을 모았어요.",
        "/faq/", body,
        f'<script type="application/ld+json">{json.dumps(faq_schema, ensure_ascii=False)}</script>'),
        encoding="utf-8")

    # 소개·문의
    body = """
<h1>소개 · 문의</h1>
<p class="lead">“페이 돼요?”는 자치구 사랑상품권을 어디서 쓸 수 있는지 찾기 어려워하는 분들을 위해 만든 가맹점 검색 사이트예요.</p>
<div class="card">
<h3>무엇을 알려주나요?</h3>
<p>가게 이름을 검색하면 그 가게가 속한 자치구의 사랑상품권과 광역 서울사랑상품권 중 어느 상품권을 쓸 수 있는지 배지로 알려드려요.
서울 25개 자치구 가맹점을 한곳에서 검색할 수 있습니다.</p>
<h3>데이터 출처</h3>
<p>서울 열린데이터광장의 “서울사랑상품권 가맹점 현황” 공공데이터를 사용합니다.
이 사이트는 서울특별시 공식 사이트가 아니며, 가맹점 정보는 바뀔 수 있으니 결제 전 서울페이플러스 앱에서 최종 확인하세요.</p>
<h3>문의</h3>
<p>사이트 내용에 대한 문의나 잘못된 정보 제보는 운영자 이메일로 보내주세요.
<!-- TODO: 배포 전 실제 문의 이메일로 교체하세요 -->
<strong>문의 이메일: (배포 전 입력)</strong></p>
</div>
"""
    (SITE / "about").mkdir()
    (SITE / "about" / "index.html").write_text(page(
        "소개 · 문의 | 페이 돼요?",
        "페이 돼요?는 자치구 사랑상품권과 광역 서울사랑상품권 사용 가능 가맹점을 검색으로 알려주는 사이트입니다.",
        "/about/", body), encoding="utf-8")

    # 이용 안내
    body = """
<h1>이용 안내</h1>
<p class="lead">사랑상품권 종류와 이 사이트 사용법을 정리했어요.</p>
<div class="card">
<h3>자치구 사랑상품권</h3>
<p>각 자치구가 발행하는 상품권으로, 발행한 구 안의 가맹점에서만 쓸 수 있어요.
검색 결과의 초록 배지가 그 가게에서 쓸 수 있는 자치구 상품권을 뜻합니다.</p>
<h3>광역 서울사랑상품권</h3>
<p>서울 전역의 서울사랑상품권 가맹점에서 쓸 수 있는 상품권이에요.
검색 결과의 보라 배지로 표시합니다. 온라인 전용 상품권은 지정 온라인 플랫폼에서만 쓸 수 있어 이 사이트에서는 다루지 않아요.</p>
<h3>검색 방법</h3>
<p>가게 이름 전체를 입력하면 더 정확하고, 일부만 입력해도 검색할 수 있어요.
같은 이름의 가게가 여러 곳이면 주소와 지도를 확인해 원하는 지점을 찾으세요.</p>
<h3>주의 사항</h3>
<p>이 사이트는 서울특별시 공식 사이트가 아닙니다. 공공데이터 기준일 이후 가맹점 정보가 바뀌었을 수 있으니,
결제 전 서울페이플러스 앱의 가맹점 찾기에서 최종 확인하세요.</p>
</div>
"""
    (SITE / "guide").mkdir()
    (SITE / "guide" / "index.html").write_text(page(
        "이용 안내 | 페이 돼요?",
        "자치구 사랑상품권과 광역 서울사랑상품권의 차이와 가맹점 검색 방법을 안내합니다.",
        "/guide/", body), encoding="utf-8")

    # 개인정보처리방침
    body = """
<h1>개인정보처리방침</h1>
<p class="lead">페이 돼요?(paydoeyo.pages.dev)는 방문자의 개인정보를 소중히 다룹니다.</p>
<div class="card">
<h3>수집하는 정보</h3>
<p>이 사이트는 회원가입이 없고, 이름·연락처 같은 개인정보를 직접 수집하지 않습니다.
검색어는 방문자의 브라우저 안에서만 처리되며 서버에 저장되지 않습니다.</p>
<h3>쿠키와 광고</h3>
<p>이 사이트는 Google 애드센스 광고를 게재할 수 있습니다.
Google을 포함한 제3자 공급업체는 쿠키를 사용해 방문자의 이전 방문 기록을 바탕으로 광고를 게재할 수 있습니다.
Google의 광고 쿠키 사용으로 Google과 그 파트너는 이 사이트 및 다른 사이트 방문 기록을 바탕으로 광고를 제공할 수 있습니다.
방문자는 <a href="https://adssettings.google.com" target="_blank" rel="noopener">Google 광고 설정</a>에서 맞춤 광고를 거부할 수 있습니다.</p>
<h3>방문 통계</h3>
<p>사이트 개선을 위해 익명 방문 통계를 사용할 수 있으며, 이 경우에도 개인을 식별하는 정보는 수집하지 않습니다.</p>
<h3>문의</h3>
<p>개인정보 관련 문의는 <a href="/about/">소개·문의 페이지</a>의 운영자 이메일로 보내주세요.</p>
<p>시행일: 배포일에 맞춰 확정합니다.</p>
</div>
"""
    (SITE / "privacy").mkdir()
    (SITE / "privacy" / "index.html").write_text(page(
        "개인정보처리방침 | 페이 돼요?",
        "페이 돼요?의 개인정보처리방침입니다. 쿠키와 Google 애드센스 광고 관련 고지를 포함합니다.",
        "/privacy/", body), encoding="utf-8")

    # 404
    (SITE / "404.html").write_text(page(
        "페이지를 찾을 수 없어요 | 페이 돼요?",
        "요청하신 페이지를 찾을 수 없습니다.",
        "/404.html",
        '<h1>페이지를 찾을 수 없어요</h1><p class="lead">주소가 바뀌었거나 삭제된 페이지예요.</p>'
        '<p><a href="/">가맹점 찾기로 돌아가기</a></p>'), encoding="utf-8")

    # sitemap / robots / headers / favicon
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sitemap.append(f"<url><loc>{BASE}{u}</loc><lastmod>{DATA_DATE}</lastmod></url>")
    sitemap.append("</urlset>")
    (SITE / "sitemap.xml").write_text("\n".join(sitemap), encoding="utf-8")
    (SITE / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    (SITE / "_headers").write_text(
        "/data/*\n  Cache-Control: public, max-age=86400\n"
        "/assets/*\n  Cache-Control: public, max-age=86400\n"
        "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n",
        encoding="utf-8")
    (SITE / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<rect width="64" height="64" rx="14" fill="#075c33"/>'
        '<text x="32" y="44" font-size="34" font-weight="900" fill="#fff" '
        'text-anchor="middle" font-family="sans-serif">?</text></svg>', encoding="utf-8")

    # OG 이미지 (텍스트 SVG: GitHub 스냅샷 업로드와 호환)
    (SITE / "og-image.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" '
        'viewBox="0 0 1200 630"><rect width="1200" height="630" fill="#075c33"/>'
        '<text x="80" y="250" font-size="110" font-weight="900" fill="#ffffff" '
        'font-family="sans-serif">페이 돼요?</text>'
        '<text x="84" y="370" font-size="52" fill="#bef0d2" '
        'font-family="sans-serif">사랑상품권 가맹점 찾기</text>'
        '<text x="84" y="460" font-size="52" fill="#ffffff" '
        'font-family="sans-serif">가게 이름만 검색하면 바로 알려드려요</text></svg>',
        encoding="utf-8")

    print(f"built: total={total} pages={len(urls) + 1}")


if __name__ == "__main__":
    main()
