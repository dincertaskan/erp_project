#!/usr/bin/env bash
# Canlı demo sırasında: demo veritabanını demo/demo.dump dökümüne geri döndürür.
# Döküm yoksa veritabanını boş açar, göçleri ve seed --with-orders --with-modules'ü çalıştırır (SEED_PASSWORD
# gerekir); modül verisi tedarikçi, satın alma, sayım, öneri, bildirim ve denetim ekranlarını doldurur.
# Her iki yolda da göçleri uygular (döküm eski şemayla alınmış olabilir) ve eski öneri üretiminin bıraktığı
# kayıtları temizler (python -m app.recommendations cleanup --apply); arka uç imajında bu komut yoksa kısa bir not
# yazıp devam eder.
# Kullanım (depo kökünden, docker compose ile db çalışırken):
#   scripts/demo-sifirla.sh --yes <veritabanı>
#   COMPOSE_FILE=docker-compose.prod.yml scripts/demo-sifirla.sh --yes erp    # üretim compose'u
# Veritabanı adı zorunludur. --yes verilmezse yalnızca yapılacakları yazar. Deney ve test veritabanları reddedilir.
# Arka uç durdurulduktan sonra bir adım başarısız olursa (ya da Ctrl+C) arka uç yine de yeniden başlatılır.
# İnternet gerekmez: yalnızca yerelde var olan imajlar ve döküm kullanılır.
set -euo pipefail

usage() {
  echo "Kullanım: $0 [--yes] <veritabanı>" >&2
  echo "  ör. $0 --yes erp" >&2
  echo "  Üretim compose'u için: COMPOSE_FILE=docker-compose.prod.yml $0 --yes erp" >&2
  exit 2
}

CONFIRM=0
TARGET_DB=""
for arg in "$@"; do
  case "$arg" in
    --yes) CONFIRM=1 ;;
    -h|--help) usage ;;
    -*) echo "Bilinmeyen seçenek: $arg" >&2; usage ;;
    *) [[ -n "$TARGET_DB" ]] && usage; TARGET_DB="$arg" ;;
  esac
done
if [[ -z "$TARGET_DB" ]]; then
  echo "Hedef veritabanı adı verilmedi." >&2
  usage
fi

if [[ ! "$TARGET_DB" =~ ^[a-z_][a-z0-9_]*$ ]]; then
  echo "Geçersiz veritabanı adı: $TARGET_DB (yalnızca küçük harf, rakam ve alt çizgi)" >&2
  exit 2
fi
# Deney, ölçüm ve test veritabanları hiçbir koşulda silinmez.
case "$TARGET_DB" in
  erp_deney*|erp_w*|erp_x*|erp_demo|*_test|postgres|template0|template1)
    echo "Reddedildi: '$TARGET_DB' korunan bir veritabanı (erp_deney*, erp_w*, erp_x*, erp_demo, *_test)." >&2
    exit 3
    ;;
esac

cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

DUMP="demo/demo.dump"
if [[ -f "$DUMP" ]]; then
  MODE="dump"
  PLAN="'$DUMP' dökümü geri yüklenecek"
else
  MODE="seed"
  PLAN="döküm yok; 'python -m app.seed --with-orders --with-modules' çalıştırılacak"
  if [[ -z "${SEED_PASSWORD:-}" ]]; then
    echo "Döküm bulunamadı ($DUMP) ve SEED_PASSWORD tanımlı değil. Önce scripts/demo-hazirla.sh çalıştırın" >&2
    echo "ya da demo hesap şifresini SEED_PASSWORD ile verin." >&2
    exit 2
  fi
fi

echo "Compose dosyası: ${COMPOSE_FILE:-docker-compose.yml}"
echo "Hedef veritabanı: $TARGET_DB"
echo "  1. Arka uç çalışıyorsa durdurulur, '$TARGET_DB' veritabanına açık bağlantılar kapatılır."
echo "  2. '$TARGET_DB' silinir ve boş olarak yeniden oluşturulur (içindeki TÜM veri gider)."
echo "  3. $PLAN."
echo "  4. Göçler uygulanır (alembic upgrade head) ve eski stok önerisi kayıtları temizlenir"
echo "     (python -m app.recommendations cleanup --apply; komut yoksa atlanır)."
echo "  5. Arka uç durdurulduysa yeniden başlatılır ve sağlıklı olması beklenir."
if [[ "$CONFIRM" != 1 ]]; then
  echo "Hiçbir şey yapılmadı. Onaylamak için --yes ekleyin." >&2
  exit 1
fi

start=$(date +%s)

backend_stopped=0
db_done=0
CONTAINER_FILE=""

