@echo off
rem VQ82: play the teaser candidate setup by hand (visible, sound on, your controls). See .pc-work\VQ_play_teaser.md.
rem   "Play Paldea Teaser.cmd"              teaser (Sprigatito alone, at the Cabo Poco court at 10:00 once that start is verified)
rem   "Play Paldea Teaser.cmd" --dawn       the old start: Lumiose at 03:03, travel to Cabo Poco yourself (dawn there)
rem   "Play Paldea Teaser.cmd" lumiose      the same session for a stock Lumiose walk (do not open the travel list)
rem   add  --hz 120  once host mh-80 exists
setlocal
set "PY=C:\Users\sjbel\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
"%PY%" -B "%~dp0.pc-work\VQ_play_teaser.py" %*
pause
endlocal
