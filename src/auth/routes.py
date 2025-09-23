from fastapi import APIRouter, Depends, status, BackgroundTasks
from .schema import (
    UserCreateModel,
    UserModel,
    UserLoginModel,
    UserBooksModel,
    EmailModel,
    PasswordResetRequestModel,
    PasswordResetConfirmModel,
)
from .service import UserService
from src.db.main import get_session
from sqlmodel.ext.asyncio.session import AsyncSession
from fastapi.exceptions import HTTPException
from .utils import (
    create_access_token,
    decode_token,
    verify_password,
    generate_passwd_hash,
    create_url_safe_token,
    decode_url_safe_token,
)
from datetime import timedelta, datetime, timezone
from fastapi.responses import JSONResponse
from .dependencies import (
    RefreshTokenBearer,
    AccessTokenBearer,
    get_current_user,
    RoleChecker,
)
from src.db.redis import add_jti_to_blacklist
from src.errors import UserAlreadyExists, InvalidCredentials, InvalidToken, UserNotFound
from src.mail import mail, create_message
from src.config import Config
from src.db.main import get_session
from src.celery_tasks import send_email

auth_router = APIRouter()
user_service = UserService()
role_checker = RoleChecker(["admin", "user"])

REFRESH_TOKEN_EXPIRY = 2


@auth_router.post("/send_mail")
async def send_mail(emails: EmailModel):
    emails = emails.addresses
    html = f"""

    <div style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
        <div style="max-width: 600px; margin: auto; background-color: #ffffff; padding: 30px; border-radius: 8px;">
            <h1 style="color: #4CAF50;">Welcome to Bookly, Sam!</h1>
            <p>Hi sam,</p>
            <p>We're excited to have you on board. Get started now and explore all the features Bookly offers.</p>
            <a href='https://bookly.com/dashboard' style="display: inline-block; background-color: #4CAF50; color: white; padding: 12px 25px; border-radius: 5px; text-decoration: none; margin-top: 20px;">Go to Dashboard</a>
            <p style="color: #777777; font-size: 12px; margin-top: 20px;">If you did not sign up for this account, please ignore this email.</p>
        </div>
    </div>
    """
    subject = "Welcome to Bookly"
    send_email.delay(emails, subject, html)
    return {"message": "Email sent successfully"}


