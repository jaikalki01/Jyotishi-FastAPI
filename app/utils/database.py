from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.models import Base
# ✅ MySQL Database URL
# DATABASE_URL = "mysql+pymysql://root:office1234@localhost/astro_schemas_new"
DATABASE_URL = "mysql+pymysql://sameerbangkokumeed:Sameer1313umeed@localhost/astro_schemas_new"

# ✅ Create engine and session
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # Checks connection before using it
    pool_size=0,  # No persistent connections
    max_overflow=-1,  # Unlimited overflow (temporary) connections
    echo=True #or SQL logs during dev
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# ✅ Create DB Session
# def get_db():
#     db = SessionLocal()
#     try:
#         yield db
#     finally:
#         db.close()
def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except:
        db.rollback()
        raise
    finally:
        db.close()


# ✅ Create tables on DB Init
def init_db():
    Base.metadata.create_all(bind=engine)

def create_admin_if_not_exists(SessionLocal):
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.role == "admin").first()
        if not admin:
            admin = User(
                id=str(uuid.uuid4()),
                name="Admin",
                email="admin@jyotishi.com",
                password=hash_password("Admin@123"),
                role="admin",
                is_active=True,
                is_deleted=False,
            )
            db.add(admin)
            db.commit()
            # print("✅ Admin user created")
    finally:
        db.close()