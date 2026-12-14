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
├── ads.txt               # AdSense 인증 파일(승인 후 한 줄 추가)
├── .nojekyll             # GitHub Pages 가 파일을 그대로 서빙하도록
├── assets/
│   ├── style.css         # 디자인 전체 (색은 :root 변수)
│   ├── app.js            # 카테고리 필터 (10여 줄)
│   └── favicon.svg
├── content/posts/*.md    # ← 글 원본. 여기에만 쓰면 됩니다
└── scripts/
    ├── build.py          # 빌드 + 수익화 설정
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

1. **Google AdSense** — https://adsense.google.com 에서 사이트(`song2231123.github.io`)를 추가하고 심사 요청.
   승인되면:
   - `scripts/build.py` 의 `CONFIG` 에서 `adsense_client` 에 `ca-pub-...` 값을 넣습니다.
   - AdSense 에서 광고 단위를 만들어 `ad_slot_article`, `ad_slot_index` 에 숫자를 넣습니다.
   - `ads.txt` 의 주석을 풀고 `google.com, pub-..., DIRECT, f08c47fec0942fa0` 한 줄을 넣습니다.
   - `python3 scripts/build.py && ./scripts/publish.sh`
2. **제휴 링크** — 글 안에 링크를 넣으면 하단의 제휴 고지가 자동으로 모든 페이지에 표시됩니다
   (`CONFIG["affiliate_notice"]`, 소개 페이지 `#affiliate`). 쿠팡파트너스·네이버 등 어떤 프로그램이든 동일합니다.
3. **검색 등록** — Google Search Console / 네이버 서치어드바이저에 `sitemap.xml` 을 제출하면 됩니다.
   이미 `robots.txt` 가 사이트맵을 가리키고 있습니다.

## 원칙

- 확인한 값만 적습니다. 확인하지 못한 값은 "미확인"으로 표시합니다.
- 직접 써 보지 않은 제품을 "써 봤다"고 쓰지 않습니다.
- 코인 글에는 투자 유의 문구가 자동으로 붙습니다(`disclaimer: invest`).
