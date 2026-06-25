# Godot Generated Scene Pipeline

This project contains Python generators, linters, and validators for producing deterministic Godot 4.7 scene projects. The current stable ladder generates 33 Godot projects, runs them through Godot, captures screenshots, validates manifests and package indexes, checks visual regions, and builds dashboard evidence.

The repository boundary is source-first. Local engine binaries, downloaded documentation, generated projects, screenshots, and bulk evidence are excluded from Git by default.

## Current Status

Latest stable baseline:

- Generated root: `GeneratedScenesSprint4AStable`
- Evidence root: `Agents/Composition/Evidence/Sprint4A`
- Stability note: `Agents/Composition/Evidence/Sprint-4A-Stability-Checkpoint.md`
- Runtime result: 33 generated projects passed.
- Visual-region result: 0 weak regions and 0 weak specs across 206 regions.

GitHub packaging cleanup has produced the root packaging files and validation wrapper. The license follows the SuperSynthLab precedent: Apache 2.0 with a NOTICE/trademark boundary. Repository initialization and publishing should still wait until the project owner approves setup from a clean public review directory.

Current setup gate: `GITHUB-SETUP-GATE.md`

Current approval package: `GITHUB-APPROVAL-PACKAGE.md`

## Repository Contents

Initial public commit boundary:

- `Agents/Generators/*.py`
- `Agents/Linters/*.py`
- `Agents/Composition/*.py`
- source fixtures and capture baselines used by the validation tools
- `Agents/README.md`
- root packaging files such as this README, `.gitignore`, and setup notes
- root `GITHUB-*.md` setup docs
- `LICENSE`
- `NOTICE`

Do not commit by default:

- `Engine/`
- `Downloads/`
- downloaded docs snapshots under `Docs/`
- `GeneratedScenes*/`
- `GeneratedCompositionScenes*/`
- `Agents/GenerationEvidence/`
- bulk evidence folders under `Agents/Composition/Evidence/`
- historical sprint notes, local setup notes, and roadmap drafts until they receive a separate public-doc scrub
- Python cache directories

Concise status notes may be committed when they are useful project documentation. Full evidence bundles should be attached as release artifacts or retained locally.

## Prerequisites

- Windows PowerShell
- Python 3.11 or newer
- Godot 4.7 console executable available at `Engine/4.7-stable-win64/Godot_v4.7-stable_win64_console.exe`

The Python tools currently use the Python standard library only. No third-party Python package install is required for the stable validation ladder.

## Generate Scenes

```powershell
python Agents\Generators\godot_scene_generator.py --spec all --out-root GeneratedScenes --clean --json
```

## Validate The Stable Ladder

Use the wrapper for the full validation sequence:

```powershell
powershell -ExecutionPolicy Bypass -File tools\run_full_validation.ps1
```

By default, the wrapper writes generated output to `GeneratedScenesValidation` and evidence to `Agents/Composition/Evidence/ValidationRun`.

Sprint 4C verified this wrapper successfully with:

- Generated root: `GeneratedScenesSprint4CValidation`
- Evidence root: `Agents/Composition/Evidence/Sprint4CValidation`
- Runtime result: 33 generated projects passed.
- Visual-region quality result: 0 weak regions and 0 weak specs.

Custom output paths:

```powershell
powershell -ExecutionPolicy Bypass -File tools\run_full_validation.ps1 `
  -OutRoot GeneratedScenesSprint4CValidation `
  -EvidenceRoot Agents\Composition\Evidence\Sprint4CValidation
```

## Artifact Policy

Generated projects, captures, dashboards, JSON reports, and fixture workspaces are validation artifacts, not source. Keep them local during development. For audits or release snapshots, publish a selected evidence bundle separately instead of committing the full generated tree.

## GitHub Setup Gate

The project is stable enough for repository setup planning. GitHub initialization is blocked on explicit owner approval, repository name, and public visibility confirmation. See `GITHUB-SETUP-GATE.md` and `GITHUB-APPROVAL-PACKAGE.md`.

## License

Licensed under the Apache License, Version 2.0. See `LICENSE` and `NOTICE`.
