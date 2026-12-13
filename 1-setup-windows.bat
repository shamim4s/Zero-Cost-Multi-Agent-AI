@echo off
setlocal EnableDelayedExpansion

:: 1. Auto-elevate to Administrator while preserving working directory
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Requesting Administrator privileges...
    powershell -Command "Start-Process -FilePath '%~f0' -WorkingDirectory '%CD%' -Verb RunAs"
    exit /b
)

echo [1/4] Installing Python Install Manager via winget...
winget install --id Python.PythonInstallManager -e --source winget --accept-package-agreements --accept-source-agreements --silent

:: Refresh PATH for the current batch session to recognize 'py' and 'pymanager'
set "PATH=%LOCALAPPDATA%\Programs\Python\Launcher;%ProgramFiles%\Python\Launcher;%LOCALAPPDATA%\Microsoft\WindowsApps;%PATH%"

echo [2/4] Downloading and installing the latest default Python version...
py install default
if %errorlevel% neq 0 (
    pymanager install default
)

echo [3/4] Configuring PATH and global shims...
py install --configure -y

:: Locate the newly installed Python directory dynamically
for /f "delims=" %%I in ('py -c "import sys; print(sys.prefix)" 2^>nul') do set "PYPATH=%%I"

if defined PYPATH (
    echo Found Python at: !PYPATH!
    :: Add Python and Scripts to System PATH permanently if not already present
    echo !PATH! | find /i "!PYPATH!" >nul || (
        setx PATH "%PATH%;!PYPATH!;!PYPATH!\Scripts" /M >nul
    )
    set "PATH=!PYPATH!;!PYPATH!\Scripts;!PATH!"
)

echo [4/4] Verifying Python and upgrading pip...
python --version
python -m ensurepip --upgrade
python -m pip install --upgrade pip
pip --version


echo.
echo ==========================================
echo             Creating SETUP.PY
echo ==========================================
echo.



set "URL=https://raw.githubusercontent.com/shamim4s/Zero-Cost-Multi-Agent-AI/refs/heads/master/start-setup.bat"
set "OUTPUT=%~dp0setup.py"

curl -fsSL "%URL%" -o "%OUTPUT%"

if %errorlevel% equ 0 (
    echo Successfully saved to %OUTPUT%
) else (
    echo Failed to download from %URL%
    exit /b %errorlevel%
)







echo.
echo ==========================================
echo             RUNNING SETUP.PY
echo ==========================================
echo.

:: Locate setup.py in the same directory as this BAT file
set "SETUP_FILE=%~dp0setup.py"

if not exist "!SETUP_FILE!" (
    echo ERROR: setup.py was not found.
    echo Expected location: !SETUP_FILE!
    pause
    exit /b 1
)

:: Execute setup.py using the installed Python
python "!SETUP_FILE!"

if errorlevel 1 (
    echo.
    echo ERROR: setup.py execution failed.
    pause
    exit /b 1
)

echo.
echo setup.py executed successfully.
echo.

