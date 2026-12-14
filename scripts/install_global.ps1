<#
.SYNOPSIS
  Install or sync the Roberta Antigravity Plugin globally into ~/.gemini/config/plugins/roberta/.

.DESCRIPTION
  Copies only the lightweight Antigravity plugin bundle (plugin.json, rules/, skills/,
  assets/roberta.png, README.md, and optional dna/) so .venv/ and node_modules/ stay
  in the source repository without duplication.
#>

param(
    [string]$TargetDir = (Join-Path $env:USERPROFILE ".gemini\config\plugins\roberta")
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot

Write-Host "Installing Roberta Antigravity Plugin..."
Write-Host "  Source: $RepoRoot"
Write-Host "  Target: $TargetDir"

New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $TargetDir "assets") | Out-Null

# Core manifest, hooks & docs
Copy-Item -Force (Join-Path $RepoRoot "plugin.json") (Join-Path $TargetDir "plugin.json")
Copy-Item -Force (Join-Path $RepoRoot "hooks.json") (Join-Path $TargetDir "hooks.json")
Copy-Item -Force (Join-Path $RepoRoot "README.md") (Join-Path $TargetDir "README.md")
Copy-Item -Force (Join-Path $RepoRoot "assets\roberta.png") (Join-Path $TargetDir "assets\roberta.png")

# Cleanly sync rules/, skills/, checklists/, and hooks/ (in-place so active IDE file watchers don't lock folder removal)
foreach ($folder in @("rules", "skills", "checklists", "hooks")) {
    $src = Join-Path $RepoRoot $folder
    $dst = Join-Path $TargetDir $folder
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    Copy-Item -Recurse -Force (Join-Path $src "*") $dst
}

# Optionally sync dna/ if already learned
$dnaSrc = Join-Path $RepoRoot "dna"
if (Test-Path $dnaSrc) {
    $dnaDst = Join-Path $TargetDir "dna"
    if (Test-Path $dnaDst) { Remove-Item -Recurse -Force $dnaDst }
    Copy-Item -Recurse -Force $dnaSrc $dnaDst
}

Write-Host "Roberta plugin synced successfully to: $TargetDir"
Write-Host "Antigravity discovers it automatically - manage it via customization://roberta"
