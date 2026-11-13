#!/usr/bin/env bash
# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
#
# promote.sh — propose tested work from the private integration branch (dev)
# for the public main branch, as a pull request.
#
# main is a *lean, production-only* branch on the public remote. It is NOT
# updated by merging dev into it (a merge would drag internal-only files in).
# This script takes the source branch's tree, removes the internal-only paths,
# and commits that tree on top of the public main. It pushes the commit to a
# `promote/...` branch and opens a pull request into main. CI runs on the pull
# request; merging it is what changes main, and a merge that carries a new
# version starts the release workflow.
#
# Net invariant after the pull request merges:   main == <source>  minus  $EXCLUDE
#
# Nothing here touches the working tree, the local main or the source branch.
#
# Usage:
#   scripts/promote.sh [options] [source-branch]     # default source: dev
#
# Options:
#   --remote NAME        public remote (default: $PROMOTE_REMOTE, else "public")
#   --no-push            build the commit and show it, push nothing
#   --no-pr              push the branch but do not open the pull request
#   --allow-overwrite    promote even though main has commits that are not in
#                        the source branch; they are reverted (prints a warning)
#
set -euo pipefail

SUBJECT_PREFIX="chore: promote production from "
REMOTE="${PROMOTE_REMOTE:-public}"
PUSH=1
OPEN_PR=1
ALLOW_OVERWRITE=0
SRC=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --remote) REMOTE="$2"; shift 2 ;;
    --remote=*) REMOTE="${1#*=}"; shift ;;
    --no-push) PUSH=0; shift ;;
    --no-pr) OPEN_PR=0; shift ;;
    --allow-overwrite) ALLOW_OVERWRITE=1; shift ;;
    -h|--help) sed -n '5,29p' "$0"; exit 0 ;;
    -*) echo "error: unknown option $1" >&2; exit 2 ;;
    *) SRC="$1"; shift ;;
  esac
done
SRC="${SRC:-dev}"

# Internal-only paths that must never appear on main.
# Keep this list in sync with website/docs/Contributing/Branching-Workflow.md.
EXCLUDE=(
  AGENTS.md
  CLAUDE.md
  LEARNINGS.md
  backlog.md
  internal
  security
  .claude
  .vscode
)

# --- safety checks -----------------------------------------------------------
if ! git rev-parse --verify --quiet "$SRC^{commit}" >/dev/null; then
  echo "error: source branch '$SRC' not found." >&2
  exit 1
fi
if ! git remote get-url "$REMOTE" >/dev/null 2>&1; then
  echo "error: no remote named '$REMOTE'. Add the public repository first, for example:" >&2
  echo "  git remote add public git@github.com:sassoftware/SASVI.git" >&2
  exit 1
fi

git fetch --quiet "$REMOTE" main
BASE="$REMOTE/main"

# --- build the promote tree in a private index --------------------------------
SCRATCH="$(mktemp -d)"
trap 'rm -rf "$SCRATCH"' EXIT
export GIT_INDEX_FILE="$SCRATCH/index"
git read-tree "$SRC"
for p in "${EXCLUDE[@]}"; do
  git rm -r --quiet --cached --ignore-unmatch -- "$p" >/dev/null
done
TREE="$(git write-tree)"
unset GIT_INDEX_FILE

if [[ "$TREE" == "$(git rev-parse "$BASE^{tree}")" ]]; then
  echo "Nothing to promote: $BASE already matches $SRC."
  exit 0
fi

