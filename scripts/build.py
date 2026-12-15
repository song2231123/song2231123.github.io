#!/usr/bin/env python3
"""정적 블로그 빌드 스크립트 (의존성 0개, 파이썬 3.8+).

사용법
------
  python3 scripts/build.py                 # content/posts/*.md -> posts/*.html + index + sitemap + feed
  python3 scripts/build.py --new "제목" --category coin    # 새 글 초안 파일 생성
  python3 scripts/build.py --clean         # posts/*.html 삭제 후 재생성

새 글은 content/posts/ 에 .md 파일을 만들고(또는 --new) 머리말(front matter)만 채운 뒤
빌드 한 번이면 끝입니다.

수익화 설정
----------
scripts/monetize.json 한 파일에 값만 넣으면 광고·제휴 코드가 자동으로 들어갑니다.
  · adsense_client + ad_slot_*  → 애드센스 스크립트·광고 유닛(글 위·글 아래·목록 위)
  · coupang_partners_id         → 푸터의 쿠팡 파트너스 표준 고지
  · affiliate_links             → [문구](aff:이름) 짧은 링크
값을 비워 두면 광고 관련 마크업은 전혀 출력되지 않습니다(빈 자리도 남기지 않음).
"""

import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content" / "posts"
POSTS_DIR = ROOT / "posts"

CONFIG = {
    # ── 기본 정보 ────────────────────────────────────────────────────────────
    "site_title": "송의 인사이트 & 리뷰 노트",
    "site_tagline": "숫자로 정리하는 코인 시장, 직접 비교하는 생활 상품",
    "site_description": "코인 시장 흐름을 숫자로 정리하고, 생활 속 상품을 조건별로 비교하는 블로그입니다.",
    "base_url": "https://song2231123.github.io",   # 끝에 / 없이
    "author": "송",
    "lang": "ko",
    # ── 수익화: Google AdSense ───────────────────────────────────────────────
    # 실제 값은 scripts/monetize.json 에서 넣습니다(빌드할 때 아래 값에 덮어씀).
    # 1) AdSense 승인 후 "ca-pub-0000000000000000" 형태의 게시자 ID를 넣습니다.
    # 2) 광고 단위를 만들고 각 자리의 data-ad-slot 숫자를 넣습니다(비우면 그 자리는 표시 안 됨).
    "adsense_client": "",          # 예: "ca-pub-1234567890123456"
    "ad_slot_article_top": "",     # 예: "1234567890"  (글 본문 위)
    "ad_slot_article_bottom": "",  # 예: "2345678901"  (글 본문 아래)
    "ad_slot_index": "",           # 예: "0987654321"  (홈 글 목록 위)
    "show_ad_placeholders": False, # True 면 승인 전에도 광고 자리(회색 박스)를 보여 줍니다
    # ── 수익화: 제휴(어필리에이트) 고지 ──────────────────────────────────────
    "ads_notice": (
        "이 블로그는 Google AdSense 광고를 게재할 수 있습니다. 광고는 글 내용과 무관하게 "
        "자동으로 선택되며, 광고 수익은 블로그 운영에 사용됩니다."
    ),
    "affiliate_notice": (
        "이 블로그에는 제휴 마케팅 링크가 포함될 수 있습니다. 링크를 통해 구매하시면 "
        "블로그 운영자가 일정액의 수수료를 받을 수 있으며, 구매 가격은 달라지지 않습니다."
    ),
    "affiliate_notice_url": "/about.html#affiliate",
    "coupang_partners_id": "",     # 쿠팡 파트너스 아이디(AF...) — 넣으면 푸터에 표준 고지가 붙습니다
    "affiliate_links": {},          # {"핸들커버": "https://link.coupang.com/a/abcdEF"}
    # ── 외부 링크 ───────────────────────────────────────────────────────────
    "github_url": "https://github.com/song2231123",
}

# ── 수익화 설정 파일 ──────────────────────────────────────────────────────────
# scripts/monetize.json 만 고치면 됩니다. 없거나 형식이 깨져 있으면 기본값(광고 없음)으로 빌드합니다.
MONETIZE_FILE = ROOT / "scripts" / "monetize.json"
MONETIZE_TEXT_KEYS = (
    "adsense_client",
    "ad_slot_article_top",
    "ad_slot_article_bottom",
    "ad_slot_index",
    "coupang_partners_id",
)


# 쿠팡 파트너스가 요구하는 표준 고지 문구(문구는 그대로 두세요)
COUPANG_NOTICE = (
    "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
)


