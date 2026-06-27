# osat-fluent-hugo -- Commit and Versioning Workflow

Version: 0.1.0
Status: Draft
Style Guide: style-guide--technical-documentation-for-technologists-v0.2.0

## Abstract

This document describes the commit and versioning workflow for `osat-fluent-hugo`. It covers branch verification, staging, committing with structured messages, tagging, and pushing to origin. It is intended for the project owner and any contributors.

## 1. Verify the branch

Confirm the repository is on `main` before making any commits:

```bash
git status
```

If not on `main`, create and switch to it:

```bash
git checkout -b main
```

Note: `git init -b main` will re-initialise an existing repository and emit the following warning, which can be ignored if the repository already exists:

```text
warning: re-init: ignored --initial-branch=main
Reinitialized existing Git repository in /home/<user>/Documents/areas/development/osat-fluent-hugo/.git/
```

## 2. Stage and review

Stage all files:

```bash
git add .
git status
```

The `git status` output after staging is used directly in the commit message. For the initial commit, the expected output is:

```text
new file:   .gitignore
new file:   LICENSE
new file:   README.md
new file:   ROADMAP.md
new file:   VERSION
new file:   en/README.md
new file:   install-hugo.py
new file:   scripts/nix/hugo
new file:   scripts/windows/hugo.cmd
```

## 3. Commit

The commit message opens with a summary line, followed by the staged file list taken directly from `git status`. This makes the commit message self-describing without requiring the author to paraphrase what changed.

```bash
git commit -m "Initial commit — v0.1.0
	new file:   .gitignore
	new file:   LICENSE
	new file:   README.md
	new file:   ROADMAP.md
	new file:   VERSION
	new file:   en/README.md
	new file:   install-hugo.py
	new file:   scripts/nix/hugo
	new file:   scripts/windows/hugo.cmd
"
```

For subsequent commits the summary line describes the change and references the new version, and the file list reflects whatever `git status` shows for that commit:

```bash
git commit -m "Bump version to v0.1.1
	modified:   VERSION
	modified:   en/README.md
"
```

## 4. Tag and push

Apply the version tag, then push both the branch and the tag:

```bash
git tag v0.1.0
git push origin main
git push origin v0.1.0
```

## 5. Subsequent version bumps

Use `bump-version.py` to update `VERSION` and `en/README.md`, stage both files, and print the git commands to complete the release:

```bash
python3 bump-version.py 0.1.1 Draft "Brief description of change"
git diff --staged
git commit -m "Bump version to v0.1.1
	modified:   VERSION
	modified:   en/README.md
"
git tag v0.1.1
git push origin main
git push origin v0.1.1
```

## Notes

Once these processes are stable, agreed upon and considered complete this will be promoted to governance

## Changelog

| Version | Status | Notes |
|---------|--------|-------|
| 0.1.0 | Draft | Initial draft |

