#!/usr/bin/env bash
# GitHub Pages 배포 스크립트 — 저장소가 준비된 뒤 한 번 실행하면 끝까지 처리합니다.
#   1) 커밋  2) 푸시(main)  3) Pages 활성화  4) 실제 URL 이 200 으로 뜰 때까지 확인
#
# 사용법:  ./scripts/publish.sh
set -euo pipefail
cd "$(dirname "$0")/.."

OWNER="song2231123"
REPO="song2231123.github.io"          # 저장소 이름을 바꿨다면 여기도 바꾸세요
BRANCH="main"
URL="https://${OWNER}.github.io/"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }

say "[1/6] 빌드"
python3 scripts/build.py

say "[2/6] 저장소 확인 — ${OWNER}/${REPO}"
if ! gh repo view "${OWNER}/${REPO}" >/dev/null 2>&1; then
  cat <<EOF
✗ 저장소가 아직 없습니다. Pickle 의 GitHub 연결에는 저장소 생성 권한(administration:write)이 없어
  대신 만들어 드릴 수 없습니다. 아래 한 번만 해 주세요.

  1) https://github.com/new 접속 (song2231123 계정으로 로그인)
  2) Repository name: ${REPO}
  3) Public 선택, "Add a README file" 은 체크하지 않음
  4) Create repository 클릭

  그다음 이 스크립트를 다시 실행하면 나머지(푸시·Pages 활성화·확인)는 자동입니다.
EOF
  exit 1
fi

say "[3/6] 커밋"
git init -q 2>/dev/null || true
git symbolic-ref HEAD "refs/heads/${BRANCH}" 2>/dev/null || true
git config user.name "${OWNER}"
git config user.email "${OWNER}@users.noreply.github.com"
git add -A
if git diff --cached --quiet; then
  echo "· 변경 없음"
else
  git commit -q -m "blog: build $(date +%Y-%m-%d' '%H:%M)"
  echo "· 커밋 생성"
fi

say "[4/6] 푸시 → ${BRANCH}"
git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/${OWNER}/${REPO}.git"
git remote set-url origin "https://github.com/${OWNER}/${REPO}.git"
if ! git push -u origin "${BRANCH}" 2>&1 | tail -5; then
  cat <<EOF
✗ 푸시에 실패했습니다. 대개 Pickle 의 GitHub 연결이 이 저장소를 아직 못 보는 경우입니다.
  앱의 GitHub 연결 화면에서 저장소 접근에 ${REPO} 를 추가한 뒤 다시 실행해 주세요
  (또는 https://github.com/apps/pickle/installations/new).
EOF
  exit 1
fi

say "[5/6] GitHub Pages 확인"
# 이 저장소(<user>.github.io)는 첫 푸시 때 Pages 가 자동으로 켜집니다.
# Pages 설정 API 는 앱 권한(pages:write)이 필요해 403 이 날 수 있으니, 확인만 하고 넘어갑니다.
pages_json=$(gh api "repos/${OWNER}/${REPO}/pages" 2>/dev/null || true)
if [ -n "${pages_json}" ]; then
  echo "· 설정: $(printf '%s' "${pages_json}" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("source",{}).get("branch"),d.get("source",{}).get("path"),"status="+str(d.get("status")),"https="+str(d.get("https_enforced")))' 2>/dev/null)"
else
  echo "· Pages 설정을 읽지 못했습니다(앱 권한). 푸시 시 자동 게시되므로 아래 URL 확인으로 판단합니다."
fi
echo "· URL: ${URL}"

say "[6/6] 배포 확인 (최대 5분 대기)"
for i in $(seq 1 30); do
  code=$(curl -s -o /dev/null -w '%{http_code}' -m 10 "${URL}" || true)
  if [ "$code" = "200" ]; then
    echo "✓ ${URL} → HTTP 200"
    curl -s -m 10 "${URL}" | grep -o "<title>[^<]*</title>" | head -1
    exit 0
  fi
  printf '· %s초: HTTP %s\n' "$((i*10))" "${code:-000}"
  sleep 10
done

echo "· 아직 200 이 아닙니다. Pages 빌드 상태:"
gh api "repos/${OWNER}/${REPO}/pages/builds/latest" --jq '.status + " / " + (.error.message // "no error")' 2>/dev/null || true
echo "· 잠시 뒤 https://github.com/${OWNER}/${REPO}/actions 또는 저장소 Settings → Pages 를 확인하세요."
exit 2