def load_monetize(cfg=None):
    """scripts/monetize.json 의 값을 CONFIG 에 덮어쓴다(값이 비면 기본값 유지)."""
    cfg = CONFIG if cfg is None else cfg
    if not MONETIZE_FILE.exists():
        return cfg
    try:
        data = json.loads(MONETIZE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"! scripts/monetize.json 을 읽지 못했습니다({e}) — 광고 없이 빌드합니다.", file=sys.stderr)
        return cfg
    if not isinstance(data, dict):
        print("! scripts/monetize.json 이 JSON 객체가 아닙니다 — 광고 없이 빌드합니다.", file=sys.stderr)
        return cfg
    for key in MONETIZE_TEXT_KEYS:
        if key in data and data[key] is not None:
            cfg[key] = str(data[key]).strip()
    links = data.get("affiliate_links")
    if isinstance(links, dict):
        cfg["affiliate_links"] = {
            str(k).strip(): str(v).strip() for k, v in links.items() if str(v).strip()
        }
    return cfg


load_monetize()


# 카테고리: slug -> (표시 이름, 영문 라벨)
CATEGORIES = {
    "coin": ("코인 인사이트", "COIN"),
    "review": ("상품 리뷰", "REVIEW"),
    "etc": ("기타", "ETC"),
}

DISCLAIMERS = {
    "invest": (
        "이 글은 정보 제공을 목적으로 작성된 시장 정리이며, 특정 코인의 매수·매도를 권유하는 "
        "투자 자문이 아닙니다. 가격과 지표는 글에 적힌 기준 시각의 값이고 이후 달라질 수 있습니다. "
        "가상자산 투자는 원금 손실 위험이 있으므로 모든 판단과 책임은 투자자 본인에게 있습니다."
    ),
    "affiliate": (
        "이 글은 특정 판매처의 구매를 권유하지 않습니다. 가격은 글에 적힌 시점에 공개된 판매 "
        "페이지에서 확인한 값이며, 판매처 사정에 따라 달라질 수 있습니다."
    ),
}

NAV = [
    ("/", "홈"),
    ("/category/coin.html", "코인 인사이트"),
    ("/category/review.html", "상품 리뷰"),
    ("/about.html", "소개"),
]

MONTH_KO = None


# ────────────────────────────────────────────────────────────── 유틸 ──
def esc(s: str) -> str:
    return html.escape(s, quote=True)


def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def parse_front_matter(raw: str):
    """아주 단순한 YAML 머리말 파서(문자열/숫자/리스트만)."""
    if not raw.startswith("---"):
        return {}, raw
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return {}, raw
    head, body = parts[1], parts[2]
    meta = {}
    for line in head.splitlines():
        line = line.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key, val = key.strip(), val.strip()
        if val.startswith("[") and val.endswith("]"):
            items = [x.strip().strip("'\"") for x in val[1:-1].split(",")]
            meta[key] = [x for x in items if x]
        else:
            meta[key] = val.strip("'\"")
    return meta, body


def slug_of(path: Path) -> str:
    return re.sub(r"\.md$", "", path.name)


def reading_minutes(text: str) -> int:
    chars = len(re.sub(r"\s+", "", text))
    return max(1, round(chars / 500))


def fmt_date(d: str) -> str:
    try:
        return dt.date.fromisoformat(d).strftime("%Y년 %m월 %d일").replace(" 0", " ")
    except Exception:
        return d


def fmt_short(d: str) -> str:
    try:
        x = dt.date.fromisoformat(d)
        return f"{x.year}.{x.month:02d}.{x.day:02d}"
    except Exception:
        return d


# ──────────────────────────────────────────────────────── 마크다운 ──
INLINE_CODE = re.compile(r"`([^`]+)`")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
ITALIC = re.compile(r"(?<![\*\w])\*([^*\n]+)\*(?!\*)")
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")

# 제휴 링크로 보는 도메인 — 검색엔진 가이드에 맞춰 rel="sponsored nofollow" 를 붙입니다.
AFFILIATE_HOSTS = (
    "coupang.com", "coupa.ng",
    "smartstore.naver.com", "brand.naver.com", "shopping.naver.com",
)
UNRESOLVED_AFFILIATE = set()  # 빌드 끝에 경고로 알립니다


def _host(url: str) -> str:
    m = re.match(r"^https?://([^/?#]+)", url, re.I)
    h = (m.group(1) if m else "").lower()
    return h[4:] if h.startswith("www.") else h


def is_affiliate_url(url: str) -> bool:
    h = _host(url)
    return any(h == d or h.endswith("." + d) for d in AFFILIATE_HOSTS)


