from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

# Component Schemas
class ComponentBase(BaseModel):
    name: str
    type: str
    specifications: Optional[Dict[str, Any]] = {}

class ComponentCreate(ComponentBase):
    pass

class Component(ComponentBase):
    id: int
    machine_id: int

    class Config:
        from_attributes = True

# Document Schemas
class DocumentBase(BaseModel):
    title: str
    type: str

class DocumentCreate(DocumentBase):
    pass

class Document(DocumentBase):
    id: int
    machine_id: int
    file_path: str
    uploaded_at: datetime
    is_processed: bool

    class Config:
        from_attributes = True

# Machine Schemas
class MachineBase(BaseModel):
    name: str
    serial_number: str
    location: str
    type: str
    connection_config: Optional[Dict[str, Any]] = {}
    metadata_info: Optional[Dict[str, Any]] = {}

class MachineCreate(MachineBase):
    pass

class MachineUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
    connection_config: Optional[Dict[str, Any]] = None
    metadata_info: Optional[Dict[str, Any]] = None

class Machine(MachineBase):
    id: int
    status: str
    created_at: datetime
    updated_at: datetime
    components: List[Component] = []
    documents: List[Document] = []

    class Config:
        from_attributes = True

# Metric Schemas
class MetricBase(BaseModel):
    timestamp: Optional[datetime] = None
    data: Dict[str, Any]

class MetricCreate(MetricBase):
    machine_id: int

class Metric(MetricBase):
    id: int
    machine_id: int
    timestamp: datetime

    class Config:
        from_attributes = True
