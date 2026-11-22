@echo off
setlocal
if defined PALDEA_PYTHON (
    "%PALDEA_PYTHON%" "%~dp0tools\crossover.py" open
) else (
    py -3 "%~dp0tools\crossover.py" open
)
if errorlevel 1 pause