def link_html(label_html: str, url: str, cfg=CONFIG) -> str:
    """내부 링크는 그대로, 외부·제휴 링크는 rel 표시.

    [문구](aff:이름) 은 scripts/monetize.json 의 affiliate_links 에서 주소를 찾습니다.
    등록되지 않은 이름이면 링크를 만들지 않고 문구만 남깁니다(깨진 링크 방지).
    """
    if url.startswith("aff:"):
        key = url[4:].strip()
        url = (cfg.get("affiliate_links") or {}).get(key, "").strip()
        if not url:
            UNRESOLVED_AFFILIATE.add(key or "(이름 없음)")
            return f'<span class="aff-pending">{label_html}</span>'
    external = bool(re.match(r"^https?://", url, re.I))
    rel = []
    if is_affiliate_url(url):
        rel += ["sponsored", "nofollow"]
    if external:
        rel.append("noopener")
    attrs = f' rel="{" ".join(rel)}"' if rel else ""
    return f'<a href="{esc(url)}"{attrs}>{label_html}</a>'


def inline(text: str, cfg=CONFIG) -> str:
    codes = []

    def keep_code(m):
        codes.append(m.group(1))
        return f"\x00{len(codes)-1}\x00"

    text = INLINE_CODE.sub(keep_code, text)
    text = esc(text)
    text = BOLD.sub(r"<strong>\1</strong>", text)
    text = ITALIC.sub(r"<em>\1</em>", text)
    text = LINK.sub(lambda m: link_html(m.group(1), m.group(2), cfg), text)
    text = re.sub(r"\x00(\d+)\x00", lambda m: "<code>" + esc(codes[int(m.group(1))]) + "</code>", text)
    return text


def md_to_html(md: str) -> str:
    lines = md.replace("\r\n", "\n").split("\n")
    out, i, n = [], 0, len(lines)

    def is_table_start(idx):
        return (idx + 1 < n and lines[idx].strip().startswith("|")
                and re.match(r"^\s*\|[\s:\-\|]+\|\s*$", lines[idx + 1] or ""))

    while i < n:
        line = lines[i]
        s = line.strip()

        # 코드 블록
        if s.startswith("```"):
            lang = s[3:].strip()
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{esc(lang)}"' if lang else ""
            out.append(f"<pre><code{cls}>" + esc("\n".join(buf)) + "</code></pre>")
            continue

        # 콜아웃 :::note 제목 ... :::
        if s.startswith(":::"):
            spec = s[3:].strip()
            first, _, rest = spec.partition(" ")
            if first in ("note", "tip", "warn"):
                kind, title = first, rest.strip()
            else:
                kind, title = "note", spec
            i += 1
            buf = []
            while i < n and lines[i].strip() != ":::":
                buf.append(lines[i])
                i += 1
            i += 1
            inner = md_to_html("\n".join(buf))
            head = f'<p class="callout-title">{inline(title)}</p>' if title else ""
            out.append(f'<div class="callout callout-{esc(kind)}">{head}{inner}</div>')
            continue

        # 표
        if is_table_start(i):
            header = [c.strip() for c in s.strip("|").split("|")]
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            th = "".join(f"<th>{inline(c)}</th>" for c in header)
            trs = []
            for r in rows:
                tds = "".join(f"<td>{inline(c)}</td>" for c in r)
                trs.append(f"<tr>{tds}</tr>")
            out.append('<div class="table-wrap"><table><thead><tr>' + th + "</tr></thead><tbody>"
                       + "".join(trs) + "</tbody></table></div>")
            continue

        # 제목
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            lvl = min(max(len(m.group(1)), 2), 6)  # 본문 제목은 h2 부터(글 제목이 h1)
            out.append(f"<h{lvl}>{inline(m.group(2).strip())}</h{lvl}>")
            i += 1
            continue

        # 구분선
        if re.match(r"^(-{3,}|\*{3,})$", s):
            out.append("<hr>")
            i += 1
            continue

        # 인용
        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            out.append("<blockquote>" + md_to_html("\n".join(buf)) + "</blockquote>")
            continue

        # 목록
        if re.match(r"^([-*]|\d+\.)\s+", s):
            ordered = bool(re.match(r"^\d+\.\s+", s))
            tag = "ol" if ordered else "ul"
            items = []
            while i < n and re.match(r"^([-*]|\d+\.)\s+", lines[i].strip()):
                item = re.sub(r"^([-*]|\d+\.)\s+", "", lines[i].strip())
                m_task = re.match(r"^\[([ xX])\]\s*(.*)$", item)
                if m_task:
                    done = " done" if m_task.group(1).lower() == "x" else ""
                    items.append(f'<li class="task{done}"><span class="box" aria-hidden="true"></span>'
                                 f'<span>{inline(m_task.group(2))}</span></li>')
                else:
                    items.append(f"<li>{inline(item)}</li>")
                i += 1
            cls = ' class="tasks"' if any("class=\"task" in it for it in items) else ""
            out.append(f"<{tag}{cls}>" + "".join(items) + f"</{tag}>")
            continue

        # 빈 줄
        if not s:
            i += 1
            continue

        # 문단
        buf = []
        while i < n and lines[i].strip() and not re.match(
            r"^(#{1,4}\s|[-*]\s|\d+\.\s|>|\||```|:::|(-{3,}|\*{3,})$)", lines[i].strip()
        ):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")

    return "\n".join(out)


