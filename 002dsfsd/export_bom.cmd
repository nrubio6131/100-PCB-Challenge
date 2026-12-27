@echo off
setlocal
cd /d "%~dp0"

set "PROJECT_COUNT=0"
set "PROJECT_FILE="
for %%F in ("%~dp0*.kicad_pro") do if exist "%%~fF" (
    set /a PROJECT_COUNT+=1 >nul
    set "PROJECT_FILE=%%~fF"
)
if not "%PROJECT_COUNT%"=="1" (
    echo Expected exactly one .kicad_pro file next to this command file.
    goto :failed
)
if not exist "%~dp0datapack.kicad_jobset" (
    echo Missing datapack.kicad_jobset.
    goto :failed
)
if exist "%~dp0BOM_only" (
    echo BOM_only already exists. Move or remove it before running again.
    goto :failed
)

if not defined KICAD_CLI (
    if exist "%ProgramFiles%\KiCad\10.0\bin\kicad-cli.exe" (
        set "KICAD_CLI=%ProgramFiles%\KiCad\10.0\bin\kicad-cli.exe"
    ) else (
        for %%I in (kicad-cli.exe) do set "KICAD_CLI=%%~$PATH:I"
    )
)
if not defined KICAD_CLI (
    echo KiCad CLI not found. Set KICAD_CLI to the full path of kicad-cli.exe.
    goto :failed
)
if not exist "%KICAD_CLI%" (
    echo KiCad CLI not found at "%KICAD_CLI%".
    goto :failed
)

"%KICAD_CLI%" jobset run --file "%~dp0datapack.kicad_jobset" --output "BOM only" "%PROJECT_FILE%"
if errorlevel 1 goto :failed
if not exist "%~dp0BOM_only\bom.csv" (
    echo The jobset did not create BOM_only\bom.csv.
    goto :failed
)
echo.
echo BOM export completed: "%~dp0BOM_only\bom.csv"
pause
exit /b 0

:failed
echo.
echo BOM export failed.
pause
exit /b 1
