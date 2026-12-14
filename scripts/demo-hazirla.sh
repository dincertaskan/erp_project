#!/usr/bin/env bash
# Canlı demo öncesi: hazır demo veritabanının dökümünü demo/demo.dump dosyasına alır.
# Kullanım (depo kökünden, docker compose ile db çalışırken):
#   scripts/demo-hazirla.sh <veritabanı>
#   COMPOSE_FILE=docker-compose.prod.yml scripts/demo-hazirla.sh erp    # üretim compose'u
# Kaynak veritabanı adı zorunludur ve yalnızca okunur. Döküm git dışındadır (demo/ klasörü).
set -euo pipefail

if [[ $# -ne 1 || "$1" == -* ]]; then
  echo "Kullanım: $0 <veritabanı>   (ör. $0 erp)" >&2
  exit 2
fi
SOURCE_DB="$1"
if [[ ! "$SOURCE_DB" =~ ^[a-z_][a-z0-9_]*$ ]]; then
  echo "Geçersiz veritabanı adı: $SOURCE_DB (yalnızca küçük harf, rakam ve alt çizgi)" >&2
  exit 2
fi

cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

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
