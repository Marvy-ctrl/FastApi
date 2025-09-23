from pydantic_settings import BaseSettings, SettingsConfigDict
import ssl
import os


# Settings class will read environment variables from .env file
class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str
    REDIS_URL: str
    MAIL_USERNAME: str
    MAIL_PASSWORD: str
    MAIL_FROM: str
    MAIL_PORT: int
    MAIL_SERVER: str
    MAIL_FROM_NAME: str
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    USE_CREDENTIALS: bool = True
    VALIDATE_CERTS: bool = True
    DOMAIN: str
    ENV: str = "development"

    # tell Pydantic to load from .env and ignore extra vars

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


# Create a Config instance you can use anywhere in your app
Config = Settings()

broker_url = Config.REDIS_URL
result_backend = Config.REDIS_URL
broker_connection_retry_on_startup = True


if Config.ENV == "production":
    broker_use_ssl = {"ssl_cert_reqs": ssl.CERT_REQUIRED}
else:
    broker_use_ssl = {"ssl_cert_reqs": ssl.CERT_NONE}
