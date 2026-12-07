@echo off
rem VX5: play the CANDIDATE build = proven shared build + every ingested candidate layer, minus the names listed in
rem D:\Games\Paldea\shared-build\manual\candidates-off.txt (one layer name per line).
rem Uses its own save (manual\save-cand) so unproven layers never touch your proven-build save.
rem   "Play Paldea Candidate Build.cmd"            play
rem   "Play Paldea Candidate Build.cmd" off        edit which candidates are switched off, then play
setlocal
set "SB=D:\Games\Paldea\shared-build"
set "M=%SB%\manual"
set "PY=C:\Users\sjbel\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
set "SEED=D:\Games\Paldea\pc-agent-20261114\private\unified-za-qa\_supplied-saves\lumiose-open-01\save"
set "MARK=D:\Games\Paldea\temp\manual-play-active.json"
if exist "D:\Games\Paldea\temp\wd-promotion-active.lock" (echo The shared build is being updated. Try again after it finishes.& exit /b 1)

if not exist "%M%" mkdir "%M%"
if not exist "%M%\candidates-off.txt" (type nul > "%M%\candidates-off.txt")
if /i "%~1"=="off" (notepad "%M%\candidates-off.txt")
"%PY%" "%~dp0.pc-work\VX_candidates.py" --play-build || (pause & exit /b 1)

set /p HOST=<"%SB%\current-host.txt"
if not exist "%M%\data-home-cand" mkdir "%M%\data-home-cand"
if not exist "%M%\save-cand\save_0\main" robocopy "%SEED%" "%M%\save-cand" /E /NFL /NDL /NJH /NJS >nul
if exist "%M%\switches.cmd" call "%M%\switches.cmd"
if exist "D:\Games\Paldea\temp\native-test-active.json" (
  echo An automated native test is running now. Playing at the same time slows both down.
  choice /m "Play anyway"
  if errorlevel 2 exit /b 0
)
set "LARECOMP_DATA_ROOT=%SB%\cand-data"
set "LARECOMP_DATA_HOME=%M%\data-home-cand"
set "LARECOMP_SAVE_DIR=%M%\save-cand"
set "LARECOMP_SETTINGS=%M%\settings-cand.ini"
set "LARECOMP_GAME_LIB=D:\Games\Paldea\pc-agent-20261114\private\unified-za-host-01\data\extracted\lasgame.dll"
set "LARECOMP_NO_LAUNCHER=1"
set "LARECOMP_NO_UPDATE_CHECK=1"
set "LARECOMP_MG_OFFLINE=1"
> "%MARK%" echo {"who": "user manual play (candidate build)"}
echo Playing the candidate build. Close the game window to finish.
start "" /wait "%HOST%"
del "%MARK%" 2>nul
endlocal
