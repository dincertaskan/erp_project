"""Hatalı giriş denemelerini (e-posta, IP) çifti, e-posta ve IP başına sınırlar.

- Aynı e-postaya aynı IP'den 15 dakikada 5 hatalı deneme: o IP'den o e-postayla giriş engellenir (hesaba yönelik
  tahmin). Sınır IP'ye bağlı olduğu için başka bir adresten yapılan denemeler hesap sahibini dışarıda bırakmaz.
- Aynı e-postaya 15 dakikada 50 hatalı deneme (IP'ler farklı olsa da): o e-postayla giriş her IP'den engellenir
  (çok sayıda adrese dağıtılmış tahmin).
- Aynı IP'den 15 dakikada 20 hatalı deneme (e-postalar farklı olsa da): o IP engellenir (çok hesaba yayılan
  kaba kuvvet).

Şifre değiştirmede hatalı girilen mevcut şifre de aynı sayaca, kullanıcının e-postasıyla yazılır; çalınmış bir
token'la şifre tahmini giriş ucundaki tahminle birlikte sınırlanır.

Sayaçlar login_attempts tablosundadır; uygulama yeniden başlayınca korunur, tüm uvicorn süreçleri aynı sayacı görür.
Kontrol ve yazma ayrı adımlar olduğundan eşzamanlı isteklerde sınır birkaç deneme aşılabilir; amaç tahmini
pratikte imkânsız kılmaktır, tam sayım değil.

Hatalı ve engellenen girişler denetim günlüğüne de yazılır. Bu kayıtları saldırgan üretebildiği için
AUDIT_LOGIN_FAILED_RETENTION_DAYS günden eskileri sayaç temizliğiyle birlikte silinir.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import ColumnElement, delete, exists, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import AuditEvent, AuditLog, LoginAttempt
from app.services import audit

MAX_FAILURES_PER_EMAIL_AND_IP = 5
MAX_FAILURES_PER_EMAIL = 50
MAX_FAILURES_PER_IP = 20
WINDOW = timedelta(minutes=15)

# Saldırganın üretebildiği giriş kayıtları; saklama süresi dolunca silinir.
LOGIN_AUDIT_EVENTS = (AuditEvent.LOGIN_FAILED, AuditEvent.LOGIN_THROTTLED, AuditEvent.PASSWORD_CHANGE_FAILED)


class LoginThrottle:
    def __init__(self, db: Session):
        self.db = db

    def check(self, email: str, ip_address: str) -> tuple[int, str]:
        """Engelliyse (beklenecek saniye, engelleyen sınır), değilse (0, "") döndürür.

        Sınır adları: "email_ip", "email", "ip".
        """
        now = datetime.now(UTC)
        email = email.lower()
        waits = {
            "email_ip": self._wait(
                (LoginAttempt.email == email) & (LoginAttempt.ip_address == ip_address),
                MAX_FAILURES_PER_EMAIL_AND_IP,
                now,
            ),
            "email": self._wait(LoginAttempt.email == email, MAX_FAILURES_PER_EMAIL, now),
            "ip": self._wait(LoginAttempt.ip_address == ip_address, MAX_FAILURES_PER_IP, now),
        }
        scope = max(waits, key=waits.__getitem__)
        return (waits[scope], scope) if waits[scope] else (0, "")

    def retry_after(self, email: str, ip_address: str) -> int:
        """Engelliyse kaç saniye beklenmesi gerektiğini, değilse 0 döndürür."""
        return self.check(email, ip_address)[0]

    def _wait(self, condition: ColumnElement[bool], limit: int, now: datetime) -> int:
        # Penceredeki denemelerin en yenisinden sayınca limit'inci olan düşünce sayı sınırın altına iner.
        oldest_counted = self.db.scalar(
            select(LoginAttempt.created_at)
            .where(condition, LoginAttempt.created_at > now - WINDOW)
            .order_by(LoginAttempt.created_at.desc())
            .offset(limit - 1)
            .limit(1)
        )
        if oldest_counted is None:
            return 0
        return int((oldest_counted + WINDOW - now).total_seconds()) + 1

    def record_failure(self, email: str, ip_address: str) -> None:
        now = datetime.now(UTC)
        self._prune(now)
        self.db.add(LoginAttempt(email=email.lower(), ip_address=ip_address, created_at=now))

    def record_throttled(self, email: str, ip_address: str, scope: str, retry_after: int) -> None:
        """Engellenen denemeyi denetim günlüğüne yazar; şifre saklanmaz.

        Engel süresince her istek yeni kayıt üretmesin diye pencere başına tek kayıt yazılır: IP sınırında IP başına,
        öteki sınırlarda (e-posta, IP) çifti başına.
        """
        now = datetime.now(UTC)
        self._prune(now)
        email = email.lower()
        already_logged = [
            AuditLog.event_type == AuditEvent.LOGIN_THROTTLED,
            AuditLog.created_at > now - WINDOW,
            AuditLog.ip_address == ip_address,
        ]
        if scope != "ip":
            already_logged.append(AuditLog.entity_label == email)
        if self.db.scalar(select(exists().where(*already_logged))):
            return
        audit.record(
            self.db,
            AuditEvent.LOGIN_THROTTLED,
            actor=None,
            entity_type="user",
            entity_id=None,
            entity_label=email,
            new={"scope": scope, "retry_after": retry_after},
            ip_address=ip_address,
        )

    def _prune(self, now: datetime) -> None:
        # Pencereden eski denemeler artık sayılmaz; tablo büyümesin diye burada silinir.
        self.db.execute(delete(LoginAttempt).where(LoginAttempt.created_at <= now - WINDOW))
        retention = timedelta(days=settings.AUDIT_LOGIN_FAILED_RETENTION_DAYS)
        self.db.execute(
            delete(AuditLog).where(AuditLog.event_type.in_(LOGIN_AUDIT_EVENTS), AuditLog.created_at <= now - retention)
        )

    def reset(self, email: str, ip_address: str) -> None:
        """Başarılı girişten sonra o e-postanın bu IP'den gelen sayacı sıfırlanır.

        Aynı e-postaya başka IP'lerden ve aynı IP'den öteki e-postalara yapılan denemeler kalır; kendi hesabına
        girmek ne IP sayacını ne de dağıtılmış tahmine karşı tutulan e-posta sayacını temizler.
        """
        self.db.execute(
            delete(LoginAttempt).where(LoginAttempt.email == email.lower(), LoginAttempt.ip_address == ip_address)
        )
