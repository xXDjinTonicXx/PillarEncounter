# Windows PowerShell 5.1. Doppelklick auf Rotunde-Editor.cmd baut und öffnet die Karte.
# -BuildOnly baut nur das Projekt. -DryRun prüft die Pfade und zeigt die Befehle.
[CmdletBinding()]
param([switch]$DryRun, [switch]$BuildOnly)

$ErrorActionPreference = 'Stop'
try {
    $Root = Split-Path -Parent $PSScriptRoot
    $Project = Join-Path $Root 'PillarEncounter.uproject'
    $Map = 'L_XR_Rotunde_EG'
    if (-not (Test-Path -LiteralPath $Project -PathType Leaf)) {
        throw "Projektdatei fehlt. Prüfe $Project"
    }
    if (-not $BuildOnly) {
        $Level = Join-Path $Root "Content\Levels\$Map.umap"
        if (-not (Test-Path -LiteralPath $Level -PathType Leaf) -or
            (Get-Item -LiteralPath $Level).Length -lt 1024) {
            throw "Die Karte $Map fehlt oder ist unvollständig. Prüfe den Branch und lade die Dateien mit git lfs pull."
        }
    }

    $Installed = Get-ItemPropertyValue -LiteralPath 'HKLM:\SOFTWARE\EpicGames\Unreal Engine\5.8' -Name InstalledDirectory -ErrorAction SilentlyContinue
    $Bases = @($Installed, "$env:ProgramFiles\Epic Games\UE_5.8")
    $Manifest = Join-Path $env:ProgramData 'Epic\UnrealEngineLauncher\LauncherInstalled.dat'
    if (Test-Path -LiteralPath $Manifest -PathType Leaf) {
        try {
            $Launcher = Get-Content -Raw -LiteralPath $Manifest -Encoding UTF8 | ConvertFrom-Json
            $Bases += @($Launcher.InstallationList | Where-Object AppName -eq 'UE_5.8' | Select-Object -ExpandProperty InstallLocation)
        } catch {
            Write-Warning 'Die Installationsliste von Epic konnte nicht gelesen werden.'
        }
    }
    $Build = $null
    foreach ($Base in $Bases) {
        if (-not $Base) { continue }
        $Batch = Join-Path $Base 'Engine\Build\BatchFiles\Build.bat'
        $Editor = Join-Path $Base 'Engine\Binaries\Win64\UnrealEditor.exe'
        if ((Test-Path -LiteralPath $Batch -PathType Leaf) -and (Test-Path -LiteralPath $Editor -PathType Leaf)) {
            $Build = $Batch
            break
        }
    }
    if (-not $Build) {
        throw 'Unreal Engine 5.8 fehlt oder ist unvollständig. Prüfe die Installation im Epic Games Launcher.'
    }

    $BuildArgs = @('PillarEncounterEditor', 'Win64', 'Development', "-Project=$Project", '-WaitMutex', '-NoHotReloadFromIDE')
    $EditorArgs = @(('"{0}"' -f $Project), "/Game/Levels/$Map")
    if ($DryRun) {
        Write-Host 'Testlauf ohne Kompilieren oder Öffnen'
        Write-Host ('"{0}" "{1}"' -f $Build, ($BuildArgs -join '" "'))
        if (-not $BuildOnly) { Write-Host ('"{0}" {1}' -f $Editor, ($EditorArgs -join ' ')) }
        exit 0
    }

    Write-Host 'Kompiliere PillarEncounterEditor für Win64 (Development).'
    & $Build @BuildArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Kompilieren fehlgeschlagen (Code $LASTEXITCODE). Prüfe die erste Fehlermeldung oben. Benötigt werden die Visual Studio C++-Buildtools mit MSVC und Windows SDK."
    }
    if (-not $BuildOnly) {
        Write-Host "Öffne $Map im Unreal Editor."
        Start-Process -FilePath $Editor -ArgumentList $EditorArgs -WorkingDirectory $Root
    }
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
