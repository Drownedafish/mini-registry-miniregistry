from sqlalchemy import Column, Integer, String, BigInteger, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship
from app.database import Base


class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, autoincrement=True)
    repository_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    digest = Column(String(255))
    size_bytes = Column(BigInteger, default=0)
    architecture = Column(String(20))
    os = Column(String(20))
    created_at = Column(DateTime, server_default=func.now())
    pushed_at = Column(DateTime, server_default=func.now())

    __table_args__ = (UniqueConstraint("repository_id", "name"),)

    repository = relationship("Repository", back_populates="tags")