# ──────────────────────────────────────────────────────── 레이아웃 ──
def ad_block(kind: str, cfg=CONFIG) -> str:
    """광고 자리. 설정이 비어 있으면 빈 문자열(마크업 없음)."""
    client = cfg.get("adsense_client", "").strip()
    slot = cfg.get(f"ad_slot_{kind}", "").strip()
    if client and slot:
        return (
            f'\n<aside class="ad" aria-label="광고">\n'
            f'  <ins class="adsbygoogle" style="display:block" '
            f'data-ad-client="{esc(client)}" data-ad-slot="{esc(slot)}" '
            f'data-ad-format="auto" data-full-width-responsive="true"></ins>\n'
            f'  <script>(adsbygoogle = window.adsbygoogle || {{}}).push({{}});</script>\n'
            f"</aside>\n"
        )
    if cfg.get("show_ad_placeholders"):
        return '\n<aside class="ad ad-placeholder" aria-label="광고 자리">광고 영역</aside>\n'
    return "\n<!-- 광고 자리: scripts/monetize.json 의 adsense_client / ad_slot_%s 를 채우면 표시됩니다 -->\n" % kind


def asset_version(name: str) -> str:
    """assets/ 파일 내용 해시 — 캐시 무효화용 ?v= 값."""
    p = ROOT / "assets" / name
    try:
        return hashlib.sha1(p.read_bytes()).hexdigest()[:8]
    except OSError:
        return "1"


def head_html(title: str, description: str, canonical: str, cfg=CONFIG, extra: str = "") -> str:
    client = cfg["adsense_client"].strip()
    adsense_meta = f'<meta name="google-adsense-account" content="{esc(client)}">' if client else ""
    client_script = (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
        f'?client={esc(client)}" crossorigin="anonymous"></script>' if client else
        "<!-- Google AdSense: scripts/build.py 의 ADSENSE_CLIENT 에 ca-pub-... 를 넣으면 자동 삽입 -->"
    )
    return f"""<!doctype html>
<html lang="{cfg['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(cfg['site_title'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{esc(cfg['site_title'])}" href="/feed.xml">
<link rel="stylesheet" href="/assets/style.css?v={esc(asset_version('style.css'))}">
{adsense_meta}
{client_script}
{extra}</head>
<body>
<a class="skip" href="#main">본문으로 건너뛰기</a>
"""


def header_html(cfg=CONFIG, current: str = "") -> str:
    links = []
    for href, label in NAV:
        cls = ' class="on"' if current == href else ""
        links.append(f'<a href="{href}"{cls}>{esc(label)}</a>')
    return f"""<header class="site-head">
  <div class="wrap head-inner">
    <a class="brand" href="/">
      <span class="brand-mark" aria-hidden="true">송</span>
      <span class="brand-text">
        <strong>{esc(cfg['site_title'])}</strong>
        <small>{esc(cfg['site_tagline'])}</small>
      </span>
    </a>
    <nav class="site-nav" aria-label="주요 메뉴">
      {"".join(links)}
    </nav>
  </div>
</header>
"""


def footer_html(cfg=CONFIG) -> str:
    year = dt.date.today().year
    coupang = ""
    if (cfg.get("coupang_partners_id") or "").strip():
        coupang = ('<p class="affiliate-note coupang-note"><strong>쿠팡 파트너스 고지</strong> — '
                   + esc(COUPANG_NOTICE) + "</p>\n    ")
    return f"""<footer class="site-foot">
  <div class="wrap foot-inner">
    <div class="foot-main">
      <p class="foot-title">{esc(cfg['site_title'])}</p>
      <p class="foot-text">{esc(cfg['site_description'])}</p>
    </div>
    <div class="foot-links">
      <a href="/about.html">소개</a>
      <a href="/about.html#affiliate">제휴 고지</a>
      <a href="/feed.xml">RSS</a>
      <a href="{esc(cfg['github_url'])}" rel="noopener">GitHub</a>
    </div>
  </div>
  <div class="wrap foot-sub">
    <p class="affiliate-note ad-note"><strong>광고 고지</strong> — {esc(cfg['ads_notice'])}</p>
    <p class="affiliate-note"><strong>제휴 고지</strong> — {esc(cfg['affiliate_notice'])}</p>
    {coupang}<p class="copy">© {year} {esc(cfg['author'])}. 이 블로그의 글은 정보 제공을 목적으로 하며 투자 권유가 아닙니다.</p>
  </div>
</footer>
<script src="/assets/app.js?v={esc(asset_version('app.js'))}" defer></script>
</body>
</html>
"""


