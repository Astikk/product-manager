from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Webhook
import httpx

router = APIRouter()

@router.get("/")
def get_webhooks(db: Session = Depends(get_db)):
    return db.query(Webhook).all()

@router.post("/")
def create_webhook(webhook: dict, db: Session = Depends(get_db)):
    new_webhook = Webhook(url=webhook['url'], event_type=webhook['event_type'], enabled=webhook.get('enabled', True))
    db.add(new_webhook)
    db.commit()
    return new_webhook

@router.put("/{webhook_id}")
def update_webhook(webhook_id: int, webhook: dict, db: Session = Depends(get_db)):
    db_webhook = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not db_webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    db_webhook.url = webhook['url']
    db_webhook.event_type = webhook['event_type']
    db_webhook.enabled = webhook.get('enabled', True)
    db.commit()
    return db_webhook

@router.delete("/{webhook_id}")
def delete_webhook(webhook_id: int, db: Session = Depends(get_db)):
    db_webhook = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not db_webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    db.delete(db_webhook)
    db.commit()
    return {"message": "Deleted"}

@router.post("/{webhook_id}/test")
async def test_webhook(webhook_id: int, db: Session = Depends(get_db)):
    db_webhook = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not db_webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(db_webhook.url, json={"test": "payload"}, timeout=5.0)
            return {"status": response.status_code, "response_time": response.elapsed.total_seconds()}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Test failed: {str(e)}")
