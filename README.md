# 송의 인사이트 & 리뷰 노트

코인 시장을 숫자로 정리하고, 생활 상품을 조건별로 비교하는 정적 블로그입니다.
**외부 라이브러리 0개**(프레임워크·CDN·폰트 요청 없음)로, HTML 파일 몇 장과 CSS 한 장으로 돌아갑니다.

- 주소: https://song2231123.github.io/ (GitHub Pages)
- 저장소: https://github.com/song2231123/song2231123.github.io

## 폴더 구조

```
.
├── index.html            # 자동 생성 (글 목록 + 카테고리 필터)
├── about.html            # 자동 생성 (소개·제휴 고지)
├── 404.html              # 자동 생성
├── category/{coin,review,etc}.html   # 자동 생성 (카테고리 목록)
├── posts/<slug>.html     # 자동 생성 (글 본문)
├── sitemap.xml, feed.xml, robots.txt # 자동 생성
├── ads.txt               # AdSense 인증 파일(adsense_client 를 채우면 자동 생성)
├── .nojekyll             # GitHub Pages 가 파일을 그대로 서빙하도록
├── assets/
│   ├── style.css         # 디자인 전체 (색은 :root 변수)
│   ├── app.js            # 카테고리 필터 (10여 줄)
│   └── favicon.svg
├── content/posts/*.md    # ← 글 원본. 여기에만 쓰면 됩니다
└── scripts/
    ├── monetize.json     # ← 광고·제휴 설정 (이 한 파일만 고침)
    ├── build.py          # 빌드
    └── publish.sh        # 커밋 → 푸시 → Pages 활성화 → 200 확인
```

## 글 쓰는 법 (한 명령)

```bash
python3 scripts/build.py --new "글 제목" --category coin   # 초안 생성 (draft: true)
# content/posts/2026-1215-1.md 를 채우고 draft: true → false 로 바꾼 뒤
python3 scripts/build.py            # posts/*.html + 목록 + sitemap + RSS 갱신
./scripts/publish.sh                # 배포까지
```

머리말(front matter) 항목:

| 키 | 설명 |
|---|---|
| `title` | 글 제목 |
| `date` | `YYYY-MM-DD` (목록 정렬 기준) |
| `category` | `coin`(코인 인사이트) / `review`(상품 리뷰) / `etc` |
| `description` | 목록 카드와 검색·SNS 미리보기에 쓰이는 1~2문장 |
| `tags` | `[비트코인, 이더리움]` |
| `disclaimer` | `invest`(투자 유의) / `affiliate`(가격 변동 안내) / 비움 |
| `draft` | `true` 면 빌드에서 제외 |

본문은 제목(`##`), 목록(`-`), 표(`|`), 인용(`>`), 굵게(`**`), 링크(`[텍스트](주소)`)를 지원하고,
`:::note 제목 … :::` 로 강조 박스를 넣을 수 있습니다.

## 수익화 설정 (승인 후 3분)

설정은 **`scripts/monetize.json` 한 파일**에 모여 있습니다. 값을 비우면 광고·제휴 마크업이 한 줄도 출력되지 않습니다.

| 키 | 넣는 값 | 채우면 일어나는 일 |
|---|---|---|
| `adsense_client` | `ca-pub-...` | 모든 페이지 head 에 애드센스 스크립트 + `meta` · `ads.txt` 한 줄 자동 생성 |
| `ad_slot_article_top` | 광고 단위 숫자 | 글 본문 **위** 광고 |
| `ad_slot_article_bottom` | 광고 단위 숫자 | 글 본문 **아래** 광고 |
| `ad_slot_index` | 광고 단위 숫자 | 홈 글 목록 위 광고 |
| `coupang_partners_id` | `AF...` | 모든 페이지 푸터 + 제휴 글 맨 앞에 쿠팡 파트너스 대가성 문구 |
| `affiliate_links` | `{"핸들커버": "https://link.coupang.com/a/..."}` | 글에서 `[문구](aff:핸들커버)` 로 링크 (없는 이름이면 링크 없이 문구만 + 빌드 경고) |

고친 뒤: `python3 scripts/build.py && ./scripts/publish.sh`

- 쿠팡·네이버쇼핑 등 제휴 도메인 링크에는 `rel="sponsored nofollow noopener"` 가 자동으로 붙습니다.
- 광고·제휴 고지는 푸터에 항상 나가고, 문구는 `build.py` 의 `CONFIG["ads_notice"]` / `CONFIG["affiliate_notice"]` 에서 바꿉니다.
- 승인 전에 광고 자리 모양을 보고 싶으면 `show_ad_placeholders: true`(회색 박스, 실제 광고는 안 나감).

### 검색 등록

Google Search Console / 네이버 서치어드바이저에 `sitemap.xml` 을 제출하면 됩니다.
이미 `robots.txt` 가 사이트맵을 가리키고 있습니다.

## 원칙

- 확인한 값만 적습니다. 확인하지 못한 값은 "미확인"으로 표시합니다.
- 직접 써 보지 않은 제품을 "써 봤다"고 쓰지 않습니다.
- 코인 글에는 투자 유의 문구가 자동으로 붙습니다(`disclaimer: invest`).
