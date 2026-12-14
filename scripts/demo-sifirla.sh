#!/usr/bin/env bash
# Canlı demo sırasında: demo veritabanını demo/demo.dump dökümüne geri döndürür.
# Döküm yoksa veritabanını boş açar, göçleri ve seed --with-orders'ı çalıştırır (SEED_PASSWORD gerekir).
# Ardından eski öneri üretiminin bıraktığı kayıtları temizler (python -m app.recommendations cleanup --apply);
# arka uç imajında bu komut yoksa kısa bir not yazıp devam eder.
# Kullanım (depo kökünden, docker compose ile db çalışırken):
#   scripts/demo-sifirla.sh --yes              # varsayılan hedef: erp
#   scripts/demo-sifirla.sh --yes <veritabanı>
# --yes verilmezse yalnızca yapılacakları yazar. Deney ve test veritabanları reddedilir.
# İnternet gerekmez: yalnızca yerelde var olan imajlar ve döküm kullanılır.
set -euo pipefail

usage() {
  echo "Kullanım: $0 [--yes] [veritabanı]   (varsayılan veritabanı: erp)" >&2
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
TARGET_DB="${TARGET_DB:-erp}"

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
  PLAN="döküm yok; göçler ve 'python -m app.seed --with-orders' çalıştırılacak"
  if [[ -z "${SEED_PASSWORD:-}" ]]; then
    echo "Döküm bulunamadı ($DUMP) ve SEED_PASSWORD tanımlı değil. Önce scripts/demo-hazirla.sh çalıştırın" >&2
    echo "ya da demo hesap şifresini SEED_PASSWORD ile verin." >&2
    exit 2
  fi
fi

echo "Hedef veritabanı: $TARGET_DB"
echo "  1. Arka uç çalışıyorsa durdurulur, '$TARGET_DB' veritabanına açık bağlantılar kapatılır."
echo "  2. '$TARGET_DB' silinir ve boş olarak yeniden oluşturulur (içindeki TÜM veri gider)."
echo "  3. $PLAN."
echo "  4. Eski stok önerisi kayıtları temizlenir (python -m app.recommendations cleanup --apply; komut yoksa atlanır)."
echo "  5. Arka uç durdurulduysa yeniden başlatılır."
if [[ "$CONFIRM" != 1 ]]; then
  echo "Hiçbir şey yapılmadı. Onaylamak için --yes ekleyin." >&2
  exit 1
fi

start=$(date +%s)

backend_running=0
if [[ -n "$(docker compose ps --status running -q backend 2>/dev/null)" ]]; then
  backend_running=1
  echo "Arka uç durduruluyor..."
  docker compose stop backend >/dev/null
fi

echo "Veritabanı yeniden oluşturuluyor..."
docker compose exec -T db sh -c "psql -v ON_ERROR_STOP=1 -q -U \"\$POSTGRES_USER\" -d postgres" >/dev/null <<SQL
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$TARGET_DB' AND pid <> pg_backend_pid();
DROP DATABASE IF EXISTS "$TARGET_DB" WITH (FORCE);
CREATE DATABASE "$TARGET_DB";
SQL

if [[ "$MODE" == dump ]]; then
  echo "Döküm geri yükleniyor..."
  CONTAINER_FILE="/tmp/erp-demo-$$.dump"
  docker compose cp "$DUMP" "db:$CONTAINER_FILE"
  docker compose exec -T db sh -c \
    "pg_restore -U \"\$POSTGRES_USER\" -d '$TARGET_DB' --no-owner --exit-on-error -j 4 '$CONTAINER_FILE'; rc=\$?; rm -f '$CONTAINER_FILE'; exit \$rc"
else
  echo "Göçler ve seed çalıştırılıyor..."
  # Bağlantı adresi compose'taki DATABASE_URL'den türetilir; yalnızca veritabanı adı değişir.
  docker compose run --rm --no-deps -e SEED_PASSWORD backend sh -c \
    "export DATABASE_URL=\"\${DATABASE_URL%/*}/$TARGET_DB\" && alembic upgrade head && python -m app.seed --with-orders"
fi

echo "Eski stok önerisi kayıtları temizleniyor..."
# Komut yalnızca imajda varsa çalışır (modül aranır, içe aktarılmaz): yoksa not yazılıp devam edilir; varsa ve
# başarısız olursa betik de başarısız olur.
CLEANUP='if python -c "import importlib.util as u, sys; sys.exit(u.find_spec(sys.argv[1]) is None)" app.recommendations; then
  python -m app.recommendations cleanup --apply
else
  echo "Not: arka uç imajında python -m app.recommendations yok; öneri temizliği atlandı."
fi'
docker compose run --rm --no-deps backend sh -c \
  "export DATABASE_URL=\"\${DATABASE_URL%/*}/$TARGET_DB\" && $CLEANUP"

if [[ "$backend_running" == 1 ]]; then
  echo "Arka uç başlatılıyor..."
  docker compose start backend >/dev/null
  for _ in $(seq 1 60); do
    [[ "$(docker inspect -f '{{.State.Health.Status}}' "$(docker compose ps -q backend)")" == healthy ]] && break
    sleep 1
  done
fi

echo "Tamamlandı: '$TARGET_DB' sıfırlandı ($(( $(date +%s) - start )) sn)."
