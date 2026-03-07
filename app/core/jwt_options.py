from pydantic import BaseModel


class JwtOptions(BaseModel):
    issuer: str
    audience: str
    signing_key: str
    algorithm: str = "HS256"
    access_token_ttl_minutes: int = 30
