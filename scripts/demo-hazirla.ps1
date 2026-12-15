# Canlı demo öncesi: hazır demo veritabanının dökümünü demo\demo.dump dosyasına alır.
# Kullanım (depo kökünden, docker compose ile db çalışırken):
#   .\scripts\demo-hazirla.ps1 <veritabanı>
#   $env:SEED_PASSWORD = '...'; .\scripts\demo-hazirla.ps1 --seed <veritabanı>   # önce demo verisini tamamlar
#   $env:COMPOSE_FILE = 'docker-compose.prod.yml'; .\scripts\demo-hazirla.ps1 erp    # üretim compose'u
# Kaynak veritabanı adı zorunludur. --seed (ya da -Seed) verilmezse kaynak yalnızca okunur. --seed ile dökümden önce
# kaynağa 'python -m app.seed --with-orders --with-modules' çalıştırılır (tekrar çalıştırılabilir; var olan kayıtlar
# atlanır): tedarikçi, satın alma, sayım, öneri, bildirim ve denetim ekranları da dolu gelir. Döküm git dışındadır
# (demo\ klasörü).
$ErrorActionPreference = 'Stop'

function Invoke-Native([scriptblock]$Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "Komut başarısız oldu (çıkış kodu $LASTEXITCODE)." }
}

function Show-Usage {
    Write-Host 'Kullanım: demo-hazirla.ps1 [--seed] <veritabanı>   (ör. .\scripts\demo-hazirla.ps1 erp)'
    exit 2
}

$RunSeed = $false
$SourceDb = $null
foreach ($arg in $args) {
    $a = [string]$arg
    if ($a -eq '--seed' -or $a -eq '-Seed') { $RunSeed = $true }
    elseif ($a.StartsWith('-')) { Show-Usage }
    elseif ($null -ne $SourceDb) { Show-Usage }
    else { $SourceDb = $a }
}
if ($null -eq $SourceDb) { Show-Usage }
if ($SourceDb -cnotmatch '^[a-z_][a-z0-9_]*$') {
    Write-Host "Geçersiz veritabanı adı: $SourceDb (yalnızca küçük harf, rakam ve alt çizgi)"
    exit 2
}

Set-Location (Join-Path $PSScriptRoot '..')

if ($RunSeed) {
    # Seed kaynağa yazar: deney, ölçüm ve test veritabanları reddedilir (demo-sifirla ile aynı liste).
    $Protected = @('erp_deney*', 'erp_w*', 'erp_x*', 'erp_demo', '*_test', 'postgres', 'template0', 'template1')
    foreach ($pattern in $Protected) {
        if ($SourceDb -clike $pattern) {
            Write-Host "Reddedildi: '$SourceDb' korunan bir veritabanı; --seed ile kullanılamaz."
            exit 3
        }
    }
    if (-not $env:SEED_PASSWORD) {
        Write-Host '--seed için demo hesap şifresini $env:SEED_PASSWORD ile verin.'
        exit 2
    }
    Write-Host "Demo verisi tamamlanıyor: $SourceDb (seed --with-orders --with-modules)"
    # Bağlantı adresi backend servisinin DATABASE_URL'inden türetilir; yalnızca veritabanı adı değişir.
    Invoke-Native { docker compose run --rm --no-deps -e SEED_PASSWORD backend sh -c "export DATABASE_URL=`${DATABASE_URL%/*}/$SourceDb && python -m app.seed --with-orders --with-modules" }
}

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
