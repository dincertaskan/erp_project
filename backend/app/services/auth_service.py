import math
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core import invite_codes
from app.core.errors import AppError, ConflictError, ForbiddenError, TooManyRequestsError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import AuditEvent, Customer, RecordSource, User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.user import LoginRequest, PasswordChangeRequest, ProfileUpdateRequest, RegisterRequest
from app.services import audit
from app.services.login_throttle import LoginThrottle

CUSTOMER_ONLY_FIELDS = ("phone", "company_name", "address", "city")
INVITE_REQUIRED = (
    "Bu e-posta adresine ait bir müşteri kaydı var. Hesabınızı bağlamak için mağazadan aldığınız davet kodunu girin."
)
INVITE_INVALID = "Davet kodu geçersiz ya da süresi dolmuş. Mağazadan yeni bir kod isteyin."
# Kayıtlı olmayan e-postada şifre bu özete karşı denetlenir; yanıt süresi e-postanın kayıtlı olup olmadığını ele
# vermez. Uygulama açılırken bir kez hesaplanır.
DUMMY_PASSWORD_HASH = hash_password("kayitli-olmayan-kullanici")


def _invite_error(message: str, code: str) -> AppError:
    return AppError(message, code=code, details=[{"field": "invite_code", "message": message}])


def _check_throttle(throttle: LoginThrottle, email: str, ip_address: str) -> None:
    """Sınır dolduysa engellenen denemeyi günlüğe yazar ve 429 döndürür."""
    retry_after, scope = throttle.check(email, ip_address)
    if retry_after:
        throttle.record_throttled(email, ip_address, scope, retry_after)
        throttle.db.commit()
        minutes = math.ceil(retry_after / 60)
        raise TooManyRequestsError(
            f"Çok fazla hatalı deneme yapıldı. {minutes} dakika sonra tekrar deneyin.",
            details={"retry_after": retry_after},
        )


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)

    def register(self, data: RegisterRequest) -> User:
        """Yeni kayıtlar her zaman müşteri rolüyle oluşturulur (FR-01)."""
        # bcrypt veritabanı işlemi açılmadan çalışır; yavaş özetleme sırasında havuzdan bağlantı tutulmaz.
        password_hash = hash_password(data.password)
        # Davet koduyla kayıtta kart kilitlenir: aynı kodla gelen eşzamanlı ikinci kayıt, ilki bitene kadar bekler ve
        # kartı kullanılmış (kodu silinmiş) hâliyle görür.
        customer = self.users.get_customer_by_email(data.email, for_update=data.invite_code is not None)
        # Olist kartlarının e-postaları tahmin edilebilir (olist-00001@example.com); bunlar hiçbir hesaba bağlanmaz.
        olist_card = customer is not None and customer.source == RecordSource.OLIST
        # Kod gönderildiyse önce kod denetlenir; kullanılmış kodla gelen istek "e-posta kullanılıyor" yerine kod
        # hatası alır.
        if (
            data.invite_code is not None
            and not olist_card
            and (customer is None or not invite_codes.accepts(customer, data.invite_code))
        ):
            raise _invite_error(INVITE_INVALID, "INVALID_INVITE_CODE")
        taken = olist_card or (customer is not None and customer.user_id is not None)
        if self.users.get_by_email(data.email) or taken:
            raise ConflictError(
                "Bu e-posta adresi zaten kayıtlı.",
                code="EMAIL_TAKEN",
                details=[{"field": "email", "message": "Bu e-posta adresi zaten kayıtlı."}],
            )
        # Yöneticinin uygulamada açtığı kart, e-posta sahipliği kanıtlanmadan bağlanırsa kartın sipariş geçmişi,
        # adresi ve telefonu kayıt olan kişiye açılır. Kanıt olarak yöneticinin müşteriye ilettiği davet kodu istenir.
        if customer is not None and data.invite_code is None:
            raise _invite_error(INVITE_REQUIRED, "INVITE_CODE_REQUIRED")

        user = User(
            full_name=data.full_name,
            email=data.email,
            password_hash=password_hash,
            role=UserRole.CUSTOMER,
        )
        self.db.add(user)
        self.db.flush()

        if customer is None:
            customer = Customer(full_name=data.full_name, email=data.email, phone=data.phone)
            self.db.add(customer)
        else:
            invite_codes.revoke(customer)  # tek kullanımlık
            if data.phone and not customer.phone:
                customer.phone = data.phone
        customer.user_id = user.id

        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, data: LoginRequest, ip_address: str) -> tuple[str, User]:
        throttle = LoginThrottle(self.db)
        _check_throttle(throttle, data.email, ip_address)

        user = self.users.get_by_email(data.email)
        # Okuma işlemi bcrypt'ten önce kapatılır; bağlantı doğrulama süresince havuza döner.
        self.db.commit()
        password_ok = verify_password(data.password, user.password_hash if user else DUMMY_PASSWORD_HASH)
        if user is None or not password_ok:
            throttle.record_failure(data.email, ip_address)
            audit.record(
                self.db,
                AuditEvent.LOGIN_FAILED,
                actor=None,
                entity_type="user",
                entity_id=user.id if user is not None else None,
                entity_label=data.email,
                new={"reason": "unknown_email" if user is None else "wrong_password"},
                ip_address=ip_address,
            )
            self.db.commit()
            raise UnauthorizedError("E-posta veya şifre hatalı.", code="INVALID_CREDENTIALS")
        if not user.is_active:
            raise ForbiddenError("Hesabınız pasif durumda. Yöneticiyle iletişime geçin.", code="ACCOUNT_INACTIVE")

        throttle.reset(data.email, ip_address)
        user.last_login_at = datetime.now(UTC)
        self.db.commit()
        return create_access_token(user.id, user.role.value, user.token_version), user

    def update_profile(self, user: User, data: ProfileUpdateRequest) -> User:
        changes = data.model_dump(exclude_unset=True)
        customer_changes = {key: changes.pop(key) for key in CUSTOMER_ONLY_FIELDS if key in changes}
        if customer_changes and user.customer is None:
            raise AppError("Bu alanlar yalnızca müşteri hesaplarında kullanılabilir.", code="NOT_A_CUSTOMER")

        if "full_name" in changes:
            user.full_name = changes["full_name"]
            if user.customer is not None:
                user.customer.full_name = changes["full_name"]
        for key, value in customer_changes.items():
            setattr(user.customer, key, value)

        self.db.commit()
        self.db.refresh(user)
        return user

    def change_password(self, user: User, data: PasswordChangeRequest, ip_address: str) -> str:
        """Şifreyi değiştirir ve kullanıcının tüm oturumlarını sonlandırır; bu oturum için yeni token döndürür.

        Hatalı mevcut şifre girişteki sayaca yazılır ve denetim günlüğüne kaydedilir; sınır dolunca 429 döner.
        """
        throttle = LoginThrottle(self.db)
        _check_throttle(throttle, user.email, ip_address)
        # Okuma işlemi bcrypt'ten önce kapatılır.
        self.db.commit()
        if not verify_password(data.current_password, user.password_hash):
            throttle.record_failure(user.email, ip_address)
            audit.record(
                self.db,
                AuditEvent.PASSWORD_CHANGE_FAILED,
                actor=user,
                entity_type="user",
                entity_id=user.id,
                entity_label=user.email,
                new={"reason": "wrong_password"},
                ip_address=ip_address,
            )
            self.db.commit()
            raise AppError(
                "Mevcut şifre hatalı.",
                code="INVALID_PASSWORD",
                details=[{"field": "current_password", "message": "Mevcut şifre hatalı."}],
            )
        user.password_hash = hash_password(data.new_password)
        throttle.reset(user.email, ip_address)
        self._end_sessions(user)
        return create_access_token(user.id, user.role.value, user.token_version)

    def logout(self, user: User) -> None:
        """Kullanıcının tüm cihazlardaki oturumlarını sonlandırır (token sürümü artar)."""
        self._end_sessions(user)

    def _end_sessions(self, user: User) -> None:
        # Artırma veritabanında yapılır; eşzamanlı iki istek aynı sürümü yazıp birbirini ezmez.
        user.token_version = User.token_version + 1
        self.db.commit()
        self.db.refresh(user)
