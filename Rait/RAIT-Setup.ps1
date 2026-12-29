[CmdletBinding()]
param(
    [string]$Root = 'C:\Data\Education\ctfs\Rait',
    [string]$Challenge,
    [switch]$FoldersOnly
)

$ErrorActionPreference = 'Stop'

Write-Host "RAIT workspace: $Root" -ForegroundColor Cyan
foreach ($dir in @('chal', 'writeup', 'writeup\assets')) {
    New-Item -ItemType Directory -Path (Join-Path $Root $dir) -Force | Out-Null
}

if ($Challenge) {
    if ($Challenge -in @('.', '..') -or $Challenge -match '[<>:"/\\|?*\x00-\x1f]' -or $Challenge -match '[ .]$' -or $Challenge -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)') {
        throw 'Use a valid single Windows folder name for -Challenge.'
    }
    $challengeDir = Join-Path (Join-Path $Root 'chal') $Challenge
    $scriptDir = Join-Path $challengeDir 'scripts'
    $evidenceDir = Join-Path (Join-Path (Join-Path $Root 'writeup') 'assets') $Challenge
    New-Item -ItemType Directory -Path $challengeDir, $scriptDir, $evidenceDir -Force | Out-Null
    $desc = Join-Path $challengeDir 'desc.md'
    if (-not (Test-Path -LiteralPath $desc)) {
        Set-Content -LiteralPath $desc -Value "# $Challenge" -Encoding UTF8
    }
    Write-Host "Challenge: $challengeDir" -ForegroundColor Green
    Start-Process -FilePath notepad.exe -ArgumentList ('"{0}"' -f $desc)
}

if (-not $FoldersOnly) {
    $native = Get-Command opencode -ErrorAction SilentlyContinue
    if ($native) {
        Write-Host 'Updating native OpenCode (current release line)...' -ForegroundColor Cyan
        & opencode --version
        & opencode upgrade
        if ($LASTEXITCODE -ne 0) {
            Write-Warning 'Native update failed. Check the original installation method.'
        }
        & opencode --version
    }

    if (Get-Command wsl.exe -ErrorAction SilentlyContinue) {
        Write-Host 'Checking OpenCode in the default WSL distro...' -ForegroundColor Cyan
        & wsl.exe --exec bash -lc 'if command -v opencode >/dev/null 2>&1; then opencode --version; opencode upgrade && opencode --version; else echo "OpenCode not installed in this WSL distro."; exit 42; fi'
        if ($LASTEXITCODE -eq 42) {
            Write-Warning 'WSL has no OpenCode installation. It was not installed automatically.'
        } elseif ($LASTEXITCODE -ne 0) {
            Write-Warning 'WSL check/update did not complete. Check your distro and OpenCode install.'
        }
    } elseif (-not $native) {
        Write-Warning 'OpenCode was not found in Windows; WSL was not found.'
    }

    if (Get-Command winget.exe -ErrorAction SilentlyContinue) {
        Write-Host 'Installing or updating T3 Code...' -ForegroundColor Cyan
        & winget.exe install --id T3Tools.T3Code --exact
        if ($LASTEXITCODE -ne 0) {
            Write-Warning 'winget did not report success. Check whether T3 Code is already installed or use its official download page.'
        }
    } else {
        Write-Warning 'winget not found. Download T3 Code from https://t3.codes.'
    }
}

Write-Host ''
Write-Host "Ready: $Root" -ForegroundColor Green
Write-Host 'chal     : challenge description, supplied attachments, and scripts subfolder'
Write-Host 'writeup  : one Markdown writeup per challenge, plus screenshot assets'
Write-Host 'Add a challenge with: .\RAIT-Setup.ps1 -FoldersOnly -Challenge "Challenge Name"'
