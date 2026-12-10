#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wooapet 장소별 상세 페이지 — add_cat_pages.py 다음에 실행(재실행해도 같은 결과).

URL: 장소/{contentid}.html
시군구 페이지에는 마커 구간으로 상세 링크를 넣고, sitemap에 새 주소를 덧붙인다.
"""
import json
import math
import os
import re
import shutil
import sys
from collections import defaultdict
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_pages as g  # noqa: E402
import add_cat_pages as ac  # noqa: E402

DOCS = g.DOCS
BASE_URL = ac.BASE_URL
OUT = os.path.join(DOCS, "장소")
MARK_A = "<!-- place-links:start -->"
MARK_B = "<!-- place-links:end -->"
esc = g.esc

DETAIL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_pet_detail.json")
try:
    with open(DETAIL_PATH, encoding="utf-8") as f:
        DETAIL = json.load(f)
except OSError:
    DETAIL = {}

GUIDE = {
    "관광지": "야외 관광지는 목줄(2m 이내)과 배변봉투가 기본입니다. 실내 전시관·체험장·문화재 구역은 반려동물 출입이 따로 제한될 수 있으니 입구 안내판을 확인하세요. 여름 한낮에는 아스팔트가 뜨거워 산책 시간을 아침·저녁으로 잡는 것이 좋습니다.",
    "음식점": "동반 식당·카페는 테라스나 지정 좌석만 허용하는 곳이 많습니다. 방문 전에 전화로 실내 동반 가능 여부, 마릿수와 크기 제한, 이동장·매너벨트 필요 여부를 확인하세요.",
    "숙박": "숙소는 객실 유형에 따라 동반 가능 여부가 갈리고 추가 요금이나 마릿수·몸무게 제한이 있는 경우가 많습니다. 예약 전에 반려동물 요금, 예방접종 증명서 요구 여부, 객실에 혼자 두기 가능 여부를 확인하세요.",
    "레포츠": "활동 중에는 반려동물이 흥분해 사고가 날 수 있으므로 리드줄을 짧게 잡고, 보호자 한 명이 전담해 돌보는 것이 안전합니다. 수상 활동은 반려동물용 구명조끼를 준비하세요.",
    "문화시설": "문화시설은 전시실 내부 출입이 제한되고 야외 공간만 허용되는 경우가 있습니다. 이동장 사용 조건을 미리 확인하세요.",
    "축제공연행사": "축제장은 사람이 많고 소음이 커서 반려동물이 스트레스를 받기 쉽습니다. 행사 기간과 동반 가능 구역을 주최 측에 먼저 확인하세요.",
}


def https(u):
    return (u or "").replace("http://tong.visitkorea.or.kr", "https://tong.visitkorea.or.kr")


def coords(r):
    try:
        return float(r["lat"]), float(r["lng"])
    except (KeyError, TypeError, ValueError):
        return None


def km(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def multiline(s):
    s = re.sub(r"(?<!^)(?<!\n)(?=- )", "\n", (s or "").strip())
    return esc(s).replace("\n", "<br>")


def eun(word):
    """받침 유무로 은/는"""
    for ch in reversed(word):
        if "가" <= ch <= "힣":
            return "은" if (ord(ch) - 0xAC00) % 28 else "는"
    return "은"


def info_rows(r):
    d = DETAIL.get(r["id"], {})
    rows = [
        ("동반 구역", r.get("acmpyType") or d.get("acmpyTypeCd")),
        ("동반 가능 동물", r.get("acmpySize") or d.get("acmpyPsblCpam")),
        ("필수 준비", r.get("acmpyNeed") or d.get("acmpyNeedMtr")),
        ("동반 시 주의", r.get("acmpyEtc") or d.get("etcAcmpyInfo")),
        ("사고 예방 안내", d.get("relaAcdntRiskMtr")),
        ("보유 시설", d.get("relaPosesFclty")),
        ("비치 품목", d.get("relaFrnshPrdlst")),
        ("구매 가능 품목", d.get("relaPurcPrdlst")),
        ("대여 품목", d.get("relaRntlPrdlst")),
    ]
    return [(k, v.strip()) for k, v in rows if v and v.strip() and v.strip() != "없음"]


def page(r, nearby, same_city):
    name, region, city, cat = r["title"], r["region"], r["city"], r["category"]
    short = g.REGION_SHORT.get(region, region)
    addr = " ".join(x for x in (r.get("addr"), r.get("addr2")) if x)
    url = f"{BASE_URL}/장소/{r['id']}.html"
    rows = info_rows(r)
    kind = r.get("acmpyType")
    intro = f"{name}{eun(name)} {region} {city}에 있는 반려동물 동반 {cat}입니다."
    if kind:
        intro += f" 한국관광공사 반려동물 동반여행 정보에는 '{kind}'으로 등록돼 있습니다."
    else:
        intro += " 동반 가능한 구역 구분은 등록돼 있지 않으니 방문 전에 확인하세요."
    if r.get("acmpySize"):
        intro += f" 동반 조건: {r['acmpySize']}."
    intro += f" {city}에는 이곳을 포함해 반려동물 동반 장소가 {same_city}곳 있습니다."
    desc = esc(re.sub(r"\s+", " ", f"{city} {name} 반려동물 동반 조건과 위치. {intro}"))[:155]
    table = "".join(f'<tr><th style="text-align:left;vertical-align:top;padding:8px 12px 8px 0;white-space:nowrap;">{k}</th>'
                    f'<td style="padding:8px 0;line-height:1.7;">{multiline(v)}</td></tr>' for k, v in rows)
    cond = (f'<h2>{esc(name)} 반려동물 동반 조건</h2><table style="width:100%;border-collapse:collapse;font-size:.92rem;">{table}</table>'
            if rows else f'<h2>{esc(name)} 반려동물 동반 조건</h2><p>상세 조건이 등록돼 있지 않습니다. 방문 전에 시설에 직접 문의하세요.</p>')
    img = ""
    if r.get("image"):
        img = (f'<p><img src="{esc(https(r["image"]))}" alt="{esc(name)}" loading="lazy" '
               'style="max-width:100%;height:auto;border-radius:12px;" onerror="this.parentNode.style.display=\'none\'">'
               '<br><small>사진: 한국관광공사</small></p>')
    maps = ""
    c = coords(r)
    if c:
        maps = (f'<p><a href="https://map.kakao.com/link/map/{quote(name)},{c[0]},{c[1]}">카카오맵에서 보기</a> · '
                f'<a href="https://map.kakao.com/link/to/{quote(name)},{c[0]},{c[1]}">길찾기 →</a></p>')
    tel = f"<p>전화: {esc(r['tel'])}</p>" if r.get("tel") else ""
    near = ""
    if nearby:
        items = "".join(f'<li style="margin:6px 0;"><a href="{n["id"]}.html">{esc(n["title"])}</a> — {esc(n["category"])}, '
                        f'{esc(n["city"])} · 직선거리 {dist:.1f}km</li>' for dist, n in nearby)
        near = f'<h2>{esc(name)} 근처 반려동물 동반 장소</h2><ul>{items}</ul>'
    links = [f'<a href="../지역/{esc(region)}/{esc(city)}.html">{esc(city)} 동반 장소 전체</a>',
             f'<a href="../지역/{esc(region)}.html">{esc(short)} 동반 장소</a>']
    if os.path.exists(os.path.join(DOCS, "분류", cat, region, f"{city}.html")):
        links.append(f'<a href="../분류/{cat}/{esc(region)}/{esc(city)}.html">{esc(city)} {ac.label(cat)}</a>')
    elif os.path.exists(os.path.join(DOCS, "분류", cat, f"{region}.html")):
        links.append(f'<a href="../분류/{cat}/{esc(region)}.html">{esc(short)} {ac.label(cat)}</a>')
    ld = json.dumps({"@context": "https://schema.org", "@type": "Place", "name": name, "url": url,
                     "address": {"@type": "PostalAddress", "streetAddress": addr, "addressCountry": "KR"},
                     **({"geo": {"@type": "GeoCoordinates", "latitude": c[0], "longitude": c[1]}} if c else {})},
                    ensure_ascii=False).replace("</", "<\\/")
    title = f"{name} 반려견 동반 — {short} {city} {cat} | 우아펫"
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{desc}">
  <meta name="keywords" content="{esc(name)} 애견동반,{esc(name)} 강아지,{esc(city)} 반려견 동반 {esc(cat)}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  {g.HEAD_STYLE}
  <link rel="stylesheet" href="../css/style.css">
  <script type="application/ld+json">{ld}</script>
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <a href="../" class="site-logo"><span class="logo-icon">🐾</span><span class="logo-text">우아펫</span></a>
    <nav class="header-nav">
      <a href="../">동반여행지 찾기</a>
      <a href="../지역/" class="active-nav">지역별</a>
      <a href="https://wooahouse.com" target="_blank" rel="noopener">WooaHouse →</a>
    </nav>
  </div>
<script src="../js/wooa-sites-bar.js"></script>
<script src="../js/ad-dev-placeholder.js"></script>
</header>

<section class="region-hero">
  <nav class="breadcrumb-hero">
    <a href="../">홈</a> <span>›</span> <a href="../지역/{esc(region)}.html">{esc(region)}</a> <span>›</span>
    <a href="../지역/{esc(region)}/{esc(city)}.html">{esc(city)}</a> <span>›</span> <span>{esc(name)}</span>
  </nav>
  <h1>🐾 {esc(name)} 반려동물 동반 안내</h1>
  <p class="sub">{g.CATEGORY_ICON.get(cat, "📍")} {esc(cat)} · {esc(addr)}</p>
</section>

<div class="tab-bottom-ad">
  <ins class="adsbygoogle" style="display:inline-block;width:728px;max-width:100%;height:90px"
       data-ad-client="ca-pub-6464921081676309" data-ad-slot="7080296704"></ins>
</div>

<div class="region-layout">
  <div class="region-list-col">
    <section class="seo-section">
      <p>{esc(intro)}</p>
      {img}
      {cond}
      <h2>위치</h2><p>{esc(addr)}</p>{tel}{maps}
      <h2>{esc(cat)} 방문 전 확인할 것</h2><p>{GUIDE.get(cat, GUIDE["관광지"])}</p>
      {near}
      <p>{" · ".join(links)}</p>
      <p><small>정보는 한국관광공사 반려동물 동반여행 서비스 기준이며, 동반 정책은 시설 사정에 따라 바뀔 수 있습니다.</small></p>
    </section>
  </div>
  <div class="region-aside">
    <div class="mid-ad" style="min-height:600px;">
      <div class="ad-label">📢 광고</div>
      <ins class="adsbygoogle" style="display:inline-block;width:300px;height:600px"
           data-ad-client="ca-pub-6464921081676309" data-ad-slot="6255378195"></ins>
    </div>
  </div>
</div>

{g.COUPANG_HTML}
{ac.RELATED}
<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-grid">
      <div class="footer-col"><p class="footer-logo">🐾 우아펫</p><p>전국 반려동물 동반여행지 정보<br>설치 불필요 · 로그인 불필요</p><a href="https://wooahouse.com" target="_blank" style="color:var(--primary);margin-top:8px;display:inline-block;">wooahouse.com →</a></div>
      <div class="footer-col"><p class="footer-heading">정보</p><a href="../privacy.html">개인정보처리방침</a><a href="../">메인으로</a></div>
    </div>
    <div class="footer-bottom"><p>&copy; 2026 WooaHouse. All rights reserved.</p><p>데이터 출처: 한국관광공사 반려동물 동반여행 서비스</p></div>
{g.COUPANG_DISCLOSURE}  </div>
</footer>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6464921081676309" crossorigin="anonymous"></script>
<script>document.querySelectorAll('ins.adsbygoogle').forEach(function(){{(adsbygoogle=window.adsbygoogle||[]).push({{}});}});</script>
</body>
</html>"""


