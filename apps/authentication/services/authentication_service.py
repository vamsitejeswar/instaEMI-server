import random,requests,redis
from django.db.models import Q
from django.db import transaction
from django.core.cache import cache

import logging,os,jwt,uuid,math
from django.template.loader import render_to_string
from django.conf import settings
from django.core.mail import send_mail
from apps.authentication.models.user_model import OTP,Customuser,ForgotPasswordRequestModel
from apps.authentication.serializers.authentication_serializer import (
   UserSerializer
)
from django.utils.dateparse import parse_date
from django.utils import timezone as django_tz 
from datetime import datetime, timedelta, timezone as dt_tz

from apps.customer.models.customer_models import Customer
from apps.authentication.serializers.authentication_serializer import CustomTokenObtainPairSerializer
from apps.customer.utils import UserUtilityService, ExistingCustomerCheckService
from rest_framework import status

logger = logging.getLogger(__name__)

class OTPService:
    OTP_EXPIRY_MINUTES = 5
    RATE_LIMIT_SECONDS = 60
    MAX_ATTEMPTS = 3
    BLOCK_DURATION = 300  # 5 minutes

    @staticmethod
    def _check_redis_connectivity():
        """Test Redis connectivity for cache operations."""
        try:
            REDIS_HOST = os.getenv("REDIS_HOST", "redis")
            REDIS_PORT = os.getenv("REDIS_PORT", "6379")
            REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")
            r = redis.Redis(
                host=REDIS_HOST,
                port=int(REDIS_PORT),
                password=REDIS_PASSWORD if REDIS_PASSWORD else None,
                ssl=True if os.getenv("REDIS_URL", "").startswith("rediss://") else False,
                ssl_cert_reqs=None
            )
            r.ping()
            logger.debug("Redis connection successful")
            return True
        except Exception as e:
            logger.error(f"Redis connection failed: {str(e)}")
            return False

    @staticmethod
    def send_otp(phone_number, client_key):
        """
        Send OTP to the provided phone number and store it
        """
        try:
            # Check if phone is blocked
            redis_available = OTPService._check_redis_connectivity()
            if redis_available:
                try:
                    if OTPService._is_phone_blocked(phone_number):
                        logger.warning(f"Phone {phone_number} is blocked")
                        return False, {"message": "Phone number is temporarily blocked. Please try again later."}
                except Exception as cache_error:
                    logger.debug(f"Cache unavailable for block check on {phone_number}: {str(cache_error)}. Assuming not blocked.")
            else:
                logger.debug(f"Redis unavailable, skipping block check for {phone_number}")

            # Check rate limiting
            if redis_available:
                try:
                    if not OTPService._check_rate_limit(phone_number):
                        logger.warning(f"Rate limit exceeded for {phone_number}")
                        return False, {"message": "Please wait 60 seconds before requesting a new OTP."}
                except Exception as cache_error:
                    logger.debug(f"Cache unavailable for rate limit check on {phone_number}: {str(cache_error)}. Skipping rate limiting.")
            else:
                logger.debug(f"Redis unavailable, skipping rate limit check for {phone_number}")

            # Generate OTP
            otp_code = OTPService.generate_otp()

            with transaction.atomic():
                # Invalidate previous OTPs
                OTP.objects.filter(phone=phone_number, is_verified=False).update(is_verified=True)

                # Create new OTP
                otp_instance = OTP.objects.create(phone=phone_number, otp_code=otp_code, client_key=client_key)

            # Send SMS
            print(phone_number, 'phone number to send custom otp')
            print(otp_code, 'otp code is ')
            sms_success = OTPService._send_sms(phone_number, otp_code)
            print(sms_success, 'sms status ')

            if sms_success:
                # Attempt to cache OTP for quick verification
                if redis_available:
                    try:
                        cache.set(
                            f'otp_{phone_number}_{otp_code}',
                            {
                                'otp_id': str(otp_instance.id),
                                'created_at': otp_instance.created_at.isoformat(),
                                'attempts': 0,
                                'client_key': client_key
                            },
                            timeout=OTPService.OTP_EXPIRY_MINUTES * 60
                        )
                        # Set rate limit cache
                        OTPService._set_rate_limit(phone_number)
                        logger.info(f"OTP cached successfully for {phone_number}, client_key: {client_key}")
                    except Exception as cache_error:
                        logger.debug(f"Failed to cache OTP for {phone_number}: {str(cache_error)}. Proceeding with database storage.")
                else:
                    logger.debug(f"Redis unavailable, skipping OTP caching for {phone_number}")

                logger.info(f"OTP generated and sent for {phone_number}, client_key: {client_key}")
                return True, {"client_key": client_key, "message": "OTP sent successfully", "otp_type": "sms"}
            else:
                logger.error(f"Failed to send SMS to {phone_number}")
                return False, {"message": "Failed to send SMS. Please try again later."}

        except Exception as e:
            logger.error(f"Error sending OTP to {phone_number}: {str(e)}")
            return False, {"message": f"Failed to send OTP. Please try again later: {str(e)}"}

    @staticmethod
    def verify_otp(data):
        """
        Verify custom OTP, handle existing/new user, and link to model for application purpose.
        """
        logger.info(f"Verifying OTP with data: {dict(data, otp_code='[REDACTED]')}")
        
        # Extract fields
        phone_number = data.get('phone_number')
        otp_code = data.get('otp_code')
        client_key = data.get('client_key')
        pan = data.get('pan')
        email = data.get('email')
        purpose = data.get('purpose', 'application')

        # Validate required fields
        required_fields = {
            "phone_number": phone_number,
            "otp_code": otp_code,
            "client_key": client_key,
            "pan": pan,
            "email": email
        }
        missing_fields = [name for name, value in required_fields.items() if not value]
        if missing_fields:
            logger.error(f"Missing required fields for client_key {client_key}: {missing_fields}")
            return {
                "status": "error",
                "message": f"Missing required fields: {', '.join(missing_fields)}"
            }

        # Validate OTP format
        if not isinstance(otp_code, str) or not otp_code.isdigit() or len(otp_code) != 6:
            logger.error(f"Invalid OTP format for client_key {client_key}: {otp_code}")
            return {"status": "error", "message": "Invalid OTP format. Must be a 6-digit number."}

        try:
            # Check if phone is blocked
            redis_available = OTPService._check_redis_connectivity()
            if redis_available:
                if OTPService._is_phone_blocked(phone_number):
                    logger.warning(f"Phone {phone_number} is blocked")
                    return {"status": "error", "message": "Phone number is temporarily blocked."}

            # Fetch OTP instance (cache first, then DB)
            cache_key = f'otp_{phone_number}_{otp_code}'
            cached_otp = None
            if redis_available:
                cached_otp = cache.get(cache_key)
            otp_instance = None

            if cached_otp:
                otp_instance = OTP.objects.filter(
                    id=cached_otp['otp_id'],
                    phone=phone_number,
                    otp_code=otp_code,
                    is_verified=False
                ).first()

            if not otp_instance:
                otp_instance = OTP.objects.filter(
                    phone=phone_number,
                    otp_code=otp_code,
                    is_verified=False
                ).order_by('-created_at').first()

            if not otp_instance or otp_instance.is_expired():
                if redis_available:
                    OTPService._handle_failed_verification(phone_number, otp_code)
                logger.error(f"Invalid or expired OTP for phone_number {phone_number}")
                return {"status": "error", "message": "Invalid or expired OTP"}

            # OTP is valid, mark as verified
            with transaction.atomic():
                otp_instance.is_verified = True
                otp_instance.save()
                if redis_available:
                    cache.delete(cache_key)
                    OTPService._clear_rate_limit(phone_number)

            # Check for existing customer
            check_result = ExistingCustomerCheckService.is_existing_customer(
                phone_number=phone_number,
                pan=pan
            )
            if check_result['code'] != 200:
                logger.error(f"Customer check failed for client_key {client_key}: {check_result['message']}")
                return {"status": "error", "message": check_result['message']}

            # Existing or new user
            if check_result['exists']:
                user = check_result['customer'].custom_user_id
                logger.info(f"Existing user found for client_key {client_key}: {user.Customuser_id}")
            else:
                # Prepare registration data
                register_data = UserUtilityService._prepare_register_data(data, purpose, client_key)
                if "error" in register_data:
                    logger.error(f"Error preparing register data for client_key {client_key}: {register_data['error']}")
                    return {"status": "error", "message": register_data["error"]}

                # Create new user
                user_creation_result = UserUtilityService._create_new_user(register_data)

                if isinstance(user_creation_result, dict) and "error" in user_creation_result:
                    logger.error(f"User creation failed for client_key {client_key}: {user_creation_result['error']}")
                    return {"status": "error", "message": user_creation_result["error"]}

                user = user_creation_result
                logger.info(f"New user created successfully: {user.Customuser_id}")

            # Link user to model
            link_result = UserUtilityService._link_user_to_model(client_key, user, "application")
            if not link_result.get("success"):
                logger.error(f"Failed to link user to model for client_key {client_key}: {link_result.get('error')}")
                return {"status": "error", "message": link_result.get("error", "Failed to link user to model")}

            # Successful response
            response_data = {
                "status": "success",
                "message": "OTP verified and customer linked successfully",
                "user": UserSerializer(user).data
            }
            logger.debug(f"Response for client_key {client_key}: {response_data}")
            return response_data

        except Exception as e:
            logger.error(f"Unexpected error in verify_otp for phone_number {phone_number}: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "message": f"Internal server error: {str(e)}",
                "user": UserSerializer(user).data if 'user' in locals() else None
            }

    
    
    @staticmethod
    def verify_login_otp(client_key, otp_code):
        """
        Verify login OTP using client_key and otp_code against cache or OTP model.
        Returns user data with tokens on success or error message on failure.
        """
        try:
            # Check OTP in database using client_key and otp_code
            otp_instance = OTP.objects.filter(
                client_key=client_key,
                otp_code=otp_code,
                is_verified=False
            ).order_by('-created_at').first()

            if otp_instance and not otp_instance.is_expired():
                # OTP is valid and not expired
                phone_number = otp_instance.phone
                with transaction.atomic():
                    otp_instance.is_verified = True
                    otp_instance.save()

                # Clear cache and rate limit
                redis_available = OTPService._check_redis_connectivity()
                if redis_available:
                    try:
                        cache.delete(f'otp_{phone_number}_{otp_code}')
                        OTPService._clear_rate_limit(phone_number)
                    except Exception as cache_error:
                        logger.debug(f"Failed to clear cache for {phone_number}: {str(cache_error)}")

                if len(phone_number) == 13:
                    phone_number = phone_number[3:]

                # Find user by phone_number
                existing_user = Customuser.objects.filter(phone_number=phone_number).first()

                if existing_user:
                    role_name = existing_user.role.role
                    if role_name != 'customer':
                        logger.info(f"Existing user has different role: {role_name} for phone_number: {phone_number}")
                        return False, {"message": f"Existing user already has a different role: {role_name}"}
                    else:
                        try:
                            customer = Customer.objects.get(custom_user_id=existing_user.Customuser_id)
                            logger.info(f"User found for phone_number: {phone_number}, Customuser_id: {existing_user.Customuser_id}")
                            # Generate tokens
                            refresh = CustomTokenObtainPairSerializer.get_token(existing_user)
                            user_data = UserSerializer(existing_user).data
                            user_data['refresh'] = str(refresh)
                            user_data['access'] = str(refresh.access_token)
                            if existing_user.role:
                                user_data['role_id'] = existing_user.role.role_id
                                user_data['role'] = existing_user.role.role
                            else:
                                user_data['role_id'] = None
                                user_data['role'] = None
                            return True, {
                                "user": user_data,
                                "message": "Verification success, please login"
                            }
                        except Customer.DoesNotExist:
                            logger.warning(f"User exists with role customer but no Customer model object found for user {existing_user.Customuser_id}")
                            return False, {"message": "User exists but no customer profile found. Please contact support."}
                else:
                    logger.error(f"No user found for phone_number: {phone_number}")
                    return False, {"message": "No user found for this phone number"}
            else:
                # Handle failed verification
                if otp_instance:
                    phone_number = otp_instance.phone
                else:
                    phone_number = "unknown"  # Fallback if no OTP instance found
                redis_available = OTPService._check_redis_connectivity()
                if redis_available:
                    OTPService._handle_failed_verification(phone_number, otp_code)
                return False, {"message": "Verification failed, please use resend OTP"}

        except Exception as e:
            logger.error(f"Error in verify_login_otp: {str(e)}")
            return False, {"message": f"Verification failed: {str(e)}"}

    @staticmethod
    def _send_sms(phone_number, otp_code):
        """
        Send SMS with OTP
        """
        try:
            url = "https://www.smsstriker.com/API/sms.php"
            params = {
                "username": "Wealthhunt",
                "password": "787209",
                "from": "WHISPL",
                "to": phone_number,
                "msg": f"{otp_code} is your Verification code. Please do not share with anyone.@www.instaemi.com",
                "type": 1,
                "template_id": "1107174643930687496"
            }
            print(f"Sending SMS to {phone_number}")
            response = requests.get(url, params=params, timeout=10)
            print(f"SMS API Response Status: {response.status_code}, Content: {response.text}")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error in SMS send: {str(e)}")
            return False

    @staticmethod
    def generate_otp():
        return str(random.randint(100000, 999999))

    @staticmethod
    def _check_rate_limit(phone_number):
        """Check if phone number is rate limited"""
        try:
            cache_key = f'otp_rate_limit_{phone_number}'
            return not cache.get(cache_key)
        except Exception as cache_error:
            logger.debug(f"Cache unavailable for rate limit check on {phone_number}: {str(cache_error)}. Skipping rate limiting.")
            return True

    @staticmethod
    def _set_rate_limit(phone_number):
        """Set rate limit for phone number"""
        try:
            cache_key = f'otp_rate_limit_{phone_number}'
            cache.set(cache_key, True, timeout=OTPService.RATE_LIMIT_SECONDS)
        except Exception as cache_error:
            logger.debug(f"Failed to set rate limit for {phone_number}: {str(cache_error)}")

    @staticmethod
    def _clear_rate_limit(phone_number):
        """Clear rate limit for phone number"""
        try:
            cache_key = f'otp_rate_limit_{phone_number}'
            cache.delete(cache_key)
        except Exception as cache_error:
            logger.debug(f"Failed to clear cache for {phone_number}: {str(cache_error)}")

    @staticmethod
    def _is_phone_blocked(phone_number):
        """Check if phone number is blocked"""
        try:
            block_key = f'otp_block_{phone_number}'
            return cache.get(block_key)
        except Exception as cache_error:
            logger.debug(f"Cache unavailable for block check on {phone_number}: {str(cache_error)}. Assuming not blocked.")
            return False

    @staticmethod
    def _block_phone(phone_number):
        """Block phone number temporarily"""
        try:
            block_key = f'otp_block_{phone_number}'
            cache.set(block_key, True, timeout=OTPService.BLOCK_DURATION)
            logger.warning(f"Phone {phone_number} blocked for {OTPService.BLOCK_DURATION} seconds")
        except Exception as cache_error:
            logger.debug(f"Failed to block phone {phone_number}: {str(cache_error)}")

    @staticmethod
    def _handle_failed_verification(phone_number, otp_code):
        """Handle failed OTP verification attempts"""
        try:
            attempt_key = f'otp_attempts_{phone_number}'
            attempts = cache.get(attempt_key, 0) + 1

            if attempts >= OTPService.MAX_ATTEMPTS:
                OTPService._block_phone(phone_number)
                cache.delete(attempt_key)
            else:
                cache.set(attempt_key, attempts, timeout=300)
            logger.warning(f"Failed OTP verification for {phone_number}, attempt {attempts}")
        except Exception as cache_error:
            logger.debug(f"Cache unavailable for failed verification handling on {phone_number}: {str(cache_error)}")


