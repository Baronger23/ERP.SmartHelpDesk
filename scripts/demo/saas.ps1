param(
    [ValidateSet('setup', 'start', 'stop', 'seed', 'verify', 'access', 'preflight', 'prepare-applicants')]
    [string]$Action = 'start'
)
$ErrorActionPreference = 'Stop'
$repoPath = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$linuxRepoResult = & wsl -d Ubuntu --exec wslpath -a $repoPath.Replace('\', '/')
if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve repository in Ubuntu' }
$linuxRepo = ($linuxRepoResult -join '').Trim()
$operatorHomeResult = & wsl -d Ubuntu --exec printenv HOME
if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve Ubuntu operator home' }
$operatorHome = ($operatorHomeResult -join '').Trim()
$runtime = "$operatorHome/.local/share/shd-platform/demo"
$operator = "$linuxRepo/infra/deploy/platform_local.py"
$showcase = "$linuxRepo/scripts/demo/saas.py"
$python = "$operatorHome/frappe-bench/env/bin/python"

function Invoke-Pool([string]$Task) {
    & wsl -d Ubuntu -u root --exec /usr/bin/python3 $operator $Task --run-id demo --runtime $runtime
    if ($LASTEXITCODE -ne 0) { throw "Local pool $Task failed" }
}
function Invoke-Showcase([string]$Task) {
    & wsl -d Ubuntu -u root --exec $python $showcase $Task --runtime $runtime
    if ($LASTEXITCODE -ne 0) { throw "Showcase $Task failed; private details are in runtime/operator" }
}
function Invoke-ApplicantPreparation {
    & wsl -d Ubuntu -u root --exec $python "$linuxRepo/scripts/demo/prepare_applicants.py" --runtime $runtime
    if ($LASTEXITCODE -ne 0) { throw 'Applicant preparation failed; inspect private runtime/operator diagnostics' }
}

switch ($Action) {
    'setup' {
        & wsl -d Ubuntu --exec /usr/bin/python3 $operator setup --run-id demo --domain-suffix smarthelpdesk.localhost --control-label console
        if ($LASTEXITCODE -ne 0) { throw 'Local setup failed; inspect private runtime logs' }
        Invoke-Pool 'stop'
        Invoke-Pool 'harden'
        Invoke-Pool 'start'
        Invoke-ApplicantPreparation
        Invoke-Showcase 'seed'
        Invoke-Showcase 'verify'
        Invoke-Showcase 'access'
    }
    'start' { Invoke-Pool 'start' }
    'stop' { Invoke-Pool 'stop' }
    'seed' { Invoke-Showcase 'seed' }
    'preflight' { Invoke-Showcase 'preflight' }
    'prepare-applicants' { Invoke-ApplicantPreparation }
    'verify' { Invoke-Showcase 'verify' }
    'access' { Invoke-Showcase 'access' }
}
if ($Action -ne 'stop') {
    Write-Host 'Console: https://console.smarthelpdesk.localhost:8444/console/'
    Write-Host 'AIS: https://ais.smarthelpdesk.localhost:8445/ops/'
    Write-Host 'BMS: https://bms.smarthelpdesk.localhost:8445/ops/'
    Write-Host "Private logins: $runtime/operator/showcase-logins.md"
}
