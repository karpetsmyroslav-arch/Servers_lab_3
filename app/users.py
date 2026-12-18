from flask import Blueprint, abort, jsonify, url_for
from sqlalchemy import delete, select

from app.models import Account, User, db
from app.schemas import NameSchema, UserSchema
from app.validation import load_body

bp = Blueprint("users", __name__)


def abort_not_found(user_id):
    abort(404, description=f"User with id {user_id} not found")


@bp.get("/users")
def list_users():
    users = db.session.scalars(select(User).order_by(User.id))
    return jsonify(UserSchema(many=True).dump(users))


@bp.get("/user/<id:user_id>")
def get_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        abort_not_found(user_id)
    return jsonify(UserSchema().dump(user))


@bp.post("/user")
def create_user():
    new_user = load_body(NameSchema())
    # Рахунок створюється разом з користувачем в одній транзакції
    user = User(name=new_user.name, account=Account())
    db.session.add(user)
    db.session.commit()
    location = url_for("users.get_user", user_id=user.id)
    return jsonify(UserSchema().dump(user)), 201, {"Location": location}


@bp.delete("/user/<id:user_id>")
def delete_user(user_id):
    # Рахунок і записи користувача видаляє БД (ON DELETE CASCADE)
    result = db.session.execute(delete(User).where(User.id == user_id))
    db.session.commit()
    if result.rowcount == 0:
        abort_not_found(user_id)
    return "", 204
