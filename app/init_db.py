# init_db.py

from app.utils.database import engine

# 🔥 VERY IMPORTANT: import models so Base knows them
import app.models.models
import app.models.notification  # if this file exists

from app.models.models import Base

Base.metadata.create_all(bind=engine)

# print("✅ Database tables created successfully")
