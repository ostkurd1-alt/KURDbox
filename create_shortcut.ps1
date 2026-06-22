$WshShell = New-Object -ComObject WScript.Shell
$scriptPath = Split-Path -Parent -Path $MyInvocation.MyCommand.Definition
$targetPath = Join-Path $scriptPath "KURDOST.bat"
$shortcutPath = Join-Path ([Environment]::GetFolderPath("Desktop")) "KURDOST.lnk"

$shortcut = $WshShell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $targetPath
$shortcut.WorkingDirectory = $scriptPath
$shortcut.Description = "KURDOST API Orchestrator - Desktop Application"
$shortcut.Save()

Write-Host "✅ تم إنشاء Shortcut على سطح المكتب: KURDOST.lnk" -ForegroundColor Green
