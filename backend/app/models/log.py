from sqlalchemy import Column, Integer, String, Text, DateTime, func
from app.database import Base


class OperationLog(Base):
    __tablename__ = "operation_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50))
    action = Column(String(50), nullable=False)
    resource_type = Column(String(50))
    resource_name = Column(String(255))
    detail = Column(Text)
    ip_address = Column(String(45))
    created_at = Column(DateTime, server_default=func.now())
