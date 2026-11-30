# core/hakedis/database.py
"""Hakediş & Keşif - SQLAlchemy modelleri (izole veritabanı)."""
import atexit
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import (
    create_engine, Column, Integer, String, Date, DateTime,
    ForeignKey, Text, Boolean, Numeric
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from passlib.context import CryptContext

# Proje kökünde ayrı bir DB (mevcut proje verilerinizi etkilemez)
_DB_PATH = Path(__file__).resolve().parent.parent.parent / "hakedis_data.db"
DATABASE_URL = f"sqlite:///{_DB_PATH}"

engine = create_engine(DATABASE_URL, future=True)
# SQLAlchemy bağlantı havuzu süreç sonunda kendiliğinden kapanmaz; havuzdaki
# SQLite tanıtıcısı GC sırasında ResourceWarning üretiyordu.
atexit.register(engine.dispose)
Base = declarative_base()
Session = sessionmaker(bind=engine, future=True)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ---- MODELLER (Streamlit koduyla birebir) ----
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    role = Column(String(20), default="user")
    created_at = Column(DateTime, default=datetime.now)

    def set_password(self, password):
        self.password_hash = pwd_context.hash(password)

    def check_password(self, password):
        return pwd_context.verify(password, self.password_hash)


class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True)
    name = Column(String(500), nullable=False, default="")
    yuklenici = Column(String(200), default="")
    idare = Column(String(200), default="")
    contract_amount = Column(Numeric(18, 2), default=0)
    ihale_tarihi = Column(Date, nullable=True)
    yer_teslim = Column(Date, nullable=True)
    is_suresi_gun = Column(Integer, default=730)
    kdv_orani = Column(Numeric(5, 4), default=Decimal("0.20"))
    tevkifat_orani = Column(Numeric(5, 4), default=Decimal("0.40"))
    stopaj_orani = Column(Numeric(5, 4), default=Decimal("0.05"))
    gecici_kabul_orani = Column(Numeric(5, 4), default=Decimal("0.03"))
    ek_teminat_orani = Column(Numeric(5, 4), default=Decimal("0.06"))
    avans_kesinti_orani = Column(Numeric(5, 4), default=Decimal("0.075"))
    ff_katsayilari = Column(Text, default='{"a":0.15,"b1":0.20,"b2":0.20,"b3":0.15,"b5":0.05,"b6":0.10,"c":0.15}')
    ff_b_katsayisi = Column(Numeric(5, 4), default=Decimal("0.90"))
    musavir = Column(String(200), default="")
    musavir_yetkili = Column(String(100), default="")
    yuklenici_yetkili = Column(String(100), default="")
    kontrol_amiri = Column(String(100), default="")
    proje_muduru = Column(String(100), default="")


class WorkItem(Base):
    __tablename__ = "work_items"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    parent_id = Column(Integer, ForeignKey("work_items.id"), nullable=True)
    aciklama = Column(String(500))
    level = Column(String(20))
    grup_pursantaj = Column(Numeric(10, 6), default=Decimal("1.0"))
    alt_pursantaj = Column(Numeric(10, 6), default=Decimal("1.0"))
    children = relationship("WorkItem")


class IndexEntry(Base):
    __tablename__ = "indices"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    donem_id = Column(Integer, ForeignKey("hakkedis_periods.id"), nullable=True)
    tarih = Column(Date, nullable=False)
    labor = Column(Numeric(18, 6), default=0)
    cement = Column(Numeric(18, 6), default=0)
    steel = Column(Numeric(18, 6), default=0)
    fuel = Column(Numeric(18, 6), default=0)
    timber = Column(Numeric(18, 6), default=0)
    other = Column(Numeric(18, 6), default=0)
    equipment = Column(Numeric(18, 6), default=0)
    is_base = Column(Boolean, default=False)


class HakkedisPeriod(Base):
    __tablename__ = "hakkedis_periods"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    hakkedis_no = Column(Integer)
    donem_tarihi = Column(Date)
    created_at = Column(DateTime, default=datetime.now)
    work_done = Column(Numeric(18, 2), default=0)
    price_diff = Column(Numeric(18, 2), default=0)
    ozet_json = Column(Text, default="{}")


class ProgressEntry(Base):
    __tablename__ = "progress_entries"
    id = Column(Integer, primary_key=True)
    period_id = Column(Integer, ForeignKey("hakkedis_periods.id"))
    work_item_id = Column(Integer, ForeignKey("work_items.id"))
    gerceklesme_orani = Column(Numeric(10, 6), default=0)


Base.metadata.create_all(engine)


def get_session():
    return Session()


def init_admin():
    session = get_session()
    try:
        if not session.query(User).filter_by(username="admin").first():
            admin = User(username="admin", role="admin")
            admin.set_password("admin123")
            session.add(admin)
            session.commit()
    finally:
        session.close()