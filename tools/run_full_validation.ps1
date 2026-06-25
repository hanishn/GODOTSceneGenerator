param(
    [string]$Python = "python",
    [string]$OutRoot = "GeneratedScenesValidation",
    [string]$EvidenceRoot = "Agents\Composition\Evidence\ValidationRun"
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$OutPath = Join-Path $RepoRoot $OutRoot
$EvidencePath = Join-Path $RepoRoot $EvidenceRoot
$Generators = Join-Path $RepoRoot "Agents\Generators"
$Manifest = Join-Path $OutPath "generated-scene-manifest.json"

New-Item -ItemType Directory -Force -Path $EvidencePath | Out-Null

function Invoke-Step {
    param(
        [string]$Name,
        [string[]]$StepArgs,
        [string]$StdOutPath = ""
    )

    Write-Host "==> $Name"
    if ($StdOutPath) {
        & $Python @StepArgs | Tee-Object -FilePath $StdOutPath
    } else {
        & $Python @StepArgs
    }

    if ($LASTEXITCODE -ne 0) {
        throw "Validation step failed: $Name"
    }
}

Invoke-Step -Name "Generate all scenes" -StepArgs @(
    (Join-Path $Generators "godot_scene_generator.py"),
    "--spec", "all",
    "--out-root", $OutPath,
    "--clean",
    "--json"
) -StdOutPath (Join-Path $EvidencePath "generation-full-output.json")

Invoke-Step -Name "Verify generated scenes" -StepArgs @(
    (Join-Path $Generators "verify_generated_scenes.py"),
    $OutPath,
    "--evidence-root", (Join-Path $EvidencePath "runtime-full"),
    "--json-out", (Join-Path $EvidencePath "runtime-full.json")
)

Invoke-Step -Name "Validate manifest" -StepArgs @(
    (Join-Path $Generators "validate_generated_manifest.py"),
    $Manifest,
    "--json-out", (Join-Path $EvidencePath "manifest-full.json")
)

Invoke-Step -Name "Build package index" -StepArgs @(
    (Join-Path $Generators "build_package_index.py"),
    $Manifest,
    "--json-out", (Join-Path $EvidencePath "package-index.json"),
    "--markdown-out", (Join-Path $EvidencePath "package-index.md")
)

Invoke-Step -Name "Validate capture baselines" -StepArgs @(
    (Join-Path $Generators "validate_capture_baselines.py"),
    $OutPath,
    "--json-out", (Join-Path $EvidencePath "capture-baselines-full.json")
)

Invoke-Step -Name "Validate visual regions" -StepArgs @(
    (Join-Path $Generators "validate_visual_regions.py"),
    $OutPath,
    "--json-out", (Join-Path $EvidencePath "visual-regions-full.json")
)

Invoke-Step -Name "Validate visual-region coverage" -StepArgs @(
    (Join-Path $Generators "validate_visual_region_coverage.py"),
    "--json-out", (Join-Path $EvidencePath "visual-region-coverage-full.json")
)

Invoke-Step -Name "Validate capture composition quality" -StepArgs @(
    (Join-Path $Generators "validate_capture_composition_quality.py"),
    $OutPath,
    "--json-out", (Join-Path $EvidencePath "capture-composition-quality-full.json")
)

Invoke-Step -Name "Build visual-region quality report" -StepArgs @(
    (Join-Path $Generators "build_visual_region_quality_report.py"),
    (Join-Path $EvidencePath "visual-regions-full.json"),
    "--json-out", (Join-Path $EvidencePath "visual-region-quality-full.json"),
    "--markdown-out", (Join-Path $EvidencePath "visual-region-quality-full.md")
)

Invoke-Step -Name "Validate visual-region fixtures" -StepArgs @(
    (Join-Path $Generators "validate_visual_region_fixtures.py"),
    "--good-root", $OutPath,
    "--json-out", (Join-Path $EvidencePath "visual-region-fixtures.json")
)

Invoke-Step -Name "Build generation dashboard" -StepArgs @(
    (Join-Path $Generators "build_generation_dashboard.py"),
    "--manifest", $Manifest,
    "--package-index", (Join-Path $EvidencePath "package-index.json"),
    "--batch-report", (Join-Path $EvidencePath "runtime-full.json"),
    "--capture-baseline-report", (Join-Path $EvidencePath "capture-baselines-full.json"),
    "--visual-region-report", (Join-Path $EvidencePath "visual-regions-full.json"),
    "--visual-region-coverage-report", (Join-Path $EvidencePath "visual-region-coverage-full.json"),
    "--visual-region-fixtures-report", (Join-Path $EvidencePath "visual-region-fixtures.json"),
    "--json-out", (Join-Path $EvidencePath "generation-dashboard.json"),
    "--markdown-out", (Join-Path $EvidencePath "generation-dashboard.md")
)

Invoke-Step -Name "Validate dashboard Markdown" -StepArgs @(
    (Join-Path $Generators "validate_generation_dashboard_markdown.py"),
    (Join-Path $EvidencePath "generation-dashboard.md"),
    "--dashboard-json", (Join-Path $EvidencePath "generation-dashboard.json"),
    "--json-out", (Join-Path $EvidencePath "generation-dashboard-markdown-validation.json")
)

foreach ($Mode in @("missing-row", "wrong-value", "malformed-table")) {
    Invoke-Step -Name "Validate dashboard Markdown fixture: $Mode" -StepArgs @(
        (Join-Path $Generators "validate_generation_dashboard_markdown_fixture.py"),
        (Join-Path $EvidencePath "generation-dashboard.md"),
        "--dashboard-json", (Join-Path $EvidencePath "generation-dashboard.json"),
        "--fixture-markdown", (Join-Path $EvidencePath "generation-dashboard-$Mode-fixture.md"),
        "--mode", $Mode,
        "--json-out", (Join-Path $EvidencePath "generation-dashboard-$Mode-fixture.json")
    )
}

Invoke-Step -Name "Validate dashboard multiblock fixture" -StepArgs @(
    (Join-Path $Generators "validate_generation_dashboard_multiblock_fixture.py"),
    "--evidence-root", $EvidencePath,
    "--json-out", (Join-Path $EvidencePath "generation-dashboard-multiblock-fixture.json")
)

Write-Host "Full validation completed."
Write-Host "Generated root: $OutPath"
Write-Host "Evidence root: $EvidencePath"
