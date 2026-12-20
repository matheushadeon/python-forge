from marshmallow import fields

from src.app import ma
from src.models import User
from src.views.role import RoleSchema


class UserSchema(ma.SQLAlchemySchema):
    class Meta:
        model = User
        include_fk = True


class UserIdParameter(ma.Schema):
    user_id = fields.Int(required=True, strict=True)


class CreateUserSchema(ma.Schema):
    username = fields.String(required=True)
    password = fields.String(required=True)
    role_id = fields.Integer(required=True, strict=True)

    class Meta:
        fields = ("username", "password", "role_id")
