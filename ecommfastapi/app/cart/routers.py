from fastapi import APIRouter, Depends, HTTPException, status
from app.account.deps import get_current_user
from app.account.models import User
from app.db.config import SessionDep
from app.cart.schemas import CartItemOut, CartItemCreate, CartSummary
from app.cart.services import add_to_cart, list_user_cart


router = APIRouter()



@router.get("", response_model=CartSummary)
async def list_user_cart_item(
    session : SessionDep,
    user: User = Depends(get_current_user)
):
    return await list_user_cart(session, user.id)



@router.post("/add", response_model=CartItemOut)
async def add_item_to_cart(
    session: SessionDep,
    item : CartItemCreate,
    user : User = Depends(get_current_user)
): 
    return await add_to_cart(session, user.id, item)



