from marshmallow import fields

from src.app import ma


class RoleSchema(ma.Schema):
    id = fields.Integer()
    name = fields.String(required=True)

    class Meta:
        fields = ("id", "name")
