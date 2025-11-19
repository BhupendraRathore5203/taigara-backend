# api/schemas.py
from ninja import Schema
from typing import Optional
from pydantic import EmailStr, validator

class LoginSchema(Schema):
    email: EmailStr
    password: str

class RegisterSchema(Schema):
    first_name: str
    last_name: str
    email: EmailStr
    password: str
    confirm_password: str
    phone_number: Optional[str] = None

    @validator('confirm_password')
    def passwords_match(cls, v, values, **kwargs):
        if 'password' in values and v != values['password']:
            raise ValueError('Passwords do not match')
        return v

    @validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

class UserResponseSchema(Schema):
    id: int
    first_name: str
    last_name: str
    email: str
    user_type: str
    is_verified: bool
    phone_number: Optional[str] = None

class AuthResponseSchema(Schema):
    access: str
    refresh: str
    user: UserResponseSchema

class MessageSchema(Schema):
    message: str
    success: bool

class ErrorSchema(Schema):
    error: str
    detail: Optional[str] = None