import traceback
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.db import transaction
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from rest_framework_simplejwt.exceptions import InvalidToken
from django.utils import timezone
from apps.authentication.serializers.authentication_serializer import(
    RegisterWithoutEmailVerificationSerializer,
    UserSerializer,
    LoginSerializer,
    CustomTokenObtainPairSerializer,
    CustomerCreateByRoleSerializer,
    ForgotPasswordRequestSerializer,
    ForgotPasswordSerializer,
    ForgetPasswordTokenSerializer,
    UpdatePasswordSerializer

)
from apps.authentication.services.authentication_service import (
    OTPService,ForgotPasswordService
)
from apps.authentication.models.user_model import (
    Customuser,Role
)
from django.db.models import Q
from django.conf import settings
from apps.admins.permissions import IsAdminUser
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework import generics, status
from rest_framework.exceptions import ParseError
import logging,uuid,random,string
from django.contrib.sessions.models import Session
from rest_framework_simplejwt.tokens import OutstandingToken, BlacklistedToken, AccessToken
from apps.customer.models.customer_models import Customer
from apps.regional_sales_manager.models.regional_sales_manager_models import RegionalSalesManagerPersonalInfo
from apps.zonal_sales_manager.models.zonal_sales_manager_models import ZonalSalesManagerPersonalInfo
from apps.national_sales_manager.models.national_sales_manager_models import NationalSalesManagerPersonalInfo
from apps.bank_coordinator.models.bank_coordinator_models import BankCoordinatorPersonalInfo
from apps.credit_manager.models.credit_manager_models import CreditManagerPersonalInfo
from apps.executive.models.executive_models import ExecutivePersonalInfo
from apps.process_associate.models.process_associate_models import ProcessAssociatePersonalInfo
from apps.loan_advisor.models.loan_advisor_models import LoanAdvisorPersonalInfo
from apps.admins.models.admin_models import AdminPersonalInfo
from django.utils import timezone
from datetime import datetime
from datetime import datetime, timezone as dt_timezone
from rest_framework_simplejwt.authentication import JWTAuthentication
logger = logging.getLogger(__name__)


    

class CustomPagination(PageNumberPagination):
    page_size = 6  # default page size
    page_size_query_param = "limit"  # query param for custom page size
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response(
            {
                "total": self.page.paginator.count,
                "page": self.page.number,
                "limit": self.get_page_size(self.request),
                "totalPages": self.page.paginator.num_pages,
                "data": data,
            }
        )

def generate_random_password():
    """Generate a random password with 4 letters and 3 numbers."""
    letters = random.sample(string.ascii_lowercase, 4)
    numbers = random.sample(string.digits, 3)
    combined = letters + numbers
    random.shuffle(combined)
    password_gen = ''.join(combined)
    print(password_gen,'genrated random password ')
    return password_gen


