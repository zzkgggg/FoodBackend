from sqlalchemy.orm import DeclarativeBase, declared_attr


class Base(DeclarativeBase):
    # SQLAlchemy 2.0 推荐：集中声明基类，自动表名=类名小写
    @declared_attr.directive
    def __tablename__(cls) -> str:  # noqa: N805
        return cls.__name__.lower()
