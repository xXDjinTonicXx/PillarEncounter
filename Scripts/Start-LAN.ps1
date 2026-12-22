# Windows PowerShell 5.1. Test ohne Spielstart: .\Scripts\Start-LAN.ps1 -Mode Camera -IP 192.168.1.20 -DryRun
param(
    [ValidateSet('Host','VR','Camera','Preview')][string]$Mode,
    [Alias('HostIP','Address')][string]$IP,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'

function Test-PrivateIPv4([string]$Text) {
    $Parsed = $null
    # Nur die kanonische Schreibweise zulassen. Keine Ports, Optionen oder verkürzten Adressen.
    if (-not [Net.IPAddress]::TryParse($Text, [ref]$Parsed) -or
        $Parsed.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork -or
        -not [string]::Equals($Parsed.ToString(), $Text, [StringComparison]::Ordinal)) { return $false }
    $Bytes = $Parsed.GetAddressBytes()
    return ($Bytes[0] -eq 10 -or
        ($Bytes[0] -eq 172 -and $Bytes[1] -ge 16 -and $Bytes[1] -le 31) -or
        ($Bytes[0] -eq 192 -and $Bytes[1] -eq 168))
}

function Get-LanAddresses {
    foreach ($Adapter in [Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
        if ($Adapter.OperationalStatus -ne 'Up') { continue }
        foreach ($Entry in $Adapter.GetIPProperties().UnicastAddresses) {
            $Address = $Entry.Address.ToString()
            if (Test-PrivateIPv4 $Address) { "$Address   ($($Adapter.Name))" }
        }
    }
}

try {
    $Root = Split-Path -Parent $PSScriptRoot
    $Project = Join-Path $Root 'PillarEncounter.uproject'
    $Map = 'L_XR_Rotunde_EG'
    $Module = Join-Path $Root 'Binaries\Win64\UnrealEditor-PillarEncounter.dll'
    if (-not (Test-Path -LiteralPath $Project -PathType Leaf)) { throw "Projekt fehlt. Prüfe $Project" }
    if (-not (Test-Path -LiteralPath (Join-Path $Root "Content\Levels\$Map.umap") -PathType Leaf)) {
        throw "Die Map $Map fehlt. Prüfe deinen Branch und Git LFS."
    }
    $Installed = Get-ItemPropertyValue -LiteralPath 'HKLM:\SOFTWARE\EpicGames\Unreal Engine\5.8' -Name InstalledDirectory -ErrorAction SilentlyContinue
    $Bases = @($Installed, "$env:ProgramFiles\Epic Games\UE_5.8")
    $Manifest = Join-Path $env:ProgramData 'Epic\UnrealEngineLauncher\LauncherInstalled.dat'
    if (Test-Path -LiteralPath $Manifest -PathType Leaf) {
        $Launcher = Get-Content -Raw -LiteralPath $Manifest -Encoding UTF8 | ConvertFrom-Json -ErrorAction SilentlyContinue
        $Bases += @($Launcher.InstallationList | Where-Object AppName -eq 'UE_5.8' | Select-Object -ExpandProperty InstallLocation)
    }
    $Editor = $null
    foreach ($Base in $Bases) {
        if (-not $Base) { continue }
        $Exe = Join-Path $Base 'Engine\Binaries\Win64\UnrealEditor.exe'
        if (Test-Path -LiteralPath $Exe -PathType Leaf) { $Editor = $Exe; break }
    }
    if (-not $Editor) { throw 'UnrealEditor.exe fehlt. Prüfe die Installation von Unreal Engine 5.8 im Epic Games Launcher.' }
    if (-not (Test-Path -LiteralPath $Module -PathType Leaf)) {
        throw 'Das Spielmodul fehlt. Baue PillarEncounterEditor für Win64 in Development mit UE 5.8 und starte diese Datei erneut.'
    }

    Write-Host 'Pillar Encounter   |   LAN für zwei Spieler' -ForegroundColor Cyan
    if (-not $Mode -and $PSBoundParameters.ContainsKey('IP')) { $Mode = 'Camera' }
    if (-not $Mode -and $DryRun) { $Mode = 'Host' }
    if (-not $Mode) {
        Write-Host '1   Klinik erkunden am PC  (Host)'
        Write-Host '2   Klinik erkunden in VR  (Host mit verbundenem Headset)'
        Write-Host '3   Kameras bedienen am zweiten PC'
        Write-Host '4   Kameras alleine testen  (Vorschau ohne LAN)'
        Write-Host '0   Beenden'
        do {
            switch (Read-Host 'Wähle 1, 2, 3, 4 oder 0') {
                '1' { $Mode = 'Host' }
                '2' { $Mode = 'VR' }
                '3' { $Mode = 'Camera' }
                '4' { $Mode = 'Preview' }
                '0' { exit 0 }
            }
        } until ($Mode)
    }

    $Port = 7777
    if ($Mode -eq 'Camera') {
        if (-not $DryRun -and -not $PSBoundParameters.ContainsKey('IP')) {
            Write-Host 'Warte, bis beim Host die Klinik geladen ist.'
            do {
                $IP = Read-Host 'Private IPv4 des Hosts ohne Port (Enter zum Beenden)'
                if (-not $IP) { exit 0 }
                if (Test-PrivateIPv4 $IP) { break }
                Write-Warning 'Gib eine private IPv4 wie 192.168.1.20 ein.'
            } while ($true)
        }
        if (-not (Test-PrivateIPv4 $IP)) { throw 'Ungültige Hostadresse. Erlaubt ist eine private IPv4 ohne Port.' }
        $Destination = "$($IP):$Port"
        Write-Host "Verbinde mit $Destination. Wechsle die Kamera mit Q/E oder Pfeil links/rechts."
    } elseif ($Mode -eq 'Preview') {
        $Destination = "/Game/Levels/$Map"
        Write-Host 'Vorschau ohne Netzwerk. Gespeicherte Kameras mit Q/E, Pfeiltasten oder Mausrad testen.'
    } else {
        $Destination = "/Game/Levels/$Map" + '?listen?WardCCTV=1'
        Write-Host 'Sobald die Klinik geladen ist, gib dem zweiten Spieler die Adresse eures gemeinsamen LANs oder WLANs.'
        $Addresses = @(Get-LanAddresses)
        if (-not $Addresses.Count) { Write-Warning 'Keine private IPv4 gefunden. Prüfe deine Netzwerkverbindung.' }
        foreach ($Address in $Addresses) { Write-Host "  $Address" -ForegroundColor Green }
    }
    if ($Mode -ne 'Preview') { Write-Host 'Zum Sprechen V gedrückt halten.' }
    $LaunchArgs = @(('"{0}"' -f $Project), $Destination, '-game', '-NoSteam', '-NoLiveCoding')
    if ($Mode -in 'Host','VR') { $LaunchArgs += "-port=$Port" }
    if ($Mode -eq 'Preview') { $LaunchArgs += @('-WardCameraPreview','-windowed','-ResX=1280','-ResY=720') }
    if ($Mode -ne 'VR') { $LaunchArgs += @('-NoHMD', '-NoXR') }
    if ($DryRun) {
        Write-Host ('Testlauf ohne Start   "{0}" {1}' -f $Editor, ($LaunchArgs -join ' '))
    } else {
        Start-Process -FilePath $Editor -ArgumentList $LaunchArgs -WorkingDirectory $Root
    }
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
