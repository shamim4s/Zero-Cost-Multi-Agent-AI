
@echo off
setlocal EnableExtensions

title FreeLLMAPI Complete Automated Setup

echo ==================================================================
echo FREE LLM API - SINGLE FILE AUTOMATED SETUP
echo ==================================================================
echo.

set "TARGET_ROOT=%USERPROFILE%\AI-DevTeam"

set /p "TARGET_ROOT=Enter install folder (default %TARGET_ROOT%): "
if not defined TARGET_ROOT set "TARGET_ROOT=%USERPROFILE%\AI-DevTeam"

set "TARGET_ROOT=%TARGET_ROOT:"=%"
if "%TARGET_ROOT:~-1%"=="\" set "TARGET_ROOT=%TARGET_ROOT:~0,-1%"

if not exist "%TARGET_ROOT%\" mkdir "%TARGET_ROOT%" 2>nul

if not exist "%TARGET_ROOT%\" (
    echo [ERROR] Cannot create installation folder.
    pause
    exit /b 1
)

set "TEMP_PS=%TEMP%\freellmapi-setup-%RANDOM%-%RANDOM%.ps1"
set "PSLINE="

for /f "tokens=1 delims=:" %%N in ('findstr /n /c:":__PS_PAYLOAD__" "%~f0"') do set "PSLINE=%%N"

if not defined PSLINE (
    echo [ERROR] Embedded PowerShell payload not found.
    pause
    exit /b 1
)

more +%PSLINE% "%~f0" > "%TEMP_PS%"

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%TEMP_PS%" -TargetRoot "%TARGET_ROOT%"

set "RESULT=%ERRORLEVEL%"

del "%TEMP_PS%" >nul 2>&1

if not "%RESULT%"=="0" (
    echo [ERROR] Could not generate installation scripts.
    pause
    exit /b 1
)

echo.
echo ==================================================================
echo ALL THREE INSTALLERS GENERATED
echo ==================================================================

echo.
echo Starting FreeLLMAPI installation...

call "%TARGET_ROOT%\1-install-freellmapi.bat" "%TARGET_ROOT%"

if errorlevel 1 (
    echo [ERROR] Initial installation failed.
    pause
    exit /b 1
)

endlocal
exit /b 0

:__PS_PAYLOAD__
param(
    [Parameter(Mandatory = $true)]
    [string]$TargetRoot
)

$ErrorActionPreference = 'Stop'

