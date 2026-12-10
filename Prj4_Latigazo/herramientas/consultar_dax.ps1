# Runs DAX queries against the Power BI Desktop instance that has the project open, without touching the report.
# Uses the ADOMD client that ships with Power BI Desktop (loaded by path, no install needed).
# Input: JSON file with [{ "id": "...", "query": "EVALUATE ..." }, ...]
# Output: JSON file with [{ "id": "...", "ms": 12, "rows": [ { "col": value, ... } ], "error": null }, ...]
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File consultar_dax.ps1 -Puerto 56877 -Entrada q.json -Salida r.json
# -Paralelo: runs all the queries at the same time, one connection each (as Desktop does when it draws a page), and
# adds an entry with id "_total" and the wall time. Connections and threads are ready before the clock starts.
# (ASCII only on purpose: Windows PowerShell 5 misreads accents in scripts without BOM.)
param(
    [Parameter(Mandatory = $true)][int]$Puerto,
    [Parameter(Mandatory = $true)][string]$Entrada,
    [Parameter(Mandatory = $true)][string]$Salida,
    [switch]$Paralelo
)
$ErrorActionPreference = 'Stop'
$escritorio = Get-Process -Name PBIDesktop -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $escritorio) { throw 'Power BI Desktop is not running' }
$dll = Join-Path (Split-Path $escritorio.Path) 'Microsoft.PowerBI.AdomdClient.dll'
[void][Reflection.Assembly]::LoadFrom($dll)
$consultas = @((Get-Content -Raw -Encoding UTF8 $Entrada | ConvertFrom-Json) | ForEach-Object { $_ })
$resultados = New-Object System.Collections.ArrayList

$consultar = {
    param($conexion, $id, $query)
    $reloj = [Diagnostics.Stopwatch]::StartNew()
    $filas = New-Object System.Collections.ArrayList
    $fallo = $null
    try {
        $cmd = $conexion.CreateCommand()
        $cmd.CommandText = $query
        $cmd.CommandTimeout = 600
        $lector = $cmd.ExecuteReader()
        while ($lector.Read()) {
            $fila = [ordered]@{}
            for ($i = 0; $i -lt $lector.FieldCount; $i++) {
                $v = $lector.GetValue($i)
                if ($v -is [DBNull]) { $v = $null }
                $fila[$lector.GetName($i)] = $v
            }
            [void]$filas.Add($fila)
        }
        $lector.Close()
    } catch {
        $fallo = $_.Exception.Message
    }
    $reloj.Stop()
    [ordered]@{ id = $id; ms = $reloj.ElapsedMilliseconds; rows = $filas; error = $fallo }
}

function New-Conexion {
    $c = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Puerto")
    $c.Open()
    $c
}

if (-not $Paralelo) {
    $conexion = New-Conexion
    foreach ($c in $consultas) { [void]$resultados.Add((& $consultar $conexion $c.id $c.query)) }
    $conexion.Close()
} else {
    $n = $consultas.Count
    $conexiones = @(for ($i = 0; $i -lt $n; $i++) { New-Conexion })
    foreach ($cx in $conexiones) { [void](& $consultar $cx 'warm' 'EVALUATE ROW ( "x", 1 )') }
    $pool = [RunspaceFactory]::CreateRunspacePool($n, $n)
    $pool.Open()
    $calentar = @(foreach ($i in 1..$n) {
        $ps = [PowerShell]::Create(); $ps.RunspacePool = $pool
        [void]$ps.AddScript({ param($x) $x }).AddArgument($i)
        [pscustomobject]@{ ps = $ps; h = $ps.BeginInvoke() }
    })
    foreach ($t in $calentar) { [void]$t.ps.EndInvoke($t.h); $t.ps.Dispose() }
    $total = [Diagnostics.Stopwatch]::StartNew()
    $tareas = @(for ($i = 0; $i -lt $n; $i++) {
        $ps = [PowerShell]::Create(); $ps.RunspacePool = $pool
        [void]$ps.AddScript($consultar).AddArgument($conexiones[$i]).AddArgument($consultas[$i].id).AddArgument($consultas[$i].query)
        [pscustomobject]@{ ps = $ps; h = $ps.BeginInvoke() }
    })
    foreach ($t in $tareas) {
        foreach ($r in $t.ps.EndInvoke($t.h)) { [void]$resultados.Add($r) }
    }
    $total.Stop()
    foreach ($t in $tareas) { $t.ps.Dispose() }
    [void]$resultados.Add([ordered]@{ id = '_total'; ms = $total.ElapsedMilliseconds; rows = @(); error = $null })
    $pool.Close()
    foreach ($cx in $conexiones) { $cx.Close() }
}
$json = ConvertTo-Json -InputObject $resultados -Depth 6
[IO.File]::WriteAllText($Salida, $json, (New-Object Text.UTF8Encoding($false)))
Write-Output ("queries: " + $consultas.Count)
