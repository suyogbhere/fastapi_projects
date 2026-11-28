from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Float, Integer, ForeignKey
from app.db.base import Base
from typing import TYPE_CHECKING
from app.db.base import Base


if TYPE_CHECKING:
    from app.account.models import User
    from app.product.models import Product,Category    



class CartItem(Base):
    __tablename__ = "cart_items"

    id : Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id",ondelete="CASCADE"), nullable=False)
    product_id: Mapped[ int | None ] = mapped_column(ForeignKey("products.id", ondelete='SET NULL'), nullable=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"),nullable=True)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=True)
    user: Mapped["User"] = relationship("User", back_populates="cart_items")
    product: Mapped["Product"] = relationship("Product", back_populates="cart_items")
    category: Mapped["Category"] = relationship("Category", back_populates="cart_items")
    




