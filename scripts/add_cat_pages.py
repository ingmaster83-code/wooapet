#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wooapet 분류×지역 페이지 추가 (기존 docs에 덧붙임, 재실행해도 같은 결과).

URL: 분류/{cat}.html · 분류/{cat}/{시도}.html · 분류/{cat}/{시도}/{시군구}.html
     분류/전구역동반.html · 분류/전구역동반/{시도}.html
기존 시도·시군구·메인 페이지에는 마커 구간으로 링크를 넣고, sitemap에 새 주소를 덧붙인다.
"""
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_pages as g  # noqa: E402

DOCS = g.DOCS
BASE_URL = "https://wooapet.wooahouse.com"
MIN_ITEMS = 3
MAX_STATIC = 12

PHRASE = {
    "관광지": ("반려견 동반 관광지", "반려견과 함께 갈 수 있는 관광지"),
    "음식점": ("강아지 동반 식당", "강아지와 함께 들어갈 수 있는 식당·카페"),
    "숙박": ("반려견 동반 숙소", "반려견과 함께 묵을 수 있는 숙소·애견펜션"),
    "레포츠": ("반려견 동반 레포츠", "반려견과 함께 즐길 수 있는 레포츠·체험"),
    "문화시설": ("반려견 동반 문화시설", "반려견과 함께 갈 수 있는 문화시설"),
}
ALL_KEY = "전구역동반"
ALL_PHRASE = ("전구역 동반가능 장소", "시설 전체에 반려동물이 함께 들어갈 수 있는 장소")

MARK_A = "<!-- cat-links:start -->"
MARK_B = "<!-- cat-links:end -->"
REL_MARK = "<!-- crosslinks-2026-11 -->"

records = g.raw
SHORT = g.REGION_SHORT


def extract_related():
    p = os.path.join(DOCS, "지역", "서울특별시", "강남구.html")
    if not os.path.exists(p):
        return ""
    s = open(p, encoding="utf-8").read()
    m = re.search(re.escape(REL_MARK) + r".*?</section>", s, re.S)
    return m.group(0) if m else ""


RELATED = extract_related()


def esc(s):
    return g.esc(s)


def static_list(recs):
    rows = []
    for r in recs[:MAX_STATIC]:
        extra = r.get("acmpyType") or ""
        size = (r.get("acmpySize") or "").strip()
        if len(size) > 40:
            size = size[:40] + "…"
        bits = [b for b in (extra, size) if b]
        tail = f" — {esc(' · '.join(bits))}" if bits else ""
        rows.append(f"<li><strong>{esc(r['title'])}</strong> ({esc(r['category'])}) {esc(r['addr'])}{tail}</li>")
    return "<ul>" + "".join(rows) + "</ul>"


def pick(cat_key, recs):
    if cat_key == ALL_KEY:
        return [r for r in recs if r.get("acmpyType") == "전구역 동반가능"]
    return [r for r in recs if r["category"] == cat_key]


def page_html(depth, rel_path, cat_key, region, city, recs, parent_links, sibling_links):
    up = "../" * depth
    short = SHORT.get(region, region) if region else ""
    kw, longphrase = ALL_PHRASE if cat_key == ALL_KEY else PHRASE[cat_key]
    place = city if city else (short if region else "전국")
    count = len(recs)
    title_core = f"{place} {kw} {count}곳"
    full_place = f"{region} {city}" if city else (region or "전국")
    n_all = sum(1 for r in recs if r.get("acmpyType") == "전구역 동반가능")
    n_part = sum(1 for r in recs if r.get("acmpyType") == "일부구역 동반가능")
    cities = sorted({r["city"] for r in recs})
    stat = f"전구역 동반가능 {n_all}곳, 일부구역 동반가능 {n_part}곳"
    if not city and region:
        stat += f", {len(cities)}개 시·군·구에 분포"
    rec_sorted = sorted(recs, key=lambda r: (r.get("acmpyType") != "전구역 동반가능", r["city"], r["title"]))
    cat_label = "" if cat_key == ALL_KEY else cat_key
    tabs = f'<button class="tab-btn active" data-tab="전체">전체 <span class="tab-cnt">{count}</span></button>'
    if cat_key == ALL_KEY:
        counts = defaultdict(int)
        for r in recs:
            counts[r["category"]] += 1
        for c in g.CATEGORIES:
            if counts[c]:
                tabs += f'<button class="tab-btn" data-tab="{esc(c)}">{g.CATEGORY_ICON[c]} {esc(c)} <span class="tab-cnt">{counts[c]}</span></button>'
    url = f"{BASE_URL}/{rel_path}"
    desc = f"{esc(full_place)} {esc(longphrase)} {count}곳. {stat}. 장소별 동반 조건과 주소를 확인하세요."
    crumbs = " <span>›</span> ".join(parent_links + [f"<span>{esc(place)}</span>"])
    sib = ""
    if sibling_links:
        sib = ('<section class="seo-section"><h2>함께 보면 좋은 목록</h2><p>'
               + " · ".join(sibling_links) + "</p></section>")
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title_core)} | 우아펫</title>
  <meta name="description" content="{desc}">
  <meta name="keywords" content="{esc(place)} {esc(kw)},{esc(place)} 반려동물 동반,{esc(place)} 강아지 동반 {esc(cat_label)}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{esc(title_core)} | 우아펫">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  <meta name="twitter:card" content="summary">
  {g.HEAD_STYLE}
  <link rel="stylesheet" href="{up}css/style.css">
  <script type="application/ld+json">
  {{"@context":"https://schema.org","@type":"CollectionPage",
   "name":"{esc(title_core)}","url":"{url}",
   "description":"{desc}"}}
  </script>
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <a href="{up}" class="site-logo"><span class="logo-icon">🐾</span><span class="logo-text">우아펫</span></a>
    <nav class="header-nav">
      <a href="{up}">동반여행지 찾기</a>
      <a href="{up}지역/" class="active-nav">지역별</a>
      <a href="https://wooahouse.com" target="_blank" rel="noopener">WooaHouse →</a>
    </nav>
    <button class="mobile-menu-btn" aria-label="메뉴">☰</button>
  </div>
<script src="{up}js/wooa-sites-bar.js"></script>
<script src="{up}js/ad-dev-placeholder.js"></script>
</header>

<section class="region-hero">
  <nav class="breadcrumb-hero">
    <a href="{up}">홈</a> <span>›</span> {crumbs}
  </nav>
  <h1>🐾 {esc(place)} {esc(kw)}</h1>
  <p class="sub">{count}곳 — {esc(stat)}</p>
  <p class="keywords">{esc(place)} {esc(kw)} · {esc(place)} 반려동물 동반 · {esc(full_place)} 강아지와 함께</p>
  <div class="region-search-bar">
    <input type="text" id="regionSearchInput" placeholder="장소명 또는 주소 검색">
    <button id="regionSearchBtn">검색</button>
  </div>
</section>

<div class="tab-bar">
  <div class="tab-inner">
    {tabs}
  </div>
</div>

<div class="tab-bottom-ad">
  <ins class="adsbygoogle" style="display:inline-block;width:728px;max-width:100%;height:90px"
       data-ad-client="ca-pub-6464921081676309" data-ad-slot="7080296704"></ins>
</div>

<div class="region-layout">
  <div class="region-list-col">
    <div class="result-header">
      <div class="result-count">총 <strong id="listCount">{count}</strong>곳</div>
      <a href="{up}" class="result-back">← 전국 검색</a>
    </div>
    <div id="parkingList"></div>
    <div id="loadMore" style="text-align:center;margin:20px 0;display:none;">
      <button id="loadMoreBtn" style="padding:10px 28px;background:var(--primary);color:#fff;border-radius:8px;font-size:.9rem;font-weight:600;">더 보기</button>
    </div>
  </div>
  <div class="region-aside">
    <div class="mid-ad" style="min-height:600px;">
      <div class="ad-label">📢 광고</div>
      <ins class="adsbygoogle" style="display:inline-block;width:300px;height:600px"
           data-ad-client="ca-pub-6464921081676309" data-ad-slot="6255378195"></ins>
    </div>
  </div>
</div>

<section class="seo-section">
  <h2>{esc(place)} {esc(kw)} 안내</h2>
  <p>{esc(full_place)}에서 {esc(longphrase)}은(는) 총 {count}곳입니다. {esc(stat)}입니다.
  같은 반려동물 동반 장소라도 입장 가능한 구역과 견종·크기 제한, 목줄·이동장 요구 사항이 시설마다 다르니
  방문 전에 각 장소의 동반 조건을 꼭 확인하세요.</p>
  <h3>주요 장소 요약</h3>
  {static_list(rec_sorted)}
</section>
{sib}
<div class="crosslink-box">
  <a href="https://wooatown.wooahouse.com/지역/{esc(short or '서울')}.html" target="_blank" rel="noopener" class="crosslink-link">
    🏠 {esc(short or '서울')} 다른 생활정보 보기 (우아동네) →
  </a>
</div>

{g.COUPANG_HTML}
{RELATED}
<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-grid">
      <div class="footer-col"><p class="footer-logo">🐾 우아펫</p><p>전국 반려동물 동반여행지 정보<br>설치 불필요 · 로그인 불필요</p><a href="https://wooahouse.com" target="_blank" style="color:var(--primary);margin-top:8px;display:inline-block;">wooahouse.com →</a></div>
      <div class="footer-col"><p class="footer-heading">정보</p><a href="{up}privacy.html">개인정보처리방침</a><a href="{up}">메인으로</a></div>
    </div>
    <div class="footer-bottom"><p>&copy; 2026 WooaHouse. All rights reserved.</p><p>데이터 출처: 한국관광공사 반려동물 동반여행 서비스</p></div>
{g.COUPANG_DISCLOSURE}  </div>
</footer>

<script src="{up}js/config.js"></script>
<script>
  const PET_RECORDS = {json.dumps(rec_sorted, ensure_ascii=False)};
  const REGION_NAME = '{esc(place)}';
  const REGION_SHORT = '{esc(place)}';
</script>
<script src="{up}js/region.js"></script>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6464921081676309" crossorigin="anonymous"></script>
<script>document.querySelectorAll('ins.adsbygoogle').forEach(function(){{(adsbygoogle=window.adsbygoogle||[]).push({{}});}});</script>
</body>
</html>"""


