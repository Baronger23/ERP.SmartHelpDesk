param(
    [Parameter(Mandatory=$true)]
    [ValidatePattern('^[a-z0-9][a-z0-9-]{0,23}$')]
    [string]$RunId
)
$ErrorActionPreference = 'Stop'
$taskRepo = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$taskWslRepo = (wsl.exe -d Ubuntu -- wslpath -u $taskRepo).Trim()
wsl.exe -d Ubuntu -u root -- python3 "$taskWslRepo/scripts/tests/saas/hostnames.py" --run-id $RunId
if ($LASTEXITCODE -ne 0) { throw 'Synthetic hostname setup failed' }
# The run ID validation and single-quoted repository path bound this shell command.
$taskQuotedRepo = "'" + $taskWslRepo.Replace("'", "'\''") + "'"
wsl.exe -d Ubuntu -- bash -lc "cd $taskQuotedRepo && ~/frappe-bench/env/bin/python scripts/tests/saas/run.py --run-id '$RunId'"
if ($LASTEXITCODE -ne 0) { throw 'P0/P1 verification failed; inspect the run evidence and private logs' }
