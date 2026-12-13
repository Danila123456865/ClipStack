Option Explicit

Dim fso, shell, startupDir, shortcutPath
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

startupDir = shell.SpecialFolders("Startup")
shortcutPath = fso.BuildPath(startupDir, "ClipStack.lnk")

If fso.FileExists(shortcutPath) Then
    fso.DeleteFile shortcutPath, True
    shell.Popup "Autostart is disabled." & vbCrLf & _
                "ClipStack will no longer open automatically when you sign in.", _
                5, "ClipStack", 64
Else
    shell.Popup "ClipStack autostart is already disabled.", _
                4, "ClipStack", 64
End If
