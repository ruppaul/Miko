from fastapi import FastAPI, Depends, HTTPException, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from . import models, schemas, database
from .auth import create_access_token, get_current_active_user, ACCESS_TOKEN_EXPIRE_MINUTES
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta

# Create tables
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Industrial AI Monitor API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/token")
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # In a real app, we would verify password hash. For prototype, we'll auto-create user if not exists or just allow "admin"
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user:
        # Auto-create for demo purposes
        from .auth import get_password_hash
        user = models.User(username=form_data.username, hashed_password=get_password_hash(form_data.password), role="Admin")
        db.add(user)
        db.commit()
    
    # Verify (simplified for demo, usually check hash)
    # if not verify_password(form_data.password, user.hashed_password): ...

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# Dependency
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def read_root():
    return {"message": "Welcome to the Industrial AI Monitor API"}

# Machine Endpoints
@app.post("/machines/", response_model=schemas.Machine)
def create_machine(machine: schemas.MachineCreate, db: Session = Depends(get_db)):
    db_machine = db.query(models.Machine).filter(models.Machine.serial_number == machine.serial_number).first()
    if db_machine:
        raise HTTPException(status_code=400, detail="Machine with this serial number already exists")
    
    new_machine = models.Machine(
        name=machine.name,
        serial_number=machine.serial_number,
        location=machine.location,
        type=machine.type,
        connection_config=machine.connection_config,
        metadata_info=machine.metadata_info
    )
    db.add(new_machine)
    db.commit()
    db.refresh(new_machine)
    return new_machine

@app.get("/machines/", response_model=List[schemas.Machine])
def read_machines(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    machines = db.query(models.Machine).offset(skip).limit(limit).all()
    return machines

@app.get("/machines/{machine_id}", response_model=schemas.Machine)
def read_machine(machine_id: int, db: Session = Depends(get_db)):
    machine = db.query(models.Machine).filter(models.Machine.id == machine_id).first()
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    return machine

@app.put("/machines/{machine_id}", response_model=schemas.Machine)
def update_machine(machine_id: int, machine: schemas.MachineUpdate, db: Session = Depends(get_db)):
    db_machine = db.query(models.Machine).filter(models.Machine.id == machine_id).first()
    if db_machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    
    update_data = machine.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_machine, key, value)
    
    db.commit()
    db.refresh(db_machine)
    return db_machine

# Ingestion Endpoint
@app.post("/ingest/", response_model=schemas.Metric)
def ingest_data(metric: schemas.MetricCreate, db: Session = Depends(get_db)):
    # Verify machine exists
    machine = db.query(models.Machine).filter(models.Machine.id == metric.machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
    
    new_metric = models.Metric(
        machine_id=metric.machine_id,
        timestamp=metric.timestamp or datetime.utcnow(),
        data=metric.data
    )
    db.add(new_metric)
    db.commit()
    db.refresh(new_metric)
    
    # Update machine status to "Online" if it was offline
    if machine.status != "Online":
        machine.status = "Online"
        db.commit()
        
    return new_metric

@app.get("/machines/{machine_id}/metrics", response_model=List[schemas.Metric])
def read_metrics(machine_id: int, limit: int = 100, db: Session = Depends(get_db)):
    metrics = db.query(models.Metric)\
        .filter(models.Metric.machine_id == machine_id)\
        .order_by(models.Metric.timestamp.desc())\
        .limit(limit)\
        .all()
    return metrics

# Document Endpoints
from fastapi import File, UploadFile
import shutil
import os
from .rag import service as rag_service

UPLOAD_DIR = "uploads"

@app.post("/documents/upload", response_model=schemas.Document)
def upload_document(
    machine_id: int, 
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    # Verify machine
    machine = db.query(models.Machine).filter(models.Machine.id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")

    # Save file
    file_location = f"{UPLOAD_DIR}/{machine_id}_{file.filename}"
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Save to DB (Initial status: is_processed=False)
    new_doc = models.Document(
        machine_id=machine_id,
        title=file.filename,
        file_path=file_location,
        type="Manual",
        embedding_id="pending",
        is_processed=False
    )
    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)

    # Trigger Background Task
    from .worker import process_document_task
    process_document_task.delay(new_doc.id, file_location, machine_id)

    return new_doc

@app.get("/machines/{machine_id}/documents", response_model=List[schemas.Document])
def read_documents(machine_id: int, db: Session = Depends(get_db)):
    return db.query(models.Document).filter(models.Document.machine_id == machine_id).all()

# AI Chat Endpoint
class ChatRequest(BaseModel):
    query: str

@app.post("/machines/{machine_id}/chat")
def chat_with_machine(machine_id: int, chat_request: ChatRequest, db: Session = Depends(get_db)):
    # 1. Get Context from Manuals
    context_docs = rag_service.query_knowledge_base(chat_request.query, machine_id)
    context_text = "\n\n".join([doc.page_content for doc in context_docs])
    
    # 2. Get Real-time Context (Latest Metrics)
    latest_metric = db.query(models.Metric)\
        .filter(models.Metric.machine_id == machine_id)\
        .order_by(models.Metric.timestamp.desc())\
        .first()
    
    metric_text = f"Current Telemetry: {latest_metric.data}" if latest_metric else "No telemetry available."
    
    # 3. Construct Prompt (Simulated LLM for now)
    prompt = f"""
    You are an expert industrial engineer assistant.
    
    CONTEXT FROM MANUALS:
    {context_text}
    
    REAL-TIME DATA:
    {metric_text}
    
    USER QUERY:
    {chat_request.query}
    
    ANSWER:
    """
    
    # For this prototype, we will return the constructed prompt and context 
    # to prove the RAG pipeline works without needing an OpenAI key.
    # In production, we would pass `prompt` to `openai.ChatCompletion`.
    
    return {
        "response": f"Based on the manual (Source: {context_docs[0].metadata['source'] if context_docs else 'None'}), here is the insight...",
        "context_used": context_text[:500] + "...",
        "telemetry_used": metric_text,
        "full_prompt_debug": prompt
    }