try {
    $TargetRoot = $TargetRoot.TrimEnd('\')

    $Bat1 = Join-Path $TargetRoot '1-install-freellmapi.bat'
    $Bat2 = Join-Path $TargetRoot 'Run-freellmapi.bat'
    $Bat3 = Join-Path $TargetRoot '3-install-claude-and-plugins.bat'

    # ================================================================
    # INSTALLER 1 - FREELLMAPI
    # ================================================================

    $B1 = @'
@echo off
setlocal EnableExtensions

title FreeLLMAPI Installation

set "INSTALL_ROOT=%~1"
if not defined INSTALL_ROOT set "INSTALL_ROOT=%USERPROFILE%\AI-DevTeam"

set "FREELLM_DIR=%INSTALL_ROOT%\freellmapi"
set "CONFIG_FILE=%INSTALL_ROOT%\config.txt"

echo ==================================================================
echo INSTALLING FREELLMAPI
echo ==================================================================

if not exist "%INSTALL_ROOT%\" mkdir "%INSTALL_ROOT%"

where winget >nul 2>&1
if errorlevel 1 (
    echo [ERROR] winget is required to install missing dependencies.
    goto :error
)

where git >nul 2>&1
if errorlevel 1 (
    echo Installing Git...
    winget install --id Git.Git -e --source winget --accept-package-agreements --accept-source-agreements
    if errorlevel 1 goto :error
)

where node >nul 2>&1
if errorlevel 1 (
    echo Installing Node.js LTS...
    winget install --id OpenJS.NodeJS.LTS -e --source winget --accept-package-agreements --accept-source-agreements
    if errorlevel 1 goto :error
)

set "PATH=%PATH%;%ProgramFiles%\nodejs;%ProgramFiles%\Git\cmd;%AppData%\npm"

where git >nul 2>&1
if errorlevel 1 goto :dependencies_error

where node >nul 2>&1
if errorlevel 1 goto :dependencies_error

where npm >nul 2>&1
if errorlevel 1 goto :dependencies_error

if exist "%FREELLM_DIR%\package.json" (
    echo [INFO] Existing FreeLLMAPI installation detected.
    echo [INFO] Keeping existing installation.
    goto :install_dependencies
)

if exist "%FREELLM_DIR%\" (
    echo [ERROR] Folder exists but is not a valid installation:
    echo "%FREELLM_DIR%"
    goto :error
)

echo Cloning FreeLLMAPI...

git clone https://github.com/tashfeenahmed/freellmapi.git "%FREELLM_DIR%"
if errorlevel 1 goto :error

:install_dependencies

cd /d "%FREELLM_DIR%"

echo Installing npm dependencies...

call npm install
if errorlevel 1 goto :error

call npm install -D @rolldown/binding-win32-x64-msvc
if errorlevel 1 goto :error

call npm install bindings --no-save
if errorlevel 1 goto :error

call npm rebuild better-sqlite3 --foreground-scripts
if errorlevel 1 goto :error

echo Generating encryption key...

set "HEX_KEY="

for /f "delims=" %%H in ('node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"') do set "HEX_KEY=%%H"

if not defined HEX_KEY goto :error

if not exist ".env" (
    > ".env" echo ENCRYPTION_KEY=%HEX_KEY%
    >> ".env" echo PORT=3001
    >> ".env" echo REQUEST_ANALYTICS_MAX_ROWS=1000
    >> ".env" echo REQUEST_ANALYTICS_RETENTION_DAYS=30
)

if not exist "%CONFIG_FILE%" (
    echo INSTALL_ROOT=%INSTALL_ROOT%> "%CONFIG_FILE%"
    echo FREELLM_DIR=%FREELLM_DIR%>> "%CONFIG_FILE%"
    echo UNIFIED_API_KEY=>> "%CONFIG_FILE%"
)

echo.
echo ==================================================================
echo FREELLMAPI INSTALLATION COMPLETE
echo ==================================================================
echo.

call "%INSTALL_ROOT%\Run-freellmapi.bat" "%INSTALL_ROOT%"
exit /b %errorlevel%

:dependencies_error
echo [ERROR] Git, Node.js, or npm is not available.
echo Restart this installer after installing dependencies.
goto :error

:error
echo.
echo [ERROR] FreeLLMAPI installation failed.
pause
exit /b 1
'@

    # ================================================================
    # INSTALLER 2 - RUN GATEWAY AND RETRIEVE KEY
    # ================================================================

    $B2 = @'
@echo off
setlocal EnableExtensions

title FreeLLMAPI Gateway

set "INSTALL_ROOT=%~1"
if not defined INSTALL_ROOT set "INSTALL_ROOT=%USERPROFILE%\AI-DevTeam"

set "FREELLM_DIR=%INSTALL_ROOT%\freellmapi"
set "DB_FILE=%FREELLM_DIR%\server\data\freeapi.db"
set "CONFIG_FILE=%INSTALL_ROOT%\config.txt"

set "PATH=%PATH%;%ProgramFiles%\nodejs;%AppData%\npm"

if not exist "%FREELLM_DIR%\package.json" (
    echo [ERROR] FreeLLMAPI installation not found.
    pause
    exit /b 1
)

echo ==================================================================
echo STARTING FREELLMAPI GATEWAY
echo ==================================================================

start "FreeLLMAPI Gateway" cmd /k "cd /d ""%FREELLM_DIR%"" && npm run dev"

echo.
echo Open this address in your browser:
echo.
echo http://localhost:3001
echo.
echo Add your provider API keys and initialize the database.
echo.
echo After completing initialization, return here and press a key.
echo.

pause

if not exist "%DB_FILE%" (
    echo [ERROR] Database not found:
    echo "%DB_FILE%"
    echo Initialize FreeLLMAPI first.
    pause
    exit /b 1
)

echo.
echo Retrieving unified API key...

set "DB_FILE=%DB_FILE%"
set "UNIFIED_KEY="

for /f "usebackq delims=" %%I in (`node -e "const {DatabaseSync}=require('node:sqlite');const db=new DatabaseSync(process.env.DB_FILE);try{const r=db.prepare('SELECT value FROM settings WHERE key = ?').get('unified_api_key');if(r&&r.value)process.stdout.write(r.value)}finally{db.close()}"`) do set "UNIFIED_KEY=%%I"

if not defined UNIFIED_KEY (
    echo [ERROR] Unified API key not found.
    echo Check database initialization and settings.
    pause
    exit /b 1
)



REM ============================================================
REM SAVE CONFIGURATION - ALWAYS USE THREE SEPARATE LINES
REM ============================================================

echo.
echo Saving configuration...

(
    echo INSTALL_ROOT=%INSTALL_ROOT%
    echo FREELLM_DIR=%FREELLM_DIR%
    echo UNIFIED_API_KEY=%UNIFIED_KEY%
) > "%CONFIG_FILE%"

if errorlevel 1 (
    echo [ERROR] Could not save configuration.
    pause
    exit /b 1
)

if not exist "%CONFIG_FILE%" (
    echo [ERROR] Configuration file was not created.
    pause
    exit /b 1
)

REM Verify that the API key was saved
findstr /b /c:"UNIFIED_API_KEY=" "%CONFIG_FILE%" >nul

if errorlevel 1 (
    echo [ERROR] API key entry missing from config.txt.
    pause
    exit /b 1
)

echo [SUCCESS] Configuration saved.



echo.
echo ==================================================================
echo GATEWAY CONFIGURATION COMPLETE
echo ==================================================================
echo API key saved securely in:
echo "%CONFIG_FILE%"
echo.
echo The key is not displayed on screen.
echo.

set "RUN_STEP3=Y"
set /p "RUN_STEP3=Run Claude and plugin installer now? (Y/N, default Y): "

if /i "%RUN_STEP3%"=="N" exit /b 0

call "%INSTALL_ROOT%\3-install-claude-and-plugins.bat" "%INSTALL_ROOT%"

exit /b %errorlevel%
'@

    # ================================================================
    # INSTALLER 3 - CLAUDE, SKILLS AND G0DM0D3
    # ================================================================

    $B3 = @'
@echo off
setlocal EnableExtensions

title Claude and Plugin Installation

set "INSTALL_ROOT=%~1"
if not defined INSTALL_ROOT set "INSTALL_ROOT=%USERPROFILE%\AI-DevTeam"

set "FREELLM_DIR=%INSTALL_ROOT%\freellmapi"
set "CONFIG_FILE=%INSTALL_ROOT%\config.txt"
set "CLAUDE_DIR=%USERPROFILE%\.claude"
set "SKILLS_DIR=%CLAUDE_DIR%\skills"
set "INBOX_DIR=%INSTALL_ROOT%\inbox"
set "GODMODE_DIR=%INSTALL_ROOT%\G0DM0D3"

set "PATH=%PATH%;%ProgramFiles%\nodejs;%AppData%\npm;%ProgramFiles%\Git\cmd"






REM ============================================================
REM READ UNIFIED_API_KEY FROM CONFIG.TXT
REM SUPPORTS NORMAL MULTILINE CONFIGURATION
REM ============================================================

set "UNIFIED_API_KEY="

if not exist "%CONFIG_FILE%" (
    echo [ERROR] Config file not found:
    echo "%CONFIG_FILE%"
    goto :missing_key
)

for /f "usebackq tokens=1,* delims==" %%A in ("%CONFIG_FILE%") do (
    if /i "%%A"=="UNIFIED_API_KEY" (
        set "UNIFIED_API_KEY=%%B"
    )
)

if not defined UNIFIED_API_KEY (
    echo [ERROR] UNIFIED_API_KEY is missing or empty.
    goto :missing_key
)

echo [SUCCESS] Unified API key loaded from config.txt.

REM Make key available to child processes
set "UNIFIED_API_KEY=%UNIFIED_API_KEY%"

:CONFIG_KEY_LOADED






echo ==================================================================
echo CLAUDE CODE INSTALLATION
echo ==================================================================

where node >nul 2>&1
if errorlevel 1 goto :dependency_error

where npm >nul 2>&1
if errorlevel 1 goto :dependency_error

call npm install -g @anthropic-ai/claude-code
if errorlevel 1 goto :error

where claude >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Claude Code executable not found.
    goto :error
)

