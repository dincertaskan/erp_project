# Canlı demo sırasında: demo veritabanını demo\demo.dump dökümüne geri döndürür.
# Döküm yoksa veritabanını boş açar, göçleri ve seed --with-orders --with-modules'ü çalıştırır (SEED_PASSWORD
# gerekir); modül verisi tedarikçi, satın alma, sayım, öneri, bildirim ve denetim ekranlarını doldurur.
# Her iki yolda da göçleri uygular (döküm eski şemayla alınmış olabilir) ve eski öneri üretiminin bıraktığı
# kayıtları temizler (python -m app.recommendations cleanup --apply); arka uç imajında bu komut yoksa kısa bir not
# yazıp devam eder.
# Kullanım (depo kökünden, docker compose ile db çalışırken):
#   .\scripts\demo-sifirla.ps1 --yes <veritabanı>
#   $env:COMPOSE_FILE = 'docker-compose.prod.yml'; .\scripts\demo-sifirla.ps1 --yes erp    # üretim compose'u
# Veritabanı adı zorunludur. --yes (ya da -Yes) verilmezse yalnızca yapılacakları yazar. Deney ve test
# veritabanları reddedilir. Arka uç durdurulduktan sonra bir adım başarısız olursa (ya da Ctrl+C) arka uç yine de
# yeniden başlatılır.
# İnternet gerekmez: yalnızca yerelde var olan imajlar ve döküm kullanılır.
$ErrorActionPreference = 'Stop'

function Invoke-Native([scriptblock]$Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "Komut başarısız oldu (çıkış kodu $LASTEXITCODE)." }
}

function Show-Usage {
    Write-Host 'Kullanım: demo-sifirla.ps1 [--yes] <veritabanı>'
    Write-Host '  ör. .\scripts\demo-sifirla.ps1 --yes erp'
    Write-Host "  Üretim compose'u için: `$env:COMPOSE_FILE = 'docker-compose.prod.yml'; .\scripts\demo-sifirla.ps1 --yes erp"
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
if ($null -eq $TargetDb) {
    Write-Host 'Hedef veritabanı adı verilmedi.'
    Show-Usage
}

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
    $Plan = "döküm yok; 'python -m app.seed --with-orders --with-modules' çalıştırılacak"
    if (-not $env:SEED_PASSWORD) {
        Write-Host "Döküm bulunamadı ($Dump) ve SEED_PASSWORD tanımlı değil. Önce scripts\demo-hazirla.ps1 çalıştırın"
        Write-Host 'ya da demo hesap şifresini $env:SEED_PASSWORD ile verin.'
        exit 2
    }
}

$ComposeFile = if ($env:COMPOSE_FILE) { $env:COMPOSE_FILE } else { 'docker-compose.yml' }
Write-Host "Compose dosyası: $ComposeFile"
Write-Host "Hedef veritabanı: $TargetDb"
Write-Host "  1. Arka uç çalışıyorsa durdurulur, '$TargetDb' veritabanına açık bağlantılar kapatılır."
Write-Host "  2. '$TargetDb' silinir ve boş olarak yeniden oluşturulur (içindeki TÜM veri gider)."
Write-Host "  3. $Plan."
Write-Host '  4. Göçler uygulanır (alembic upgrade head) ve eski stok önerisi kayıtları temizlenir'
Write-Host '     (python -m app.recommendations cleanup --apply; komut yoksa atlanır).'
Write-Host '  5. Arka uç durdurulduysa yeniden başlatılır ve sağlıklı olması beklenir.'
if (-not $Confirm) {
    Write-Host 'Hiçbir şey yapılmadı. Onaylamak için --yes ekleyin.'
    exit 1
}

$Timer = [Diagnostics.Stopwatch]::StartNew()

$BackendStopped = $false
$DbDone = $false
$ContainerFile = $null
$ExitCode = 0

