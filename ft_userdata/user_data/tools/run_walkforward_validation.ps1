param(
    [ValidateSet("A","B","C","all")][string]$Window = "all",
    [switch]$Check,
    [switch]$Run
)

$arguments = @((Join-Path $PSScriptRoot "run_walkforward_validation.py"), "--window", $Window)
if ($Check) { $arguments += "--check" }
if ($Run) { $arguments += "--run" }
python @arguments
exit $LASTEXITCODE
