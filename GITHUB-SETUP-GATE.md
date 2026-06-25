# GitHub Setup Gate

Date: 2026-06-25

## Current Status

The Godot generated-scene pipeline is stable enough to prepare for repository setup.

Latest verified validation run:

- Generated root: `GeneratedScenesSprint4CValidation`
- Evidence root: `Agents/Composition/Evidence/Sprint4CValidation`
- Runtime result: 33 generated projects passed.
- Manifest result: 33 declared projects and 33 actual projects.
- Visual-region quality: 0 weak regions and 0 weak specs across 206 regions.
- Dashboard Markdown validation and fixtures passed.

Repository packaging now exists:

- `.gitignore`
- `README.md`
- `requirements.txt`
- `LICENSE`
- `NOTICE`
- `tools/run_full_validation.ps1`
- `GITHUB-APPROVAL-PACKAGE.md`

Final scrub status:

- `Agents/Composition/Evidence/Sprint-4G-Final-Pre-GitHub-Scrub-Pass.md`

The project is still not a Git repository, and no GitHub repository has been initialized or published.

## Repository Boundary

Initial public commit boundary:

- `Agents/Generators/*.py`
- `Agents/Linters/*.py`
- `Agents/Composition/*.py`
- source fixtures and capture baselines used by validation tools
- `Agents/README.md`
- root packaging files
- root `GITHUB-*.md` setup docs

Keep local, scrub in a later documentation pass, or publish separately as release artifacts:

- `Engine/`
- `Downloads/`
- downloaded Godot documentation snapshots under `Docs/`
- `GeneratedScenes*/`
- `GeneratedCompositionScenes*/`
- `Agents/GenerationEvidence/`
- bulk evidence folders under `Agents/Composition/Evidence/`
- historical sprint notes, local setup notes, deep knowledge-base notes, and roadmap drafts

## Public-Readiness Notes

The root README, roadmap, linter README, generator README entry section, and agent workspace README have been scrubbed toward relative paths and repository-facing wording.

Some deep historical sprint documentation still contains absolute local paths because it records old evidence locations. Treat those sections as internal history unless they are specifically selected for publication and scrubbed. The initial public package should use a narrower source-first boundary.

## License Precedent

The license follows the SuperSynthLab GitHub setup precedent:

- Apache 2.0, not MIT.
- Code is open under Apache 2.0.
- Names/trade names are not granted under the license.
- Project-specific name/trademark boundary is documented in `NOTICE`.

## Remaining Gate

GitHub setup is not ready to begin until the project owner decides:

- repository name;
- GitHub visibility;
- whether to initialize local Git now;
- whether to create/publish the GitHub repository now.

After that decision, repository initialization still needs explicit project-owner approval.

## Approval Package

The final setup decision package is documented in `GITHUB-APPROVAL-PACKAGE.md`.
