from celery import Celery
from src.mail import mail, create_message
from asgiref.sync import async_to_sync
from src.config import (
    broker_url,
    result_backend,
    broker_use_ssl,
    broker_connection_retry_on_startup,
)
import os
from dotenv import load_dotenv


load_dotenv()

REDIS_URL = os.getenv("REDIS_URL")

c_app = Celery(
    "worker",
    broker=broker_url,
    backend=result_backend,
)
# c_app.config_from_object("src.config")


c_app.conf.broker_use_ssl = broker_use_ssl
c_app.conf.redis_backend_use_ssl = broker_use_ssl

c_app.conf.broker_connection_retry_on_startup = broker_connection_retry_on_startup


@c_app.task()
def send_email(recipients: list[str], subject: str, body: str):
    message = create_message(
        recipients=recipients,
        subject=subject,
        body=body,
    )
    async_to_sync(mail.send_message)(message)
    print("Email Sent")
