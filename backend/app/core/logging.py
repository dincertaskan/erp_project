"""Uygulama günlükleri: zaman, düzey ve kaynak adıyla standart hataya yazılır.

Yalnızca "app" altındaki günlükçüler yapılandırılır; kök günlükçü değiştirilmez, böylece SQLAlchemy gibi
kütüphaneler kendi varsayılan düzeylerinde kalır. Düzey ayarlardaki LOG_LEVEL değerinden (ortam değişkeni
veya backend/.env) okunur (varsayılan INFO).
"""

import logging

from app.core.config import settings

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
HANDLER_NAME = "app-stderr"


def configure_logging() -> None:
    logger = logging.getLogger("app")
    logger.setLevel(settings.LOG_LEVEL)
    # Tekrar çağrıldığında (ör. testlerde) ikinci bir işleyici eklenmez.
    if any(handler.get_name() == HANDLER_NAME for handler in logger.handlers):
        return
    handler = logging.StreamHandler()
    handler.set_name(HANDLER_NAME)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(handler)