echo.
echo Configuring FreeLLMAPI for Claude...

cd /d "%FREELLM_DIR%"

call npx --yes freellmapi setup-claude --url http://localhost:3001 --api-key "%UNIFIED_API_KEY%"

if errorlevel 1 (
    echo [WARNING] Automatic Claude configuration reported an error.
)

if not exist "%CLAUDE_DIR%\" mkdir "%CLAUDE_DIR%"

set "CLAUDE_SETTINGS=%CLAUDE_DIR%\settings.json"
set "UNIFIED_API_KEY=%UNIFIED_API_KEY%"

node -e "const fs=require('fs');if(!process.env.UNIFIED_API_KEY)throw new Error('Missing UNIFIED_API_KEY');fs.writeFileSync(process.env.CLAUDE_SETTINGS,JSON.stringify({env:{ANTHROPIC_BASE_URL:'http://localhost:3001',ANTHROPIC_AUTH_TOKEN:process.env.UNIFIED_API_KEY}},null,2))"

if errorlevel 1 goto :error

echo.
echo Installing ECC...

call npx --yes ecc-universal setup --scope user --mode standard

if errorlevel 1 (
    echo [WARNING] ECC installation reported an error.
)

if not exist "%SKILLS_DIR%\" mkdir "%SKILLS_DIR%"