def run():
    records = g.raw
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    by_city = defaultdict(list)
    for r in records:
        by_city[(r["region"], r["city"])].append(r)
    pts = [(coords(r), r) for r in records if coords(r)]
    urls = []
    for r in records:
        c = coords(r)
        nearby = []
        if c:
            nearby = sorted(((km(c, p), n) for p, n in pts if n["id"] != r["id"]), key=lambda x: x[0])[:8]
        with open(os.path.join(OUT, f"{r['id']}.html"), "w", encoding="utf-8") as f:
            f.write(page(r, nearby, len(by_city[(r["region"], r["city"])])))
        urls.append(f"장소/{r['id']}.html")

    # 시군구 페이지에 상세 링크(검색엔진이 따라갈 수 있는 정적 링크)
    patched = 0
    for (rg, ct), lst in by_city.items():
        p = os.path.join(DOCS, "지역", rg, f"{ct}.html")
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read()
        s = re.sub(re.escape(MARK_A) + r".*?" + re.escape(MARK_B) + r"\n?", "", s, flags=re.S)
        items = "".join(f'<li><a href="../../장소/{r["id"]}.html">{esc(r["title"])}</a> ({esc(r["category"])})</li>'
                        for r in sorted(lst, key=lambda x: x["title"]))
        block = f'{MARK_A}<section class="seo-section"><h2>{esc(ct)} 장소별 동반 조건</h2><ul>{items}</ul></section>{MARK_B}\n'
        anchor = '<div class="crosslink-box">'
        if anchor in s:
            s = s.replace(anchor, block + anchor, 1)
        else:
            s = s.replace("<footer", block + "<footer", 1)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        patched += 1

    sp = os.path.join(DOCS, "sitemap.xml")
    s = open(sp, encoding="utf-8").read()
    s = re.sub(r"  <url><loc>[^<]*/장소/[^<]*</loc>.*?</url>\n", "", s)
    add = "".join(f"  <url><loc>{BASE_URL}/{u}</loc><changefreq>monthly</changefreq><priority>0.6</priority></url>\n" for u in urls)
    with open(sp, "w", encoding="utf-8") as f:
        f.write(s.replace("</urlset>", add + "</urlset>"))
    print(f"장소 상세 {len(urls)}개, 시군구 페이지 링크 {patched}개")


if __name__ == "__main__":
    run()
