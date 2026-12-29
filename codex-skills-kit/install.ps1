$ErrorActionPreference = "Stop"
$TargetSkills = Join-Path $HOME ".agents\skills"
$TargetMemory = Join-Path $TargetSkills "_memory"

New-Item -ItemType Directory -Force -Path $TargetSkills | Out-Null
New-Item -ItemType Directory -Force -Path $TargetMemory | Out-Null

Copy-Item -Path (Join-Path $PSScriptRoot "skills\*") -Destination $TargetSkills -Recurse -Force
Copy-Item -Path (Join-Path $PSScriptRoot "_memory\*") -Destination $TargetMemory -Force

Write-Host "[OK] Installed Codex skills to: $TargetSkills"
Write-Host "[OK] Installed experience memory to: $TargetMemory"
Write-Host "Optional: Copy '$PSScriptRoot\AGENTS.md' to '$HOME\.codex\AGENTS.md' (or merge with your existing AGENTS.md)."
