from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.cart.models import CartItem
from app.product.models import Product
from app.cart.schemas import CartItemCreate, CartItemOut, CartSummary




async def list_user_cart(
        session: AsyncSession,
        user_id: int
) ->  CartSummary :
    stmt = select(CartItem).where(CartItem.user_id == user_id).options(selectinload(CartItem.product))
    result = await session.execute(stmt)
    cart_items = result.scalars().all()

    cart_data : list[CartItemOut] = []
    total_quantity = 0
    total_price = 0.0

    for item in cart_items:
        if not item.product:
            continue
        price = item.price
        quantity = item.quantity
        total = price * quantity
        total_price += total
        total_quantity += quantity
        cart_data.append(CartItemOut(
            id = item.id,
            product_id = item.product_id,
            user_id = user_id,
            product_title = item.product.title,
            quantity= quantity,
            price=price,
            total = total  
        ))
    return CartSummary(
        items = cart_data,
        total_quantity=total_quantity,
        total_price=total_price
    )





async def add_to_cart(
        session: AsyncSession,
        user_id: int,
        data: CartItemCreate
):
    product = await session.get(Product, data.product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product Not found !!!")
    if product.stock_quantity < data.quantity:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insuffcient stock!!")

    stmt = select(CartItem).where(CartItem.user_id == user_id, CartItem.product_id == data.product_id)
    result = await session.execute(stmt)
    item = result.scalar_one_or_none()

    if item:
        item.quantity += data.quantity
        item.price = product.price
    else:
        item = CartItem(
            user_id = user_id,
            product_id = data.product_id,
            quantity = data.quantity,
            price = product.price,
        )
        session.add(item)
    await session.commit()
    await session.refresh(item)

    return  CartItemOut(
        id = item.id,
        user_id = item.user_id,
        product_id = item.product_id,
        product_title = product.title,
        quantity = item.quantity,
        price = product.price,
        total = round(product.price * item.quantity, 2)
    )



async def change_cart_item_quantity_by_product(session: AsyncSession,
                                               user_id: int,
                                               product_id: int,
                                               delta: int):
        stmt = select(CartItem).where(CartItem.user_id == product_id)
        result = await session.execute(stmt)
        item = result.scalar_one_or_none()

        product = await session.get(Product, product_id)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found !!")
        
