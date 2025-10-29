# Script Name: system_cleanup.ps1
# Description: Performs basic Windows system cleanup tasks
# Author: OKReaper Repository
# Version: 1.0
# Date: 2025-10-02
# Dependencies: PowerShell 5.0+, Administrator privileges recommended
# Usage: .\system_cleanup.ps1

[CmdletBinding()]
param(
    [switch]$WhatIf = $false
)

Write-Host "=== Windows System Cleanup Script ===" -ForegroundColor Green
Write-Host "Starting cleanup process..." -ForegroundColor Yellow

if ($WhatIf) {
    Write-Host "Running in WhatIf mode - no changes will be made" -ForegroundColor Cyan
}

# Function to get folder size
function Get-FolderSize {
    param([string]$Path)
    if (Test-Path $Path) {
        $size = (Get-ChildItem -Path $Path -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum
        return [math]::Round($size / 1MB, 2)
    }
    return 0
}

# Clean Temporary Files
Write-Host "`nCleaning temporary files..." -ForegroundColor Yellow
$tempPaths = @(
    "$env:TEMP",
    "$env:LOCALAPPDATA\Temp",
    "C:\Windows\Temp"
)

$totalCleaned = 0
foreach ($path in $tempPaths) {
    if (Test-Path $path) {
        $sizeBefore = Get-FolderSize -Path $path
        Write-Host "Cleaning: $path (Size: $sizeBefore MB)" -ForegroundColor White
        
        if (-not $WhatIf) {
            try {
                Get-ChildItem -Path $path -Recurse -Force -ErrorAction SilentlyContinue | 
                Remove-Item -Force -Recurse -ErrorAction SilentlyContinue
                $sizeAfter = Get-FolderSize -Path $path
                $cleaned = $sizeBefore - $sizeAfter
                $totalCleaned += $cleaned
                Write-Host "Cleaned: $cleaned MB" -ForegroundColor Green
            }
            catch {
                Write-Host "Error cleaning $path : $($_.Exception.Message)" -ForegroundColor Red
            }
        }
    }
}

# Clean Recycle Bin
Write-Host "`nCleaning Recycle Bin..." -ForegroundColor Yellow
if (-not $WhatIf) {
    try {
        Clear-RecycleBin -Force -ErrorAction SilentlyContinue
        Write-Host "Recycle Bin cleaned" -ForegroundColor Green
    }
    catch {
        Write-Host "Error cleaning Recycle Bin: $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Clean Windows Update Cache
Write-Host "`nCleaning Windows Update cache..." -ForegroundColor Yellow
$updateCachePath = "C:\Windows\SoftwareDistribution\Download"
if (Test-Path $updateCachePath) {
    $sizeBefore = Get-FolderSize -Path $updateCachePath
    Write-Host "Update cache size: $sizeBefore MB" -ForegroundColor White
    
    if (-not $WhatIf) {
        try {
            Stop-Service -Name wuauserv -Force -ErrorAction SilentlyContinue
            Get-ChildItem -Path $updateCachePath -Recurse -Force -ErrorAction SilentlyContinue | 
            Remove-Item -Force -Recurse -ErrorAction SilentlyContinue
            Start-Service -Name wuauserv -ErrorAction SilentlyContinue
            $sizeAfter = Get-FolderSize -Path $updateCachePath
            $cleaned = $sizeBefore - $sizeAfter
            $totalCleaned += $cleaned
            Write-Host "Cleaned: $cleaned MB" -ForegroundColor Green
        }
        catch {
            Write-Host "Error cleaning update cache: $($_.Exception.Message)" -ForegroundColor Red
        }
    }
}

Write-Host "`n=== Cleanup Summary ===" -ForegroundColor Green
Write-Host "Total space cleaned: $totalCleaned MB" -ForegroundColor Cyan

if ($WhatIf) {
    Write-Host "This was a simulation. Run without -WhatIf to perform actual cleanup." -ForegroundColor Yellow
}

Write-Host "Cleanup completed!" -ForegroundColor Green