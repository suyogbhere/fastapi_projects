from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.product.models import Product, Category
from app.product.schemas import CategoryOut, CategoryCreate, PaginatedProductOut, ProductCreate, ProductOut, ProductUpdate
from sqlalchemy import and_, select, func
from fastapi import HTTPException, UploadFile, status
from app.product.utils import save_upload_file, generate_slug

########################  Category  ###################################

async def create_category(
    session: AsyncSession,
    category: CategoryCreate
) -> CategoryOut:

    # 1. Check whether the category already exists
    stmt = select(Category).where(
        Category.name == category.name
    )

    result = await session.execute(stmt)
    existing_category = result.scalar_one_or_none()

    # 2. Return an error if it already exists
    if existing_category:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Category '{category.name}' already exists"
        )

    # 3. Create a new category
    new_category = Category(name=category.name)
    session.add(new_category)

    # 4. Save to database
    await session.commit()
    await session.refresh(new_category)

    return new_category



async def get_all_categories(session: AsyncSession) -> list[CategoryOut]:
    stmt = select(Category)
    print("STMT:", stmt)
    result = await session.execute(stmt)
    print("RESULT:", result)
    return result.scalars().all()



async def delete_category(session: AsyncSession, category_id: int) -> bool:
    category = await session.get(Category, category_id)
    if not category:
        return False
    await session.delete(category)
    await session.commit()
    return True




########################  Product  ###################################

async def create_product(session: AsyncSession, data: ProductCreate, image_url: UploadFile | None= None) -> Product:
    if data.stock_quantity < 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Stock quantity cannot be Negative")
    image_path = await save_upload_file(image_url, "images")

    categories = []
    if data.category_ids:
        category_stmt = select(Category).where(Category.id.in_(data.category_ids))
        category_result = await session.execute(category_stmt)

    product_dict = data.model_dump(exclude={"category_ids"})
    if not product_dict.get("slug"):
        product_dict["slug"] = generate_slug(product_dict.get("title"))

    new_product = Product(**product_dict, image_url=image_path, categories=categories)
    session.add(new_product)
    await session.commit()
    return new_product



async def get_all_products(session: AsyncSession,
                           category_names: list[str] | None=None,
                           limit: int= 5,
                           page: int=1
                           ) -> dict:
        stmt = select(Product).options(selectinload(Product.categories))

        if category_names:
            stmt = stmt.join(Product.categories).where(Category.name.in_(category_names)).distinct()

        count_stmt = stmt.with_only_columns(func.count(Product.id)).order_by(None)
        total = await session.scalar(count_stmt)

        stmt = stmt.limit(limit).offset((page-1)*limit)

        result = await session.execute(stmt)

        products = result.scalars().all()

        return {
            "total": total,
            "page": page,
            "limit": limit,
            "items": products
        }



async def search_product(session: AsyncSession, 
                         category_names: list[str]| None = None,
                         title: str | None = None,
                         description: str | None = None,
                         min_price: float | None = None,
                         max_price: float | None = None,
                         limit: int = 5,
                         page: int = 1
                         ) -> dict:
                        stmt = select(Product).options(selectinload(Product.categories))
                        print("STMT:",stmt)

                        if category_names:
                              stmt = stmt.join(Product.categories).where(Category.name.in_(category_names)).distinct()

                        filters = []

                        if title:
                              filters.append(Product.title.like(f"%{title}%"))

                        if description:
                              filters.append(Product.description.like(f"%{description}%"))

                        if min_price is not None:
                              filters.append(Product.price >= min_price)

                        if max_price is not None:
                              filters.append(Product.price <= max_price)

                        if filters:
                              stmt = stmt.where(and_(*filters))

                        count_stmt = stmt.with_only_columns(func.count(Product.id)).order_by(None)
                        print("COUNT_STMT:",count_stmt)
                        # count_result= await session.execute(count_stmt)
                        # total = count_result.scalar_one()
                        total = await session.scalar(count_stmt)
                        stmt = stmt.limit(limit).offset((page-1)*limit)

                        result = await session.execute(stmt)
                        products = result.scalars().all()
                        return{
                              "total": total,
                              "page": page,
                              "limit": limit,
                              "items": products
                        }
 
                        

async def get_product_by_slug(
        session: AsyncSession,
        slug: str,
) -> ProductOut | None :
    stmt = select(Product).options(selectinload(Product.categories)).where(Product.slug == slug)
    result = await session.execute(stmt)
    return result.scalar()


# async def search_product(
#             session: AsyncSession,
#             category_names: list[str] | None=None,
#             title: str | None = None,
#             description: str | None=None,
#             min_price: float | None=None,
#             max_price: float | None=None,
#             limit: int=5,
#             page: int=1
#         ) -> dict:
#     stmt = select(Product).options(selectinload(Product.categories))

#     if category_names:
#         stmt = stmt.join(Product.categories).where(Category.name.in_(category_names)).distinct()

#     filters = []

#     if title:
#         filters.append(Product.title.like(f"%{title}%"))
    
#     if description:
#             filters.append(Product.description.like(f"%{description}%"))

#     if min_price is not None:
#           filters.append(Product.price >= min_price)

#     if max_price is not None:
#               filters.append(Product.price >= max_price)

#     if filters:
#           stmt = stmt.where(and_(*filters))

#     count_stmt = stmt.with_only_columns(func.count(Product.id)).order_by(None)
#     total = await session.scalar(count_stmt)
#     stmt = stmt.limit(limit).offset((page-1)*limit)
#     result = await session.execute(stmt)
#     products = result.scalars().all()
#     return {
#           "total": total,
#           "page": page,
#           "limit": limit,
#           "items": products
#     }



async def update_product_by_id(
            session: AsyncSession,
            product_id: int,
            data: ProductUpdate,
            image_url: UploadFile | None = None
        ) -> Product:
    stmt = select(Product).options(selectinload(Product.categories)).where(Product.id == product_id)
    result = await session.execute(stmt)
    product = result.scalar_one_or_none()

    if not product:
          return None
    if data.category_ids is not None:
        category_stmt = select(Category).where(Category.id.in_(data.category_ids))
        category_result = await session.execute(category_stmt)
        product.categories = category_result.scalars().all()
    for  key, value in data.model_dump(exclude={"category_ids"}, exclude_none=True).items():
          setattr(product, key, value)

    if image_url is not None:
        image_path = await save_upload_file(image_url, "images")
        product.image_url = image_path

    await session.commit()
    await session.refresh(product)
    return product




async def delete_product(session: AsyncSession, product_id: int) -> bool:
      stmt = select(Product).where(Product.id == product_id)
      result = await session.execute(stmt)
      product = result.scalar()
      if not product:
            return None
      await session.delete(product)
      await session.commit()
      return True


      