@auth_router.post("/signup", status_code=status.HTTP_201_CREATED)
async def create_user_account(
    user_data: UserCreateModel,
    bg_task: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    email = user_data.email
    user_exists = await user_service.user_exists(email, session)

    if user_exists:
        raise UserAlreadyExists()
    new_user = await user_service.create_user(user_data, session)

    token = create_url_safe_token({"email": email})

    verification_url = f"http://{Config.DOMAIN}/api/v1/auth/verify/{token}"

    html_message = f"""
<div style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
    <div style="max-width: 600px; margin: auto; background-color: #ffffff; padding: 30px; border-radius: 8px;">
        <h1 style="color: #4CAF50;">Verify Your Email for Bookly</h1>
        <p>Hi {user_data.first_name},</p>
        <p>Thank you for signing up for Bookly! Please verify your email address to activate your account.</p>
        <a href='{verification_url}' style="display: inline-block; background-color: #4CAF50; color: white; padding: 12px 25px; border-radius: 5px; text-decoration: none; margin-top: 20px;">Verify Email</a>
        <p style="margin-top: 20px;">If you did not create this account, please ignore this email.</p>
        <p style="color: #777777; font-size: 12px; margin-top: 20px;">This verification link will expire in 24 hours.</p>
    </div>
</div>
"""

    emails = [email]
    subject = "Verify your Email"
    send_email.delay(emails, subject, html_message)

    return {
        "message": "Account Created! Check email to verify your account",
        "user": new_user,
    }


@auth_router.get("/verify/{token}")
async def verify_user_account(token: str, session: AsyncSession = Depends(get_session)):
    token_data = decode_url_safe_token(token)
    user_email = token_data.get("email")
    if user_email:
        user = await user_service.get_user_by_email(user_email, session)
        if not user:
            raise UserNotFound()
        await user_service.update_user(user, {"is_verified": True}, session)
        return JSONResponse(
            content={
                "message": "Account verified successfully",
            },
            status_code=status.HTTP_200_OK,
        )
    return JSONResponse(
        content={"message": "Error occurred during verification"},
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


@auth_router.post("/login")
async def login_users(
    login_data: UserLoginModel, session: AsyncSession = Depends(get_session)
):
    email = login_data.email
    password = login_data.password

    user = await user_service.get_user_by_email(email, session)

    if user is not None:
        password_valid = verify_password(password, user.password_hash)
        if password_valid:
            access_token = create_access_token(
                user_data={
                    "email": user.email,
                    "user_uid": str(user.uid),
                    "role": user.role,
                }
            )
            refresh_token = create_access_token(
                user_data={"email": user.email, "user_uid": str(user.uid)},
                refresh=True,
                expiry=timedelta(days=REFRESH_TOKEN_EXPIRY),
            )

            return JSONResponse(
                content={
                    "massage": "Login Successful",
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "user": {"email": user.email, "uid": str(user.uid)},
                }
            )
    raise InvalidCredentials()


@auth_router.get("/refresh_token")
async def get_new_access_token(token_details: dict = Depends(RefreshTokenBearer())):
    expiry_timestamp = token_details["exp"]
    expiry_dt = datetime.fromtimestamp(expiry_timestamp, tz=timezone.utc)

    if expiry_dt > datetime.now(timezone.utc):
        new_access_token = create_access_token(user_data=token_details["user"])

        return JSONResponse(content={"access_token": new_access_token})
    raise InvalidToken()


@auth_router.get("/me", response_model=UserBooksModel)
async def get_current_user(
    user=Depends(get_current_user), _: bool = Depends(role_checker)
):
    return user


@auth_router.get("/logout")
async def revoke_token(token_details: dict = Depends(AccessTokenBearer())):
    jti = token_details["jti"]
    await add_jti_to_blacklist(jti)
    return JSONResponse(
        content={"message": "Logged out successfully"}, status_code=status.HTTP_200_OK
    )


@auth_router.post("/password_reset_request")
async def password_reset_request(
    email_data: PasswordResetRequestModel, session: AsyncSession = Depends(get_session)
):
    email = email_data.email
    user = await user_service.get_user_by_email(email, session)
    if not user:
        raise UserNotFound()
    token = create_url_safe_token({"email": email})

    reset_url = f"http://{Config.DOMAIN}/api/v1/auth/password-reset-confirm/{token}"

    html_message = f"""
    <div style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
    <div style="max-width: 600px; margin: auto; background-color: #ffffff; padding: 30px; border-radius: 8px;">
        <h1 style="color: #4CAF50;">Reset Your Password</h1>
        <p>Hi {user.first_name},</p>
        <p>We received a request to reset your Bookly account password. Click the button below to set a new password:</p>
        <a href='{reset_url}' 
        style="display: inline-block; background-color: #4CAF50; color: white; 
                padding: 12px 25px; border-radius: 5px; text-decoration: none; margin-top: 20px;">
        Reset Password
        </a>
        <p style="margin-top: 20px;">If you did not request a password reset, you can safely ignore this email.</p>
        <p style="color: #777777; font-size: 12px; margin-top: 20px;">
        This reset link will expire in 1 hour for security reasons.
        </p>
    </div>
    </div>
    """

    message = create_message(
        recipients=[email],
        subject="Reset your password",
        body=html_message,
    )
    await mail.send_message(message)
    return JSONResponse(
        content={
            "message": "Please check your email for instructions to reset your password",
        },
        status_code=status.HTTP_200_OK,
    )


@auth_router.post("/password-reset-confirm/{token}")
async def reset_account_password(
    token: str,
    passwords: PasswordResetConfirmModel,
    session: AsyncSession = Depends(get_session),
):
    new_password = passwords.new_password
    confirm_password = passwords.confirm_new_password
    if new_password != confirm_password:
        raise HTTPException(
            detail="Passwords do not match", status_code=status.HTTP_400_BAD_REQUEST
        )

    token_data = decode_url_safe_token(token)
    user_email = token_data.get("email")
    if user_email:
        user = await user_service.get_user_by_email(user_email, session)
        if not user:
            raise UserNotFound()
        password_hash = generate_passwd_hash(new_password)
        await user_service.update_user(user, {"password_hash": password_hash}, session)
        return JSONResponse(
            content={
                "message": "Password reset successfully",
            },
            status_code=status.HTTP_200_OK,
        )
    return JSONResponse(
        content={"message": "Error occurred during password reset"},
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
