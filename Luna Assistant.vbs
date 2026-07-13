Set WshShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")
strPath = objFSO.GetParentFolderName(WScript.ScriptFullName)

' 1. Run start_luna.bat completely hidden and detached
Set objShell = CreateObject("Shell.Application")
objShell.ShellExecute "cmd.exe", "/c start_luna.bat", strPath, "open", 0

' 2. Create/Refresh Desktop shortcut with custom icon
strDesktop = WshShell.SpecialFolders("Desktop")
Set objShortcut = WshShell.CreateShortcut(strDesktop & "\Luna Assistant.lnk")
objShortcut.TargetPath = "wscript.exe"
objShortcut.Arguments = Chr(34) & strPath & "\Luna Assistant.vbs" & Chr(34)
objShortcut.WorkingDirectory = strPath
objShortcut.Description = "Launch Luna AI Desktop Assistant"
' Use project icon if available
If objFSO.FileExists(strPath & "\assets\icon.ico") Then
    objShortcut.IconLocation = strPath & "\assets\icon.ico"
End If
objShortcut.Save
