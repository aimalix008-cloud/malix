import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.db.models import Base
from app.db.session import engine
Base.metadata.create_all(bind=engine)
print("Database ready")