def write(rel, html):
    p = os.path.join(DOCS, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(html)


def label(cat_key):
    return ALL_PHRASE[0] if cat_key == ALL_KEY else PHRASE[cat_key][0]


def run():
    cat_keys = list(PHRASE.keys()) + [ALL_KEY]
    # 그룹 수집
    nat = {}
    reg = {}
    cty = {}
    for ck in cat_keys:
        rs = pick(ck, records)
        if len(rs) >= MIN_ITEMS:
            nat[ck] = rs
        by_r = defaultdict(list)
        by_c = defaultdict(list)
        for r in rs:
            by_r[r["region"]].append(r)
            by_c[(r["region"], r["city"])].append(r)
        for k, v in by_r.items():
            if len(v) >= MIN_ITEMS:
                reg[(ck, k)] = v
        for k, v in by_c.items():
            if len(v) >= MIN_ITEMS:
                cty[(ck, k[0], k[1])] = v

    urls = []
    for ck, rs in nat.items():
        rel = f"분류/{ck}.html"
        sib = [f'<a href="{o}.html">{label(o)} {len(nat[o])}곳</a>' for o in nat if o != ck]
        write(rel, page_html(1, rel, ck, None, None, rs, ['<a href="../지역/">지역별</a>'], sib))
        urls.append(rel)
    for (ck, rg), rs in reg.items():
        rel = f"분류/{ck}/{rg}.html"
        short = SHORT.get(rg, rg)
        sib = [f'<a href="../{o}/{rg}.html">{short} {label(o)}</a>' for o in cat_keys if o != ck and (o, rg) in reg]
        sib += [f'<a href="../../지역/{rg}/{c}.html">{c} 전체</a>' for c in sorted({r["city"] for r in rs})][:12]
        parents = [f'<a href="../../지역/{esc(rg)}.html">{esc(rg)}</a>', f'<a href="../{ck}.html">{label(ck)}</a>' if ck in nat else ""]
        parents = [p for p in parents if p]
        write(rel, page_html(2, rel, ck, rg, None, rs, parents, sib))
        urls.append(rel)
    for (ck, rg, ct), rs in cty.items():
        rel = f"분류/{ck}/{rg}/{ct}.html"
        sib = [f'<a href="../../{o}/{rg}/{ct}.html">{ct} {label(o)}</a>' for o in cat_keys if o != ck and (o, rg, ct) in cty]
        sib.append(f'<a href="../../../지역/{rg}/{ct}.html">{ct} 반려동물 동반여행지 전체</a>')
        parents = [f'<a href="../../../지역/{esc(rg)}.html">{esc(rg)}</a>']
        if (ck, rg) in reg:
            parents.append(f'<a href="../{esc(rg)}.html">{esc(SHORT.get(rg, rg))} {label(ck)}</a>')
        write(rel, page_html(3, rel, ck, rg, ct, rs, parents, sib))
        urls.append(rel)

    # 기존 페이지 링크 구간 삽입
    def chip(href, text):
        return (f'<a href="{href}" style="display:inline-block;padding:6px 12px;margin:3px;border:1px solid rgba(128,128,128,.35);'
                f'border-radius:999px;font-size:.88rem;text-decoration:none;color:inherit">{esc(text)}</a>')

    def block(title, chips):
        if not chips:
            return ""
        return (f'{MARK_A}<section class="seo-section"><h2>{esc(title)}</h2><div>{"".join(chips)}</div></section>{MARK_B}\n')

    def patch(path, html_block):
        if not os.path.exists(path):
            return False
        s = open(path, encoding="utf-8").read()
        s = re.sub(re.escape(MARK_A) + r".*?" + re.escape(MARK_B) + r"\n?", "", s, flags=re.S)
        if not html_block:
            open(path, "w", encoding="utf-8").write(s)
            return False
        if REL_MARK in s:
            s = s.replace(REL_MARK, html_block + REL_MARK, 1)
        elif "<footer" in s:
            s = s.replace("<footer", html_block + "<footer", 1)
        else:
            return False
        open(path, "w", encoding="utf-8").write(s)
        return True

    patched = 0
    chips = [chip(f"분류/{ck}.html", f"{label(ck)} {len(rs)}곳") for ck, rs in nat.items()]
    if patch(os.path.join(DOCS, "index.html"), block("분류별 반려동물 동반 장소", chips)):
        patched += 1
    for rg in sorted({k[1] for k in reg}):
        chips = [chip(f"../분류/{ck}/{rg}.html", f"{SHORT.get(rg, rg)} {label(ck)} {len(rs)}곳")
                 for (ck, r2), rs in reg.items() if r2 == rg]
        if patch(os.path.join(DOCS, "지역", f"{rg}.html"), block(f"{SHORT.get(rg, rg)} 분류별 동반 장소", chips)):
            patched += 1
    pairs = sorted({(k[1], k[2]) for k in cty})
    for rg, ct in pairs:
        chips = [chip(f"../../분류/{ck}/{rg}/{ct}.html", f"{ct} {label(ck)} {len(rs)}곳")
                 for (ck, r2, c2), rs in cty.items() if r2 == rg and c2 == ct]
        if patch(os.path.join(DOCS, "지역", rg, f"{ct}.html"), block(f"{ct} 분류별 동반 장소", chips)):
            patched += 1

    # sitemap
    sp = os.path.join(DOCS, "sitemap.xml")
    s = open(sp, encoding="utf-8").read()
    s = re.sub(r"  <url><loc>[^<]*/분류/[^<]*</loc>.*?</url>\n", "", s)
    add = "".join(
        f"  <url><loc>{BASE_URL}/{u}</loc><changefreq>weekly</changefreq><priority>0.7</priority></url>\n" for u in urls
    )
    s = s.replace("</urlset>", add + "</urlset>")
    open(sp, "w", encoding="utf-8").write(s)
    print(f"분류 페이지 {len(urls)}개 (전국 {len(nat)}, 시도 {len(reg)}, 시군구 {len(cty)}), 기존 페이지 링크 패치 {patched}개")


if __name__ == "__main__":
    run()
    sys.modules.setdefault("add_cat_pages", sys.modules[__name__])
    import add_detail_pages
    add_detail_pages.run()
