@echo off
rem VQ97: the daylight teaser (Cabo Poco court at 10:00, new ground, Sprigatito material fix, Nemona's ball, the
rem after-battle fix, Compass rules). Visible, sound on, your controls. Falls back to "Play Paldea Teaser.cmd"'s
rem route until the daylight start has passed its test. See .pc-work\VQ_play_teaser_r97.py.
setlocal
set "PY=C:\Users\sjbel\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
"%PY%" -B "%~dp0.pc-work\VQ_play_teaser_r97.py" %*
pause
endlocal
