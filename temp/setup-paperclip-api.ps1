# ==========================================================
# Paperclip + FreeLLMAPI Zero-Touch Setup (Windows)
# ==========================================================
$ErrorActionPreference = "Stop"

$Paperclip = "http://127.0.0.1:3100"
$Gateway   = "http://127.0.0.1:3001/v1"
$Company   = "Shamim Company"
$AgentName = "CEO"

# Optional: Set key via env var ($env:FREELLMAPI_KEY) to avoid prompt
$ApiKey = $env:FREELLMAPI_KEY
if ([string]::IsNullOrWhiteSpace($ApiKey)) {
    $SecureKey = Read-Host "Enter FreeLLMAPI unified API key" -AsSecureString
    $BSTR = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecureKey)
    $ApiKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($BSTR)
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($BSTR)
}

# 1. Initialize Paperclip if not already onboarded
$ConfigPath = "$env:USERPROFILE\.paperclip\instances\default\config.json"
if (-not (Test-Path $ConfigPath)) {
    Write-Host "[INFO] Initializing Paperclip (non-interactive)..." -ForegroundColor Cyan
    npx --yes paperclipai@latest onboard --yes
}

# 2. Ensure Paperclip server is running on :3100
function Test-Paperclip {
    try {
        $null = Invoke-RestMethod "$Paperclip/api/companies" -TimeoutSec 3
        return $true
    } catch { return $false }
}

if (-not (Test-Paperclip)) {
    Write-Host "[INFO] Starting Paperclip server in background..." -ForegroundColor Cyan
    Start-Process -FilePath "npx.cmd" -ArgumentList "--yes", "paperclipai@latest", "run" -WindowStyle Hidden
    
    # Wait up to 30 seconds for embedded Postgres + API to boot
    $Ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        if (Test-Paperclip) { $Ready = $true; break }
    }
    if (-not $Ready) { throw "Paperclip failed to start on $Paperclip within 30s." }
}
Write-Host "[OK] Paperclip is running" -ForegroundColor Green

# 3. Discover model from FreeLLMAPI gateway
$Model = $null
try {
    $Headers = @{ "x-api-key" = $ApiKey; "Authorization" = "Bearer $ApiKey" }
    $ModelResult = Invoke-RestMethod -Uri "$Gateway/models" -Headers $Headers -TimeoutSec 10
    if ($ModelResult.data -and $ModelResult.data.Count -gt 0) {
        $Model = $ModelResult.data[0].id
    }
} catch {}

if (-not $Model) {
    $Model = Read-Host "Enter exact FreeLLMAPI model ID (e.g. claude-sonnet-4-6)"
}

# 4. Create Company (skips UI onboarding company screen)
$Companies = Invoke-RestMethod "$Paperclip/api/companies"
$ExistingCompany = $Companies | Where-Object { $_.name -eq $Company } | Select-Object -First 1

if ($ExistingCompany) {
    $CompanyId = $ExistingCompany.id
} else {
    $NewCompany = Invoke-RestMethod -Uri "$Paperclip/api/companies" -Method POST `
        -ContentType "application/json" `
        -Body (@{ name = $Company; description = "AI-powered company" } | ConvertTo-Json)
    $CompanyId = $NewCompany.id
}
Write-Host "[OK] Company ID: $CompanyId" -ForegroundColor Green

# 5. Store Encrypted Unified API Key
$SecretsUrl = "$Paperclip/api/companies/$CompanyId/secrets"
$ExistingSecret = (Invoke-RestMethod $SecretsUrl) | Where-Object { $_.name -eq "FREELLMAPI_UNIFIED_KEY" } | Select-Object -First 1

if ($ExistingSecret) {
    $SecretId = $ExistingSecret.id
} else {
    $NewSecret = Invoke-RestMethod -Uri $SecretsUrl -Method POST `
        -ContentType "application/json" `
        -Body (@{
            name = "FREELLMAPI_UNIFIED_KEY"
            value = $ApiKey
            description = "FreeLLMAPI unified key"
        } | ConvertTo-Json)
    $SecretId = $NewSecret.id
}
Write-Host "[OK] Secret ID: $SecretId" -ForegroundColor Green

# 6. Create CEO Agent with Custom Gateway (skips UI onboarding agent screen)
$AgentsUrl = "$Paperclip/api/companies/$CompanyId/agents"
$ExistingAgent = (Invoke-RestMethod $AgentsUrl) | Where-Object { $_.name -eq $AgentName -and $_.role -eq "ceo" } | Select-Object -First 1

if (-not $ExistingAgent) {
    $AgentBody = @{
        name = $AgentName
        role = "ceo"
        title = "Chief Executive Officer"
        reportsTo = $null
        capabilities = "Company strategy, planning, task delegation and execution oversight."
        adapterType = "claude_local"
        adapterConfig = @{
            model = $Model
            env = @{
                ANTHROPIC_BASE_URL = $Gateway
                ANTHROPIC_API_KEY = @{
                    type = "secret_ref"
                    secretId = $SecretId
                    version = "latest"
                }
            }
        }
        runtimeConfig = @{
            heartbeat = @{ enabled = $false }
        }
    } | ConvertTo-Json -Depth 12

    $NewAgent = Invoke-RestMethod -Uri $AgentsUrl -Method POST -ContentType "application/json" -Body $AgentBody
    Write-Host "[OK] CEO Agent Created: $($NewAgent.id)" -ForegroundColor Green
} else {
    Write-Host "[OK] CEO Agent already exists: $($ExistingAgent.id)" -ForegroundColor Green
}

Write-Host "`nSetup Complete! Open http://127.0.0.1:3100" -ForegroundColor Cyan
