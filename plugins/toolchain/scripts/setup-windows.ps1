<#
.SYNOPSIS
    Lists, in install order, the tools this plugin's dependents share on
    Windows, and with -Install installs the missing ones for this user
    alone. az, which it does not install, stays the fabric plugin's own
    check.
.DESCRIPTION
    Bare, it only reads: a row per tool, where a new process finds it and
    at what version, then the commands still owed, in order. With -Install
    it runs each owed command, then reads again. It ends on one line:
    restart Claude Code and the app or terminal it was started from, since
    neither sees a PATH written after it started.

    WINDOWS POWERSHELL 5.1. It runs before pwsh exists, so it is written
    for powershell.exe and kept ASCII: 5.1 reads a script with no BOM in
    the ANSI code page.

    ORDER. Git for Windows first: on Windows no plugin hook starts without
    Git Bash, and Claude Code registers no Bash tool. Then gh and its
    sign-in, pwsh 7, uv and jq, and pre-commit, which uv installs.

    FOR THIS USER ALONE. No command needs admin. Git: winget hands an Inno
    installer no scope switch, so --scope user only picks the manifest's
    user entry, the same file as its machine entry, and the installer
    installs per user because it runs without admin rights: it asks for
    the lowest privileges and writes HKCU, not HKLM, when not elevated
    (winget-cli's default Inno switches in ManifestCommon.cpp; Git.Git
    2.56.1's installer manifest; Git for Windows' install.iss; all read
    2026-12-03). So -Install refuses an elevated run, which would install
    for all users, or into the admin's profile. gh: winget's portable zip
    under --scope user, where winget would otherwise pick the machine-wide
    MSI. pwsh: the MSIX package, the only one from 7.7.0, installed per
    user (Learn, "Install PowerShell 7 on Windows", read 2026-12-03). uv
    and jq: portable. pre-commit: uv's own tool folder.

    OUTSIDE CLAUDE. -Install refuses to run where CLAUDECODE is 1, as in a
    Claude Code session's shell: the desktop app's shells run in its MSIX
    package, where HKCU writes, PATH among them, stay private to it
    (observed 2026-11-12), and no session sees a PATH written after it
    started. A session runs this bare and hands the developer the line.

    THE PATH IT READS. It first rebuilds its own PATH from the machine and
    user values in the registry, so a terminal opened before an install
    reports what a new process finds, as Claude Code will after a restart,
    and rebuilds it again after each install so that a later step finds an
    earlier one's tool. TOOLCHAIN_SETUP_KEEP_PATH=1 keeps the inherited
    PATH instead, and LOCALAPPDATA names winget's folder: the test seams.
.PARAMETER Install
    Run each owed command, then read again. Run it from a terminal outside
    Claude Code, not elevated. gh's sign-in prompts, so it runs only where
    a keyboard can answer, and is listed as owed otherwise.
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File setup-windows.ps1

    Reads: a row per tool, then the commands still owed, in order.
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File setup-windows.ps1 -Install

    Runs the owed commands, gh's sign-in included, then reads again.
