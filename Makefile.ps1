# OECD Finance Pipeline — dev commands
# Usage: .\Makefile.ps1 help

param(
    [Parameter(Position = 0)]
    [string]$Target = "help",
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Extra = @()
)

$Root = $PSScriptRoot

function Import-DotEnv {
    param([string]$Path)
    if (-not (Test-Path $Path)) { return }
    Get-Content $Path | ForEach-Object {
        $line = $_.Trim()
        if ($line -eq "" -or $line.StartsWith("#")) { return }
        $eq = $line.IndexOf("=")
        if ($eq -lt 1) { return }
        $name = $line.Substring(0, $eq).Trim()
        $value = $line.Substring($eq + 1).Trim().Trim('"').Trim("'")
        Set-Item -Path "env:$name" -Value $value
    }
}

function Show-Help {
    Write-Host "  install     pip install -e .[dev]"
    Write-Host "  extract     Fetch OECD CSV from API (OECD_API_URL in .env)"
    Write-Host "  load        Transform + load into SQLite"
    Write-Host "  pipeline    extract + load"
    Write-Host "  test        Run unit tests"
}

switch ($Target) {
    "help" { Show-Help }
    "install" {
        Set-Location $Root
        pip install -e ".[dev]"
    }
    "extract" {
        Set-Location $Root
        Import-DotEnv (Join-Path $Root ".env")
        oecd-pipeline --extract
    }
    "load" {
        Set-Location $Root
        Import-DotEnv (Join-Path $Root ".env")
        oecd-pipeline --load
    }
    "pipeline" {
        Set-Location $Root
        Import-DotEnv (Join-Path $Root ".env")
        oecd-pipeline --extract
        oecd-pipeline --load
    }
    "test" {
        Set-Location $Root
        pytest tests -v
    }
    default {
        Write-Error "Unknown target: $Target"
        exit 1
    }
}
