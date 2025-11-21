from sqlalchemy import Column, Integer, String, ForeignKey, JSON, DateTime, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class Machine(Base):
    __tablename__ = "machines"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    serial_number = Column(String, unique=True, index=True)
    location = Column(String)
    type = Column(String) # e.g., "CNC", "Robot", "PLC"
    status = Column(String, default="Offline") # Online, Offline, Error, Maintenance
    
    # Configuration for connection (IP, Port, Protocol)
    connection_config = Column(JSON, default={})
    
    # Metadata (Make, Model, Year)
    metadata_info = Column(JSON, default={})

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    components = relationship("Component", back_populates="machine")
    documents = relationship("Document", back_populates="machine")

class Component(Base):
    __tablename__ = "components"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id"))
    name = Column(String)
    type = Column(String) # e.g., "Motor", "Sensor", "Controller"
    specifications = Column(JSON, default={})
    
    machine = relationship("Machine", back_populates="components")

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id"))
    title = Column(String)
    file_path = Column(String)
    type = Column(String) # e.g., "Manual", "Backup", "Schematic"
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    
    # Vector embedding ID for AI search
    embedding_id = Column(String, nullable=True)
    
    # Processing Status
    is_processed = Column(Boolean, default=False)

    machine = relationship("Machine", back_populates="documents")

class Metric(Base):
    __tablename__ = "metrics"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id"), index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Storing metrics as a JSON blob for flexibility: {"speed": 100, "temp": 55}
    # In a real Postgres setup with TimescaleDB, we might use specific columns or a JSONB column.
    data = Column(JSON)

    machine = relationship("Machine")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="Operator") # Admin, Engineer, Operator