# Çıkışta (hata ya da Ctrl+C dahil): db konteynerindeki geçici dökümü siler, durdurulan arka ucu yeniden başlatır ve
# hata durumunda ne yapılacağını yazar.
on_exit() {
  local rc=$?
  trap - EXIT
  if [[ -n "$CONTAINER_FILE" ]]; then
    docker compose exec -T db rm -f "$CONTAINER_FILE" >/dev/null 2>&1 || true
  fi
  if [[ "$backend_stopped" == 1 ]]; then
    echo "Arka uç yeniden başlatılıyor (sıfırlama yarıda kaldı)..." >&2
    docker compose start backend >/dev/null 2>&1 \
      || echo "Arka uç başlatılamadı; elle başlatın: docker compose start backend" >&2
  fi
  if [[ "$rc" != 0 && "$db_done" != 1 ]]; then
    echo "HATA: sıfırlama tamamlanamadı (çıkış kodu $rc). '$TARGET_DB' boş ya da yarım kalmış olabilir." >&2
    echo "Sorunu giderip komutu yeniden çalıştırın: $0 --yes $TARGET_DB" >&2
    echo "Döküm bozuksa scripts/demo-hazirla.sh ile yeniden alın ya da demo/demo.dump'ı kaldırıp SEED_PASSWORD ile seed yolunu kullanın." >&2
  fi
  exit "$rc"
}
trap on_exit EXIT
trap 'exit 130' INT TERM

if [[ -n "$(docker compose ps --status running -q backend 2>/dev/null)" ]]; then
  echo "Arka uç durduruluyor..."
  # Durdurma yarıda kalsa da çıkışta yeniden başlatılması için bayrak önce kaldırılır.
  backend_stopped=1
  docker compose stop backend >/dev/null
fi

echo "Veritabanı yeniden oluşturuluyor..."
docker compose exec -T db sh -c "psql -v ON_ERROR_STOP=1 -q -U \"\$POSTGRES_USER\" -d postgres" >/dev/null <<SQL
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$TARGET_DB' AND pid <> pg_backend_pid();
DROP DATABASE IF EXISTS "$TARGET_DB" WITH (FORCE);
CREATE DATABASE "$TARGET_DB";
SQL

SEED=""
if [[ "$MODE" == dump ]]; then
  echo "Döküm geri yükleniyor..."
  CONTAINER_FILE="/tmp/erp-demo-$$.dump"
  docker compose cp "$DUMP" "db:$CONTAINER_FILE"
  docker compose exec -T db sh -c \
    "pg_restore -U \"\$POSTGRES_USER\" -d '$TARGET_DB' --no-owner --exit-on-error -j 4 '$CONTAINER_FILE'; rc=\$?; rm -f '$CONTAINER_FILE'; exit \$rc"
  CONTAINER_FILE=""
  echo "Göçler uygulanıyor ve eski stok önerisi kayıtları temizleniyor..."
else
  SEED="python -m app.seed --with-orders --with-modules && "
  echo "Göçler, seed ve eski stok önerisi temizliği çalıştırılıyor..."
fi
# Göçler her iki yolda da burada, tek konteynerde uygulanır: geri yüklenen döküm eski şemayla alınmış olabilir ve
# arka uç açılışta göç çalıştırmayabilir (RUN_MIGRATIONS; üretimde ayrı migrate servisi).
# Öneri temizliği yalnızca komut imajda varsa çalışır (modül aranır, içe aktarılmaz): yoksa not yazılıp devam
# edilir; varsa ve başarısız olursa betik de başarısız olur.
CLEANUP='if python -c "import importlib.util as u, sys; sys.exit(u.find_spec(sys.argv[1]) is None)" app.recommendations; then
  python -m app.recommendations cleanup --apply
else
  echo "Not: arka uç imajında python -m app.recommendations yok; öneri temizliği atlandı."
fi'
# Bağlantı adresi backend servisinin DATABASE_URL'inden türetilir (geliştirme ve üretim compose'unda tanımlı);
# yalnızca veritabanı adı değişir.
docker compose run --rm --no-deps -e SEED_PASSWORD backend sh -c \
  "export DATABASE_URL=\"\${DATABASE_URL%/*}/$TARGET_DB\" && alembic upgrade head && $SEED$CLEANUP"
db_done=1

if [[ "$backend_stopped" == 1 ]]; then
  echo "Arka uç başlatılıyor..."
  docker compose start backend >/dev/null
  backend_stopped=0
  healthy=0
  for _ in $(seq 1 60); do
    if [[ "$(docker inspect -f '{{.State.Health.Status}}' "$(docker compose ps -q backend)" 2>/dev/null)" == healthy ]]; then
      healthy=1
      break
    fi
    sleep 1
  done
  if [[ "$healthy" != 1 ]]; then
    echo "HATA: '$TARGET_DB' sıfırlandı ancak arka uç 60 sn içinde sağlıklı duruma geçmedi." >&2
    echo "Günlüklere bakın: docker compose logs --tail 100 backend" >&2
    exit 4
  fi
fi

echo "Tamamlandı: '$TARGET_DB' sıfırlandı ($(( $(date +%s) - start )) sn)."
