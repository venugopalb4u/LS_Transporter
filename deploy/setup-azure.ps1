<#
 One-time hosting setup for LS Port: the API on Azure Container Apps, the website on Azure Static Web Apps
 (both with HTTPS), the database on Neon. Afterwards every push to main publishes by itself. See docs\HOSTING.md.

 Needs: `az login`, `gh auth login`, the code pushed to GitHub (branch main), and setup-db.cmd run once on this PC.

     .\deploy\setup-azure.ps1                 everything (safe to run again)
     .\deploy\setup-azure.ps1 -AdminOnly      only create the admin, or set a new password, on Neon
     .\deploy\setup-azure.ps1 -SkipAdmin      run again without being asked for the admin password
#>
param(
  [string]$NeonUrl = "",
  [string]$DbSchema = "lsport",
  [string]$AppName = "ls-port-api",
  [string]$WebName = "ls-port-web",
  [string]$ResourceGroup = "ls-port-rg",
  [string]$Location = "centralindia",
  [string]$WebLocation = "eastasia",            # Static Web Apps is offered in a few regions only
  [string]$Domain = "port.venustechnosoft.com",
  [int]$MinReplicas = 0,                        # 0 = sleeps when idle (first visit is slow); 1 = always on (costs money)
  [string]$Repo = "",                           # owner/name, found from git when empty
  [switch]$AdminOnly,
  [switch]$SkipAdmin                           # the admin on Neon is already made
)
$ErrorActionPreference = "Stop"
# Windows PowerShell treats a native program's warnings on stderr as errors when redirected, so relax while probing
function Probe([scriptblock]$cmd) {
  $old = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { & $cmd 1>$null 2>$null; return ($LASTEXITCODE -eq 0) } finally { $ErrorActionPreference = $old }
}
function Quiet([scriptblock]$cmd) {
  $old = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { return (& $cmd 2>$null) } finally { $ErrorActionPreference = $old }
}
function Step($text) { Write-Host "`n== $text" -ForegroundColor Cyan }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed (see the message above)." } }

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$python = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Run setup-db.cmd first: it installs what this script needs." }

# ---- the Neon address, as copied from the Neon console ----
if (-not $NeonUrl) { $NeonUrl = Read-Host "Paste the Neon connection string" }
$NeonUrl = $NeonUrl.Trim() -replace "^psql\s+", "" -replace "^['""]|['""]$", ""
if ($NeonUrl -notmatch '^postgres(ql)?://') { throw "That is not a Postgres address (postgresql://...)." }
# only sslmode is kept: an '&' in the address would break the Azure CLI on Windows
$NeonUrl = ($NeonUrl -split '\?')[0] + "?sslmode=require"

if (-not $AdminOnly) {
  foreach ($tool in "az", "gh") { if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "$tool is not installed." } }
  if (-not (Probe { az account show })) { throw "Run 'az login' first." }
  if (-not (Probe { az group list --query "[0].name" })) { throw "Azure refused the request. Run 'az logout', then 'az login' and approve the sign-in." }
  if (-not (Probe { gh auth status })) { throw "Run 'gh auth login' first." }
  if (-not $Repo) { $Repo = (Quiet { gh repo view --json nameWithOwner -q .nameWithOwner }) }
  if (-not $Repo) { throw "This folder has no GitHub repository yet. See step 2 of docs\HOSTING.md." }
  if (-not (Probe { gh workflow view deploy-backend.yml --repo $Repo })) { throw "Push the code to the main branch first (step 2 of docs\HOSTING.md)." }
}

# ---- 1. Neon: tables, vehicle types and your admin login ----
Step "1 of 6: the database on Neon"
$old = @{ DATABASE_URL = $env:DATABASE_URL; JWT_SECRET = $env:JWT_SECRET; DB_SCHEMA = $env:DB_SCHEMA }
try {
  $env:DATABASE_URL = $NeonUrl; $env:DB_SCHEMA = $DbSchema; $env:JWT_SECRET = "used-only-while-setting-up-the-database"
  Set-Location (Join-Path $root "backend")
  & $python -m app.prepare; Check "Preparing the Neon database"
  if (-not $SkipAdmin) {
    Write-Host "`nYour admin login for the hosted site (use a strong password, this one is on the internet):"
    & $python -m app.create_admin; Check "Creating the admin"
  }
} finally {
  foreach ($name in $old.Keys) { Set-Item "env:$name" $old[$name] }
  Set-Location $root
}
if ($AdminOnly) { return }

# ---- 2. Azure resources (a placeholder image until the first build) ----
Write-Host "`n== 2 of 6: Azure resources. Can take 5 to 10 minutes; do not close this window" -ForegroundColor Cyan
az extension add --name containerapp --upgrade -o none
az provider register --namespace Microsoft.App --wait
az provider register --namespace Microsoft.OperationalInsights --wait
az provider register --namespace Microsoft.Web --wait
az group create -n $ResourceGroup -l $Location -o none; Check "Creating the resource group"
$envName = "$AppName-env"
if (-not (Probe { az containerapp env show -n $envName -g $ResourceGroup })) {
  az containerapp env create -n $envName -g $ResourceGroup -l $Location -o none; Check "Creating the Container Apps environment"
}
if (-not (Probe { az containerapp show -n $AppName -g $ResourceGroup })) {
  az containerapp create -n $AppName -g $ResourceGroup --environment $envName `
    --image mcr.microsoft.com/k8se/quickstart:latest --target-port 80 --ingress external `
    --min-replicas $MinReplicas --max-replicas 1 --cpu 0.5 --memory 1Gi -o none
  Check "Creating the API app"
}
az containerapp ingress update -n $AppName -g $ResourceGroup --target-port 8000 -o none
$api = "https://" + (az containerapp show -n $AppName -g $ResourceGroup --query properties.configuration.ingress.fqdn -o tsv)

