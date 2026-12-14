"""Bir anahtar (ör. IP) için bellekte, kayan pencerede deneme sayısını sınırlar. Kayıt ucunda kullanılır.

Sayaçlar bellekte tutulur; uygulama yeniden başlatılınca sıfırlanır ve her uvicorn süreci kendi sayacını tutar.
Kaynak tüketimini önlemek için bu yeterlidir. Kaba kuvvete karşı kalıcı olması gereken hatalı giriş sayaçları
veritabanındadır (app.services.login_throttle).
"""

import time
from collections import defaultdict, deque
from threading import Lock

from app.core.config import settings


class MemoryRateLimiter:
    def __init__(self, max_attempts: int, window_seconds: int):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()
        self._last_sweep = time.monotonic()

    def hit(self, key: str) -> int:
        """Denemeyi sayar ve 0 döndürür; sınır dolmuşsa saymadan beklenecek saniyeyi döndürür.

        Kontrol ve sayma aynı kilit altında yapılır; eşzamanlı istekler sınırı aşamaz.
        """
        with self._lock:
            now = time.monotonic()
            self._sweep(now)
            attempts = self._attempts[key]
            while attempts and now - attempts[0] > self.window_seconds:
                attempts.popleft()
            if len(attempts) >= self.max_attempts:
                return int(self.window_seconds - (now - attempts[0])) + 1
            attempts.append(now)
            return 0

    def _sweep(self, now: float) -> None:
        # Penceresi dolan anahtarlar silinir; çok sayıda IP adresiyle sözlük sınırsız büyümez. Tarama pencere başına
        # en fazla bir kez yapılır.
        if now - self._last_sweep <= self.window_seconds:
            return
        self._last_sweep = now
        window = self.window_seconds
        for key in [key for key, times in self._attempts.items() if not times or now - times[-1] > window]:
            del self._attempts[key]

    def reset(self) -> None:
        with self._lock:
            self._attempts.clear()


register_throttle = MemoryRateLimiter(settings.REGISTER_RATE_LIMIT, settings.REGISTER_RATE_WINDOW_MINUTES * 60)
