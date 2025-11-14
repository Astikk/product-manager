from sqlalchemy import Column, Integer, String, Boolean, Text
from database import Base

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String, unique=True, index=True)  # Case-insensitive uniqueness handled in code
    name = Column(String, index=True)
    description = Column(Text)
    active = Column(Boolean, default=True)

class Webhook(Base):
    __tablename__ = "webhooks"
    id = Column(Integer, primary_key=True, index=True)
    url = Column(String)
    event_type = Column(String)  # e.g., "product_created", "product_updated", "product_deleted"
    enabled = Column(Boolean, default=True)
