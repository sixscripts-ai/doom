@echo off
REM Script Name: backup_files.bat
REM Description: Creates a backup of specified directory
REM Author: OKReaper Repository
REM Version: 1.0
REM Date: 2025-10-02
REM Dependencies: Windows Command Prompt
REM Usage: backup_files.bat [source_directory] [backup_directory]

setlocal enabledelayedexpansion

echo === File Backup Script ===

REM Check if parameters are provided
if "%~1"=="" (
    echo Usage: backup_files.bat [source_directory] [backup_directory]
    echo Example: backup_files.bat "C:\Documents" "D:\Backups"
    pause
    exit /b 1
)

if "%~2"=="" (
    echo Usage: backup_files.bat [source_directory] [backup_directory]
    echo Example: backup_files.bat "C:\Documents" "D:\Backups"
    pause
    exit /b 1
)

set SOURCE_DIR=%~1
set BACKUP_DIR=%~2

REM Check if source directory exists
if not exist "%SOURCE_DIR%" (
    echo Error: Source directory "%SOURCE_DIR%" does not exist.
    pause
    exit /b 1
)

REM Create backup directory if it doesn't exist
if not exist "%BACKUP_DIR%" (
    echo Creating backup directory: %BACKUP_DIR%
    mkdir "%BACKUP_DIR%"
)

REM Generate timestamp for backup folder
for /f "tokens=2 delims==" %%a in ('wmic OS Get localdatetime /value') do set "dt=%%a"
set "YY=%dt:~2,2%" & set "YYYY=%dt:~0,4%" & set "MM=%dt:~4,2%" & set "DD=%dt:~6,2%"
set "HH=%dt:~8,2%" & set "Min=%dt:~10,2%" & set "Sec=%dt:~12,2%"
set "timestamp=%YYYY%-%MM%-%DD%_%HH%-%Min%-%Sec%"

set BACKUP_FOLDER=%BACKUP_DIR%\backup_%timestamp%

echo Source Directory: %SOURCE_DIR%
echo Backup Directory: %BACKUP_FOLDER%
echo.

echo Starting backup process...
xcopy "%SOURCE_DIR%" "%BACKUP_FOLDER%" /E /I /H /Y

if %errorlevel% equ 0 (
    echo.
    echo Backup completed successfully!
    echo Backup location: %BACKUP_FOLDER%
) else (
    echo.
    echo Backup failed with error code: %errorlevel%
)

echo.
pause