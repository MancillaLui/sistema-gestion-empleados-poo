Option Explicit
Dim shell, fso, carpeta, comando
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
carpeta = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = carpeta
comando = "pyw -3 " & Chr(34) & carpeta & "\main.py" & Chr(34)
On Error Resume Next
shell.Run comando, 1, False
If Err.Number <> 0 Then
    Err.Clear
    shell.Run "pythonw " & Chr(34) & carpeta & "\main.py" & Chr(34), 1, False
    If Err.Number <> 0 Then
        MsgBox "No se encontro Python. Ejecuta Iniciar.cmd para ver el detalle.", 48, "Huamanga"
    End If
End If
