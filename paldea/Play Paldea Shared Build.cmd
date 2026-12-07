@echo off
rem VX: play the ONE shared build by hand (visible window, sound on). Your own save and settings live in
rem D:\Games\Paldea\shared-build\manual and are never used by automated tests.
rem   "Play Paldea Shared Build.cmd"            play
rem   "Play Paldea Shared Build.cmd" switches   edit feature switches (set LARECOMP_...=1 lines), then play
setlocal
set "SB=D:\Games\Paldea\shared-build"
set "M=%SB%\manual"
set "SEED=D:\Games\Paldea\pc-agent-20261114\private\unified-za-qa\_supplied-saves\lumiose-open-01\save"
set "MARK=D:\Games\Paldea\temp\manual-play-active.json"
set "WD_GUARD=D:\Games\Paldea\temp\wd-promotion-active.lock"

if exist "%WD_GUARD%" (echo The shared build is being updated. Try again after it finishes.& exit /b 1)

if not exist "%SB%\current-host.txt" (echo Shared build not built yet: run VX_shared_build.py --build first.& pause & exit /b 1)
set /p HOST=<"%SB%\current-host.txt"
if not exist "%HOST%" (echo Host missing: %HOST%& pause & exit /b 1)

if not exist "%M%\data-home" mkdir "%M%\data-home"
if not exist "%M%\save\save_0\main" (
  echo First run: copying the supplied save into your manual-test save folder.
  robocopy "%SEED%" "%M%\save" /E /NFL /NDL /NJH /NJS >nul
)
if not exist "%M%\switches.cmd" (
  > "%M%\switches.cmd" echo rem Feature switches for manual play: one "set LARECOMP_NAME=1" per line. rem = off.
  >>"%M%\switches.cmd" echo rem set LARECOMP_FO_OPEN_TRACE=1
)
if /i "%~1"=="switches" (notepad "%M%\switches.cmd")
call "%M%\switches.cmd"

if exist "D:\Games\Paldea\temp\native-test-active.json" (
  echo An automated native test is running now. Playing at the same time slows both down.
  choice /m "Play anyway"
  if errorlevel 2 exit /b 0
)

set "LARECOMP_DATA_ROOT=%SB%\data"
set "LARECOMP_DATA_HOME=%M%\data-home"
set "LARECOMP_SAVE_DIR=%M%\save"
set "LARECOMP_SETTINGS=%M%\settings.ini"
set "LARECOMP_GAME_LIB=D:\Games\Paldea\pc-agent-20261114\private\unified-za-host-01\data\extracted\lasgame.dll"
set "LARECOMP_NO_LAUNCHER=1"
set "LARECOMP_NO_UPDATE_CHECK=1"
set "LARECOMP_MG_OFFLINE=1"

> "%MARK%" echo {"who": "user manual play", "host": "%HOST:\=/%"}
if exist "%WD_GUARD%" (
  del "%MARK%" 2>nul
  echo The shared build is being updated. Try again after it finishes.
  exit /b 1
)
echo Playing the shared build (host %HOST%). Close the game window to finish.
start "" /wait "%HOST%"
del "%MARK%" 2>nul
endlocal
