from pydantic_settings import BaseSettings, SettingsConfigDict


# Settings class will read environment variables from .env file
class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str
    REDIS_URL: str = "redis://localhost:6379/0"
    MAIL_USERNAME = ("username",)
    MAIL_PASSWORD = ("........",)
    MAIL_FROM = ("ava@gmail.com",)
    MAIL_PORT = (587,)
    MAIL_SERVER = ("mail server",)
    MAIL_FROM_NAME = ("Marvel",)
    MAIL_STARTTLS = (True,)
    MAIL_SSL_TLS = (False,)
    USE_CREDENTIALS = (True,)
    VALIDATE_CERTS = (True,)

    # tell Pydantic to load from .env and ignore extra vars

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


# Create a Config instance you can use anywhere in your app
Config = Settings()