def badge(cat_slug: str) -> str:
    name = CATEGORIES.get(cat_slug, CATEGORIES["etc"])[0]
    return f'<span class="badge badge-{esc(cat_slug)}">{esc(name)}</span>'


# ──────────────────────────────────────────────────────── 페이지 ──
def load_posts():
    posts = []
    for path in sorted(CONTENT_DIR.glob("*.md")):
        meta, body = parse_front_matter(read_text(path))
        slug = slug_of(path)
        cat = (meta.get("category_slug") or meta.get("category") or "etc").strip()
        if cat not in CATEGORIES:
            for k, (name, _) in CATEGORIES.items():
                if name == cat:
                    cat = k
                    break
            else:
                cat = "etc"
        tags = meta.get("tags") or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]
        posts.append({
            "slug": slug,
            "title": meta.get("title", slug),
            "date": meta.get("date", "2026-01-01"),
            "description": meta.get("description", ""),
            "category": cat,
            "tags": tags,
            "disclaimer": meta.get("disclaimer", ""),
            "order": int(meta.get("order") or 0) if str(meta.get("order", "")).isdigit() else 0,
            "draft": str(meta.get("draft", "")).lower() == "true",
            "body": body,
            "html": md_to_html(body),
            "minutes": reading_minutes(body),
        })
    posts = [p for p in posts if not p["draft"]]
    posts.sort(key=lambda p: (p["date"], p["order"], p["slug"]), reverse=True)
    return posts


def card_html(p, cfg=CONFIG) -> str:
    tags = "".join(f'<span class="tag">#{esc(t)}</span>' for t in p["tags"])
    return f"""    <article class="card" data-category="{esc(p['category'])}">
      <a class="card-link" href="/posts/{esc(p['slug'])}.html">
        <div class="card-top">{badge(p['category'])}<time datetime="{esc(p['date'])}">{esc(fmt_short(p['date']))}</time></div>
        <h2 class="card-title">{esc(p['title'])}</h2>
        <p class="card-desc">{esc(p['description'])}</p>
        <div class="card-foot"><span class="read">{p['minutes']}분 읽기</span><span class="tags">{tags}</span></div>
      </a>
    </article>
"""


def render_index(posts, cfg=CONFIG) -> str:
    cards = "".join(card_html(p, cfg) for p in posts)
    latest = posts[0] if posts else None
    hero_latest = ""
    if latest:
        hero_latest = (
            f'<p class="hero-latest">최근 글 · <a href="/posts/{esc(latest["slug"])}.html">'
            f'{esc(latest["title"])}</a></p>'
        )
    cats = [("all", "전체")] + [(k, v[0]) for k, v in CATEGORIES.items() if any(p["category"] == k for p in posts)]
    chips = "".join(
        f'<button class="chip{" on" if k == "all" else ""}" data-filter="{esc(k)}" '
        f'aria-pressed="{"true" if k == "all" else "false"}">{esc(label)}</button>'
        for k, label in cats
    )
    html_out = head_html(
        f"{cfg['site_title']} — {cfg['site_tagline']}",
        cfg["site_description"],
        cfg["base_url"] + "/",
        cfg,
    )
    html_out += header_html(cfg, "/")
    html_out += f"""
<main id="main">
  <section class="hero wrap">
    <h1>{esc(cfg['site_title'])}</h1>
    <p class="lead">
      코인 시세와 지표를 매일 숫자로 정리하고, 살 만한 생활 상품은 조건과 가격으로 비교합니다.
      과장 없이 확인한 값만 적습니다.
    </p>
    {hero_latest}
  </section>
{ad_block('index', cfg)}
  <section class="wrap list-sec">
    <div class="list-head">
      <h2 class="sec-title">글 목록</h2>
      <div class="filters" role="group" aria-label="카테고리 필터">{chips}</div>
    </div>
    <div class="grid" id="grid">
{cards}    </div>
    <p class="empty" id="empty" hidden>이 카테고리에는 아직 글이 없습니다.</p>
  </section>
</main>
"""
    html_out += footer_html(cfg)
    return html_out


