#!/usr/bin/env bash
# The Cloudflare Pages build: the static site in site/, plus the user guide built into /docs/.
#
#   Pages settings: build command `bash scripts/pages-build.sh`, build output directory `out`.
#
# Production (CF_PAGES_BRANCH=main) publishes /docs/ only while scripts/docs-published exists: the
# guide is being rewritten into task pages and the old layout is never published (ADR 0132, addendum).
# Until then main deploys site/ alone. When it does publish, it builds a release tag and leaves out the
# draft pages of docs/pilot/.
#
# Every other branch is a preview. A preview branch may set scripts/docs-preview-ref.txt to the full
# commit SHA of a release candidate to build without pilot pages. Production uses scripts/docs-ref.txt.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$ROOT/out"
TAG="$(tr -d '[:space:]' < "$ROOT/scripts/docs-ref.txt")"
REPO_URL="${AGENT_FLEET_REPO:-https://github.com/k-k1/agent-fleet.git}"
PREVIEW_REF="$ROOT/scripts/docs-preview-ref.txt"
PREVIEW_SHA=""
if [[ -n "${CF_PAGES_BRANCH:-}" && "$CF_PAGES_BRANCH" != main && -f "$PREVIEW_REF" ]]; then
  PREVIEW_SHA="$(tr -d '[:space:]' < "$PREVIEW_REF")"
  if [[ ! "$PREVIEW_SHA" =~ ^[0-9a-f]{40}$ ]]; then
    echo "ERROR: scripts/docs-preview-ref.txt must contain a full agent-fleet commit SHA" >&2
    exit 1
  fi
  TAG="$PREVIEW_SHA"
  export DOCS_PILOT=0
fi

rm -rf "$OUT"
if [ "${CF_PAGES_BRANCH:-}" = main ]; then
  if [ ! -e "$ROOT/scripts/docs-published" ]; then
    # The landing pages link into /docs/; publishing them without it would deploy dead links.
    if grep -rlq 'href="/docs/' "$ROOT/site"; then
      echo "ERROR: site/ links to /docs/, which main does not publish yet (scripts/docs-published is absent)" >&2
      exit 1
    fi
    cp -r "$ROOT/site" "$OUT"
    echo "==> out/: site/ only (/docs/ is not published yet: scripts/docs-published is absent)"
    exit 0
  fi
  case "$TAG" in
    v[0-9]*) ;;
    *) echo "ERROR: main publishes /docs/ from a release tag, not '$TAG' (scripts/docs-ref.txt)" >&2; exit 1 ;;
  esac
  export DOCS_PILOT=0
fi

SRC="$(mktemp -d)"
trap 'rm -rf "$SRC"' EXIT
# Blobless rather than shallow: the redirect stubs read the headings of deleted pages from earlier releases
# (docs/scripts/redirect_stubs.py), and history without old file contents is about 20 MB.
if [ -n "$PREVIEW_SHA" ]; then
  git clone --quiet --filter=blob:none --no-checkout "$REPO_URL" "$SRC/agent-fleet"
  if ! git -C "$SRC/agent-fleet" cat-file -e "${TAG}^{commit}" 2>/dev/null; then
    git -C "$SRC/agent-fleet" fetch --quiet --filter=blob:none origin "$TAG"
  fi
else
  git clone --quiet --filter=blob:none --branch "$TAG" "$REPO_URL" "$SRC/agent-fleet"
fi

(cd "$ROOT/docs" && npm ci --no-audit --no-fund)
bash "$ROOT/docs/scripts/build.sh" "$SRC/agent-fleet" "$TAG"
python3 -I "$ROOT/docs/scripts/check_dist.py" "$ROOT/docs/dist"
# The landing pages' links into the guide, anchors included.
python3 -I "$ROOT/scripts/check.py" --docs-dist "$ROOT/docs/dist"
# Run the search benchmark on previews that track an agent-fleet branch. A pinned candidate runs
# the same guide and site link checks as a pinned release.
if [ -z "$PREVIEW_SHA" ]; then
  case "$TAG" in v[0-9]*) ;; *) node "$ROOT/docs/scripts/search_quality.mjs" "$ROOT/docs/dist" ;; esac
fi

cp -r "$ROOT/site" "$OUT"
cp -r "$ROOT/docs/dist" "$OUT/docs"
echo "==> out/: site/ + guide $TAG (pilot pages: ${DOCS_PILOT:-1})"