class ForgotPasswordService:
    """
    Service class to handle forgot password request logic.
    Modified: No longer stores token_expiry in model. Derives expiry from JWT 'exp' claim for checks/listing/email.
    """
    @staticmethod
    @transaction.atomic
    def create_forgot_password_request(email):
        """
        Creates a new forgot-password request or returns proper success/failure messages.
        """

        logger.info(f"Creating forgot password request for email: {email}")

        try:
            # --------------------------------------------
            # 1. Email missing
            # --------------------------------------------
            if not email:
                return {
                    "data": {
                        "status": "failure",
                        "message": "Email is required."
                    },
                    "status": status.HTTP_400_BAD_REQUEST
                }

            # --------------------------------------------
            # 2. Email does NOT exist  -> FAILURE
            # --------------------------------------------
            try:
                user = Customuser.objects.get(email=email)
                logger.info(f"User found: {user.email} (ID: {user.Customuser_id})")

            except Customuser.DoesNotExist:
                logger.info(f"No user found for email: {email}")
                return {
                    "data": {
                        "status": "failure",
                        "message": "We are unable to find a user with this email."
                    },
                    "status": status.HTTP_404_NOT_FOUND
                }

            # --------------------------------------------
            # 3. Check if existing request token is valid
            # --------------------------------------------
            existing_request = ForgotPasswordRequestModel.objects.filter(
                custom_user=user,
                verification_status=False,
                password_reset_status=False
            ).first()

            if existing_request:
                try:
                    decoded = jwt.decode(existing_request.token, settings.SECRET_KEY, algorithms=['HS256'])
                    token_exp = datetime.fromtimestamp(decoded['exp'], tz=dt_tz.utc)

                    if token_exp > django_tz.now():
                        return {
                            "data": {
                                "status": "success",
                                "message": "A password reset email has already been sent. Please check your inbox."
                            },
                            "status": status.HTTP_200_OK
                        }

                except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
                    logger.info("Existing reset token expired or invalid.")

            # --------------------------------------------
            # 4. Create NEW request & token
            # --------------------------------------------
            payload = {
                'email': email,
                'type': 'password_reset',
                'exp': int((django_tz.now() + timedelta(minutes=5)).timestamp())
            }

            token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')

            request_instance = ForgotPasswordRequestModel.objects.create(
                request_id=str(uuid.uuid4()),
                custom_user=user,
                email=email,
                token=token
            )

            # --------------------------------------------
            # 5. Send Email
            # --------------------------------------------
            try:
                ForgotPasswordService.send_forgot_password_email(user, request_instance)
                request_instance.email_sent_status = True
                request_instance.save()

            except Exception as email_error:
                request_instance.failure_message = f"Email sending failed: {email_error}"
                request_instance.save()

                return {
                    "data": {
                        "status": "failure",
                        "message": "Failed to send password reset email. Please try again later."
                    },
                    "status": status.HTTP_500_INTERNAL_SERVER_ERROR
                }

            # --------------------------------------------
            # 6. SUCCESS NEW REQUEST
            # --------------------------------------------
            return {
                "data": {
                    "status": "success",
                    "message": "Password reset instructions have been sent to your email.",
                    "request_id": request_instance.request_id
                },
                "status": status.HTTP_200_OK
            }

        except Exception as e:
            logger.exception("Unexpected error in forgot password")
            return {
                "data": {
                    "status": "failure",
                    "message": f"Unexpected error: {str(e)}"
                },
                "status": status.HTTP_500_INTERNAL_SERVER_ERROR
            }
        

    @staticmethod
    def send_forgot_password_email(user, request_instance):
        """
        Sends a reset password email using an HTML template.
        Computes expiry time from JWT and sends both HTML + text emails.
        Raises exception back to caller if sending fails.
        """
        logger.info(f"Sending forgot-password email to {user.email} (Request ID: {request_instance.request_id})")

        try:
            # --------------------------------------------
            # Decode JWT for expiry time
            # --------------------------------------------
            decoded = jwt.decode(request_instance.token, settings.SECRET_KEY, algorithms=['HS256'])
            expiry_timestamp = decoded.get("exp")

            if not expiry_timestamp:
                raise ValueError("Reset token contains no expiry")

            token_exp = datetime.fromtimestamp(expiry_timestamp, tz=dt_tz.utc)
            time_remaining_seconds = (token_exp - django_tz.now()).total_seconds()

            minutes_remaining = max(1, math.ceil(time_remaining_seconds / 60))

            # Proper pluralization
            expiry_label = "minute" if minutes_remaining == 1 else "minutes"

            # --------------------------------------------
            # Load frontend base URL
            # --------------------------------------------
            front_end_base_url = os.getenv("FRONT_END_BASE_URL")
            if not front_end_base_url:
                logger.error("FRONT_END_BASE_URL missing in environment")
                raise ValueError("FRONT_END_BASE_URL is not configured in environment variables")

            # Build reset URL
            reset_url = f"{front_end_base_url.rstrip('/')}/reset-password/?token={request_instance.token}"

            # --------------------------------------------
            # User name fallback
            # --------------------------------------------
            user_name = (f"{user.first_name} {user.last_name}".strip()) or "User"

            # --------------------------------------------
            # Prepare template context
            # --------------------------------------------
            context = {
                "user_name": user_name,
                "reset_url": reset_url,
                "expiry_time": f"{minutes_remaining} {expiry_label}"
            }

            # Render HTML Template
            try:
                html_message = render_to_string("forget_password_email.html", context)
            except Exception:
                logger.exception("Required email template 'forget_password_email.html' is missing")
                raise

            # Plain text email (fallback)
            text_message = (
                f"Hello {user_name},\n\n"
                f"Click the link below to reset your password:\n{reset_url}\n\n"
                f"This link will expire in {minutes_remaining} {expiry_label}.\n\n"
                "If you did not request a password reset, please ignore this email."
            )

            # --------------------------------------------
            # Send Email
            # --------------------------------------------
            send_mail(
                subject="Password Reset Request - InstaEMI",
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )

            logger.info(f"Password reset email successfully sent to {user.email}")

        except Exception as email_error:
            logger.exception("Failed to send password reset email")
            raise

    @staticmethod
    def get_all_requests(search=None, ordering=None, email_sent_status=None):
        """
        Retrieves all forgot password requests with optional search, ordering, and status filtering.
        Expiry is computed dynamically in serializer via get_token_expiry().
        Returns: queryset of ForgotPasswordRequestModel objects
        """
        try:
            queryset = ForgotPasswordRequestModel.objects.select_related('custom_user').all()
            if email_sent_status is not None:
                queryset = queryset.filter(email_sent_status=(email_sent_status.lower() == 'true'))
            if search:
                queryset = queryset.filter(
                    Q(email__icontains=search) |
                    Q(custom_user__email__icontains=search)
                )
            if ordering:
                # Handle ordering; if 'token_expiry', you'd need custom ordering via annotations, but for now assume DB fields
                # If needed: from django.db.models import Case, When, Value; but skip for non-DB fields
                queryset = queryset.order_by(ordering)
            return queryset
        except Exception as e:
            return ForgotPasswordRequestModel.objects.none()
        

    @staticmethod
    def verify_forget_password_token(token):
        """
        Verifies the reset token: checks existence, expiry via JWT, and marks as verified if valid.
        """
        try:
            if not token:
                return {
                    "data": {"status": "error", "message": "Token is required"},
                    "status": status.HTTP_400_BAD_REQUEST
                }
            
            # Fetch the request by token
            try:
                request_instance = ForgotPasswordRequestModel.objects.get(
                    token=token,
                    verification_status=False,
                    password_reset_status=False
                )
            except ForgotPasswordRequestModel.DoesNotExist:
                return {
                    "data": {"status": "error", "message": "Invalid token."},
                    "status": status.HTTP_400_BAD_REQUEST
                }
            
            # Decode and check expiry
            try:
                decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
                if decoded.get('type') != 'password_reset':
                    return {
                        "data": {"status": "error", "message": "Invalid token type."},
                        "status": status.HTTP_400_BAD_REQUEST
                    }
                token_exp = datetime.fromtimestamp(decoded['exp'], tz=dt_tz.utc)
                if token_exp <= django_tz.now():
                    # Optionally update status to indicate expiry, but for now just error
                    return {
                        "data": {"status": "error", "message": "Token has expired."},
                        "status": status.HTTP_400_BAD_REQUEST
                    }
            except jwt.ExpiredSignatureError:
                return {
                    "data": {"status": "error", "message": "Token has expired."},
                    "status": status.HTTP_400_BAD_REQUEST
                }
            except jwt.InvalidTokenError:
                return {
                    "data": {"status": "error", "message": "Invalid token."},
                    "status": status.HTTP_400_BAD_REQUEST
                }
            
            # Mark as verified
            request_instance.verification_status = True
            request_instance.save()
            
            return {
                "data": {
                    "status": "success",
                    "message": "Token is valid.",
                    "request_id": str(request_instance.request_id)
                },
                "status": status.HTTP_200_OK
            }
        except Exception as e:
            return {
                "data": {"status": "error", "message": str(e)},
                "status": status.HTTP_500_INTERNAL_SERVER_ERROR
            }
        
    
    
    @staticmethod
    def update_password(request_id, new_password):
        """
        Updates password ONLY if the stored token is still valid.
        Token is fetched from DB, not from frontend.
        """
        try:
            if not request_id or not new_password:
                return {
                    "data": {
                        "status": "failure",
                        "message": "Request ID and new password are required."
                    },
                    "status": status.HTTP_400_BAD_REQUEST
                }

            # --------------------------------------------
            # Find the password reset request
            # --------------------------------------------
            forgot_password_request = ForgotPasswordRequestModel.objects.filter(
                request_id=request_id
            ).order_by("-created_at").first()

            if not forgot_password_request:
                return {
                    "data": {
                        "status": "failure",
                        "message": "Invalid or expired request ID."
                    },
                    "status": status.HTTP_404_NOT_FOUND
                }

            # --------------------------------------------
            # Get user from the request
            # --------------------------------------------
            user = forgot_password_request.custom_user

            # Verify user still exists
            try:
                user = Customuser.objects.get(Customuser_id=user.Customuser_id)
            except Customuser.DoesNotExist:
                return {
                    "data": {
                        "status": "failure",
                        "message": "User associated with this request no longer exists."
                    },
                    "status": status.HTTP_404_NOT_FOUND
                }

            # --------------------------------------------
            # Check if request is verified and not already used
            # --------------------------------------------
            if not forgot_password_request.verification_status:
                return {
                    "data": {
                        "status": "failure",
                        "message": "Email verification pending. Please verify your email first."
                    },
                    "status": status.HTTP_400_BAD_REQUEST
                }

            if forgot_password_request.password_reset_status:
                return {
                    "data": {
                        "status": "failure",
                        "message": "Password has already been reset using this link."
                    },
                    "status": status.HTTP_400_BAD_REQUEST
                }

            # --------------------------------------------
            # CHECK TOKEN EXPIRY (TOKEN FROM DB)
            # --------------------------------------------
            token = forgot_password_request.token

            try:
                decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
                token_exp = datetime.fromtimestamp(decoded["exp"], tz=dt_tz.utc)

                if token_exp <= django_tz.now():
                    return {
                        "data": {
                            "status": "failure",
                            "message": "Password reset link has expired. Please request a new one."
                        },
                        "status": status.HTTP_400_BAD_REQUEST
                    }

            except jwt.ExpiredSignatureError:
                return {
                    "data": {
                        "status": "failure",
                        "message": "Password reset link has expired. Please request a new one."
                    },
                    "status": status.HTTP_400_BAD_REQUEST
                }
            except jwt.InvalidTokenError:
                return {
                    "data": {
                        "status": "failure",
                        "message": "Invalid reset token. Please request a new link."
                    },
                    "status": status.HTTP_400_BAD_REQUEST
                }

            # --------------------------------------------
            # Check new password != old password
            # --------------------------------------------
            if user.check_password(new_password):
                return {
                    "data": {
                        "status": "failure",
                        "message": "New password cannot be the same as old password."
                    },
                    "status": status.HTTP_400_BAD_REQUEST
                }

           
            # --------------------------------------------
            # Update password
            # --------------------------------------------
            user.set_password(new_password)
            user.save()

            # Mark request as completed
            forgot_password_request.password_reset_status = True
            forgot_password_request.save()

            # Optional: Invalidate other active reset requests for this user
            ForgotPasswordRequestModel.objects.filter(
                custom_user=user,
                password_reset_status=False
            ).update(password_reset_status=True)

            # Optional: Log the password change
            logger.info(f"Password updated successfully for user: {user.email}")

            return {
                "data": {
                    "status": "success",
                    "message": "Password updated successfully."
                },
                "status": status.HTTP_200_OK
            }

        except Exception as e:
            logger.exception("Error updating password")
            return {
                "data": {
                    "status": "failure", 
                    "message": "An error occurred while updating password. Please try again."
                },
                "status": status.HTTP_500_INTERNAL_SERVER_ERROR
            }
        


        