def render_post(p, posts, cfg=CONFIG) -> str:
    idx = posts.index(p)
    newer = posts[idx - 1] if idx > 0 else None
    older = posts[idx + 1] if idx + 1 < len(posts) else None
    nav = []
    if newer:
        nav.append(f'<a class="prev" href="/posts/{esc(newer["slug"])}.html"><span>다음 글</span>{esc(newer["title"])}</a>')
    if older:
        nav.append(f'<a class="next" href="/posts/{esc(older["slug"])}.html"><span>이전 글</span>{esc(older["title"])}</a>')
    nav_html = f'<nav class="post-nav" aria-label="글 이동">{"".join(nav)}</nav>' if nav else ""

    disc = ""
    key = p["disclaimer"].strip()
    if key and key in DISCLAIMERS:
        disc = f'\n<aside class="disclaimer"><strong>알림</strong><p>{esc(DISCLAIMERS[key])}</p></aside>\n'

    tags = "".join(f'<a class="tag" href="/category/{esc(p["category"])}.html">#{esc(t)}</a>' for t in p["tags"])

    # 쿠팡 파트너스는 대가성 문구를 글 맨 앞에도 두도록 안내합니다(제휴 글에만).
    partner_note = ""
    if p["disclaimer"].strip() == "affiliate" and (cfg.get("coupang_partners_id") or "").strip():
        partner_note = (f'\n<aside class="disclosure">{esc(COUPANG_NOTICE)}</aside>\n')

    html_out = head_html(
        f"{p['title']} — {cfg['site_title']}",
        p["description"] or cfg["site_description"],
        f"{cfg['base_url']}/posts/{p['slug']}.html",
        cfg,
    )
    html_out += header_html(cfg)
    html_out += f"""
<main id="main">
  <article class="article">
    <p class="crumbs"><a href="/">홈</a> <span aria-hidden="true">›</span> <a href="/category/{esc(p['category'])}.html">{esc(CATEGORIES[p['category']][0])}</a></p>
    <header class="article-head">
      {badge(p['category'])}
      <h1>{esc(p['title'])}</h1>
      <p class="article-meta"><time datetime="{esc(p['date'])}">{esc(fmt_date(p['date']))}</time><span class="dot">·</span>{p['minutes']}분 읽기</p>
      {f'<p class="article-desc">{esc(p["description"])}</p>' if p['description'] else ''}
    </header>
{partner_note}{ad_block('article_top', cfg)}
    <div class="prose">
      {p['html']}
    </div>
{disc}{ad_block('article_bottom', cfg)}
    {f'<div class="article-tags">{tags}</div>' if tags else ''}
    {nav_html}
    <p class="back"><a href="/">← 글 목록으로</a></p>
  </article>
</main>
"""
    html_out += footer_html(cfg)
    return html_out


def render_category(cat_slug, posts, cfg=CONFIG) -> str:
    name = CATEGORIES[cat_slug][0]
    sel = [p for p in posts if p["category"] == cat_slug]
    cards = "".join(card_html(p, cfg) for p in sel)
    body = cards if sel else '<p class="empty">아직 이 카테고리에 글이 없습니다.</p>'
    html_out = head_html(
        f"{name} — {cfg['site_title']}",
        f"{cfg['site_title']}의 {name} 글 모음입니다.",
        f"{cfg['base_url']}/category/{cat_slug}.html",
        cfg,
    )
    html_out += header_html(cfg, f"/category/{cat_slug}.html")
    html_out += f"""
<main id="main">
  <section class="wrap list-sec cat-sec">
    <h1 class="cat-title">{esc(name)}</h1>
    <p class="cat-desc">{len(sel)}편의 글</p>
    <div class="grid">
{body}    </div>
  </section>
</main>
"""
    html_out += footer_html(cfg)
    return html_out


