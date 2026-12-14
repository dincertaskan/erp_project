"""clear non-https product image urls

Urun gorsel adresleri artik yalnizca https:// ile kabul ediliyor. Daha once
kaydedilmis https olmayan adresler (http, protokolsuz //, javascript:, data:,
bos host vb.) arayuzun CSP'si tarafindan zaten engellendigi icin gorunmuyordu;
ustelik formun tam PUT istegi bu adresi geri gonderdiginden urun duzenlenemiyordu
(422). Bu veri gocu bu adresleri NULL yapar.

Revision ID: 0021
Revises: 0020
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0021"
down_revision: str | Sequence[str] | None = "0020"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Dogrulayiciyla ayni kural: "https://" ile baslamali ve host bos olmamali (buyuk/kucuk harf duyarli).
CLEAR_NON_HTTPS_IMAGE_URLS = """
UPDATE products
SET image_url = NULL
WHERE image_url IS NOT NULL
  AND image_url !~ '^https://[^/?#]'
"""


def upgrade() -> None:
    op.execute(CLEAR_NON_HTTPS_IMAGE_URLS)


def downgrade() -> None:
    # Bilerek bos: silinen adresler geri getirilemez ve zaten CSP tarafindan engellenen
    # (gorunmeyen) adreslerdi; sema degismedigi icin geri alinacak bir sey yok.
    pass
