# GitHub Approval Package

Date: 2026-06-25

## Current Status

The project is stable and packaged enough for a public GitHub publish decision using a clean review directory.

Completed gates:

- Sprint 4A: stable generation baseline.
- Sprint 4B: code scrub and GitHub prep assessment.
- Sprint 4C: packaging cleanup and full validation wrapper.
- Sprint 4D: GitHub setup gate and public docs scrub.
- Sprint 4G: final pre-GitHub scrub pass.
- Sprint 4H: SuperSynthLab license precedent applied.

Current repository state:

- The working root is not a Git repository.
- No GitHub repository has been initialized or published.
- Root `LICENSE` exists.
- Root `NOTICE` exists.
- Root packaging files exist: `.gitignore`, `README.md`, `requirements.txt`.
- Stable validation wrapper exists: `tools/run_full_validation.ps1`.
- Final scrub found no likely secrets in the intended commit surface.

License precedent:

- SuperSynthLab used Apache 2.0, not MIT.
- SuperSynthLab used NOTICE/trade-name reservation for names.
- This project now follows that pattern: Apache 2.0 plus a conservative `NOTICE`.

Latest full validation evidence:

- Generated root: `GeneratedScenesSprint4CValidation`
- Evidence root: `Agents/Composition/Evidence/Sprint4CValidation`
- Runtime: 33 generated projects passed.
- Manifest: 33 declared and actual projects.
- Visual-region quality: 0 weak regions and 0 weak specs across 206 regions.
- Dashboard Markdown validation and fixtures passed.

## Required Owner Decisions

License is no longer the blocker. Choose:

- choose the repository name;`r`n- confirm public visibility;`r`n- approve creation of a clean public review directory;`r`n- approve local Git initialization inside that clean review directory;`r`n- approve creation/publication of the GitHub repository;`r`n- include historical docs as-is, or publish only the cleaned public entry docs first.

## Recommended Initial Commit Boundary

Include:

- `.gitignore`
- `README.md`
- `requirements.txt`
- `LICENSE`
- `NOTICE`
- `tools/run_full_validation.ps1`
- `GITHUB-SETUP-GATE.md`
- `GITHUB-APPROVAL-PACKAGE.md`
- `Agents/Generators/*.py`
- `Agents/Linters/*.py`
- `Agents/Composition/*.py`
- `Agents/README.md`
- validation fixtures and capture baselines under `Agents/Generators` and `Agents/Linters`

Exclude by `.gitignore`:

- `Engine/`
- `Downloads/`
- `Docs/`
- generated scene roots
- generated composition roots
- bulk evidence directories
- Python caches and local environment files
- historical sprint notes, roadmap drafts, local setup notes, deep knowledge-base notes, and research/procedure notes until separately scrubbed for public documentation

## Planned Public Publish Workflow After Approval

These commands are documented only. Do not run Git initialization or public publication until the owner approves.

1. Create a clean review directory outside the development tree, for example:

```text
<project>_public_github_review_<timestamp>
```

2. Run generated-output validation in a separate QA directory, for example:

```text
<project>_public_QA_run_<timestamp>
```

3. From the clean review directory only:

```powershell
git init
git status --short
git add .
git status --short
```

Review staged files before the first commit:

```powershell
git diff --cached --stat
git diff --cached --name-only
```

First commit:

```powershell
git commit -m "Initial public release"
git branch -M main
git remote add origin https://github.com/<OWNER>/<REPOSITORY>.git
```

Remote setup depends on the chosen GitHub repo name, owner, and authentication method.

## Stop Conditions

Stop before setup if any of these are true:

- owner has not approved local Git initialization inside the clean review directory;
- owner has not approved public GitHub repository creation/publication;
- staged files include `Engine`, `Downloads`, `Docs`, generated scene roots, or bulk evidence;
- validation wrapper is missing or fails unexpectedly.

## Readiness Decision

Ready for owner decision.

Not ready to initialize or publish until the owner chooses repository name/public visibility and explicitly approves repository setup from the clean review directory.

## Decision Checkpoint

Sprint 4H applies the SuperSynthLab license precedent. The project is technically prepared for setup, but execution is blocked on owner decision:

- approval to initialize local Git in the clean review directory;`r`n- GitHub repository name and public visibility confirmation;`r`n- approval to create/publish the remote repository.
