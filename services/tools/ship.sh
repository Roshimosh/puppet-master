#!/bin/bash
# Usage: services/tools/ship.sh <backend-branch> "summary". Merges the branch into backend, then backend into main, and pushes all three.
# Works on git objects only, so the working folder is never touched. Never forces.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"; export MSYS_NO_PATHCONV=1 GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never
MINE='^(services|integrations|contracts|docs/plan/backend|docs/handoffs/backend)/|^docs/assessment/(01|02|03|04|05|06|07|09|10|11|12|14)-'
C="Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"; B=${1:?branch}; SUMMARY=${2:?summary}
case "$B" in backend-*) ;; *) echo "give a backend-* branch"; exit 1;; esac
timeout 40 git fetch -q origin
[ "$(git rev-parse origin/backend)" = "$(git rev-parse backend)" ] || { echo "origin/backend moved: look first"; exit 1; }
merge() { # base, incoming, message -> prints commit, or the base when there is nothing to merge
  if git merge-base --is-ancestor "$2" "$1"; then git rev-parse "$1"; return; fi
  local t; t=$(git merge-tree --write-tree --name-only "$1" "$2") || { echo "CONFLICT merging $2 into $1:" >&2; echo "$t" | tail -n +2 >&2; return 1; }
  git commit-tree "$t" -p "$1" -p "$2" -m "$3" -m "$C"
}
NB=$(merge backend "$B" "Merge $B: $SUMMARY")
NM=$(merge origin/main "$NB" "Merge backend into main: $SUMMARY")
# SHARED names one shared file that the user has approved for this run, for example SHARED=AGENTS.md
OUT=$(git diff --name-only origin/main "$NM" | grep -vE "$MINE" | grep -vxF "${SHARED:-none}" || true)
[ -z "$OUT" ] || { echo "main would change files outside backend:"; echo "$OUT"; exit 1; }
git update-ref refs/heads/backend "$NB"
timeout 90 git push origin "$B" backend "$NM:refs/heads/main" 2>&1 | tail -4
for o in $(git for-each-ref --format='%(refname:short)' refs/remotes/origin | grep -E 'origin/(game|simulator)/'); do
  git merge-tree --write-tree "$NM" "$o" >/dev/null && echo "$o: no conflict with main" || echo "$o: CONFLICT with main"; done