echo.
echo Installing Matt Pocock skills...

if not exist "%SKILLS_DIR%\mattpocock-skills\.git" (
    git clone https://github.com/mattpocock/skills.git "%SKILLS_DIR%\mattpocock-skills"
    if errorlevel 1 goto :error
)

echo.
echo Installing Superpowers...

if not exist "%SKILLS_DIR%\superpowers\.git" (
    git clone https://github.com/obra/superpowers.git "%SKILLS_DIR%\superpowers"
    if errorlevel 1 goto :error
)

if not exist "%INBOX_DIR%\" mkdir "%INBOX_DIR%"

echo.
echo Installing G0DM0D3...

if not exist "%GODMODE_DIR%\.git" (
    git clone https://github.com/elder-plinius/G0DM0D3.git "%GODMODE_DIR%"
    if errorlevel 1 goto :error
)

if errorlevel 1 goto :error

echo.
echo Creating G0DM0D3 gateway configuration...

set "GATEWAY_CONFIG=%GODMODE_DIR%\freellmapi-gateway.json"
set "UNIFIED_API_KEY=%UNIFIED_API_KEY%"

node -e "const fs=require('fs');if(!process.env.UNIFIED_API_KEY)throw new Error('Missing UNIFIED_API_KEY');fs.writeFileSync(process.env.GATEWAY_CONFIG,JSON.stringify({provider:'freellmapi-local',baseUrl:'http://localhost:3001/v1',apiKey:process.env.UNIFIED_API_KEY,model:'auto'},null,2))"

if errorlevel 1 goto :error



REM ============================================================
REM INSTALL CLAUDE DESKTOP
REM ============================================================

echo.
echo ==================================================================
echo INSTALLING CLAUDE DESKTOP
echo ==================================================================

where winget >nul 2>&1

if errorlevel 1 (
    echo [WARNING] WinGet unavailable.
    echo Install Claude Desktop manually:
    echo https://claude.com/download
    goto :desktop_config
)

winget install --id Anthropic.Claude -e --source winget --accept-package-agreements --accept-source-agreements

if errorlevel 1 (
    echo [WARNING] Claude Desktop installation was unsuccessful.
    echo Download manually from https://claude.com/download
)

:desktop_config

echo.
echo ==================================================================
echo CLAUDE DESKTOP GATEWAY CONFIGURATION
echo ==================================================================

echo.
echo Claude Desktop installation checked.
echo.
echo Configure the local gateway if your Desktop version supports it:
echo.
echo Gateway URL: http://localhost:3001
echo API endpoint: http://localhost:3001/v1
echo Authentication: Bearer / Static API Key
echo.
echo Your API key is stored in:
echo "%CONFIG_FILE%"
echo.
echo Restart Claude Desktop after applying supported settings.
echo.

REM ============================================================
REM AUTOMATIC CLAUDE DESKTOP DEVELOPER MODE
REM ============================================================

echo.
echo Enabling Claude Desktop Developer Mode...

if not exist "%APPDATA%\Claude" mkdir "%APPDATA%\Claude"

(
    echo {
    echo   "allowDevTools": true
    echo }
) > "%APPDATA%\Claude\developer_settings.json"

if errorlevel 1 goto :error

REM ============================================================
REM AUTOMATIC THIRD-PARTY GATEWAY CONFIGURATION
REM ============================================================

echo.
echo Configuring Claude Desktop Gateway...

