# LEKKER OS - "Add My Games" helper (Windows PowerShell 5.1+)
# Copies games you own from a folder on your PC onto the LEKKER OS SD card:
#   .nds / .dsi          -> Home\DS Games   (+ box art from GameTDB)
#   .gb / .gbc / .gba    -> Home\GB Games   (+ box art and icon from libretro-thumbnails)
# Usage: double-click "Add My Games.bat" on the SD card.
#        Optional: add-games.ps1 -Source <folder> -SdRoot <drive or folder> [-NoArt]
param([string]$Source = '', [string]$SdRoot = '', [switch]$NoArt)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

function Say([string]$t, [string]$c = 'Gray') { Write-Host $t -ForegroundColor $c }

Say ''
Say '  ==========================================' Yellow
Say '     LEKKER OS  -  Add My Games' Yellow
Say '  ==========================================' Yellow
Say ''

# ---------------------------------------------------------------- find the SD card
function Test-Sd([string]$p) { return ($p -and (Test-Path (Join-Path $p '_nds\TWiLightMenu'))) }
if (-not $SdRoot) {
    $here = Split-Path -Qualifier $PSScriptRoot
    if (Test-Sd "$here\") { $SdRoot = "$here\" }
    else {
        foreach ($d in [IO.DriveInfo]::GetDrives()) {
            if ($d.IsReady -and $d.DriveType -eq 'Removable' -and (Test-Sd $d.RootDirectory.FullName)) { $SdRoot = $d.RootDirectory.FullName; break }
        }
    }
}
if (-not (Test-Sd $SdRoot)) {
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = 'Select your LEKKER OS SD card'
    if ($dlg.ShowDialog() -ne 'OK') { Say 'Cancelled.' Red; exit 1 }
    $SdRoot = $dlg.SelectedPath
}
if (-not (Test-Sd $SdRoot)) { Say "That doesn't look like a LEKKER OS SD card (no _nds\TWiLightMenu folder)." Red; exit 1 }
Say "  SD card:     $SdRoot" Green

# ---------------------------------------------------------------- pick the games folder
if (-not $Source) {
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = 'Select the folder with YOUR games (.nds .gb .gbc .gba)'
    if ($dlg.ShowDialog() -ne 'OK') { Say 'Cancelled.' Red; exit 1 }
    $Source = $dlg.SelectedPath
}
Say "  Your games:  $Source" Green
Say ''

$tm = Join-Path $SdRoot '_nds\TWiLightMenu'
$dsDir = Join-Path $SdRoot 'Home\DS Games'
$gbDir = Join-Path $SdRoot 'Home\GB Games'
$boxDir = Join-Path $tm 'boxart'
$iconDir = Join-Path $tm 'icons'
foreach ($d in $dsDir, $gbDir, $boxDir, $iconDir) { New-Item -ItemType Directory -Force $d | Out-Null }

$web = New-Object Net.WebClient
$web.Headers.Add('User-Agent', 'LEKKER-OS-add-games')

# ---------------------------------------------------------------- image helpers
function Save-Fitted([byte[]]$png, [string]$dest, [int]$w, [int]$h, [bool]$crop) {
    $ms = New-Object IO.MemoryStream(, $png)
    $src = [Drawing.Image]::FromStream($ms)
    $bmp = New-Object Drawing.Bitmap($w, $h)
    $g = [Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.Clear([Drawing.Color]::FromArgb(255, 10, 40, 26))
    if ($crop) {   # icons: a square of the cover artwork
        # skip the console-name strip on the left and the logo band on top
        $s = [int]([Math]::Min($src.Width * 0.72, $src.Height * 0.72))
        $x0 = [int]($src.Width * 0.22); $y0 = [int]($src.Height * 0.18)
        $g.DrawImage($src, (New-Object Drawing.Rectangle(0, 0, $w, $h)), (New-Object Drawing.Rectangle($x0, $y0, $s, $s)), 'Pixel')
    } else {       # whole cover, letterboxed
        $k = [Math]::Min($w / $src.Width, $h / $src.Height)
        $dw = [int]($src.Width * $k); $dh = [int]($src.Height * $k)
        $g.DrawImage($src, [int](($w - $dw) / 2), [int](($h - $dh) / 2), $dw, $dh)
    }
    $g.Dispose()
    $bmp.Save($dest, [Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose(); $src.Dispose(); $ms.Dispose()
}

function Get-Bytes([string]$url) {
    try { return $web.DownloadData($url) } catch { return $null }
}

# DS: GameTDB small covers (128x115), looked up by the 4-letter game code in the ROM header
function Get-DsArt([string]$file, [string]$dest) {
    $fs = [IO.File]::OpenRead($file)
    $hdr = New-Object byte[] 16
    [void]$fs.Read($hdr, 0, 16); $fs.Close()
    $tid = [Text.Encoding]::ASCII.GetString($hdr, 12, 4)
    if ($tid -notmatch '^[A-Z0-9]{4}$') { return $false }
    $pref = @{ 'E' = 'US'; 'O' = 'US'; 'T' = 'US'; 'P' = 'EN'; 'J' = 'JA'; 'K' = 'KO'; 'D' = 'DE'; 'F' = 'FR'; 'S' = 'ES'; 'I' = 'IT'; 'H' = 'NL'; 'U' = 'AU'; 'V' = 'EN'; 'X' = 'EN'; 'Y' = 'EN'; 'Z' = 'EN' }
    $regions = @()
    if ($pref.ContainsKey([string]$tid[3])) { $regions += $pref[[string]$tid[3]] }
    $regions += 'US', 'EN', 'JA', 'DE', 'FR', 'AU'
    foreach ($r in ($regions | Select-Object -Unique)) {
        $b = Get-Bytes "https://art.gametdb.com/ds/coverS/$r/$tid.png"
        if ($b) { Save-Fitted $b $dest 128 115 $false; return $true }
    }
    return $false
}

# Game Boy: libretro-thumbnails "Named_Boxarts", matched by game name
$script:thumbIndex = @{}
function Get-Key([string]$n) {
    $n = [IO.Path]::GetFileNameWithoutExtension($n)
    $n = $n -replace '\([^)]*\)', '' -replace '\[[^\]]*\]', '' -replace '&', 'and'
    $n = $n -replace '^the\s+', '' -replace ',\s*the\b', ''
    return ($n.ToLower() -replace '[^a-z0-9]', '')
}
function Get-Index([string]$repo) {
    if ($script:thumbIndex.ContainsKey($repo)) { return $script:thumbIndex[$repo] }
    $map = @{}
    try {
        $root = (Invoke-RestMethod "https://api.github.com/repos/libretro-thumbnails/$repo/git/trees/master" -Headers @{ 'User-Agent' = 'LEKKER-OS-add-games' })
        $sha = ($root.tree | Where-Object { $_.path -eq 'Named_Boxarts' }).sha
        $tree = Invoke-RestMethod "https://api.github.com/repos/libretro-thumbnails/$repo/git/trees/$sha" -Headers @{ 'User-Agent' = 'LEKKER-OS-add-games' }
        foreach ($e in $tree.tree) {
            if ($e.path -notlike '*.png') { continue }
            $k = Get-Key $e.path
            $score = 0
            if ($e.path -match '\(USA') { $score = 3 } elseif ($e.path -match '\(World') { $score = 2 } elseif ($e.path -match '\(Europe') { $score = 1 }
            if (-not $map.ContainsKey($k) -or $map[$k].score -lt $score) { $map[$k] = @{ name = $e.path; score = $score } }
        }
    } catch { Say "    (couldn't reach the box art library: $($_.Exception.Message))" DarkYellow }
    $script:thumbIndex[$repo] = $map
    return $map
}
function Get-GbArt([string]$file, [string]$boxDest, [string]$iconDest) {
    $repo = switch ([IO.Path]::GetExtension($file).ToLower()) {
        '.gba' { 'Nintendo_-_Game_Boy_Advance' } '.gbc' { 'Nintendo_-_Game_Boy_Color' } default { 'Nintendo_-_Game_Boy' }
    }
    $idx = Get-Index $repo
    $k = Get-Key $file
    if (-not $idx.ContainsKey($k)) { return $false }
    $b = Get-Bytes ("https://raw.githubusercontent.com/libretro-thumbnails/$repo/master/Named_Boxarts/" + [uri]::EscapeDataString($idx[$k].name))
    if (-not $b) { return $false }
    Save-Fitted $b $boxDest 128 115 $false
    Save-Fitted $b $iconDest 32 32 $true
    return $true
}

# ---------------------------------------------------------------- copy
$files = Get-ChildItem -LiteralPath $Source -File -Recurse | Where-Object { $_.Extension -match '^\.(nds|dsi|gb|gbc|gba)$' } | Sort-Object Name
if (-not $files) { Say '  No .nds / .gb / .gbc / .gba files found in that folder.' Red; exit 1 }
Say "  Found $($files.Count) games. Copying..." Cyan
Say ''

$n = 0; $copied = 0; $skipped = 0; $art = 0; $missingArt = @()
foreach ($f in $files) {
    $n++
    $isDs = $f.Extension -match '^\.(nds|dsi)$'
    $destDir = if ($isDs) { $dsDir } else { $gbDir }
    $dest = Join-Path $destDir $f.Name
    $tag = if ($isDs) { 'DS' } else { 'GB' }
    if ((Test-Path -LiteralPath $dest) -and (Get-Item -LiteralPath $dest).Length -eq $f.Length) {
        $skipped++; $state = 'already on card'
    } else {
        Copy-Item -LiteralPath $f.FullName -Destination $dest -Force
        $copied++; $state = 'copied'
    }
    $box = Join-Path $boxDir ($f.Name + '.png')
    $artState = ''
    if (-not $NoArt -and -not (Test-Path -LiteralPath $box)) {
        $ok = if ($isDs) { Get-DsArt $f.FullName $box } else { Get-GbArt $f.FullName $box (Join-Path $iconDir ($f.Name + '.png')) }
        if ($ok) { $art++; $artState = ' + box art' } else { $missingArt += $f.Name; $artState = ' (no box art found)' }
    }
    Say ("  [{0,3}/{1}] {2}  {3}  - {4}{5}" -f $n, $files.Count, $tag, $f.Name, $state, $artState) $(if ($artState -like '*no box*') { 'DarkYellow' } else { 'Gray' })
}

Say ''
Say '  ==========================================' Yellow
Say "   Done! $copied copied, $skipped already there, $art box art added." Green
if ($missingArt.Count) { Say "   $($missingArt.Count) without box art: add your own at _nds\TWiLightMenu\boxart\<file name>.png (128 x 115)." DarkYellow }
Say '   Eject the SD card, put it in your DSi. Lekker!' Green
Say '  ==========================================' Yellow
