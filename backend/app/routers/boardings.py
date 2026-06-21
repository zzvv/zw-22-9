from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, datetime
from decimal import Decimal
from app.core.database import get_db
from app.models.models import Boarding, BoardingExtra, Pet, Kennel
from app.schemas.schemas import BoardingOut, BoardingCreate, CheckoutRequest, BoardingExtraOut, BoardingExtraCreate
from app.routers.auth import get_current_user

router = APIRouter()

@router.get("", response_model=List[BoardingOut])
def list_boardings(status: Optional[str] = None, pet_id: Optional[int] = None, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    q = db.query(Boarding)
    if status: q = q.filter(Boarding.status == status)
    if pet_id: q = q.filter(Boarding.pet_id == pet_id)
    return q.order_by(Boarding.check_in.desc()).all()

@router.post("", response_model=BoardingOut)
def create_boarding(data: BoardingCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    pet = db.query(Pet).filter(Pet.id == data.pet_id).first()
    if not pet: raise HTTPException(status_code=404, detail="宠物不存在")
    kennel = db.query(Kennel).filter(Kennel.id == data.kennel_id).first()
    if not kennel: raise HTTPException(status_code=404, detail="笼位不存在")
    b = Boarding(**data.dict()); db.add(b); db.commit(); db.refresh(b)
    kennel.status = 'occupied'; db.commit()
    return b

@router.put("/{bid}/checkout", response_model=BoardingOut)
def checkout(bid: int, body: CheckoutRequest = None, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    b = db.query(Boarding).filter(Boarding.id == bid).first()
    if not b: raise HTTPException(status_code=404, detail="寄养记录不存在")
    b.check_out = datetime.now()
    b.status = 'checked_out'
    days = 0
    if b.check_in and b.check_out:
        days = max(1, (b.check_out - b.check_in).days + 1)
    base_fee = b.daily_fee * days
    extra_fee = Decimal("0")
    discount_fee = Decimal("0")
    if body and body.extras:
        for item in body.extras:
            ex = BoardingExtra(boarding_id=b.id, name=item.name, amount=item.amount, kind=item.kind, remark=item.remark)
            db.add(ex)
            if item.kind == 'charge':
                extra_fee += item.amount
            else:
                discount_fee += item.amount
    b.extra_fee = extra_fee
    b.discount_fee = discount_fee
    b.total_fee = base_fee + extra_fee - discount_fee
    if b.kennel:
        b.kennel.status = 'available'
    db.commit(); db.refresh(b); return b

@router.get("/{bid}/extras", response_model=List[BoardingExtraOut])
def list_extras(bid: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return db.query(BoardingExtra).filter(BoardingExtra.boarding_id == bid).order_by(BoardingExtra.created_at).all()

@router.post("/{bid}/extras", response_model=BoardingExtraOut)
def add_extra(bid: int, data: BoardingExtraCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    b = db.query(Boarding).filter(Boarding.id == bid).first()
    if not b: raise HTTPException(status_code=404, detail="寄养记录不存在")
    ex = BoardingExtra(boarding_id=bid, **data.dict())
    db.add(ex)
    if data.kind == 'charge':
        b.extra_fee = (b.extra_fee or 0) + data.amount
    else:
        b.discount_fee = (b.discount_fee or 0) + data.amount
    days = 0
    if b.check_in and b.check_out:
        days = max(1, (b.check_out - b.check_in).days + 1)
    elif b.check_in:
        days = max(1, (datetime.now() - b.check_in).days + 1)
    b.total_fee = b.daily_fee * days + (b.extra_fee or 0) - (b.discount_fee or 0)
    db.commit(); db.refresh(ex); return ex

@router.delete("/{bid}/extras/{eid}")
def delete_extra(bid: int, eid: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    ex = db.query(BoardingExtra).filter(BoardingExtra.id == eid, BoardingExtra.boarding_id == bid).first()
    if not ex: raise HTTPException(status_code=404, detail="附加项不存在")
    b = db.query(Boarding).filter(Boarding.id == bid).first()
    if b:
        if ex.kind == 'charge':
            b.extra_fee = max(0, (b.extra_fee or 0) - ex.amount)
        else:
            b.discount_fee = max(0, (b.discount_fee or 0) - ex.amount)
        days = 0
        if b.check_in and b.check_out:
            days = max(1, (b.check_out - b.check_in).days + 1)
        elif b.check_in:
            days = max(1, (datetime.now() - b.check_in).days + 1)
        b.total_fee = b.daily_fee * days + (b.extra_fee or 0) - (b.discount_fee or 0)
    db.delete(ex); db.commit()
    return {"message": "附加项已删除"}

@router.delete("/{bid}")
def delete_boarding(bid: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    b = db.query(Boarding).filter(Boarding.id == bid).first()
    if not b: raise HTTPException(status_code=404, detail="寄养记录不存在")
    if b.kennel: b.kennel.status = 'available'
    db.delete(b); db.commit()
    return {"message": "寄养记录已删除"}
