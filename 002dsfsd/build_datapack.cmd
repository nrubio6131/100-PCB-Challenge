@echo off
setlocal
cd /d "%~dp0"

python "%~dp0scripts\build_datapack.py"
set "RESULT=%ERRORLEVEL%"

echo.
if not "%RESULT%"=="0" echo Datapack build failed with exit code %RESULT%.
if "%RESULT%"=="0" echo Datapack build completed.
pause
exit /b %RESULT%
