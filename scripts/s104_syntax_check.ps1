# s104_syntax_check.ps1 — parse MonitorRix.ps1 for syntax errors (pwsh 7)
param([string]$Path = '/home/z/my-project/repo/MonitorRix-v2/MonitorRix.ps1')
$tokens = $null; $errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Path, [ref]$tokens, [ref]$errors)
if ($errors -and $errors.Count -gt 0) {
    Write-Output "SYNTAX ERRORS: $($errors.Count)"
    foreach ($e in $errors) {
        Write-Output ("  line {0}, col {1}: {2}" -f $e.Extent.StartLineNumber, $e.Extent.StartColumnNumber, $e.Message)
    }
    exit 1
}
Write-Output "SYNTAX OK (0 errores de parseo)"
# list all function definitions found
$funcs = $ast.FindAll({ param($a) $a -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)
Write-Output ("Funciones definidas: {0}" -f ($funcs.Name -join ', '))
# check the new functions exist
$need = 'Read-Md5EntriesFromFile','Get-Md5Dictionary','Resolve-Md5','Register-UnknownMd5','Update-Md5Dictionary'
foreach ($n in $need) {
    if ($funcs.Name -contains $n) { Write-Output "  OK  $n" } else { Write-Output "  FALTA $n"; exit 1 }
}
exit 0
