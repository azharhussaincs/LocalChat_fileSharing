import enum
import uuid
from sqlalchemy import Column, String, Integer, ForeignKey, DateTime, Enum, BigInteger, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    SUPER_USER = "super_user"
    TEAM_LEAD = "team_lead"
    TEAM_MANAGER = "team_manager"
    TEAM_MEMBER = "team_member"

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)
    role = Column(Enum(UserRole))
    team_id = Column(String, ForeignKey("teams.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    team = relationship("Team", back_populates="members", foreign_keys=[team_id])

class Team(Base):
    __tablename__ = "teams"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String)
    parent_team_id = Column(String, ForeignKey("teams.id"), nullable=True)
    lead_id = Column(String, ForeignKey("users.id"), nullable=True)
    
    members = relationship("User", back_populates="team", foreign_keys=[User.team_id])
    sub_teams = relationship("Team", backref="parent", remote_side=[id])

class MessageType(str, enum.Enum):
    TEXT = "text"
    FILE = "file"
    MIXED = "mixed"

class Message(Base):
    __tablename__ = "messages"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    sender_id = Column(String, ForeignKey("users.id"))
    receiver_id = Column(String, ForeignKey("users.id"), nullable=True)
    team_id = Column(String, ForeignKey("teams.id"), nullable=True)
    message_type = Column(Enum(MessageType), default=MessageType.TEXT)
    content = Column(Text, nullable=True) # For text content or file caption (encrypted)
    iv = Column(String, nullable=True) # Initialization vector for encryption
    file_id = Column(String, ForeignKey("files.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    file = relationship("FileMetadata", foreign_keys=[file_id])
    sender = relationship("User", foreign_keys=[sender_id])
    receiver = relationship("User", foreign_keys=[receiver_id])

class FileMetadata(Base):
    __tablename__ = "files"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String) # Encrypted
    file_path = Column(String)
    size = Column(BigInteger)
    iv = Column(String, nullable=True) # IV for file name and content encryption
    uploader_id = Column(String, ForeignKey("users.id"))
    team_id = Column(String, ForeignKey("teams.id"), nullable=True)
    is_complete = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"))
    action = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)
    ip_address = Column(String)
