#!/usr/bin/env bash
# Canlı demo öncesi: hazır demo veritabanının dökümünü demo/demo.dump dosyasına alır.
# Kullanım (depo kökünden, docker compose ile db çalışırken):
#   scripts/demo-hazirla.sh <veritabanı>
#   SEED_PASSWORD=... scripts/demo-hazirla.sh --seed <veritabanı>   # önce demo verisini tamamlar
#   COMPOSE_FILE=docker-compose.prod.yml scripts/demo-hazirla.sh erp    # üretim compose'u
# Kaynak veritabanı adı zorunludur. --seed verilmezse kaynak yalnızca okunur. --seed ile dökümden önce kaynağa
# 'python -m app.seed --with-orders --with-modules' çalıştırılır (tekrar çalıştırılabilir; var olan kayıtlar
# atlanır): tedarikçi, satın alma, sayım, öneri, bildirim ve denetim ekranları da dolu gelir. Döküm git dışındadır
# (demo/ klasörü).
set -euo pipefail

usage() {
  echo "Kullanım: $0 [--seed] <veritabanı>   (ör. $0 erp)" >&2
  exit 2
}

RUN_SEED=0
SOURCE_DB=""
for arg in "$@"; do
  case "$arg" in
    --seed) RUN_SEED=1 ;;
    -*) usage ;;
    *) [[ -n "$SOURCE_DB" ]] && usage; SOURCE_DB="$arg" ;;
  esac
done
[[ -z "$SOURCE_DB" ]] && usage
if [[ ! "$SOURCE_DB" =~ ^[a-z_][a-z0-9_]*$ ]]; then
  echo "Geçersiz veritabanı adı: $SOURCE_DB (yalnızca küçük harf, rakam ve alt çizgi)" >&2
  exit 2
fi

cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

if [[ "$RUN_SEED" == 1 ]]; then
  # Seed kaynağa yazar: deney, ölçüm ve test veritabanları reddedilir (demo-sifirla ile aynı liste).
  case "$SOURCE_DB" in
    erp_deney*|erp_w*|erp_x*|erp_demo|*_test|postgres|template0|template1)
      echo "Reddedildi: '$SOURCE_DB' korunan bir veritabanı; --seed ile kullanılamaz." >&2
      exit 3
      ;;
  esac
  if [[ -z "${SEED_PASSWORD:-}" ]]; then
    echo "--seed için demo hesap şifresini SEED_PASSWORD ile verin." >&2
    exit 2
  fi
  echo "Demo verisi tamamlanıyor: $SOURCE_DB (seed --with-orders --with-modules)"
  # Bağlantı adresi backend servisinin DATABASE_URL'inden türetilir; yalnızca veritabanı adı değişir.
  docker compose run --rm --no-deps -e SEED_PASSWORD backend sh -c \
    "export DATABASE_URL=\"\${DATABASE_URL%/*}/$SOURCE_DB\" && python -m app.seed --with-orders --with-modules"
fi

mkdir -p demo
CONTAINER_FILE="/tmp/erp-demo-$$.dump"
start=$(date +%s)

# Çıkışta (hata dahil) db konteynerindeki geçici döküm ve yarım kalan yerel kopya silinir.
cleanup() {
  docker compose exec -T db rm -f "$CONTAINER_FILE" >/dev/null 2>&1 || true
  rm -f demo/demo.dump.tmp
}
trap cleanup EXIT
trap 'exit 130' INT TERM

echo "Döküm alınıyor: $SOURCE_DB -> demo/demo.dump"
docker compose exec -T db sh -c "pg_dump -U \"\$POSTGRES_USER\" -Fc -f '$CONTAINER_FILE' '$SOURCE_DB'"
# İkili dosya kopyalanır; stdout yönlendirmesi kullanılmaz (Windows kabuklarında bozulabilir).
docker compose cp "db:$CONTAINER_FILE" demo/demo.dump.tmp
mv -f demo/demo.dump.tmp demo/demo.dump

echo "Hazır: demo/demo.dump ($(du -h demo/demo.dump | cut -f1), $(( $(date +%s) - start )) sn)"
