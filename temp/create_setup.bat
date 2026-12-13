rem need bat & sh scripts to read text from https://raw.githubusercontent.com/shamim4s/Zero-Cost-Multi-Agent-AI/refs/heads/master/start-setup.bat and save to setup.py
@echo off
set "URL=https://raw.githubusercontent.com/shamim4s/Zero-Cost-Multi-Agent-AI/refs/heads/master/start-setup.bat"
set "OUTPUT=setup1.bat"

curl -fsSL "%URL%" -o "%OUTPUT%"

if %errorlevel% equ 0 (
    echo Successfully saved to %OUTPUT%
) else (
    echo Failed to download from %URL%
    exit /b %errorlevel%
)