try {
    if ([bool](docker compose ps --status running -q backend)) {
        Write-Host 'Arka uç durduruluyor...'
        # Durdurma yarıda kalsa da finally bloğunda yeniden başlatılması için bayrak önce kaldırılır.
        $BackendStopped = $true
        Invoke-Native { docker compose stop backend | Out-Null }
    }

    Write-Host 'Veritabanı yeniden oluşturuluyor...'
    $Sql = @"
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$TargetDb' AND pid <> pg_backend_pid();
DROP DATABASE IF EXISTS "$TargetDb" WITH (FORCE);
CREATE DATABASE "$TargetDb";
"@
    Invoke-Native { $Sql | docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -q -U $POSTGRES_USER -d postgres' | Out-Null }

    $Seed = ''
    if ($Mode -eq 'dump') {
        Write-Host 'Döküm geri yükleniyor...'
        $ContainerFile = "/tmp/erp-demo-$PID.dump"
        Invoke-Native { docker compose cp $Dump "db:$ContainerFile" }
        Invoke-Native { docker compose exec -T db sh -c "pg_restore -U `$POSTGRES_USER -d '$TargetDb' --no-owner --exit-on-error -j 4 '$ContainerFile'; rc=`$?; rm -f '$ContainerFile'; exit `$rc" }
        $ContainerFile = $null
        Write-Host 'Göçler uygulanıyor ve eski stok önerisi kayıtları temizleniyor...'
    }
    else {
        $Seed = 'python -m app.seed --with-orders --with-modules && '
        Write-Host 'Göçler, seed ve eski stok önerisi temizliği çalıştırılıyor...'
    }

    # Göçler her iki yolda da burada, tek konteynerde uygulanır: geri yüklenen döküm eski şemayla alınmış olabilir
    # ve arka uç açılışta göç çalıştırmayabilir (RUN_MIGRATIONS; üretimde ayrı migrate servisi).
    # Öneri temizliği yalnızca komut imajda varsa çalışır (modül aranır, içe aktarılmaz): yoksa not yazılıp devam
    # edilir; varsa ve başarısız olursa betik de başarısız olur. Windows PowerShell yerel komutlara çift tırnak
    # geçiremediği için kabuk metninde yalnızca tek tırnak kullanılır.
    $Cleanup = 'if python -c ''import importlib.util as u, sys; sys.exit(u.find_spec(sys.argv[1]) is None)'' app.recommendations; ' +
        'then python -m app.recommendations cleanup --apply; ' +
        'else echo ''Not: arka uç imajında python -m app.recommendations yok; öneri temizliği atlandı.''; fi'
    # Bağlantı adresi backend servisinin DATABASE_URL'inden türetilir (geliştirme ve üretim compose'unda tanımlı);
    # yalnızca veritabanı adı değişir.
    Invoke-Native { docker compose run --rm --no-deps -e SEED_PASSWORD backend sh -c "export DATABASE_URL=`${DATABASE_URL%/*}/$TargetDb && alembic upgrade head && $Seed$Cleanup" }
    $DbDone = $true

    if ($BackendStopped) {
        Write-Host 'Arka uç başlatılıyor...'
        Invoke-Native { docker compose start backend | Out-Null }
        $BackendStopped = $false
        $Id = docker compose ps -q backend
        $Healthy = $false
        for ($i = 0; $i -lt 60; $i++) {
            if ((docker inspect -f '{{.State.Health.Status}}' $Id) -eq 'healthy') { $Healthy = $true; break }
            Start-Sleep -Seconds 1
        }
        if (-not $Healthy) {
            Write-Host "HATA: '$TargetDb' sıfırlandı ancak arka uç 60 sn içinde sağlıklı duruma geçmedi."
            Write-Host 'Günlüklere bakın: docker compose logs --tail 100 backend'
            $ExitCode = 4
        }
    }
}
catch {
    Write-Host "HATA: $_"
    $ExitCode = 1
}
finally {
    # Hata ya da Ctrl+C dahil: geçici döküm silinir, durdurulan arka uç yeniden başlatılır.
    $ErrorActionPreference = 'Continue'
    if ($ContainerFile) {
        docker compose exec -T db rm -f $ContainerFile 2>&1 | Out-Null
    }
    if ($BackendStopped) {
        Write-Host 'Arka uç yeniden başlatılıyor (sıfırlama yarıda kaldı)...'
        docker compose start backend 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) { Write-Host 'Arka uç başlatılamadı; elle başlatın: docker compose start backend' }
    }
    if (-not $DbDone) {
        if ($ExitCode -eq 0) { $ExitCode = 130 }
        Write-Host "HATA: sıfırlama tamamlanamadı. '$TargetDb' boş ya da yarım kalmış olabilir."
        Write-Host "Sorunu giderip komutu yeniden çalıştırın: .\scripts\demo-sifirla.ps1 --yes $TargetDb"
        Write-Host "Döküm bozuksa scripts\demo-hazirla.ps1 ile yeniden alın ya da demo\demo.dump'ı kaldırıp SEED_PASSWORD ile seed yolunu kullanın."
    }
}

if ($ExitCode -ne 0) { exit $ExitCode }
Write-Host "Tamamlandı: '$TargetDb' sıfırlandı ($([int]$Timer.Elapsed.TotalSeconds) sn)."
