
from pathlib import Path

INSTALL_ROOT = Path(r"C:\Ai-dev\AI-DevTeam")
FREELLM_DIR = INSTALL_ROOT / "freellmapi"

BAT_CONTENT = f'''@echo off
title FreeLLMAPI Gateway

cd /d "{FREELLM_DIR}"

npm run dev

pause
'''

BAT_FILE = INSTALL_ROOT / "run_freellmapi.bat"

BAT_FILE.write_text(BAT_CONTENT, encoding="utf-8")

print(f"BAT file created successfully:")
print(BAT_FILE)
