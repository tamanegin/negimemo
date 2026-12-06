# Commit the published page files (whitelisted in .gitignore) and push them to GitHub Pages.
param([Parameter(Mandatory = $true)][string]$Message)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
# the same checks the daily job runs: nothing is committed if the page is broken or too tall
py -3 -I tools/check.py
if ($LASTEXITCODE -ne 0) { throw 'check.py found a problem' }
py -3 -I tools/measure.py
if ($LASTEXITCODE -ne 0) { throw 'measure.py: a page is too tall or has an error' }
git add -A
if (-not (git status --porcelain)) { Write-Output 'No changes to publish.'; exit 0 }
git commit -q -m $Message
if ($LASTEXITCODE -ne 0) { throw 'git commit failed' }
git pull -q --rebase origin main  # the daily GitHub Actions job also commits data.js
if ($LASTEXITCODE -ne 0) { throw 'git pull --rebase failed (resolve the conflict, usually by rebuilding data.js)' }
git push origin main
if ($LASTEXITCODE -ne 0) { throw 'git push failed' }
Write-Output 'Pushed. The site updates in a few minutes.'
