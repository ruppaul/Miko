from celery import Celery
from .database import SessionLocal
from . import models
from .rag import service as rag_service
import os

# Configure Celery to use Redis
# Ensure Redis is running on localhost:6379
celery_app = Celery(
    "worker",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

@celery_app.task
def process_document_task(document_id: int, file_path: str, machine_id: int):
    print(f"Processing document {document_id} for machine {machine_id}...")
    
    try:
        # 1. Run RAG indexing (CPU intensive)
        rag_service.process_document(file_path, machine_id)
        
        # 2. Update DB status
        db = SessionLocal()
        doc = db.query(models.Document).filter(models.Document.id == document_id).first()
        if doc:
            doc.is_processed = True
            doc.embedding_id = "indexed"
            db.commit()
            print(f"Document {document_id} processed successfully.")
        db.close()
        
    except Exception as e:
        print(f"Error processing document {document_id}: {e}")
        # In a real app, we would mark status="Error"
