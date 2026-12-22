#!/usr/bin/env bash
set -euo pipefail

images=$1
worktree=$(mktemp -d)
trap 'git worktree remove --force "$worktree" 2>/dev/null || rmdir "$worktree"' EXIT

remote=$(git ls-remote --heads origin refs/heads/output)
if [[ -n "$remote" ]]; then
  git fetch --no-tags --depth=1 origin refs/heads/output
  git worktree add --detach "$worktree" FETCH_HEAD
else
  git worktree add --detach "$worktree" HEAD
  git -C "$worktree" switch --orphan output
fi

cp "$images/pudding.gif" "$images/pudding.png" "$worktree/"
git -C "$worktree" add -- pudding.gif pudding.png
if git -C "$worktree" diff --cached --quiet; then
  echo 'No image changes.'
  exit 0
fi

git -C "$worktree" -c user.name='github-actions[bot]' \
  -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
  commit -m 'Refresh Pudding Express'
git -C "$worktree" push origin HEAD:refs/heads/output
