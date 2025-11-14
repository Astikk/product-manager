from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from database import get_db
from models import Product, Webhook
import aiofiles
import csv
import asyncio
import httpx
from typing import List

router = APIRouter()

# Helper: Trigger webhooks
async def trigger_webhooks(event_type: str, data: dict, db: Session):
    webhooks = db.query(Webhook).filter(Webhook.event_type == event_type, Webhook.enabled == True).all()
    async with httpx.AsyncClient() as client:
        for wh in webhooks:
            try:
                await client.post(wh.url, json=data, timeout=5.0)
            except Exception:
                pass  # Log errors in production

# STORY 1 & 1A: File Upload with Progress
@router.post("/upload")
async def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files allowed")
    
    async def generate_progress():
        yield "data: {'status': 'Starting upload', 'progress': 0}"
        await asyncio.sleep(0.1)
        
        # Read file in chunks
        content = await file.read()
        lines = content.decode('utf-8').splitlines()
        reader = csv.DictReader(lines)
        
        total_rows = len(lines) - 1  # Exclude header
        processed = 0
        
        yield f"data: {{'status': 'Parsing CSV', 'progress': 10}}"
        await asyncio.sleep(0.1)
        
        for row in reader:
            sku = row.get('sku', '').strip().lower()  # Case-insensitive
            if not sku:
                continue
            # Check uniqueness and overwrite
            existing = db.query(Product).filter(Product.sku.ilike(sku)).first()
            if existing:
                existing.name = row.get('name', '')
                existing.description = row.get('description', '')
            else:
                product = Product(sku=sku, name=row.get('name', ''), description=row.get('description', ''))
                db.add(product)
            processed += 1
            progress = int(10 + (processed / total_rows) * 80)
            yield f"data: {{'status': 'Processing row {processed}', 'progress': {progress}}}"
            await asyncio.sleep(0.01)  # Simulate processing time
        
        db.commit()
        yield f"data: {{'status': 'Validating', 'progress':90}}"
        await asyncio.sleep(0.1)
        yield f"data: {{'status': 'Import Complete', 'progress': 100}}"
        
        # Trigger webhooks
        await trigger_webhooks("products_uploaded", {"message": "Bulk upload completed"}, db)
    
    return StreamingResponse(generate_progress(), media_type="text/event-stream")

# STORY 2: Product CRUD
@router.get("/")
def get_products(skip: int = 0, limit: int = 10, sku: str = None, name: str = None, active: bool = None, db: Session = Depends(get_db)):
    query = db.query(Product)
    if sku:
        query = query.filter(Product.sku.ilike(f"%{sku}%"))
    if name:
        query = query.filter(Product.name.ilike(f"%{name}%"))
    if active is not None:
        query = query.filter(Product.active == active)
    return query.offset(skip).limit(limit).all()

@router.post("/")
async def create_product(product: dict, db: Session = Depends(get_db)):
    sku = product['sku'].strip().lower()
    if db.query(Product).filter(Product.sku.ilike(sku)).first():
        raise HTTPException(status_code=400, detail="SKU must be unique")
    new_product = Product(sku=sku, name=product['name'], description=product['description'], active=product.get('active', True))
    db.add(new_product)
    db.commit()
    await trigger_webhooks("product_created", {"product": product}, db)
    return new_product

@router.put("/{product_id}")
async def update_product(product_id: int, product: dict, db: Session = Depends(get_db)):
    db_product = db.query(Product).filter(Product.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")
    sku = product['sku'].strip().lower()
    if db.query(Product).filter(Product.sku.ilike(sku), Product.id != product_id).first():
        raise HTTPException(status_code=400, detail="SKU must be unique")
    db_product.sku = sku
    db_product.name = product['name']
    db_product.description = product['description']
    db_product.active = product.get('active', True)
    db.commit()
    await trigger_webhooks("product_updated", {"product": product}, db)
    return db_product

@router.delete("/{product_id}")
async def delete_product(product_id: int, db: Session = Depends(get_db)):
    db_product = db.query(Product).filter(Product.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")
    db.delete(db_product)
    db.commit()
    await trigger_webhooks("product_deleted", {"product_id": product_id}, db)
    return {"message": "Deleted"}

# STORY 3: Bulk Delete
@router.delete("/")
async def bulk_delete(db: Session = Depends(get_db)):
    db.query(Product).delete()
    db.commit()
    await trigger_webhooks("products_bulk_deleted", {"message": "All products deleted"}, db)
    return {"message": "All products deleted"}