if (-not (Probe { az staticwebapp show -n $WebName -g $ResourceGroup })) {
  az staticwebapp create -n $WebName -g $ResourceGroup -l $WebLocation --sku Free -o none; Check "Creating the website"
}
$webHost = az staticwebapp show -n $WebName -g $ResourceGroup --query defaultHostname -o tsv

# ---- 3. Settings. Secrets live in Azure only; the sign-in secret is made once and kept ----
Write-Host "`n== 3 of 6: settings and secrets" -ForegroundColor Cyan
$secrets = @("database-url=$NeonUrl")
$have = Quiet { az containerapp secret list -n $AppName -g $ResourceGroup --query "[?name=='jwt-secret'].name | [0]" -o tsv }
if (-not $have -or $have -eq "None") {
  $bytes = New-Object byte[] 48
  [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
  $secrets += "jwt-secret=" + (($bytes | ForEach-Object { $_.ToString("x2") }) -join "")
}
$vars = @("DATABASE_URL=secretref:database-url", "JWT_SECRET=secretref:jwt-secret", "DB_SCHEMA=$DbSchema",
          "ENV=production", "TRUST_PROXY=true", "CORS_ORIGINS=https://$Domain,https://$webHost")
# WhatsApp, if it is set up in your local backend\.env
$envFile = Join-Path $root "backend\.env"
$token = Get-Content $envFile | Where-Object { $_ -match '^WHATSAPP_TOKEN=.+' } | Select-Object -First 1
$phone = Get-Content $envFile | Where-Object { $_ -match '^WHATSAPP_PHONE_ID=.+' } | Select-Object -First 1
if ($token -and $phone) {
  $secrets += "whatsapp-token=" + $token.Split('=', 2)[1]
  $vars += @("WHATSAPP_TOKEN=secretref:whatsapp-token", $phone)
}
az containerapp secret set -n $AppName -g $ResourceGroup --secrets $secrets -o none; Check "Saving the secrets"
az containerapp update -n $AppName -g $ResourceGroup --set-env-vars $vars -o none; Check "Saving the settings"

# ---- 4. What GitHub Actions needs to publish ----
Write-Host "`n== 4 of 6: letting GitHub publish" -ForegroundColor Cyan
$subId = az account show --query id -o tsv
$sp = az ad sp create-for-rbac --name "$AppName-github" --role contributor --scopes "/subscriptions/$subId/resourceGroups/$ResourceGroup" --sdk-auth
Check "Creating the deployment sign-in"
$sp | gh secret set AZURE_CREDENTIALS --repo $Repo
gh secret set AZURE_CONTAINER_APP_NAME --repo $Repo --body $AppName
gh secret set AZURE_RESOURCE_GROUP --repo $Repo --body $ResourceGroup
$webToken = az staticwebapp secrets list -n $WebName -g $ResourceGroup --query properties.apiKey -o tsv
gh secret set AZURE_STATIC_WEB_APPS_API_TOKEN --repo $Repo --body $webToken; Check "Saving the GitHub secrets"
gh variable set AZURE_READY --repo $Repo --body "true"

# ---- 5. First build of the API ----
Write-Host "`n== 5 of 6: building the API. Takes a few minutes" -ForegroundColor Cyan
function RunWorkflow($file) {
  gh workflow run $file --repo $Repo --ref main; Check "Starting $file"
  Start-Sleep 15
  $id = gh run list --repo $Repo --workflow $file -L 1 --json databaseId -q ".[0].databaseId"
  gh run watch $id --repo $Repo --exit-status
}
Write-Host "Building the API on GitHub (a few minutes)..."
RunWorkflow deploy-backend.yml
# the first run cannot start the app while the image is private, so a failure here is expected once
Write-Host @"

Azure must be able to read the image the build made. On GitHub: your profile > Packages > ls-port-api >
Package settings > Change visibility > Public. The image holds only program code; secrets stay in Azure.
"@
Read-Host "Press Enter once the package is public"
$image = "ghcr.io/$($Repo.ToLower())/ls-port-api"
az containerapp update -n $AppName -g $ResourceGroup --image "${image}:latest" -o none; Check "Starting the API"

Write-Host "Waiting for the API..."
$ok = $false
for ($i = 0; $i -lt 30 -and -not $ok; $i++) { try { $ok = [bool](Invoke-RestMethod "$api/api/health" -TimeoutSec 30).ok } catch { Start-Sleep 10 } }
if (-not $ok) { throw "The API does not answer. Log:  az containerapp logs show -n $AppName -g $ResourceGroup --follow" }
Write-Host "API is up: $api/api/health"

# ---- 6. The website, pointed at the API ----
Write-Host "`n== 6 of 6: publishing the website" -ForegroundColor Cyan
gh variable set API_URL --repo $Repo --body $api
RunWorkflow deploy-website.yml
Check "Publishing the website"
Write-Host @"

Done. The site: https://$webHost

For https://$Domain add this record where the domain's DNS is managed:
    CNAME   $($Domain.Split('.')[0])   $webHost
then run:  az staticwebapp hostname set -n $WebName -g $ResourceGroup --hostname $Domain
"@
