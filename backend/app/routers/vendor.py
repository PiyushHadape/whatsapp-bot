from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel

from ..database import get_db
from ..services.vendor_service import get_vendor_service

router = APIRouter(prefix="/api/vendor", tags=["Vendor"])

_vendor_sessions = {}


class VendorLoginRequest(BaseModel):
    username: str
    password: str


class OrderStatusUpdate(BaseModel):
    status: str
    message: Optional[str] = None


def get_current_vendor_id(request: Request) -> Optional[int]:
    session_id = request.cookies.get("vendor_session_id")
    if session_id and session_id in _vendor_sessions:
        return _vendor_sessions[session_id]
    # Also check new vendor management sessions
    try:
        from .vendor_mgmt import _vendor_sessions as new_sessions
        if session_id and session_id in new_sessions:
            return new_sessions[session_id]
    except:
        pass
    return None


def require_vendor(request: Request) -> int:
    vendor_id = get_current_vendor_id(request)
    if not vendor_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Vendor not authenticated")
    return vendor_id


@router.post("/login")
def vendor_login(login_data: VendorLoginRequest, response: Response, db: Session = Depends(get_db)):
    vendor_service = get_vendor_service()
    vendor, error = vendor_service.authenticate(db, login_data.username, login_data.password)
    if error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=error)

    import uuid
    session_id = str(uuid.uuid4())
    _vendor_sessions[session_id] = vendor.id
    response.set_cookie(key="vendor_session_id", value=session_id, httponly=True, samesite="lax", max_age=86400 * 7)

    return {
        "success": True,
        "vendor": {
            "id": vendor.id,
            "username": vendor.username,
            "name": vendor.name,
            "vendor_type": vendor.vendor_type,
        }
    }


@router.post("/logout")
def vendor_logout(request: Request, response: Response):
    session_id = request.cookies.get("vendor_session_id")
    if session_id and session_id in _vendor_sessions:
        del _vendor_sessions[session_id]
    response.delete_cookie("vendor_session_id")
    return {"success": True}


@router.get("/me")
def vendor_me(request: Request, db: Session = Depends(get_db)):
    vendor_id = require_vendor(request)
    vendor_service = get_vendor_service()
    vendor = vendor_service.get_vendor_by_id(db, vendor_id)
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return {
        "id": vendor.id,
        "username": vendor.username,
        "name": vendor.name,
        "vendor_type": vendor.vendor_type,
    }


@router.get("/dashboard")
def vendor_dashboard(request: Request, db: Session = Depends(get_db)):
    vendor_id = require_vendor(request)
    vendor_service = get_vendor_service()
    vendor = vendor_service.get_vendor_by_id(db, vendor_id)
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")

    vtype = vendor.category or vendor.vendor_type
    if vtype == "gym":
        return vendor_service.get_gym_dashboard(db, vendor_id)
    elif vtype == "restaurant":
        return vendor_service.get_restaurant_dashboard(db, vendor_id)
    elif vtype == "grocery":
        return vendor_service.get_grocery_dashboard(db, vendor_id)
    else:
        raise HTTPException(status_code=400, detail="Unknown vendor type")


@router.put("/orders/{order_id}/status")
def update_order_status(order_id: int, body: OrderStatusUpdate, request: Request, db: Session = Depends(get_db)):
    vendor_id = require_vendor(request)
    vendor_service = get_vendor_service()
    vendor = vendor_service.get_vendor_by_id(db, vendor_id)
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")

    allowed_statuses = {
        "restaurant": ["confirmed", "preparing", "ready", "delivered", "cancelled"],
        "grocery": ["confirmed", "processing", "shipped", "delivered", "cancelled"],
        "gym": ["confirmed", "cancelled"],
    }

    if vendor.vendor_type not in allowed_statuses:
        raise HTTPException(status_code=400, detail="Order management not available for this vendor type")

    if body.status not in allowed_statuses[vendor.vendor_type]:
        raise HTTPException(status_code=400, detail=f"Invalid status. Allowed: {', '.join(allowed_statuses[vendor.vendor_type])}")

    if vendor.vendor_type == "restaurant":
        result = vendor_service.update_restaurant_order_status(db, order_id, body.status, vendor.id, body.message)
    elif vendor.vendor_type == "grocery":
        result = vendor_service.update_grocery_order_status(db, order_id, body.status, vendor.id, body.message)
    else:
        raise HTTPException(status_code=400, detail="Not supported")

    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["message"])
    return result
