# Installing `pwsh` for the skill's scripts

`SKILL.md` § "Before step 1: `pwsh`" stops the run where `pwsh` is not
found and gives the Windows install line. This file holds what follows
that line: why it needs no admin, the route where policy blocks it, what
to do where `pwsh` is still missing afterwards, and macOS and Linux.

It needs no admin: from 7.7.0 there is no MSI, and winget installs
PowerShell only as MSIX, which is installed for one user (Learn,
"Install PowerShell 7 on Windows", read 2026-12-03). Where policy
blocks MSIX, that page's ZIP package is the other route, which any user
can deploy (Learn, "Migrating from Windows PowerShell 5.1 to PowerShell
7", read 2026-12-03). Both of Claude Code's shells found such an
install by its alias under the user's `WindowsApps` folder (observed
2026-12-03, Claude Code 2.1.336, pwsh 7.7.0). Look again after the
install; where it is still missing, restart Claude Code and the app or
terminal it was started from. On macOS or Linux, give Learn's "Install
PowerShell" page for the OS instead.