class AuthViewSet(viewsets.ViewSet):
    @action(detail=False, methods=['POST'], permission_classes=[AllowAny])
    def register_without_email_verification(self, request):
        print("=== Starting register_without_email_verification ===")
        print(f"Request data: {request.data}")

        # Create a mutable copy of request.data if it's immutable
        request_data = request.data.copy()
        print(f"Mutable request data: {request_data}")

        # Set password to phone_number if not provided
        if not request_data.get('password') and request_data.get('phone_number'):
            print("Password not provided, using 123456 as password")
            # password = generate_random_password()
            password = '123456'
            print(password,'random generated password')
            request_data['password'] = password

        serializer = RegisterWithoutEmailVerificationSerializer(data=request_data)
        print(f"Serializer initialized with data: {request_data}")

        try:
            if serializer.is_valid():
                print("Serializer validation passed")
                try:
                    with transaction.atomic():
                        print("Starting database transaction")
                        user = serializer.save()
                        print(f"User created: {user.email}, ID: {user.Customuser_id}")
                        serialized_user = UserSerializer(user).data
                        print(f"Serialized user data: {serialized_user}")
                        return Response(
                            {
                                'status': 'success',
                                'message': 'User registered successfully',
                                'user_data': serialized_user,
                            },
                            status=status.HTTP_201_CREATED,
                        )
                except Exception as e:
                    print(f"Transaction failed with error: {str(e)}")
                    return Response(
                        {'status': 'error', 'message': f'Registration failed in transaction: {str(e)}'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
            else:
                print(f"Serializer validation failed with errors: {serializer.errors}")
                return Response(
                    {
                        'status': 'error',
                        'message': 'Validation failed',
                        'errors': serializer.errors,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except Exception as e:
            print(f"Unexpected error in serializer validation: {str(e)}")
            return Response(
                {'status': 'error', 'message': f'Unexpected error: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        
    @action(detail=False, methods=['POST'], permission_classes=[AllowAny])
    def create_customer_without_verification(self, request):
        serializer = CustomerCreateByRoleSerializer(data=request.data)
        if serializer.is_valid():
            customer = serializer.save()
            return Response({
                "status": "success",
                "message": "Customer created successfully without verification.",
                "customer_id": customer.customer_id,
                "email": customer.email,
            }, status=status.HTTP_201_CREATED)
        else:
            return Response({
                "status": "error",
                "message": "Validation failed",
                "errors": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)


    @action(detail=False, methods=['POST'], permission_classes=[AllowAny]) 
    def login(self, request): 
        serializer = LoginSerializer(data=request.data) 
        if serializer.is_valid(): 
            email_or_phone = serializer.validated_data.get('email_or_phone') 
            password = serializer.validated_data.get('password') 
            # Normalize email 
            if '@' in email_or_phone: email_or_phone = email_or_phone.lower() 
            # Find user by email OR phone 
            user = Customuser.objects.filter( Q(email=email_or_phone) | Q(phone_number=email_or_phone) ).first() 
            if not user: 
                return Response( {'non_field_errors': ['User not found.']}, status=status.HTTP_400_BAD_REQUEST ) 
            # Check password 
            if not user.check_password(password): 
                return Response( {'non_field_errors': ['Invalid credentials.']}, status=status.HTTP_400_BAD_REQUEST ) 
            # Check email verification 
            if not user.is_verified: 
                return Response( {'message': 'Email is not verified.'}, status=status.HTTP_400_BAD_REQUEST ) 
            try: 
                # Generate tokens 
                refresh = CustomTokenObtainPairSerializer.get_token(user) 
                # Serialize user 
                user_data = UserSerializer(user).data 
                user_data['refresh'] = str(refresh) 
                user_data['access'] = str(refresh.access_token) 
                # Ensure role_id and role are correct 
                if user.role: 
                    user_data['role_id'] = user.role.role_id 
                    user_data['role'] = user.role.role 
                else: 
                    user_data['role_id'] = None 
                    user_data['role'] = None 
                return Response(user_data, status=status.HTTP_200_OK) 
            except Exception as e: 
                logger.error(f"Login serialization error for {email_or_phone}: {str(e)}", exc_info=True) 
                return Response( {'error': 'Something went wrong during login.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR ) 
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        

   
    

class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            print("\n" + "="*60)
            print("LOGOUT REQUEST RECEIVED")
            print(f"HEADERS: {dict(request.META)}")
            print(f"DATA: {request.data}")
            print("="*60)

            # === STEP 1: EXTRACT ACCESS TOKEN (HEADER FIRST, THEN BODY) ===
            access_token_str = None

            # 1. Try from Authorization header
            auth_header = request.META.get('HTTP_AUTHORIZATION', '')
            if auth_header.startswith('Bearer '):
                access_token_str = auth_header.split(' ')[1]
                print(f"ACCESS TOKEN FROM HEADER: {access_token_str[:50]}...")
            else:
                # 2. Fallback: from body
                access_token_str = request.data.get("access_token")
                if access_token_str:
                    print(f"ACCESS TOKEN FROM BODY: {access_token_str[:50]}...")
                else:
                    print("NO ACCESS TOKEN FOUND IN HEADER OR BODY")

            # === STEP 2: EXTRACT user_id & role_id FROM BODY ===
            personal_id = request.data.get("user_id")
            role_id = request.data.get("role_id")

            if not personal_id or not role_id:
                return Response(
                    {"error": "user_id and role_id are required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # === STEP 3: Get custom_user_id ===
            custom_user_id = self._get_custom_user_id(personal_id, role_id)
            if not custom_user_id:
                return Response(
                    {"error": f"No user found for role '{role_id}' with ID '{personal_id}'"},
                    status=status.HTTP_404_NOT_FOUND
                )

            print(f"FOUND custom_user_id: {custom_user_id}")

            # === STEP 4: BLACKLIST REFRESH TOKENS ===
            self._blacklist_user_tokens(custom_user_id)

            # === STEP 5: BLACKLIST ACCESS TOKEN (IF PROVIDED) ===
            if access_token_str:
                try:
                    self._blacklist_access_token(access_token_str)
                except Exception as e:
                    print(f"ACCESS TOKEN BLACKLIST FAILED: {e}")
                    # Don't fail logout if access token blacklist fails
                    # (refresh tokens are already blacklisted)
            else:
                print("SKIPPING ACCESS TOKEN BLACKLIST (not provided)")

            # === STEP 6: Cleanup sessions ===
            self._cleanup_user_session(custom_user_id)

            print(f"LOGOUT SUCCESSFUL FOR USER: {custom_user_id}")
            print("="*60 + "\n")

            return Response(
                {
                    "status": "success",
                    "message": f"Logout successful for {role_id}",
                    "timestamp": timezone.now().isoformat(),
                },
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            print(f"UNEXPECTED LOGOUT ERROR: {e}")
            return Response(
                {
                    "error": "server_error",
                    "message": "An error occurred during logout.",
                    "details": str(e),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        
    
    # === HELPER: Get custom_user_id ===
    def _get_custom_user_id(self, personal_id, role_id):
        role_model_map = {
            "admin": AdminPersonalInfo,
            "bank_coordinator": BankCoordinatorPersonalInfo,
            "credit_manager": CreditManagerPersonalInfo,
            "executive": ExecutivePersonalInfo,
            "process_associate": ProcessAssociatePersonalInfo,
            "loan_advisor": LoanAdvisorPersonalInfo,
            "regional_sales_manager": RegionalSalesManagerPersonalInfo,
            "zonal_sales_manager": ZonalSalesManagerPersonalInfo,
            "national_sales_manager": NationalSalesManagerPersonalInfo,
            "customer": Customer
        }
        try:
            role = Role.objects.get(role_id=role_id)
            model = role_model_map.get(str(role.role).lower())
            if not model:
                print(f"INVALID ROLE_ID: {role_id}")
                return None
            record = model.objects.get(pk=personal_id)
            return record.custom_user_id_id
        except Exception as e:
            print(f"ERROR GETTING custom_user_id: {e}")
            return None

    # === HELPER: Blacklist refresh tokens ===
    def _blacklist_user_tokens(self, custom_user_id):
        try:
            tokens = OutstandingToken.objects.filter(user_id=custom_user_id)
            count = 0
            for token in tokens:
                BlacklistedToken.objects.get_or_create(token=token)
                count += 1
            print(f"BLACKLISTED {count} REFRESH TOKEN(S) FOR USER {custom_user_id}")
        except Exception as e:
            print(f"ERROR BLACKLISTING REFRESH TOKENS: {e}")

    # === HELPER: BLACKLIST ACCESS TOKEN (WITH PRINT) ===
    def _blacklist_access_token(self, token_str):
        print("\n" + ">"*20 + " BLACKLISTING ACCESS TOKEN " + "<"*20)
        print(f"TOKEN: {token_str[:50]}...")

        if not token_str:
            print("NO TOKEN PROVIDED")
            return

        try:
            auth = JWTAuthentication()
            try:
                validated_token = auth.get_validated_token(token_str)
                jti = validated_token["jti"]
                exp = validated_token["exp"]
                user_id = validated_token["user_id"]
                print("TOKEN DECODED SUCCESSFULLY VIA JWTAuthentication")
            except InvalidToken as e:
                if "blacklisted" in str(e).lower():
                    print("TOKEN ALREADY BLACKLISTED — extracting JTI anyway")
                    raw = AccessToken(token_str)
                    jti = raw["jti"]
                    exp = raw["exp"]
                    user_id = raw["user_id"]
                else:
                    raise

            print(f"JTI: {jti}")
            print(f"USER_ID: {user_id}")
            print(f"EXP: {exp} → {datetime.fromtimestamp(exp, tz=dt_timezone.utc)}")

            # Create OutstandingToken
            print("CREATING OutstandingToken...")
            outstanding, created = OutstandingToken.objects.get_or_create(
                jti=jti,
                defaults={
                    "user_id": user_id,
                    "token": token_str[:255],
                    "created_at": timezone.now(),
                    "expires_at": datetime.fromtimestamp(exp, tz=dt_timezone.utc),
                }
            )
            print(f"OutstandingToken → {'CREATED' if created else 'EXISTS'} (jti={jti})")

            # Blacklist
            print("CREATING BlacklistedToken...")
            blacklisted, created = BlacklistedToken.objects.get_or_create(token=outstanding)
            print(f"BlacklistedToken → {'CREATED' if created else 'EXISTS'}")

            if BlacklistedToken.objects.filter(token__jti=jti).exists():
                print(f"ACCESS TOKEN SUCCESSFULLY BLACKLISTED: jti={jti}")
            else:
                raise RuntimeError("Blacklist not in DB!")

        except Exception as e:
            print(f"BLACKLIST FAILED: {e}")
            raise
        finally:
            print("<"*20 + " END ACCESS TOKEN BLACKLIST " + ">"*20 + "\n")

    # === HELPER: Cleanup sessions ===
    def _cleanup_user_session(self, custom_user_id):
        try:
            sessions = Session.objects.filter(expire_date__gte=timezone.now())
            deleted = 0
            for session in sessions:
                data = session.get_decoded()
                if data.get('_auth_user_id') == str(custom_user_id):
                    session.delete()
                    deleted += 1
            print(f"DELETED {deleted} ACTIVE SESSION(S)")
        except Exception as e:
            print(f"SESSION CLEANUP ERROR: {e}")






class SendLoginOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            logger.debug(f"Received send login OTP request data: {dict(request.data)}")
            print(request.data, 'request data in send login OTP view')

            # Extract data
            phone_number = request.data.get('phone_number')

            # Validate fields
            if not phone_number:
                return Response(
                    {"status": "error", "message": "Missing required field: phone_number"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check if user exists
            if not Customuser.objects.filter(phone_number=phone_number).exists():
                return Response(
                    {"status": "error", "message": "No user found with this phone number"},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Generate UUID as client_key
            client_key = str(uuid.uuid4())

            # Send OTP
            sms_success, message = OTPService.send_otp(phone_number, client_key)
            if sms_success:
                return Response(
                    {
                        "status": "success",
                        "message": "OTP sent successfully",
                        "client_key": client_key,
                        "otp_type": "sms"
                    },
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {"status": "error", "message": message["message"]},
                    status=status.HTTP_400_BAD_REQUEST
                )

        except Exception as e:
            logger.error(f"Error in SendLoginOTPView: {str(e)}", exc_info=True)
            return Response(
                {"status": "error", "message": f"Internal server error: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ResendCustomOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        """
        Resend OTP for both signup (sms) and login (login_sms).
        Accepts otp_type but does NOT validate it — just echoes back.
        """
        logger.debug(f"Resend OTP request: {dict(request.data)}")

        client_key = request.data.get('client_key')
        phone_number = request.data.get('phone_number')
        otp_type = request.data.get('otp_type', 'sms')  # Default to 'sms'

        # Validate only required fields
        if not client_key or not phone_number:
            return Response(
                {"status": "error", "message": "Missing client_key or phone_number"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Send OTP (same function for both flows)
            sms_success, message = OTPService.send_otp(phone_number, client_key)

            if sms_success:
                logger.info(f"OTP resent successfully for {phone_number}, client_key: {client_key}, type: {otp_type}")
                return Response(
                    {
                        "status": "success",
                        "message": "OTP sent successfully",
                        "client_key": client_key,
                        "otp_type": otp_type  # Echo back what frontend sent
                    },
                    status=status.HTTP_200_OK
                )
            else:
                logger.warning(f"Failed to resend OTP: {message.get('message')}")
                return Response(
                    {"status": "error", "message": message.get("message")},
                    status=status.HTTP_400_BAD_REQUEST
                )

        except Exception as e:
            logger.error(f"Error in ResendCustomOTPView: {str(e)}", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class CustomOTPVerifyView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        """
        Single entry point for OTP verification.
        Routes to correct logic based on otp_type:
          - 'sms' → Application/signup flow (create/link user)
          - 'login_sms' → Login flow (return tokens)
        """
        logger.debug("OTP verification request: %s", dict(request.data, otp_code='[REDACTED]'))

        data = request.data.copy()
        print(data, 'data in custom otp verify view')
        otp_type = data.get('otp_type')

        try:
            if otp_type == 'login_sms_otp':
                # Login flow: verify OTP + return user + tokens
                success, result = OTPService.verify_login_otp(
                    client_key=data.get('client_key'),
                    otp_code=data.get('otp_code')
                )
                if success:
                    return Response({
                        "status": "success",
                        "message": result["message"],
                        "user": result["user"]
                    })
                else:
                    return Response({
                        "status": "error",
                        "message": result["message"]
                    }, status=status.HTTP_400_BAD_REQUEST)

            else:
                # Default: Application/signup flow
                result = OTPService.verify_otp(data)
                return Response(result)

        except Exception as e:
            logger.error(f"Error in CustomOTPVerifyView: {str(e)}", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        

class ForgotPasswordRequestListCreateAPIView(generics.ListCreateAPIView):
    """
    API to list and create forgot password requests.
    Supports search, ordering, and pagination for listing.
    """
    permission_classes = []  # AllowAny, as it's public
    serializer_class = ForgotPasswordRequestSerializer
    search_fields = ["email", "custom_user__email"]
    ordering_fields = ["created_at", "token_expiry"]
    pagination_class = None  # Set to CustomPagination if you have one

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ForgotPasswordSerializer
        return ForgotPasswordRequestSerializer

    def get_queryset(self):
        search = self.request.query_params.get("search")
        ordering = self.request.query_params.get("ordering")
        status_filter = self.request.query_params.get("email_sent_status")  # Example filter
        return ForgotPasswordService.get_all_requests(
            search=search,
            ordering=ordering,
            email_sent_status=status_filter
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response({
            "status": "success",
            "message": "Forgot password requests retrieved successfully.",
            "requests": serializer.data
        })

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {"status": "error", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        response_data = ForgotPasswordService.create_forgot_password_request(
            email=serializer.validated_data['email']
        )
        return Response(
            response_data['data'],
            status=response_data['status']
        )



class ForgetTokenVerificationAPIView(generics.CreateAPIView):
    """
    API to verify password reset token.
    """
    serializer_class = ForgetPasswordTokenSerializer
    permission_classes = []  

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {"status": "error", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        

        response_data = ForgotPasswordService.verify_forget_password_token(
            token=serializer.validated_data['token']
        )
        return Response(
            response_data['data'],
            status=response_data['status']
        )
    


class UpdateForgetPasswordAPIView(generics.UpdateAPIView):
    """
    API to update the password after token verification.
    """
    serializer_class = UpdatePasswordSerializer
    permission_classes = []  # AllowAny

    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        request_id = self.kwargs.get('request_id')
        
        if not serializer.is_valid():
            return Response(
                {"status": "failure", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        
        new_password = serializer.validated_data["new_password"]

        response_data = ForgotPasswordService.update_password(request_id, new_password)

        return Response(
            response_data["data"],
            status=response_data["status"]
        )

