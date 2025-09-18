from sqlmodel.ext.asyncio.session import AsyncSession
from .schema import BookCreateModel, BookUpdateModel
from sqlmodel import select, desc
from src.db.models import Book
from datetime import datetime, timezone


class BookService:
    async def get_all_books(self, session: AsyncSession):
        # build a SELECT query to get all Book records, ordered by created_at (latest first) desc means descending(order from the newest book to the oldest)
        statement = select(Book).order_by(desc(Book.created_at))
        # execute the query asynchronously using the provided session
        result = await session.exec(statement)
        # return all results as a list of Book objects
        return result.all()

    async def get_user_books(self, user_uid: str, session: AsyncSession):
        statement = (
            select(Book)
            .where(Book.user_uid == user_uid)
            .order_by(desc(Book.created_at))
        )
        result = await session.exec(statement)
        return result.all()

    async def get_book(self, book_uid: str, session: AsyncSession):
        statement = select(Book).where(Book.uid == book_uid)
        result = await session.exec(statement)
        book = result.first()
        return book if book is not None else None

    async def create_book(
        self, book_data: BookCreateModel, user_uid: str, session: AsyncSession
    ):
        # Convert the Pydantic model (BookCreateModel) into a plain Python dict
        book_data_dict = book_data.model_dump()
        # Convert the Pydantic model (BookCreateModel) into a plain Python dict
        new_book = Book(**book_data_dict)
        new_book.published_date = datetime.strptime(
            book_data_dict["published_date"], "%Y-%m-%d"
        )
        new_book.user_uid = user_uid
        session.add(new_book)
        await session.commit()
        return new_book

    async def update_book(
        self, book_uid: str, update_data: BookUpdateModel, session: AsyncSession
    ):
        book_to_update = await self.get_book(book_uid, session)
        if book_to_update is not None:
            # Convert Pydantic update model into a dictionary
            update_data_dict = update_data.model_dump()
            for key, value in update_data_dict.items():
                setattr(book_to_update, key, value)
                book_to_update.updated_at = datetime.now(timezone.utc).replace(
                    tzinfo=None
                )
                await session.commit()
            return book_to_update
        else:
            return None

    async def delete_book(self, book_uid, session: AsyncSession):
        book_to_delete = await self.get_book(book_uid, session)
        if book_to_delete is not None:
            await session.delete(book_to_delete)
            await session.commit()
            return {}
        else:
            return None