def render_about(posts, cfg=CONFIG) -> str:
    updated = posts[0]["date"] if posts else dt.date.today().isoformat()
    coupang_about = (
        f'<p>{esc(COUPANG_NOTICE)}</p>'
        if (cfg.get("coupang_partners_id") or "").strip() else ""
    )
    body = f"""
  <article class="article">
    <header class="article-head">
      <h1>소개</h1>
      <p class="article-meta"><time datetime="{esc(updated)}">최근 업데이트 {esc(fmt_date(updated))}</time></p>
    </header>
    <div class="prose">
      <p>「{esc(cfg['site_title'])}」는 두 가지를 다룹니다.</p>
      <ul>
        <li><strong>코인 인사이트</strong> — 비트코인·이더리움·지캐시 같은 주요 코인의 가격, 등락률, 추세 지표를 기준 시각과 함께 정리합니다.</li>
        <li><strong>상품 리뷰</strong> — 계절 생활용품을 살 때 실제로 비교해야 하는 조건(규격·소재·가격대·반품 조건)을 정리합니다.</li>
      </ul>
      <h2>이 블로그가 지키는 것</h2>
      <p>확인한 값만 적습니다. 확인하지 못한 항목은 &ldquo;미확인&rdquo;이라고 밝히고, 추정과 사실을 섞지 않습니다. 제가 직접 써 보지 않은 제품을 써 봤다고 쓰지 않습니다.</p>
      <h2>투자 관련 안내</h2>
      <p>모든 코인 관련 글은 정보 제공 목적이며 투자 자문이나 매수·매도 권유가 아닙니다. 가상자산 투자는 원금 손실 위험이 있고, 투자 판단과 책임은 투자자 본인에게 있습니다.</p>
      <h2 id="affiliate">제휴(어필리에이트) 고지</h2>
      <p>{esc(cfg['affiliate_notice'])}</p>
      {coupang_about}
      <h2>문의</h2>
      <p>글 내용에 대한 정정 요청은 <a href="{esc(cfg['github_url'])}" rel="noopener">GitHub</a> 저장소의 이슈로 남겨 주세요.</p>
      <h2>운영</h2>
      <p>{esc(cfg['author'])} · GitHub Pages로 운영되는 정적 사이트입니다.</p>
    </div>
  </article>
"""
    html_out = head_html(f"소개 — {cfg['site_title']}", cfg["site_description"], cfg["base_url"] + "/about.html", cfg)
    html_out += header_html(cfg, "/about.html")
    html_out += '<main id="main">' + body + "</main>\n"
    html_out += footer_html(cfg)
    return html_out


def render_404(cfg=CONFIG) -> str:
    html_out = head_html(f"페이지를 찾을 수 없습니다 — {cfg['site_title']}", "404", cfg["base_url"] + "/404.html", cfg)
    html_out += header_html(cfg)
    html_out += """
<main id="main">
  <section class="article notfound">
    <h1>404</h1>
    <p>주소가 바뀌었거나 글이 삭제되었습니다.</p>
    <p><a class="btn" href="/">글 목록으로</a></p>
  </section>
</main>
"""
    html_out += footer_html(cfg)
    return html_out


