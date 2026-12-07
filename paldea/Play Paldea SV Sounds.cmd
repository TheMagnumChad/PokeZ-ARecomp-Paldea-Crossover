@echo off
rem XT: the same session as "Play Paldea Teaser.cmd" plus SV's background beds (Stage 1). See .pc-work\XT_listen_stage1.md
cd /d "%~dp0"
"C:\Users\sjbel\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -B .pc-work\XT_sv_play.py play teaser %*
pause