# --- Guard: never revert work that reached main some other way ---------------
# Pull requests from contributors merge into main on the public remote. A
# promote replaces main's tree with the source branch's, so a change made only
# on main would be reverted without anyone noticing. Find the files commits
# since the last promote touched, and refuse when the promote would change any
# of them.
LAST_PROMOTE="$(git log "$BASE" --format=%H --grep="^${SUBJECT_PREFIX}" -n 1 || true)"
RANGE="$BASE"
[[ -n "$LAST_PROMOTE" ]] && RANGE="$LAST_PROMOTE..$BASE"
FOREIGN="$(git log "$RANGE" --format='%h %s' | grep -v " ${SUBJECT_PREFIX}" || true)"
if [[ -n "$FOREIGN" ]]; then
  if [[ -n "$LAST_PROMOTE" ]]; then
    TOUCHED="$(git diff --name-only "$LAST_PROMOTE" "$BASE")"
  else
    TOUCHED="$(git ls-tree -r --name-only "$BASE")"
  fi
  REVERTED=()
  while IFS= read -r path; do
    [[ -z "$path" ]] && continue
    on_main="$(git rev-parse -q --verify "$BASE:$path" 2>/dev/null || true)"
    promoted="$(git rev-parse -q --verify "$TREE:$path" 2>/dev/null || true)"
    [[ "$on_main" != "$promoted" ]] && REVERTED+=("$path")
  done <<<"$TOUCHED"
  if [[ ${#REVERTED[@]} -gt 0 ]]; then
    echo "main has commits that are not in $SRC:" >&2
    echo "$FOREIGN" | sed 's/^/  /' >&2
    echo "Promoting would revert these files:" >&2
    printf '  %s\n' "${REVERTED[@]}" >&2
    if [[ "$ALLOW_OVERWRITE" -eq 0 ]]; then
      echo "error: bring those commits into $SRC first (merge or cherry-pick $BASE)," >&2
      echo "       or re-run with --allow-overwrite to revert them on purpose." >&2
      exit 1
    fi
    echo "WARNING: --allow-overwrite: the promote reverts them." >&2
  fi
fi

# --- commit on top of the public main ----------------------------------------
COMMIT="$(git commit-tree "$TREE" -p "$BASE" -m "${SUBJECT_PREFIX}${SRC}")"
# A main without pyproject.toml (the starter kit, before the first promote) has
# no version; under pipefail the failed `git show` must not end the script.
version_of() { { git show "$1:pyproject.toml" 2>/dev/null || true; } | sed -n 's/^version *= *"\(.*\)"/\1/p' | head -n 1; }
NEW_VERSION="$(version_of "$COMMIT")"
OLD_VERSION="$(version_of "$BASE")"
if [[ -n "$NEW_VERSION" && "$NEW_VERSION" != "$OLD_VERSION" ]]; then
  BRANCH="promote/v$NEW_VERSION"
  TITLE="Release $NEW_VERSION"
else
  BRANCH="promote/$(date +%Y-%m-%d)-$(git rev-parse --short "$SRC")"
  TITLE="Promote $SRC ($(git rev-parse --short "$SRC"))"
fi

echo "Promote commit $COMMIT on $BASE:"
git diff --stat "$BASE" "$COMMIT" | tail -n 20
if [[ "$PUSH" -eq 0 ]]; then
  echo
  echo "--no-push: nothing pushed. It would go to $REMOTE $BRANCH."
  exit 0
fi

git push --quiet "$REMOTE" "$COMMIT:refs/heads/$BRANCH"
echo
echo "Pushed $BRANCH to $REMOTE."
BODY="Promotes \`$SRC\` minus the internal-only paths. Merging it updates \`main\`"
if [[ "$BRANCH" == promote/v* ]]; then
  BODY="$BODY and releases $NEW_VERSION: TestPyPI, then PyPI after approval."
else
  BODY="$BODY. The version does not change, so nothing is released."
fi
if [[ "$OPEN_PR" -eq 1 ]] && command -v gh >/dev/null 2>&1; then
  gh pr create --base main --head "$BRANCH" --title "$TITLE" --body "$BODY" \
    --repo "$(git remote get-url "$REMOTE" | sed -E 's#(git@github.com:|https://github.com/)##; s#\.git$##')"
else
  echo "Open the pull request: $BRANCH -> main on $REMOTE ($TITLE)."
fi
