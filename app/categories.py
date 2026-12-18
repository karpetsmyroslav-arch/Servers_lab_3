from flask import Blueprint, abort, jsonify
from sqlalchemy import delete, select

from app.models import Category, db
from app.schemas import CategorySchema, NameSchema
from app.validation import load_body

bp = Blueprint("categories", __name__)


@bp.get("/category")
def list_categories():
    categories = db.session.scalars(select(Category).order_by(Category.id))
    return jsonify(CategorySchema(many=True).dump(categories))


@bp.post("/category")
def create_category():
    category = Category(name=load_body(NameSchema()).name)
    db.session.add(category)
    db.session.commit()
    return jsonify(CategorySchema().dump(category)), 201


@bp.delete("/category/<id:category_id>")
def delete_category(category_id):
    # Записи категорії видаляє БД (ON DELETE CASCADE)
    result = db.session.execute(delete(Category).where(Category.id == category_id))
    db.session.commit()
    if result.rowcount == 0:
        abort(404, description=f"Category with id {category_id} not found")
    return "", 204
