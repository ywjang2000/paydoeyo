#!/usr/bin/env python3
"""서울 열린데이터광장에서 최신 가맹점 xlsx를 내려받는다.

데이터셋 페이지에서 가장 최근 파일의 seq와 파일명을 찾아
data/ 아래에 저장한다. 갱신 후 build_site.py를 다시 실행하면 된다.
"""
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = "https://data.seoul.go.kr/dataList/OA-21099/F/1/datasetView.do"
UA = {"User-Agent": "Mozilla/5.0"}


def main():
    req = urllib.request.Request(PAGE, headers=UA)
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    # 파일 목록 첫 행이 최신 파일
    m = re.search(r'title="(서울사랑상품권[^"]*\.xlsx)"\s+onclick="javascript:downloadFile\(\'(\d+)\'\)"', html)
    if not m:
        sys.exit("파일 목록을 찾지 못했어요. 데이터셋 페이지 구조가 바뀌었는지 확인하세요.")
    filename, seq = m.group(1), m.group(2)
    print("최신 파일:", filename, "seq:", seq)
    data = urllib.parse.urlencode(
        {"infId": "OA-21099", "seqNo": "", "seq": seq, "infSeq": "1"}).encode()
    req = urllib.request.Request(
        "https://datafile.seoul.go.kr/bigfile/iot/inf/nio_download.do?&useCache=false",
        data=data, headers={**UA, "Referer": PAGE})
    blob = urllib.request.urlopen(req, timeout=300).read()
    out = ROOT / "data" / filename
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(blob)
    print(f"저장: {out} ({len(blob):,} bytes)")
    print("다음: python3 scripts/build_site.py \"data/%s\" <기준일 YYYY-MM-DD>" % filename)


if __name__ == "__main__":
    main()
