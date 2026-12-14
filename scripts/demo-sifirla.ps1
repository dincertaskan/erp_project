# Canlı demo sırasında: demo veritabanını demo\demo.dump dökümüne geri döndürür.
# Döküm yoksa veritabanını boş açar, göçleri ve seed --with-orders'ı çalıştırır (SEED_PASSWORD gerekir).
# Ardından eski öneri üretiminin bıraktığı kayıtları temizler (python -m app.recommendations cleanup --apply);
# arka uç imajında bu komut yoksa kısa bir not yazıp devam eder.
# Kullanım (depo kökünden, docker compose ile db çalışırken):
#   .\scripts\demo-sifirla.ps1 --yes              # varsayılan hedef: erp
#   .\scripts\demo-sifirla.ps1 --yes <veritabanı>
# --yes (ya da -Yes) verilmezse yalnızca yapılacakları yazar. Deney ve test veritabanları reddedilir.
# İnternet gerekmez: yalnızca yerelde var olan imajlar ve döküm kullanılır.
$ErrorActionPreference = 'Stop'

function Invoke-Native([scriptblock]$Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "Komut başarısız oldu (çıkış kodu $LASTEXITCODE)." }
}

function Show-Usage {
    Write-Host 'Kullanım: demo-sifirla.ps1 [--yes] [veritabanı]   (varsayılan veritabanı: erp)'
    exit 2
}

$Confirm = $false
$TargetDb = $null
foreach ($arg in $args) {
    $a = [string]$arg
    if ($a -eq '--yes' -or $a -eq '-Yes') { $Confirm = $true }
    elseif ($a -eq '-h' -or $a -eq '--help') { Show-Usage }
    elseif ($a.StartsWith('-')) { Write-Host "Bilinmeyen seçenek: $a"; Show-Usage }
    elseif ($null -ne $TargetDb) { Show-Usage }
    else { $TargetDb = $a }
}
if ($null -eq $TargetDb) { $TargetDb = 'erp' }

if ($TargetDb -cnotmatch '^[a-z_][a-z0-9_]*$') {
    Write-Host "Geçersiz veritabanı adı: $TargetDb (yalnızca küçük harf, rakam ve alt çizgi)"
    exit 2
}
# Deney, ölçüm ve test veritabanları hiçbir koşulda silinmez.
$Protected = @('erp_deney*', 'erp_w*', 'erp_x*', 'erp_demo', '*_test', 'postgres', 'template0', 'template1')
foreach ($pattern in $Protected) {
    if ($TargetDb -clike $pattern) {
        Write-Host "Reddedildi: '$TargetDb' korunan bir veritabanı (erp_deney*, erp_w*, erp_x*, erp_demo, *_test)."
        exit 3
    }
}

Set-Location (Join-Path $PSScriptRoot '..')

$Dump = 'demo/demo.dump'
if (Test-Path $Dump) {
    $Mode = 'dump'
    $Plan = "'$Dump' dökümü geri yüklenecek"
}
else {
    $Mode = 'seed'
    $Plan = "döküm yok; göçler ve 'python -m app.seed --with-orders' çalıştırılacak"
    if (-not $env:SEED_PASSWORD) {
        Write-Host "Döküm bulunamadı ($Dump) ve SEED_PASSWORD tanımlı değil. Önce scripts\demo-hazirla.ps1 çalıştırın"
        Write-Host 'ya da demo hesap şifresini $env:SEED_PASSWORD ile verin.'
        exit 2
    }
}

Write-Host "Hedef veritabanı: $TargetDb"
Write-Host "  1. Arka uç çalışıyorsa durdurulur, '$TargetDb' veritabanına açık bağlantılar kapatılır."
Write-Host "  2. '$TargetDb' silinir ve boş olarak yeniden oluşturulur (içindeki TÜM veri gider)."
Write-Host "  3. $Plan."
Write-Host '  4. Eski stok önerisi kayıtları temizlenir (python -m app.recommendations cleanup --apply; komut yoksa atlanır).'
Write-Host '  5. Arka uç durdurulduysa yeniden başlatılır.'
if (-not $Confirm) {
    Write-Host 'Hiçbir şey yapılmadı. Onaylamak için --yes ekleyin.'
    exit 1
}

$Timer = [Diagnostics.Stopwatch]::StartNew()

$BackendRunning = [bool](docker compose ps --status running -q backend)
if ($BackendRunning) {
    Write-Host 'Arka uç durduruluyor...'
    Invoke-Native { docker compose stop backend | Out-Null }
}

Write-Host 'Veritabanı yeniden oluşturuluyor...'
$Sql = @"
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$TargetDb' AND pid <> pg_backend_pid();
DROP DATABASE IF EXISTS $TargetDb WITH (FORCE);
CREATE DATABASE $TargetDb;
"@
Invoke-Native { $Sql | docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -q -U $POSTGRES_USER -d postgres' | Out-Null }

if ($Mode -eq 'dump') {
    Write-Host 'Döküm geri yükleniyor...'
    $ContainerFile = "/tmp/erp-demo-$PID.dump"
    Invoke-Native { docker compose cp $Dump "db:$ContainerFile" }
    Invoke-Native { docker compose exec -T db sh -c "pg_restore -U `$POSTGRES_USER -d $TargetDb --no-owner --exit-on-error -j 4 $ContainerFile; rc=`$?; rm -f $ContainerFile; exit `$rc" }
}
else {
    Write-Host 'Göçler ve seed çalıştırılıyor...'
    # Bağlantı adresi compose'taki DATABASE_URL'den türetilir; yalnızca veritabanı adı değişir.
    Invoke-Native { docker compose run --rm --no-deps -e SEED_PASSWORD backend sh -c "export DATABASE_URL=`${DATABASE_URL%/*}/$TargetDb && alembic upgrade head && python -m app.seed --with-orders" }
}

Write-Host 'Eski stok önerisi kayıtları temizleniyor...'
# Komut yalnızca imajda varsa çalışır (modül aranır, içe aktarılmaz): yoksa not yazılıp devam edilir; varsa ve
# başarısız olursa betik de başarısız olur. Windows PowerShell yerel komutlara çift tırnak geçiremediği için
# kabuk metninde yalnızca tek tırnak kullanılır.
$Cleanup = 'if python -c ''import importlib.util as u, sys; sys.exit(u.find_spec(sys.argv[1]) is None)'' app.recommendations; ' +
    'then python -m app.recommendations cleanup --apply; ' +
    'else echo ''Not: arka uç imajında python -m app.recommendations yok; öneri temizliği atlandı.''; fi'
Invoke-Native { docker compose run --rm --no-deps backend sh -c "export DATABASE_URL=`${DATABASE_URL%/*}/$TargetDb && $Cleanup" }

if ($BackendRunning) {
    Write-Host 'Arka uç başlatılıyor...'
    Invoke-Native { docker compose start backend | Out-Null }
    $Id = docker compose ps -q backend
    for ($i = 0; $i -lt 60; $i++) {
        if ((docker inspect -f '{{.State.Health.Status}}' $Id) -eq 'healthy') { break }
        Start-Sleep -Seconds 1
    }
}

Write-Host "Tamamlandı: '$TargetDb' sıfırlandı ($([int]$Timer.Elapsed.TotalSeconds) sn)."
