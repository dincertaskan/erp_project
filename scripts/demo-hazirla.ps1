# Canlı demo öncesi: hazır demo veritabanının dökümünü demo\demo.dump dosyasına alır.
# Kullanım (depo kökünden, docker compose ile db çalışırken):
#   .\scripts\demo-hazirla.ps1 <veritabanı>
#   $env:COMPOSE_FILE = 'docker-compose.prod.yml'; .\scripts\demo-hazirla.ps1 erp    # üretim compose'u
# Kaynak veritabanı adı zorunludur ve yalnızca okunur. Döküm git dışındadır (demo\ klasörü).
$ErrorActionPreference = 'Stop'

function Invoke-Native([scriptblock]$Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "Komut başarısız oldu (çıkış kodu $LASTEXITCODE)." }
}

if ($args.Count -ne 1 -or ([string]$args[0]).StartsWith('-')) {
    Write-Host 'Kullanım: demo-hazirla.ps1 <veritabanı>   (ör. .\scripts\demo-hazirla.ps1 erp)'
    exit 2
}
$SourceDb = [string]$args[0]
if ($SourceDb -cnotmatch '^[a-z_][a-z0-9_]*$') {
    Write-Host "Geçersiz veritabanı adı: $SourceDb (yalnızca küçük harf, rakam ve alt çizgi)"
    exit 2
}

Set-Location (Join-Path $PSScriptRoot '..')
New-Item -ItemType Directory -Force demo | Out-Null
$ContainerFile = "/tmp/erp-demo-$PID.dump"
$Timer = [Diagnostics.Stopwatch]::StartNew()

try {
    Write-Host "Döküm alınıyor: $SourceDb -> demo\demo.dump"
    Invoke-Native { docker compose exec -T db sh -c "pg_dump -U `$POSTGRES_USER -Fc -f '$ContainerFile' '$SourceDb'" }
    # İkili dosya kopyalanır; PowerShell 5.1'de stdout yönlendirmesi ikili veriyi bozar.
    Invoke-Native { docker compose cp "db:$ContainerFile" demo/demo.dump.tmp }
    Move-Item -Force demo/demo.dump.tmp demo/demo.dump
}
finally {
    # Hata ya da Ctrl+C dahil: db konteynerindeki geçici döküm ve yarım kalan yerel kopya silinir.
    $ErrorActionPreference = 'Continue'
    docker compose exec -T db rm -f $ContainerFile 2>&1 | Out-Null
    Remove-Item -Force -ErrorAction SilentlyContinue demo/demo.dump.tmp
}

$SizeMb = [math]::Round((Get-Item demo/demo.dump).Length / 1MB, 1)
Write-Host "Hazır: demo\demo.dump ($SizeMb MB, $([int]$Timer.Elapsed.TotalSeconds) sn)"
