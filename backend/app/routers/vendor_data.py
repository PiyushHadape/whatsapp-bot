"""Vendor business data CRUD — products, menu items, plans, trainers.
All operations are strictly scoped to the authenticated vendor's ID."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime

from ..database import get_db
from ..models.grocery import GroceryProduct, GroceryCategory
from ..models.restaurant import RestaurantMenuItem, RestaurantCategory
from ..models.gym import GymMembershipPlan, GymTrainer
from ..models.vendor import Vendor

router = APIRouter(prefix="/api/vendor-data", tags=["Vendor Data"])


def _get_vendor(request: Request, db: Session) -> Vendor:
    from .vendor_mgmt import _get_vendor_id
    vid = _get_vendor_id(request)
    if not vid:
        from .vendor import get_current_vendor_id
        vid = get_current_vendor_id(request)
    if not vid:
        raise HTTPException(status_code=401, detail="Vendor not authenticated")
    v = db.query(Vendor).filter(Vendor.id == vid).first()
    if not v:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return v


# ══════════════════════ CATEGORIES (shared) ══════════════════════

class CategoryCreate(BaseModel):
    name: str
    description: str = ""

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

# Grocery categories
@router.get("/grocery/categories")
def list_grocery_categories(request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    cats = db.query(GroceryCategory).filter(GroceryCategory.vendor_id == v.id).order_by(GroceryCategory.name).all()
    return [{"id": c.id, "name": c.name, "description": c.description or "",
             "product_count": db.query(GroceryProduct).filter(GroceryProduct.category_id == c.id, GroceryProduct.vendor_id == v.id).count()} for c in cats]

@router.post("/grocery/categories", status_code=201)
def create_grocery_category(data: CategoryCreate, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    if not data.name.strip(): raise HTTPException(400, "Category name is required")
    existing = db.query(GroceryCategory).filter(GroceryCategory.vendor_id == v.id, GroceryCategory.name == data.name.strip()).first()
    if existing: raise HTTPException(400, "Category already exists")
    cat = GroceryCategory(vendor_id=v.id, name=data.name.strip(), description=data.description, is_active=True)
    db.add(cat); db.commit(); db.refresh(cat)
    return {"success": True, "category": {"id": cat.id, "name": cat.name, "description": cat.description or "", "product_count": 0}}

@router.delete("/grocery/categories/{cid}")
def delete_grocery_category(cid: int, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    cat = db.query(GroceryCategory).filter(GroceryCategory.id == cid, GroceryCategory.vendor_id == v.id).first()
    if not cat: raise HTTPException(404, "Category not found")
    # Move products to uncategorized or delete
    db.query(GroceryProduct).filter(GroceryProduct.category_id == cid).update({"category_id": None})
    db.delete(cat); db.commit()
    return {"success": True}

# Restaurant categories
@router.get("/restaurant/categories")
def list_restaurant_categories(request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    cats = db.query(RestaurantCategory).filter(RestaurantCategory.vendor_id == v.id).order_by(RestaurantCategory.name).all()
    return [{"id": c.id, "name": c.name, "description": c.description or "",
             "item_count": db.query(RestaurantMenuItem).filter(RestaurantMenuItem.category_id == c.id, RestaurantMenuItem.vendor_id == v.id).count()} for c in cats]

@router.post("/restaurant/categories", status_code=201)
def create_restaurant_category(data: CategoryCreate, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    if not data.name.strip(): raise HTTPException(400, "Category name is required")
    existing = db.query(RestaurantCategory).filter(RestaurantCategory.vendor_id == v.id, RestaurantCategory.name == data.name.strip()).first()
    if existing: raise HTTPException(400, "Category already exists")
    cat = RestaurantCategory(vendor_id=v.id, name=data.name.strip(), description=data.description, is_active=True)
    db.add(cat); db.commit(); db.refresh(cat)
    return {"success": True, "category": {"id": cat.id, "name": cat.name, "description": cat.description or "", "item_count": 0}}

@router.delete("/restaurant/categories/{cid}")
def delete_restaurant_category(cid: int, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    cat = db.query(RestaurantCategory).filter(RestaurantCategory.id == cid, RestaurantCategory.vendor_id == v.id).first()
    if not cat: raise HTTPException(404, "Category not found")
    db.query(RestaurantMenuItem).filter(RestaurantMenuItem.category_id == cid).update({"category_id": None})
    db.delete(cat); db.commit()
    return {"success": True}


# ══════════════════════ GROCERY ══════════════════════

class GroceryProductCreate(BaseModel):
    name: str
    category_name: str = "General"
    description: str = ""
    price: float
    unit: str = "piece"
    stock_quantity: int = 0
    is_available: bool = True

class GroceryProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    unit: Optional[str] = None
    stock_quantity: Optional[int] = None
    is_available: Optional[bool] = None


@router.get("/grocery/products")
def list_grocery_products(request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    products = db.query(GroceryProduct).filter(GroceryProduct.vendor_id == v.id).order_by(GroceryProduct.name).all()
    return [_gp(p) for p in products]


@router.post("/grocery/products", status_code=201)
def create_grocery_product(data: GroceryProductCreate, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    # Get or create category for this vendor
    cat = db.query(GroceryCategory).filter(GroceryCategory.vendor_id == v.id, GroceryCategory.name == data.category_name).first()
    if not cat:
        cat = GroceryCategory(vendor_id=v.id, name=data.category_name, is_active=True)
        db.add(cat)
        db.flush()
    p = GroceryProduct(vendor_id=v.id, category_id=cat.id, name=data.name, description=data.description,
                       price=data.price, unit=data.unit, stock_quantity=data.stock_quantity, is_available=data.is_available)
    db.add(p)
    db.commit()
    db.refresh(p)
    return {"success": True, "product": _gp(p)}


@router.put("/grocery/products/{pid}")
def update_grocery_product(pid: int, data: GroceryProductUpdate, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    p = db.query(GroceryProduct).filter(GroceryProduct.id == pid, GroceryProduct.vendor_id == v.id).first()
    if not p:
        raise HTTPException(404, "Product not found")
    for k, val in data.model_dump(exclude_none=True).items():
        setattr(p, k, val)
    p.updated_at = datetime.utcnow()
    db.commit()
    return {"success": True, "product": _gp(p)}


@router.delete("/grocery/products/{pid}")
def delete_grocery_product(pid: int, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    p = db.query(GroceryProduct).filter(GroceryProduct.id == pid, GroceryProduct.vendor_id == v.id).first()
    if not p:
        raise HTTPException(404, "Product not found")
    db.delete(p)
    db.commit()
    return {"success": True}


class BulkProductItem(BaseModel):
    name: str
    price: float
    category: str = "General"
    unit: str = "piece"
    stock: int = 0
    stock_quantity: int = 0
    description: str = ""

@router.post("/grocery/products/bulk", status_code=201)
def bulk_create_grocery_products(items: List[BulkProductItem], request: Request, db: Session = Depends(get_db)):
    """Bulk create grocery products from parsed Excel/CSV data"""
    v = _get_vendor(request, db)
    created = 0
    errors = []
    for i, item in enumerate(items):
        try:
            name = item.name.strip()
            if not name:
                errors.append(f"Row {i+1}: Name is required")
                continue
            price = item.price
            if price <= 0:
                errors.append(f"Row {i+1}: Invalid price")
                continue
            cat_name = item.category.strip() or "General"
            cat = db.query(GroceryCategory).filter(GroceryCategory.vendor_id == v.id, GroceryCategory.name == cat_name).first()
            if not cat:
                cat = GroceryCategory(vendor_id=v.id, name=cat_name, is_active=True)
                db.add(cat)
                db.flush()
            stock = item.stock if item.stock > 0 else item.stock_quantity
            p = GroceryProduct(
                vendor_id=v.id, category_id=cat.id, name=name,
                description=item.description,
                price=price,
                unit=item.unit.strip() or "piece",
                stock_quantity=stock,
                is_available=True
            )
            db.add(p)
            created += 1
        except Exception as e:
            errors.append(f"Row {i+1}: {str(e)}")
    db.commit()
    return {"success": True, "created": created, "errors": errors}


def _gp(p):
    return {"id": p.id, "name": p.name, "description": p.description, "price": p.price,
            "unit": p.unit, "stock_quantity": p.stock_quantity, "is_available": p.is_available,
            "category": p.category.name if p.category else ""}


# ══════════════════════ RESTAURANT ══════════════════════

class MenuItemCreate(BaseModel):
    name: str
    category_name: str = "Main Course"
    description: str = ""
    price: float
    is_vegetarian: bool = False
    is_spicy: bool = False
    is_available: bool = True

class MenuItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    is_vegetarian: Optional[bool] = None
    is_spicy: Optional[bool] = None
    is_available: Optional[bool] = None


@router.get("/restaurant/menu")
def list_menu_items(request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    items = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.vendor_id == v.id).order_by(RestaurantMenuItem.name).all()
    return [_mi(i) for i in items]


@router.post("/restaurant/menu", status_code=201)
def create_menu_item(data: MenuItemCreate, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    cat = db.query(RestaurantCategory).filter(RestaurantCategory.vendor_id == v.id, RestaurantCategory.name == data.category_name).first()
    if not cat:
        cat = RestaurantCategory(vendor_id=v.id, name=data.category_name, is_active=True)
        db.add(cat)
        db.flush()
    item = RestaurantMenuItem(vendor_id=v.id, category_id=cat.id, name=data.name, description=data.description,
                              price=data.price, is_vegetarian=data.is_vegetarian, is_spicy=data.is_spicy, is_available=data.is_available)
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"success": True, "item": _mi(item)}


@router.put("/restaurant/menu/{iid}")
def update_menu_item(iid: int, data: MenuItemUpdate, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    item = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.id == iid, RestaurantMenuItem.vendor_id == v.id).first()
    if not item:
        raise HTTPException(404, "Menu item not found")
    for k, val in data.model_dump(exclude_none=True).items():
        setattr(item, k, val)
    db.commit()
    return {"success": True, "item": _mi(item)}


@router.delete("/restaurant/menu/{iid}")
def delete_menu_item(iid: int, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    item = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.id == iid, RestaurantMenuItem.vendor_id == v.id).first()
    if not item:
        raise HTTPException(404, "Menu item not found")
    db.delete(item)
    db.commit()
    return {"success": True}


class BulkMenuItemData(BaseModel):
    name: str
    price: float
    category: str = "Main Course"
    is_vegetarian: bool = False
    is_spicy: bool = False
    description: str = ""

@router.post("/restaurant/menu/bulk", status_code=201)
def bulk_create_menu_items(items: List[BulkMenuItemData], request: Request, db: Session = Depends(get_db)):
    """Bulk create restaurant menu items from CSV"""
    v = _get_vendor(request, db)
    created = 0; errors = []
    for i, item in enumerate(items):
        try:
            name = item.name.strip()
            if not name: errors.append(f"Row {i+1}: Name required"); continue
            if item.price <= 0: errors.append(f"Row {i+1}: Invalid price"); continue
            cat_name = item.category.strip() or "Main Course"
            cat = db.query(RestaurantCategory).filter(RestaurantCategory.vendor_id == v.id, RestaurantCategory.name == cat_name).first()
            if not cat:
                cat = RestaurantCategory(vendor_id=v.id, name=cat_name, is_active=True)
                db.add(cat); db.flush()
            mi = RestaurantMenuItem(vendor_id=v.id, category_id=cat.id, name=name, description=item.description,
                                    price=item.price, is_vegetarian=item.is_vegetarian, is_spicy=item.is_spicy, is_available=True)
            db.add(mi); created += 1
        except Exception as e: errors.append(f"Row {i+1}: {str(e)}")
    db.commit()
    return {"success": True, "created": created, "errors": errors}


def _mi(i):
    return {"id": i.id, "name": i.name, "description": i.description, "price": i.price,
            "is_vegetarian": i.is_vegetarian, "is_spicy": i.is_spicy, "is_available": i.is_available,
            "category": i.category.name if i.category else ""}


# ══════════════════════ GYM ══════════════════════

class GymPlanCreate(BaseModel):
    name: str
    duration_months: int
    price: float
    description: str = ""
    features: str = ""

class GymPlanUpdate(BaseModel):
    name: Optional[str] = None
    duration_months: Optional[int] = None
    price: Optional[float] = None
    description: Optional[str] = None
    features: Optional[str] = None
    is_active: Optional[bool] = None

class GymTrainerCreate(BaseModel):
    name: str
    specialization: str = ""
    experience_years: int = 0
    bio: str = ""
    hourly_rate: float = 0

class GymTrainerUpdate(BaseModel):
    name: Optional[str] = None
    specialization: Optional[str] = None
    experience_years: Optional[int] = None
    bio: Optional[str] = None
    hourly_rate: Optional[float] = None
    is_available: Optional[bool] = None


@router.get("/gym/plans")
def list_gym_plans(request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    plans = db.query(GymMembershipPlan).filter(GymMembershipPlan.vendor_id == v.id).order_by(GymMembershipPlan.duration_months).all()
    return [_plan(p) for p in plans]


@router.post("/gym/plans", status_code=201)
def create_gym_plan(data: GymPlanCreate, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    p = GymMembershipPlan(vendor_id=v.id, name=data.name, duration_months=data.duration_months,
                          price=data.price, description=data.description, features=data.features, is_active=True)
    db.add(p)
    db.commit()
    db.refresh(p)
    return {"success": True, "plan": _plan(p)}


@router.put("/gym/plans/{pid}")
def update_gym_plan(pid: int, data: GymPlanUpdate, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    p = db.query(GymMembershipPlan).filter(GymMembershipPlan.id == pid, GymMembershipPlan.vendor_id == v.id).first()
    if not p:
        raise HTTPException(404, "Plan not found")
    for k, val in data.model_dump(exclude_none=True).items():
        setattr(p, k, val)
    db.commit()
    return {"success": True, "plan": _plan(p)}


@router.delete("/gym/plans/{pid}")
def delete_gym_plan(pid: int, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    p = db.query(GymMembershipPlan).filter(GymMembershipPlan.id == pid, GymMembershipPlan.vendor_id == v.id).first()
    if not p:
        raise HTTPException(404, "Plan not found")
    db.delete(p)
    db.commit()
    return {"success": True}


@router.get("/gym/trainers")
def list_gym_trainers(request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    trainers = db.query(GymTrainer).filter(GymTrainer.vendor_id == v.id).all()
    return [_trainer(t) for t in trainers]


@router.post("/gym/trainers", status_code=201)
def create_gym_trainer(data: GymTrainerCreate, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    t = GymTrainer(vendor_id=v.id, name=data.name, specialization=data.specialization,
                   experience_years=data.experience_years, bio=data.bio, hourly_rate=data.hourly_rate, is_available=True)
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"success": True, "trainer": _trainer(t)}


@router.put("/gym/trainers/{tid}")
def update_gym_trainer(tid: int, data: GymTrainerUpdate, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    t = db.query(GymTrainer).filter(GymTrainer.id == tid, GymTrainer.vendor_id == v.id).first()
    if not t:
        raise HTTPException(404, "Trainer not found")
    for k, val in data.model_dump(exclude_none=True).items():
        setattr(t, k, val)
    db.commit()
    return {"success": True, "trainer": _trainer(t)}


@router.delete("/gym/trainers/{tid}")
def delete_gym_trainer(tid: int, request: Request, db: Session = Depends(get_db)):
    v = _get_vendor(request, db)
    t = db.query(GymTrainer).filter(GymTrainer.id == tid, GymTrainer.vendor_id == v.id).first()
    if not t:
        raise HTTPException(404, "Trainer not found")
    db.delete(t)
    db.commit()
    return {"success": True}


def _plan(p):
    return {"id": p.id, "name": p.name, "duration_months": p.duration_months, "price": p.price,
            "description": p.description, "features": p.features, "is_active": p.is_active}

def _trainer(t):
    return {"id": t.id, "name": t.name, "specialization": t.specialization,
            "experience_years": t.experience_years, "bio": t.bio, "hourly_rate": t.hourly_rate,
            "is_available": t.is_available}
