# Branching workflow

This repository separates what users and contributors need from internal working
material.

## Branches

| Branch          | Purpose                                                                 |
| --------------- | ----------------------------------------------------------------------- |
| `main`          | Public, on GitHub. Lean, production-only. The package, tests, CI, docs, examples, website. Internal notes never land here. Changes only through pull requests. |
| `dev`           | Private integration branch. Has everything in `main` **plus** maintainer-only material (security reviews, planning notes, the backlog, engineering learnings, editor and agent tool settings). |
| `feature/*`     | Short-lived private work branches. **Cut from `dev`, merge back into `dev`.** |
| `promote/*`     | Public, short-lived. One promote of `dev` waiting as a pull request into `main`. |
| `release/x.y`   | Only when an older minor needs a patch after `main` moved on. Cut from its `vx.y.z` tag. None exist today. |

All day-to-day development happens on `dev` (or feature branches off `dev`).
`main` is never committed to directly. Version tags (`v<version>`) live on
`main` and are created by the release workflow after the PyPI upload, so every
tag names a published version.

## Maintainer-only material (lives on `dev`, never on `main`)

The maintainer-only material is a handful of files and directories at the
repository root: the security and reliability reviews and their learnings, the
planning documents and analyses, the backlog, the engineering learnings recorded
during development, the coding-agent instructions, and editor and agent tool
settings. The authoritative list is the `EXCLUDE` array in
[`scripts/promote.sh`](../../../scripts/promote.sh); add to that array when a new
maintainer-only path appears.

A published page must not name a maintainer-only path: it would leave a
dangling reference on `main`. A test checks the published files for that.

## Promoting to `main`

Merging `dev` into `main` would drag the maintainer-only files back in, so that
is not how `main` is updated. The promotion script takes `dev`'s tree, removes
the maintainer-only paths, commits the result on top of the public `main`, and
pushes it to a `promote/...` branch with a pull request:

```bash
# dev fully tested; the public remote is named "public"
scripts/promote.sh              # source defaults to dev
scripts/promote.sh --no-push    # show the commit and its diff, push nothing
```

CI runs on the pull request, and its diff is the review of what goes public.
Merging it (squash) updates `main`. When the version changed, the merge also
starts the release; see the release runbook in the maintenance guide. The
script never touches your working tree, your local `main` or `dev`.

The result is always `main == dev` minus the maintainer-only paths, so the
separation holds no matter how many times you promote.

## Contributions that arrive on `main`

External contributors open pull requests against the public `main`. A promote
replaces `main`'s tree with `dev`'s, so a change merged only on `main` would be
reverted by the next promote. Bring every such change into `dev` (cherry-pick or
merge the public `main`) before promoting. `scripts/promote.sh` checks this: it
lists the commits on `main` that are not promotes and refuses when the promote
would change any file they touched. `--allow-overwrite` reverts them on purpose.