#>
[CmdletBinding()]
param(
    [switch]$Install
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$script:NativeExit = 0
$restartLine = 'Then restart Claude Code, and the app or terminal it was started from: neither sees a PATH written after it started.'

#region Helpers

function Sync-ProcessPath {
    # The PATH a new process gets: machine entries, then user ones, as
    # Windows composes them. The reads come back expanded, which suits a
    # process's PATH; nothing here writes the registry.
    if ($env:TOOLCHAIN_SETUP_KEEP_PATH -eq '1') {
        return
    }
    $parts = @(
        [Environment]::GetEnvironmentVariable('Path', 'Machine'),
        [Environment]::GetEnvironmentVariable('Path', 'User')
    ) | Where-Object { $_ }
    $env:Path = $parts -join ';'
}

function Find-Tool {
    # Only a file Windows would run by that name: Get-Command also returns
    # an extensionless file, such as a Git Bash wrapper script named gh, which
    # PowerShell cannot run (2026-12-03).
    param([string]$Name)
    $runnable = @('.com', '.exe', '.bat', '.cmd')
    if ($env:PATHEXT) {
        $runnable = @($env:PATHEXT -split ';' | Where-Object { $_ })
    }
    $found = @(Get-Command -Name $Name -CommandType Application -ErrorAction SilentlyContinue |
            Where-Object { $_.Extension -and ($runnable -contains $_.Extension) })
    if ($found.Count -eq 0) {
        return $null
    }
    return $found[0].Path
}

function Invoke-Native {
    # stdout as lines, stderr dropped, the exit code in $script:NativeExit.
    # Under 'Stop', 5.1 throws at a native program's first stderr line, so
    # the preference is Continue for this call alone.
    param([string]$FilePath, [string[]]$ArgumentList)
    $ErrorActionPreference = 'Continue'
    $lines = @(& $FilePath @ArgumentList 2>$null)
    $script:NativeExit = $LASTEXITCODE
    return $lines
}

function Get-ToolVersion {
    param([string]$Path)
    $lines = @(Invoke-Native -FilePath $Path -ArgumentList @('--version'))
    if ($script:NativeExit -ne 0 -or $lines.Count -eq 0) {
        return $null
    }
    if ("$($lines[0])" -match '\d+(\.\d+)+') {
        return $Matches[0]
    }
    return '?'
}

function ConvertTo-Step {
    # MayFail: a step whose failure does not stop the next, as an uninstall
    # that finds no record.
    param([string]$Exe, [string[]]$Arguments, [switch]$Prompts, [switch]$MayFail)
    [pscustomobject]@{
        Exe       = $Exe
        Arguments = $Arguments
        Prompts   = [bool]$Prompts
        MayFail   = [bool]$MayFail
        Text      = (@($Exe) + $Arguments) -join ' '
    }
}

function ConvertTo-Row {
    param([string]$Tool, [string]$Path, [string]$Version, [string]$Status, [object[]]$Steps = @())
    [pscustomobject]@{
        Tool    = $Tool
        Where   = $(if ($Path) { $Path } else { '-' })
        Version = $(if ($Version) { $Version } else { '-' })
        Status  = $Status
        Steps   = @($Steps)
    }
}

function Test-CanPrompt {
    # [Environment]::UserInteractive alone is True in an agent's shell too.
    return [Environment]::UserInteractive -and -not [Console]::IsInputRedirected
}

function Test-Elevated {
    $principal = New-Object Security.Principal.WindowsPrincipal(
        [Security.Principal.WindowsIdentity]::GetCurrent())
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

#endregion

#region Rows

function Get-WingetRow {
    # A tool winget installs: its row, or its install line where missing.
    param([string]$Tool, [string]$Command, [string[]]$InstallArgs)
    $path = Find-Tool $Command
    if (-not $path) {
        return ConvertTo-Row -Tool $Tool -Status 'missing' -Steps @(ConvertTo-Step 'winget' $InstallArgs)
    }
    $version = Get-ToolVersion $path
    if (-not $version) {
        return ConvertTo-Row -Tool $Tool -Path $path -Status 'found, but --version failed'
    }
    return ConvertTo-Row -Tool $Tool -Path $path -Version $version -Status 'ok'
}

function Get-GhRow {
    # The board skills run gh project, which needs the project scope that a
    # default sign-in lacks: its minimum scopes are repo, read:org and gist
    # (gh project --help, gh auth login --help, gh 2.106.0, 2026-12-03).
    $login = ConvertTo-Step 'gh' @('auth', 'login', '--scopes', 'project') -Prompts
    $install = ConvertTo-Step 'winget' @('install', '--id', 'GitHub.cli', '--exact', '--source', 'winget', '--scope', 'user')
    $path = Find-Tool 'gh'
    if (-not $path) {
        # winget's per-user gh lives in its package folder, put on PATH by a
        # link an upgrade can delete; an install then answers already
        # installed and changes nothing, so the uninstall comes first, and
        # the install runs even where the uninstall finds no record, as one
        # a package kept private reads as none from outside it (observed
        # 2026-11-02 and 2026-11-30; toolchain.sh's gh_unlinked).
        $package = $null
        if ($env:LOCALAPPDATA) {
            $package = Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\GitHub.cli_Microsoft.Winget.Source_8wekyb3d8bbwe\bin\gh.exe'
        }
        if ($package -and (Test-Path -LiteralPath $package)) {
            $uninstall = ConvertTo-Step 'winget' @('uninstall', '--id', 'GitHub.cli', '--exact') -MayFail
            return ConvertTo-Row -Tool 'gh' -Status 'installed, its link lost' -Steps @($uninstall, $install, $login)
        }
        return ConvertTo-Row -Tool 'gh' -Status 'missing' -Steps @($install, $login)
    }
    $version = Get-ToolVersion $path
    if (-not $version) {
        return ConvertTo-Row -Tool 'gh' -Path $path -Status 'found, but --version failed'
    }
    # gh auth token reads gh's own store and calls no API; its output, the
    # token, is dropped here.
    $null = Invoke-Native -FilePath $path -ArgumentList @('auth', 'token')
    if ($script:NativeExit -ne 0) {
        return ConvertTo-Row -Tool 'gh' -Path $path -Version $version -Status 'not signed in' -Steps @($login)
    }
    $json = (Invoke-Native -FilePath $path -ArgumentList @('auth', 'status', '--json', 'hosts', '--active', '--hostname', 'github.com')) -join "`n"
    # gh auth token answers 0 for a token GitHub has revoked or expired, as
    # it reads only gh's store; status then says state "error" and leaves
    # scopes out (gh's pkg/cmd/auth/status/status.go).
    $scopes = $null
    $state = $null
    $errorText = ''
    try {
        $entry = @(($json | ConvertFrom-Json).hosts.'github.com')[0]
        $state = [string]$entry.state
        if ($entry.PSObject.Properties['error']) {
            $errorText = [string]$entry.error
        }
        if ($entry.PSObject.Properties['scopes']) {
            $scopes = [string]$entry.scopes
        }
    }
    catch {
        $scopes = $null
    }
    # Only a 401 is GitHub refusing the token; any other error, a 5xx or a
    # proxy or TLS failure, is GitHub not reached, which no sign-in mends.
    if ($state -eq 'refresh_expired' -or ($state -eq 'error' -and $errorText -match '\bHTTP 401\b')) {
        return ConvertTo-Row -Tool 'gh' -Path $path -Version $version -Status 'token rejected' -Steps @($login)
    }
    if (-not $scopes) {
        # An older gh with no --json, or a token whose scopes gh cannot
        # read, such as a fine-grained one in GH_TOKEN.
        return ConvertTo-Row -Tool 'gh' -Path $path -Version $version -Status 'signed in, scopes not read'
    }
    if (@($scopes -split ',\s*') -contains 'project') {
        return ConvertTo-Row -Tool 'gh' -Path $path -Version $version -Status 'ok'
    }
    $refresh = ConvertTo-Step 'gh' @('auth', 'refresh', '--scopes', 'project') -Prompts
    return ConvertTo-Row -Tool 'gh' -Path $path -Version $version -Status 'signed in, no project scope' -Steps @($refresh)
}

function Get-PreCommitRow {
    # uv tool install answers already installed for a copy off PATH, and
    # update-shell puts uv's tool folder on the user's PATH, or says it is
    # there: both are safe to run again.
    $path = Find-Tool 'pre-commit'
    if ($path) {
        $version = Get-ToolVersion $path
        if (-not $version) {
            return ConvertTo-Row -Tool 'pre-commit' -Path $path -Status 'found, but --version failed'
        }
        return ConvertTo-Row -Tool 'pre-commit' -Path $path -Version $version -Status 'ok'
    }
    return ConvertTo-Row -Tool 'pre-commit' -Status 'missing' -Steps @(
        (ConvertTo-Step 'uv' @('tool', 'install', 'pre-commit')),
        (ConvertTo-Step 'uv' @('tool', 'update-shell'))
    )
}

function Get-ToolState {
    @(
        (Get-WingetRow -Tool 'Git for Windows' -Command 'git' -InstallArgs @('install', '--id', 'Git.Git', '--exact', '--source', 'winget', '--scope', 'user')),
        (Get-GhRow),
        # The MSIX is pinned, not left to winget's default, a policy that has
        # changed once already: winget's default became MSIX at 7.6.0.
        (Get-WingetRow -Tool 'pwsh 7' -Command 'pwsh' -InstallArgs @('install', '--id', 'Microsoft.PowerShell', '--exact', '--source', 'winget', '--installer-type', 'msix')),
        (Get-WingetRow -Tool 'uv' -Command 'uv' -InstallArgs @('install', '--id', 'astral-sh.uv', '--exact', '--source', 'winget')),
        (Get-WingetRow -Tool 'jq' -Command 'jq' -InstallArgs @('install', '--id', 'jqlang.jq', '--exact', '--source', 'winget')),
        (Get-PreCommitRow)
    )
}

#endregion

#region Report

function Write-Report {
    param([object[]]$Rows)
    $format = '{0,-16} {1,-10} {2,-28} {3}'
    Write-Output ($format -f 'Tool', 'Version', 'Status', 'Found at')
    foreach ($row in $Rows) {
        Write-Output ($format -f $row.Tool, $row.Version, $row.Status, $row.Where)
    }
}

function Get-OwedStep {
    param([object[]]$Rows)
    foreach ($row in $Rows) {
        foreach ($step in $row.Steps) {
            $step
        }
    }
}

function Write-Owed {
    param([object[]]$Steps)
    Write-Output ''
    Write-Output 'Owed, in this order, from a terminal outside Claude Code and not elevated:'
    $number = 0
    foreach ($step in $Steps) {
        $number++
        Write-Output ("  {0}. {1}" -f $number, $step.Text)
    }
    if (@($Steps | Where-Object { $_.Exe -eq 'winget' }).Count -gt 0 -and -not (Find-Tool 'winget')) {
        Write-Output 'winget is not on PATH: install App Installer from the Microsoft Store first.'
    }
}

#endregion

Sync-ProcessPath
$selfLine = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Install"

if ($Install) {
    if ($env:CLAUDECODE -eq '1') {
        Write-Output 'Refused: -Install runs from a terminal outside Claude Code. A PATH written from a session reaches no session already running, and from the desktop app it may stay inside the app''s package. Run there:'
        Write-Output "  $selfLine"
        exit 2
    }
    if (Test-Elevated) {
        Write-Output 'Refused: this is an elevated terminal, where Git would install for all users or into the admin''s profile. Run it from an ordinary one:'
        Write-Output "  $selfLine"
        exit 2
    }
}

$rows = @(Get-ToolState)
$owed = @(Get-OwedStep $rows)

if (-not $Install -or $owed.Count -eq 0) {
    Write-Report $rows
    if ($owed.Count -eq 0) {
        Write-Output ''
        Write-Output 'Nothing owed: every tool is on the PATH a new process gets. If Claude Code, or the app or terminal it was started from, was open before one was installed, restart both.'
        exit 0
    }
    Write-Owed $owed
    Write-Output "Or run them all with: $selfLine"
    Write-Output $restartLine
    exit 0
}

$failures = 0
foreach ($row in $rows) {
    foreach ($step in $row.Steps) {
        if ($step.Prompts -and -not (Test-CanPrompt)) {
            Write-Output "[SKIP] $($step.Text): it prompts, and no keyboard can answer here"
            break
        }
        $exe = Find-Tool $step.Exe
        if (-not $exe) {
            Write-Output "[FAIL] $($step.Text): $($step.Exe) is not on PATH"
            $failures++
            break
        }
        Write-Output "[run]  $($step.Text)"
        $ErrorActionPreference = 'Continue'
        & $exe @($step.Arguments)
        $code = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
        Sync-ProcessPath
        if ($code -ne 0 -and $step.MayFail) {
            Write-Output ("[warn] {0}: exited {1} (0x{1:X8}); the next step runs anyway" -f $step.Text, $code)
            continue
        }
        if ($code -ne 0) {
            Write-Output ("[FAIL] {0}: exited {1} (0x{1:X8})" -f $step.Text, $code)
            $failures++
            break
        }
        Write-Output "[ok]   $($step.Text)"
    }
}

Write-Output ''
$rows = @(Get-ToolState)
$owed = @(Get-OwedStep $rows)
Write-Report $rows
if ($owed.Count -gt 0) {
    Write-Owed $owed
}
Write-Output ''
Write-Output $restartLine
if ($failures -gt 0) {
    exit 1
}
exit 0
