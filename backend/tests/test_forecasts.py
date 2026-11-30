import unittest
from datetime import date, datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.catalog import Category, Product
from app.models.forecast import Forecast
from app.models.order import Order, OrderItem
from app.services.forecast_service import ForecastService


class ForecastServiceTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(
            self.engine,
            tables=[
                Category.__table__,
                Product.__table__,
                Order.__table__,
                OrderItem.__table__,
                Forecast.__table__,
            ],
        )
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.Session()
        self.cat1 = Category(name="Elektronik")
        self.cat2 = Category(name="Ev & Yasam")
        self.db.add_all([self.cat1, self.cat2])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_generate_and_filter_by_category(self):
        svc = ForecastService(self.db)
        total = svc.generate_weekly_forecasts(weeks_ahead=4, reference_date=date(2026, 11, 30))
        self.assertEqual(total, 8)  # 2 kategori x 4 hafta

        cat1_rows = svc.list_forecasts(category_id=self.cat1.id)
        self.assertEqual(len(cat1_rows), 4)
        for row in cat1_rows:
            self.assertEqual(row.category_id, self.cat1.id)
            self.assertGreaterEqual(row.q10, 0.0)
            self.assertGreaterEqual(row.q50, row.q10)
            self.assertGreaterEqual(row.q90, row.q50)




class ForecastApiTest(unittest.TestCase):
    def setUp(self):
        from types import SimpleNamespace
        from fastapi.testclient import TestClient
        from app.core.database import get_db
        from app.core.deps import get_current_user
        from app.main import app
        from app.models.user import UserRole

        from sqlalchemy.pool import StaticPool
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(
            self.engine,
            tables=[
                Category.__table__,
                Product.__table__,
                Order.__table__,
                OrderItem.__table__,
                Forecast.__table__,
            ],
        )
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.Session()
        self.cat1 = Category(name="Elektronik")
        self.cat2 = Category(name="Ev & Yasam")
        self.db.add_all([self.cat1, self.cat2])
        self.db.commit()

        ForecastService(self.db).generate_weekly_forecasts(weeks_ahead=4, reference_date=date(2026, 11, 30))

        self.app = app
        self.UserRole = UserRole
        self.current_role = UserRole.ADMIN

        def _override_db():
            yield self.db

        def _override_user():
            return SimpleNamespace(id=1, role=self.current_role, is_active=True)

        self.app.dependency_overrides[get_db] = _override_db
        self.app.dependency_overrides[get_current_user] = _override_user
        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.db.close()
        self.engine.dispose()

    def test_get_forecasts_admin_only_and_category_filter(self):
        self.current_role = self.UserRole.ADMIN
        res = self.client.get(f"/forecasts?category_id={self.cat1.id}")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data), 4)
        self.assertTrue(all(item["category_id"] == self.cat1.id for item in data))

        non_admin = next(r for r in self.UserRole if r != self.UserRole.ADMIN)
        self.current_role = non_admin
        res_forbidden = self.client.get(f"/forecasts?category_id={self.cat1.id}")
        self.assertEqual(res_forbidden.status_code, 403)


if __name__ == "__main__":
    unittest.main()
