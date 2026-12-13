Option Explicit

Dim fso, shell, projectDir, startupDir, pythonwPath, launcherPath
Dim shortcutPath, shortcut, wscriptPath, iconPath

Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

projectDir = fso.GetParentFolderName(WScript.ScriptFullName)
launcherPath = fso.BuildPath(projectDir, "run.vbs")
pythonwPath = fso.BuildPath(projectDir, ".venv\Scripts\pythonw.exe")
iconPath = fso.BuildPath(projectDir, "assets\clipstack.ico")

If Not fso.FileExists(launcherPath) Then
    shell.Popup "The ClipStack launcher (run.vbs) was not found." & vbCrLf & _
                "Keep this script inside the ClipStack folder.", _
                0, "ClipStack", 16
    WScript.Quit 1
End If

If Not fso.FileExists(pythonwPath) Then
    shell.Popup "ClipStack is not installed yet." & vbCrLf & _
                "Run setup.bat once, then enable autostart again.", _
                0, "ClipStack setup required", 48
    WScript.Quit 1
End If

startupDir = shell.SpecialFolders("Startup")
shortcutPath = fso.BuildPath(startupDir, "ClipStack.lnk")
wscriptPath = fso.BuildPath(shell.ExpandEnvironmentStrings("%SystemRoot%"), "System32\wscript.exe")

Set shortcut = shell.CreateShortcut(shortcutPath)
shortcut.TargetPath = wscriptPath
shortcut.Arguments = "//B //NoLogo " & Chr(34) & launcherPath & Chr(34)
shortcut.WorkingDirectory = projectDir
shortcut.Description = "Start ClipStack when you sign in to Windows"
If fso.FileExists(iconPath) Then
    shortcut.IconLocation = iconPath & ",0"
End If
shortcut.Save

shell.Popup "Autostart is enabled." & vbCrLf & _
            "ClipStack will open automatically when you sign in to Windows.", _
            5, "ClipStack", 64
