# Ejecuta un procedimiento DelphiScript en el Altium Designer abierto y espera su registro.
# El script debe escribir su registro paso a paso y terminar con una linea 'fin' (o 'ERROR ...').
# Uso: powershell -NoProfile -File correr_altium.ps1 -Proyecto <ruta.PrjScr> -Proc <Unidad>><Proc> -Log <ruta.txt> [-Espera 300]
# Reglas (2026-10-31, tras congelar Altium con lanzamientos repetidos):
#  - Solo se lanza si hay UN proceso X2 y responde. Con un dialogo modal abierto en Altium la orden no se entrega
#    y el proceso auxiliar queda vivo: cada reintento suma otro y la instancia principal se congela.
#  - Despues de lanzar, el auxiliar debe terminar en 60 s; si no, se avisa y NO se reintenta.
#  - Altium guarda en memoria cada proyecto de script: si se corrige el .pas, usar un nombre nuevo.
param([string]$Proyecto, [string]$Proc, [string]$Log, [int]$Espera = 300)
$x2 = @(Get-Process -Name X2 -ErrorAction SilentlyContinue)
if ($x2.Count -ne 1) { "ERROR: hay $($x2.Count) procesos X2 (debe haber 1). No se lanza nada."; exit 2 }
if (-not $x2[0].Responding) { 'ERROR: Altium no responde (dialogo modal o proceso ocupado). No se lanza nada.'; exit 3 }
$principal = $x2[0].Id
$antes = if (Test-Path $Log) { (Get-Item $Log).LastWriteTime } else { [datetime]::MinValue }
Start-Process -FilePath 'C:\Program Files\Altium\AD26\X2.EXE' -ArgumentList "-RScriptingSystem:RunScript(ProjectName=$Proyecto|ProcName=$Proc)"
$t0 = Get-Date
do {
  Start-Sleep -Seconds 2
  $aux = @(Get-Process -Name X2 -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $principal })
} until ($aux.Count -eq 0 -or ((Get-Date) - $t0).TotalSeconds -gt 60)
if ($aux.Count -gt 0) { "AVISO: el proceso auxiliar X2 ($($aux.Id -join ',')) no termino en 60 s: revisar dialogos en Altium. No reintentar." }
$txt = ''
do {
  Start-Sleep -Seconds 2
  if ((Test-Path $Log) -and ((Get-Item $Log).LastWriteTime -gt $antes)) { $txt = Get-Content $Log -Raw }
} until (($txt -match '(?m)^(fin|ERROR)') -or ((Get-Date) - $t0).TotalSeconds -gt $Espera)
if ($txt) { $txt } else { "SIN REGISTRO NUEVO tras $Espera s" }
if (-not ($txt -match '(?m)^(fin|ERROR)')) { 'AVISO: el script no llego a fin (revisar dialogos en Altium)' }
