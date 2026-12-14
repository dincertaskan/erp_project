# Canlı demo öncesi: hazır demo veritabanının dökümünü demo\demo.dump dosyasına alır.
# Kullanım (depo kökünden, docker compose ile db çalışırken):
#   .\scripts\demo-hazirla.ps1               # varsayılan kaynak: erp
#   .\scripts\demo-hazirla.ps1 <veritabanı>
# Kaynak veritabanı yalnızca okunur. Döküm git dışındadır (demo\ klasörü).
$ErrorActionPreference = 'Stop'

function Invoke-Native([scriptblock]$Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "Komut başarısız oldu (çıkış kodu $LASTEXITCODE)." }
}

if ($args.Count -gt 1) { Write-Error 'Kullanım: demo-hazirla.ps1 [veritabanı]'; exit 2 }
$SourceDb = if ($args.Count -eq 1) { [string]$args[0] } else { 'erp' }
if ($SourceDb -cnotmatch '^[a-z_][a-z0-9_]*$') {
    Write-Error "Geçersiz veritabanı adı: $SourceDb (yalnızca küçük harf, rakam ve alt çizgi)"
    exit 2
}

Set-Location (Join-Path $PSScriptRoot '..')
New-Item -ItemType Directory -Force demo | Out-Null
$ContainerFile = "/tmp/erp-demo-$PID.dump"
$Timer = [Diagnostics.Stopwatch]::StartNew()

Write-Host "Döküm alınıyor: $SourceDb -> demo\demo.dump"
Invoke-Native { docker compose exec -T db sh -c "pg_dump -U `$POSTGRES_USER -Fc -f $ContainerFile $SourceDb" }
# İkili dosya kopyalanır; PowerShell 5.1'de stdout yönlendirmesi ikili veriyi bozar.
Invoke-Native { docker compose cp "db:$ContainerFile" demo/demo.dump.tmp }
Invoke-Native { docker compose exec -T db rm -f $ContainerFile }
Move-Item -Force demo/demo.dump.tmp demo/demo.dump

$SizeMb = [math]::Round((Get-Item demo/demo.dump).Length / 1MB, 1)
Write-Host "Hazır: demo\demo.dump ($SizeMb MB, $([int]$Timer.Elapsed.TotalSeconds) sn)"
