Option Explicit

Dim fso, shell, projectDir, pythonw, scriptPath, command
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

projectDir = fso.GetParentFolderName(WScript.ScriptFullName)
pythonw = projectDir & "\.venv\Scripts\pythonw.exe"
scriptPath = projectDir & "\main.py"

If Not fso.FileExists(pythonw) Then
    shell.Popup "ClipStack is not installed yet." & vbCrLf & _
                "Open this folder and run setup.bat once.", _
                0, "ClipStack setup required", 48
    WScript.Quit 1
End If

If Not fso.FileExists(scriptPath) Then
    shell.Popup "main.py was not found in the ClipStack folder.", _
                0, "ClipStack file missing", 16
    WScript.Quit 1
End If

command = Chr(34) & pythonw & Chr(34) & " " & Chr(34) & scriptPath & Chr(34)
shell.CurrentDirectory = projectDir
shell.Run command, 0, False