def render_sitemap(posts, cfg=CONFIG):
    urls = [("/", None), ("/about.html", None)]
    urls += [(f"/category/{k}.html", None) for k in CATEGORIES]
    urls += [(f"/posts/{p['slug']}.html", p["date"]) for p in posts]
    rows = []
    for path, lastmod in urls:
        lm = f"<lastmod>{lastmod}</lastmod>" if lastmod else ""
        rows.append(f"  <url><loc>{cfg['base_url']}{path}</loc>{lm}<changefreq>weekly</changefreq></url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def render_feed(posts, cfg=CONFIG):
    now = dt.datetime.now().astimezone().strftime("%a, %d %b %Y %H:%M:%S %z")
    items = []
    for p in posts[:20]:
        try:
            d = dt.datetime.fromisoformat(p["date"] + "T09:00:00").astimezone()
            pub = d.strftime("%a, %d %b %Y %H:%M:%S %z")
        except Exception:
            pub = now
        items.append(
            "    <item>\n"
            f"      <title>{esc(p['title'])}</title>\n"
            f"      <link>{cfg['base_url']}/posts/{p['slug']}.html</link>\n"
            f"      <guid isPermaLink=\"true\">{cfg['base_url']}/posts/{p['slug']}.html</guid>\n"
            f"      <pubDate>{pub}</pubDate>\n"
            f"      <category>{esc(CATEGORIES[p['category']][0])}</category>\n"
            f"      <description>{esc(p['description'])}</description>\n"
            "    </item>"
        )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{esc(cfg['site_title'])}</title>
    <link>{cfg['base_url']}/</link>
    <description>{esc(cfg['site_description'])}</description>
    <language>ko</language>
    <lastBuildDate>{now}</lastBuildDate>
    <atom:link href="{cfg['base_url']}/feed.xml" rel="self" type="application/rss+xml"/>
{chr(10).join(items)}
  </channel>
</rss>
"""


ROBOTS = """User-agent: *
Allow: /

Sitemap: {base}/sitemap.xml
"""

ADS_TXT = """# Google AdSense — 승인 후 아래 주석을 풀고 게시자 ID 를 넣으세요.
# (ads.txt 는 주석만으로는 인증되지 않습니다. 승인 전에는 비워 두어도 무방합니다.)
# google.com, pub-0000000000000000, DIRECT, f08c47fec0942fa0
"""


def build(clean: bool = False, cfg=CONFIG) -> int:
    POSTS_DIR.mkdir(parents=True, exist_ok=True)
    if clean and POSTS_DIR.exists():
        for f in POSTS_DIR.glob("*.html"):
            f.unlink()

    posts = load_posts()
    if not posts:
        print("! content/posts/ 에 글이 없습니다.", file=sys.stderr)

    (ROOT / "index.html").write_text(render_index(posts, cfg), encoding="utf-8")
    (ROOT / "about.html").write_text(render_about(posts, cfg), encoding="utf-8")
    (ROOT / "404.html").write_text(render_404(cfg), encoding="utf-8")
    for p in posts:
        (POSTS_DIR / f"{p['slug']}.html").write_text(render_post(p, posts, cfg), encoding="utf-8")
    for k in CATEGORIES:
        d = ROOT / "category"
        d.mkdir(exist_ok=True)
        (d / f"{k}.html").write_text(render_category(k, posts, cfg), encoding="utf-8")

    (ROOT / "sitemap.xml").write_text(render_sitemap(posts, cfg), encoding="utf-8")
    (ROOT / "feed.xml").write_text(render_feed(posts, cfg), encoding="utf-8")
    (ROOT / "robots.txt").write_text(ROBOTS.format(base=cfg["base_url"]), encoding="utf-8")
    client_id = cfg.get("adsense_client", "").strip()
    if client_id:
        # ca-pub-0000... → pub-0000... (ads.txt 형식)
        pub = client_id[3:] if client_id.lower().startswith("ca-") else client_id
        (ROOT / "ads.txt").write_text(
            f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8"
        )
    elif not (ROOT / "ads.txt").exists():
        (ROOT / "ads.txt").write_text(ADS_TXT, encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")

    print(f"✓ 빌드 완료 — 글 {len(posts)}편")
    for p in posts:
        print(f"  · posts/{p['slug']}.html  [{CATEGORIES[p['category']][0]}] {p['title']}")
    print(f"  · index.html, about.html, 404.html, category/*.html, sitemap.xml, feed.xml")
    client_id = cfg.get("adsense_client", "").strip()
    slots = [k for k in ("article_top", "article_bottom", "index")
             if cfg.get(f"ad_slot_{k}", "").strip()]
    print("  · 수익화: AdSense " + (f"{client_id} / 광고 자리 " + (", ".join(slots) if slots else "없음(슬롯 비어 있음)")
                                   if client_id else "미설정(광고 마크업 없음) — scripts/monetize.json"))
    print("  · 제휴: 쿠팡 파트너스 " + ("설정(푸터 표준 고지 표시)" if cfg.get("coupang_partners_id", "").strip()
                                     else "미설정 / 링크 " + (f"{len(cfg.get('affiliate_links') or {})}개 등록" if cfg.get("affiliate_links") else "없음")))
    if UNRESOLVED_AFFILIATE:
        print("  ! 등록되지 않은 제휴 링크 이름: " + ", ".join(sorted(UNRESOLVED_AFFILIATE))
              + " — scripts/monetize.json 의 affiliate_links 에 주소를 넣으세요", file=sys.stderr)
    return 0


def new_post(title: str, category: str) -> int:
    today = dt.date.today()
    slug_base = "post-" + today.strftime("%Y%m%d")
    n = 1
    while (CONTENT_DIR / f"{slug_base}-{n}.md").exists():
        n += 1
    path = CONTENT_DIR / f"{slug_base}-{n}.md"
    cat = category if category in CATEGORIES else "etc"
    tmpl = f"""---
title: {title}
date: {today.isoformat()}
category: {cat}
description:
tags: []
disclaimer: {'invest' if cat == 'coin' else 'affiliate' if cat == 'review' else ''}
draft: true
---

## 소제목

본문을 여기에 씁니다.
"""
    path.write_text(tmpl, encoding="utf-8")
    print(f"✓ 새 글 초안: {path.relative_to(ROOT)}  (draft: true → 빌드 전에 false 로 바꾸세요)")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="정적 블로그 빌드")
    ap.add_argument("--clean", action="store_true", help="posts/*.html 삭제 후 재생성")
    ap.add_argument("--new", metavar="제목", help="새 글 초안 생성")
    ap.add_argument("--category", default="etc", help="초안 카테고리: coin / review / etc")
    args = ap.parse_args()
    if args.new:
        sys.exit(new_post(args.new, args.category))
    sys.exit(build(clean=args.clean))
