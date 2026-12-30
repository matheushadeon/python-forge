from pydantic import BaseModel, SecretStr


class LoginIn(BaseModel):
    username: str
    password: SecretStr