if not defined UNIFIED_API_KEY goto :missing_key

set "CLAUDE_REG=HKCU\SOFTWARE\Policies\Claude"

reg add "%CLAUDE_REG%" /v inferenceProvider /t REG_SZ /d gateway /f >nul
if errorlevel 1 goto :gateway_error

reg add "%CLAUDE_REG%" /v inferenceCredentialKind /t REG_SZ /d static /f >nul
if errorlevel 1 goto :gateway_error

reg add "%CLAUDE_REG%" /v inferenceGatewayBaseUrl /t REG_SZ /d "http://localhost:3001" /f >nul
if errorlevel 1 goto :gateway_error

reg add "%CLAUDE_REG%" /v inferenceGatewayApiKey /t REG_SZ /d "%UNIFIED_API_KEY%" /f >nul
if errorlevel 1 goto :gateway_error

reg add "%CLAUDE_REG%" /v inferenceGatewayAuthScheme /t REG_SZ /d bearer /f >nul
if errorlevel 1 goto :gateway_error

echo.
echo [SUCCESS] Claude Desktop Developer Mode enabled.
echo [SUCCESS] Gateway configured.
echo [SUCCESS] Static API key configured.
echo [SUCCESS] Unified API key imported from config.txt.
echo.

REM ============================================================
REM RESTART CLAUDE DESKTOP
REM ============================================================

echo Closing Claude Desktop before applying settings...

taskkill /IM Claude.exe /T /F >nul 2>&1

timeout /t 3 /nobreak >nul

echo Starting Claude Desktop...

start "" "claude://"

echo.
echo Gateway URL: http://localhost:3001
echo Authentication: Bearer / Static API Key
echo Developer Mode: Enabled
echo.
goto :gateway_complete

:gateway_error
echo [ERROR] Could not configure Claude Desktop Gateway.
pause
exit /b 1

:gateway_complete

echo.
echo ==================================================================
echo CLAUDE DESKTOP DEVELOPER GATEWAY SETUP
echo ==================================================================
echo.
echo 1. Open Claude Desktop.
echo 2. Open Help - Troubleshooting.
echo 3. Enable Developer Mode, if supported by your version.
echo 4. Open Developer settings.
echo 5. Configure Third-Party Inference.
echo 6. Select Gateway if available.
echo 7. Set Gateway URL:
echo    http://localhost:3001
echo 8. Configure Bearer / static API key authentication.
echo 9. Use the UNIFIED_API_KEY stored in config.txt.
echo.
echo ==================================================================
echo G0DM0D3 GATEWAY DETAILS
echo ==================================================================
echo.
echo Repository:
echo "%GODMODE_DIR%"
echo.
echo Configuration:
echo "%GATEWAY_CONFIG%"
echo.
echo Gateway:
echo http://localhost:3001/v1
echo.
echo Inbox:
echo "%INBOX_DIR%"
echo.
echo ==================================================================
echo INSTALLATION COMPLETE
echo ==================================================================
echo.
echo Run this whenever you want to start FreeLLMAPI:
echo "%INSTALL_ROOT%\Run-freellmapi.bat"
echo.
echo Claude settings:
echo "%CLAUDE_SETTINGS%"
echo.
pause
exit /b 0

:missing_key
echo [ERROR] UNIFIED_API_KEY is missing.
echo Run Run-freellmapi.bat and initialize the database first.
pause
exit /b 1

:dependency_error
echo [ERROR] Node.js or npm is missing.
pause
exit /b 1

:error
echo [ERROR] Claude and plugin installation failed.
pause
exit /b 1
'@

    # ================================================================
    # WRITE ALL THREE BAT FILES
    # ================================================================

    $Encoding = [System.Text.Encoding]::ASCII

    [System.IO.File]::WriteAllText($Bat1, $B1, $Encoding)
    [System.IO.File]::WriteAllText($Bat2, $B2, $Encoding)
    [System.IO.File]::WriteAllText($Bat3, $B3, $Encoding)

    Write-Host ''
    Write-Host '============================================================'
    Write-Host ' SUCCESS: ALL THREE BAT FILES CREATED'
    Write-Host '============================================================'

    Write-Host $Bat1
    Write-Host $Bat2
    Write-Host $Bat3

    exit 0
}
catch {
    Write-Host ''
    Write-Host '[ERROR] SETUP GENERATION FAILED' -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
