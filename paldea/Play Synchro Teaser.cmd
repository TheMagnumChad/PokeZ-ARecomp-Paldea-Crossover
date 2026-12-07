@echo off
setlocal
set "SYNCHRO_PY=C:\Users\sjbel\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
"%SYNCHRO_PY%" -B "%~dp0.pc-work\Synchro_teaser_play.py"
if errorlevel 1 pause
