$ErrorActionPreference = "Stop"
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$target = Join-Path $base "skills/dev-weekly"
if (Test-Path -LiteralPath $target) { throw "Already installed: $target" }
New-Item -ItemType Directory -Path $target | Out-Null
foreach ($name in "scripts", "templates") {
    New-Item -ItemType Directory -Path (Join-Path $target $name) | Out-Null
}
foreach ($item in "SKILL.md", "scripts/activity.py", "scripts/report.py", "templates/default.md", "templates/report.html", "LICENSE") {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $item) -Destination (Join-Path $target $item)
}
Write-Output $target
