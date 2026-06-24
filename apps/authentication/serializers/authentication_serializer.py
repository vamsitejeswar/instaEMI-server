
from math import perm

from rest_framework import serializers
from django.core.cache import cache
from apps.authentication.models.user_model import (
    Customuser, Role,ForgotPasswordRequestModel
)

from apps.admins.models.admin_models import (
    AdminWorkInfo,
    District
)
from apps.bank_coordinator.models.bank_coordinator_models import BankCoordinatorWorkInfo
from apps.credit_manager.models.credit_manager_models import CreditManagerWorkInfo
from apps.process_associate.models.process_associate_models import ProcessAssociateWorkInfo
from apps.regional_sales_manager.models.regional_sales_manager_models import RegionalSalesManagerWorkInfo
from apps.national_sales_manager.models.national_sales_manager_models import NationalSalesManagerPersonalInfo,NationalSalesManagerWorkInfo, ZonalSalesManagerWorkInfo
from apps.executive.models.executive_models import ExecutiveWorkInfo
from apps.admins.models.admin_models import (
    AdminPersonalInfo,
    AdminFinancialInstitutionModel,
    AdminProductMasterModel
)
from apps.bank_coordinator.models.bank_coordinator_models import (
    BankCoordinatorPersonalInfo
)
from apps.credit_manager.models.credit_manager_models import (
    CreditManagerPersonalInfo,
)
from apps.executive.models.executive_models import (
    ExecutivePersonalInfo,
)
from apps.process_associate.models.process_associate_models import (
    ProcessAssociatePersonalInfo,
)
from apps.regional_sales_manager.models.regional_sales_manager_models import (
    RegionalSalesManagerPersonalInfo,
)

from apps.smtp_handling.services.smtp_handling_serices import CustomerWelcomeEmailService
from apps.zonal_sales_manager.models.zonal_sales_manager_models import (
    ZonalSalesManagerPersonalInfo,
)
from apps.loan_advisor.models.loan_advisor_models import (
    LoanAdvisorPersonalInfo,
    LoanAdvisorWorkInfo
)
from apps.customer.models.customer_models import Customer
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.db import transaction,IntegrityError
from django.utils import timezone
from django.template.loader import render_to_string

from django.template import TemplateDoesNotExist
import logging,smtplib
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
logger = logging.getLogger(__name__)

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        try:
            token = super().get_token(user)
            # Add custom claims
            token['Customuser_id'] = str(user.Customuser_id)
            if user.role:
                token['role'] = str(user.role)  # Use role.id (UUID) instead of role.role
                print(f"Token generated with role ID: {user.role}")
            else:
                token['role'] = None
                print("No role assigned to user")
            return token
        except Exception as e:
            print(f"Error generating token: {str(e)}")
            raise



class UserSerializer(serializers.ModelSerializer):
    role_id = serializers.UUIDField(source="role.role_id", read_only=True)
    role = serializers.CharField(source="role.role", read_only=True)
    location_ids = serializers.ListField(child=serializers.CharField(), required=False)

    class Meta:
        model = Customuser
        fields = [
            'Customuser_id',
            'email',
            'phone_number',
            'first_name',
            'last_name',
            'role_id',
            'role',
            'location_ids',
            'is_verified',
            'is_active',
            'date_joined',
            'created_at',
            'updated_at'
        ]

    def to_representation(self, instance):
        logger.info(f"Serializing user: {instance.email}")
        data = super().to_representation(instance)
        role = instance.role.role if instance.role else None

        try:
            if role == 'admin':
                profile = AdminPersonalInfo.objects.filter(custom_user_id=instance).values().first()
                data['user_id'] = profile
                logger.info(f"Admin profile: {profile}")
            elif role == 'customer':
                profile = Customer.objects.filter(custom_user_id=instance).values().first()
                data['user_id'] = profile
                logger.info(f"Customer profile: {profile}")
            elif role == 'bank_coordinator':
                profile = BankCoordinatorPersonalInfo.objects.filter(custom_user_id=instance).values().first()
                data['user_id'] = profile
                logger.info(f"BankCoordinator profile: {profile}")
            elif role == 'credit_manager':
                profile = CreditManagerPersonalInfo.objects.filter(custom_user_id=instance).values().first()
                data['user_id'] = profile
                logger.info(f"CreditManager profile: {profile}")
            elif role == 'executive':
                profile = ExecutivePersonalInfo.objects.filter(custom_user_id=instance).values().first()
                data['user_id'] = profile
                logger.info(f"Executive profile: {profile}")
            elif role == 'process_associate':
                profile = ProcessAssociatePersonalInfo.objects.filter(custom_user_id=instance).values().first()
                data['user_id'] = profile
                logger.info(f"ProcessAssociate profile: {profile}")
            elif role == 'regional_sales_manager':
                profile = RegionalSalesManagerPersonalInfo.objects.filter(custom_user_id=instance).values().first()
                data['user_id'] = profile
                logger.info(f"RegionalSalesManager profile: {profile}")
            elif role == 'national_sales_manager':
                profile = NationalSalesManagerPersonalInfo.objects.filter(custom_user_id=instance).values().first()
                data['user_id'] = profile
                logger.info(f"NationalSalesManager profile: {profile}")
            elif role == 'zonal_sales_manager':
                profile = ZonalSalesManagerPersonalInfo.objects.filter(custom_user_id=instance).values().first()
                data['user_id'] = profile
                logger.info(f"ZonalSalesManager profile: {profile}")
            elif role == 'loan_advisor':
                profile = LoanAdvisorPersonalInfo.objects.filter(custom_user_id=instance).values().first()
                data['user_id'] = profile
                logger.info(f"LoanAdvisor profile: {profile}")
            else:
                data['user_id'] = None
                logger.warning(f"No profile data for role: {role}")
        except Exception as e:
            logger.error(f"Error fetching profile for user {instance.email}: {str(e)}")
            data['user_id'] = None

        return data


class LoginSerializer(serializers.Serializer):
    email_or_phone = serializers.CharField()
    password = serializers.CharField()

    def validate(self, data):
        print(f"Validating login data: {data}")
        return super().validate(data)

class AdminWorkInfoMappingSerializer(serializers.Serializer):
    product_id = serializers.CharField(required=False, allow_null=True)
    financial_institution_id = serializers.CharField(required=False, allow_null=True)
    district_id = serializers.CharField(required=False, allow_null=True)

    def validate_product_id(self, value):
        logger.info(f"Validating product_id: {value}")
        if value:
            try:
                if not AdminProductMasterModel.objects.filter(product_id=value).exists():
                    logger.error(f"Product ID {value} does not exist")
                    raise serializers.ValidationError('Invalid product ID.')
            except Exception as e:
                logger.error(f"Error validating product_id: {str(e)}")
                raise
        return value

    def validate_financial_institution_id(self, value):
        logger.info(f"Validating financial_institution_id: {value}")
        if value:
            try:
                if not AdminFinancialInstitutionModel.objects.filter(financial_institution_id=value).exists():
                    logger.error(f"Financial institution ID {value} does not exist")
                    raise serializers.ValidationError('Invalid financial institution ID.')
            except Exception as e:
                logger.error(f"Error validating financial_institution_id: {str(e)}")
                raise
        return value

    def validate_location_id(self, value):
        logger.info(f"Validating location_id: {value}")
        if value:
            try:
                if not District.objects.filter(district_id=value).exists():
                    logger.error(f"Location ID {value} does not exist")
                    raise serializers.ValidationError('Invalid location ID.')
            except Exception as e:
                logger.error(f"Error validating location_id: {str(e)}")
                raise
        return value

    def validate(self, data):
        logger.info(f"Validating work info mapping: {data}")
        if not any([data.get('product_id'), data.get('financial_institution_id'), data.get('location_id')]):
            logger.error("At least one of product_id, financial_institution_id, or location_id must be provided")
            raise serializers.ValidationError('At least one of product_id, financial_institution_id, or location_id must be provided.')
        return data



class RegisterWithoutEmailVerificationSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)
    role = serializers.SlugRelatedField(
        slug_field="role",
        queryset=Role.objects.all(),
        required=True
    )
    phone_number = serializers.CharField(required=True)
    district_ids = serializers.ListField(child=serializers.CharField(), required=False, default=list)
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    full_name = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    mobile = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    dob = serializers.DateField(required=False, allow_null=True)
    employee_id = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    current_address = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    permanent_address = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    date_of_joining = serializers.DateField(required=False, allow_null=True)
    status = serializers.ChoiceField(choices=[('active', 'Active'), ('inactive', 'Inactive')], required=False)
    reporting_manager = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    profile_photo_url = serializers.URLField(required=False, allow_null=True, allow_blank=True)
    work_info_mappings = serializers.ListField(child=AdminWorkInfoMappingSerializer(), required=False, default=list)
    pan = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    residency_city = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    gender = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    postal_code = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    region = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    legal_copy_status = serializers.BooleanField(required=False, default=True)
    user_consent = serializers.BooleanField(required=False)
    otp = serializers.CharField(required=False, write_only=True, allow_blank=True)
    salary = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    annual_salary = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    age = serializers.CharField(required=False)
    companyname = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    created_by = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    updated_by = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    class Meta:
        model = Customuser
        fields = [
            'email', 'password', 'role', 'phone_number', 'district_ids', 'first_name', 'last_name',
            'full_name', 'mobile', 'dob', 'employee_id', 'current_address', 'permanent_address' ,'date_of_joining', 'status',
            'reporting_manager', 'profile_photo_url', 'work_info_mappings', 'pan', 'residency_city',
            'gender', 'postal_code', 'region', 'legal_copy_status', 'user_consent', 'otp', 'salary',
            'annual_salary', 'age', 'companyname', 'created_by', 'updated_by'
        ]

    def validate_email(self, value):
        logger.info(f"Validating email: {value}")
        return value.lower()

    def validate_pan(self, value):
        logger.info(f"Validating PAN: {value}")
        if value and (len(value) != 10 or not value.isalnum()):
            logger.error(f"Invalid PAN: {value}")
            raise serializers.ValidationError('PAN must be 10 alphanumeric characters.')
        return value

    def validate_location_ids(self, value):
        logger.info(f"Validating location_ids: {value}")
        try:
            if value:
                existing_locations = District.objects.filter(district_id=value).count()
                if existing_locations != len(value):
                    logger.error(f"Invalid location_ids: {value}, found {existing_locations} valid IDs")
                    raise serializers.ValidationError('One or more location IDs are invalid.')
        except Exception as e:
            logger.error(f"Error validating location_ids: {str(e)}")
            raise
        return value

    def validate_reporting_manager(self, value):
        logger.info(f"Validating reporting_manager: {value}")
        role = self.initial_data.get('role')
        if not role:
            logger.error("Role is required for reporting_manager validation")
            raise serializers.ValidationError("Role is required for reporting_manager validation")
        
        role_value = role if isinstance(role, str) else role.role
        if value and role_value not in ['admin', 'national_sales_manager']:
            try:
                if role_value in ['bank_coordinator', 'credit_manager', 'executive', 'process_associate', 'loan_advisor']:
                    if not RegionalSalesManagerPersonalInfo.objects.filter(regional_sales_manager_id=value).exists():
                        logger.error(f"Invalid regional_sales_manager_id: {value}")
                        raise serializers.ValidationError('Invalid regional sales manager ID.')
                elif role_value == 'regional_sales_manager':
                    if not ZonalSalesManagerPersonalInfo.objects.filter(zonal_sales_manager_id=value).exists():
                        logger.error(f"Invalid zonal_sales_manager_id: {value}")
                        raise serializers.ValidationError('Invalid zonal sales manager ID.')
                elif role_value == 'zonal_sales_manager':
                    if not NationalSalesManagerPersonalInfo.objects.filter(national_sales_manager_id=value).exists():
                        logger.error(f"Invalid national_sales_manager_id: {value}")
                        raise serializers.ValidationError('Invalid national sales manager ID.')
            except Exception as e:
                logger.error(f"Error validating reporting_manager: {str(e)}")
                raise
        elif value and role_value in ['admin', 'national_sales_manager']:
            logger.error(f"Reporting manager is not allowed for role: {role_value}")
            raise serializers.ValidationError(f"Reporting manager is not allowed for {role_value} role.")
        return value

    def validate_gender(self, value):
        logger.info(f"Validating gender: {value}")
        if value and value.lower() not in ['male', 'female', 'others']:
            logger.error(f"Invalid gender: {value}")
            raise serializers.ValidationError('Gender must be one of: male, female, others')
        return value

    def validate(self, data):
        logger.info(f"Validating all data: {data}")
        try:
            role = data.get('role').role if data.get('role') else None

            # Role-based validation
            if role in [
                'bank_coordinator', 'credit_manager', 'executive',
                'process_associate', 'regional_sales_manager',
                'zonal_sales_manager', 'loan_advisor'
            ]:
                required_fields = [
                    'full_name', 'mobile', 'dob',
                    'employee_id', 'date_of_joining', 'status'
                ]
                for field in required_fields:
                    if not data.get(field):
                        logger.error(f"Missing required field: {field} for role {role}")
                        raise serializers.ValidationError(
                            {field: f'{field} is required for {role} role.'}
                        )

                if not data.get('work_info_mappings'):
                    logger.error(f"At least one work info mapping is required for {role}")
                    raise serializers.ValidationError(
                        f'At least one work info mapping is required for {role} role.'
                    )

                # Define valid manager models
                valid_managers = {
                    'bank_coordinator': RegionalSalesManagerPersonalInfo,
                    'credit_manager': RegionalSalesManagerPersonalInfo,
                    'executive': RegionalSalesManagerPersonalInfo,
                    'process_associate': RegionalSalesManagerPersonalInfo,
                    'loan_advisor': RegionalSalesManagerPersonalInfo,
                    'regional_sales_manager': ZonalSalesManagerPersonalInfo,
                    'zonal_sales_manager': NationalSalesManagerPersonalInfo,
                }

                # Define correct foreign key fields for reporting_manager
                manager_fields = {
                    'bank_coordinator': 'regional_sales_manager_id',
                    'credit_manager': 'regional_sales_manager_id',
                    'executive': 'regional_sales_manager_id',
                    'process_associate': 'regional_sales_manager_id',
                    'loan_advisor': 'regional_sales_manager_id',
                    'regional_sales_manager': 'zonal_sales_manager_id',
                    'zonal_sales_manager': 'national_sales_manager_id',
                }

                reporting_manager = data.get('reporting_manager')
                if role in valid_managers and reporting_manager:
                    manager_model = valid_managers[role]
                    field_name = manager_fields[role]

                    if not manager_model.objects.filter(
                        **{field_name: reporting_manager}
                    ).exists():
                        logger.error(
                            f"Invalid reporting_manager for {role}: {reporting_manager}"
                        )
                        raise serializers.ValidationError(
                            f'Invalid reporting manager ID for {role}.'
                        )

            elif role == 'customer':
                required_fields = [
                    'email', 'phone_number', 'first_name',
                    'last_name', 'dob', 'pan'
                ]
                for field in required_fields:
                    if not data.get(field):
                        logger.error(f"Missing required field: {field} for customer role")
                        raise serializers.ValidationError(
                            {field: f'{field} is required for customer role.'}
                        )

            elif role in ['admin', 'national_sales_manager']:
                required_fields = [
                    'full_name', 'mobile', 'dob',
                    'employee_id', 'date_of_joining', 'status'
                ]
                for field in required_fields:
                    if not data.get(field):
                        logger.error(f"Missing required field: {field} for role {role}")
                        raise serializers.ValidationError(
                            {field: f'{field} is required for {role} role.'}
                        )

                if not data.get('work_info_mappings'):
                    logger.error(f"At least one work info mapping is required for {role}")
                    raise serializers.ValidationError(
                        f'At least one work info mapping is required for {role} role.'
                    )

                if data.get('reporting_manager'):
                    logger.error(f"Reporting manager is not allowed for {role}")
                    raise serializers.ValidationError(
                        f'Reporting manager is not allowed for {role} role.'
                    )

            # Just log OTP for now
            if data.get('otp'):
                logger.info(f"OTP provided: {data.get('otp')} - OTP validation not implemented yet")

        except serializers.ValidationError:
            # Let DRF handle validation errors
            raise
        except Exception as e:
            logger.error(f"Error in validate: {str(e)}")
            raise serializers.ValidationError(f"Unexpected error in validation: {str(e)}")

        return data

    
    def create(self, validated_data):


        logger.info("=== Starting RegisterWithoutEmailVerificationSerializer create ===")
        logger.info(f"Validated data: {validated_data}")

        role_value = validated_data['role'].role
        print(f"Creating user with role: {role_value}")
        email = validated_data.get('email').lower()
        phone_number = validated_data.get('phone_number')
        pan = validated_data.get('pan')

        # Check for existing user
        user = None
        if phone_number:
            user = Customuser.objects.filter(phone_number=phone_number).first()
        if not user and role_value == 'customer' and pan:
            existing_customer = Customer.objects.filter(pan=pan).first()
            if existing_customer:
                user = existing_customer.custom_user_id

        if user:
            print("User already exists, validating details", user.role.role)
            if user.role.role != role_value:
                logger.error(f"Existing user has different role: {user.role.role}")
                raise serializers.ValidationError(f"Existing user has different role: {user.role.role}")
            if email and user.email != email:
                logger.error(f"Provided email {email} does not match existing user's email: {user.email}")
                raise serializers.ValidationError("Provided email does not match existing user's email.")
            if phone_number and user.phone_number != phone_number:
                logger.error(f"Provided phone number {phone_number} does not match existing user's phone number: {user.phone_number}")
                raise serializers.ValidationError("Provided phone number does not match existing user's phone number.")
            if role_value == 'customer' and pan:
                customer = Customer.objects.get(custom_user_id=user)
                if customer.pan != pan:
                    logger.error(f"Provided PAN {pan} does not match existing customer's PAN: {customer.pan}")
                    raise serializers.ValidationError("Provided PAN does not match existing customer's PAN.")
            logger.info(f"Found existing user: {user.email}")
            return user

        # Pop validated data
        role_value = validated_data.pop('role').role
        phone_number = validated_data.pop('phone_number')
        password = validated_data.pop('password', None) 
        location_ids = validated_data.pop('district_ids', [])
        first_name = validated_data.pop('first_name')
        last_name = validated_data.pop('last_name')
        full_name = validated_data.pop('full_name', None)
        mobile = validated_data.pop('mobile', None)
        dob = validated_data.pop('dob', None)
        employee_id = validated_data.pop('employee_id', None)
        current_address = validated_data.pop('current_address', None)
        permanent_address = validated_data.pop('permanent_address', None)
        date_of_joining = validated_data.pop('date_of_joining', None)
        status = validated_data.pop('status', None)
        reporting_manager_id = validated_data.pop('reporting_manager', None)
        profile_photo_url = validated_data.pop('profile_photo_url', None)
        work_info_mappings = validated_data.pop('work_info_mappings', [])
        pan = validated_data.pop('pan', None)
        residency_city = validated_data.pop('residency_city', None)
        gender = validated_data.pop('gender', None)
        postal_code = validated_data.pop('postal_code', None)
        region = validated_data.pop('region', None)
        legal_copy_status = validated_data.pop('legal_copy_status', True)
        user_consent = validated_data.pop('user_consent', True)
        otp = validated_data.pop('otp', None)
        salary = validated_data.pop('salary', None)
        annual_salary = validated_data.pop('annual_salary', None)
        age = validated_data.pop('age', None)
        companyname = validated_data.pop('companyname', None)
        created_by_id = validated_data.pop('created_by', None)
        updated_by_id = validated_data.pop('updated_by', None)
        if annual_salary:
            salary = str(int(int(annual_salary) / 12))

        try:
            with transaction.atomic():
                role_instance, created = Role.objects.get_or_create(role=role_value)
                logger.info(f"Role instance {'created' if created else 'retrieved'}: {role_instance.role}")

                # Prepare Customuser instance but don't save yet
                user = Customuser(
                    email=email,
                    role=role_instance,
                    phone_number=phone_number,
                    first_name=first_name,
                    last_name=last_name,
                    is_verified=True,
                    is_active=True,
                    location_ids=location_ids,
                    date_joined=timezone.now()
                )
                user.set_password(password)

                created_by_admin = None
                updated_by_admin = None
                try:
                    if created_by_id:
                        created_by_admin = AdminPersonalInfo.objects.filter(admin_id=created_by_id).first()
                        if not created_by_admin:
                            logger.error(f"Invalid created_by admin_id: {created_by_id}")
                            raise serializers.ValidationError(f"Invalid created_by admin_id: {created_by_id}")
                    if updated_by_id:
                        updated_by_admin = AdminPersonalInfo.objects.filter(admin_id=updated_by_id).first()
                        if not updated_by_admin:
                            logger.error(f"Invalid updated_by admin_id: {updated_by_id}")
                            raise serializers.ValidationError(f"Invalid updated_by admin_id: {updated_by_id}")
                except Exception as e:
                    logger.error(f"Error validating created_by/updated_by: {str(e)}")
                    raise

                # Fetch reporting manager instance based on role
                reporting_manager = None
                if role_value not in ['admin', 'national_sales_manager'] and reporting_manager_id:
                    if role_value in ['bank_coordinator', 'credit_manager', 'executive', 'process_associate', 'loan_advisor']:
                        reporting_manager = RegionalSalesManagerPersonalInfo.objects.filter(regional_sales_manager_id=reporting_manager_id).first()
                        if not reporting_manager:
                            logger.error(f"Invalid regional_sales_manager_id: {reporting_manager_id}")
                            raise serializers.ValidationError(f"Invalid regional sales manager ID: {reporting_manager_id}")
                    elif role_value == 'regional_sales_manager':
                        reporting_manager = ZonalSalesManagerPersonalInfo.objects.filter(zonal_sales_manager_id=reporting_manager_id).first()
                        if not reporting_manager:
                            logger.error(f"Invalid zonal_sales_manager_id: {reporting_manager_id}")
                            raise serializers.ValidationError(f"Invalid zonal sales manager ID: {reporting_manager_id}")
                    elif role_value == 'zonal_sales_manager':
                        reporting_manager = NationalSalesManagerPersonalInfo.objects.filter(national_sales_manager_id=reporting_manager_id).first()
                        if not reporting_manager:
                            logger.error(f"Invalid national_sales_manager_id: {reporting_manager_id}")
                            raise serializers.ValidationError(f"Invalid national sales manager ID: {reporting_manager_id}")

                if role_value == 'customer':
                    customer = Customer(
                        custom_user_id=user,
                        customer_name=f"{first_name} {last_name}",
                        dob=dob,
                        pan=pan,
                        phone_number=phone_number,
                        email=email,
                        current_address=current_address,
                        residency_city=residency_city,
                        gender=gender,
                        profile_photo_url=profile_photo_url,
                        
                        permanent_address=permanent_address,
                        postal_code=postal_code,
                        region=region,
                        salary=salary,
                        age=age,
                        companyname=companyname,
                        legal_copy_status=legal_copy_status,
                        user_consent=user_consent
                    )
                    customer.save()
                    user.save()
                    logger.info(f"Customer created: {customer.customer_id}, Name: {customer.customer_name}")

                elif role_value == 'admin':
                    user.save()
                    admin_personal_info = AdminPersonalInfo(
                        custom_user_id=user,
                        full_name=full_name,
                        mobile=mobile,
                        email=email,
                        dob=dob,
                        employee_id=employee_id,
                        current_address=current_address,
                        permanent_address=permanent_address
                    )
                    admin_personal_info.save()
                    for mapping in work_info_mappings:
                        admin_work_info = AdminWorkInfo(
                            admin_id=admin_personal_info,
                            date_of_joining=date_of_joining,
                            status=status,
                            product_id=mapping.get('product_id'),
                            financial_institution_id=mapping.get('financial_institution_id'),
                            location_id=mapping.get('district_id')
                        )
                        admin_work_info.save()
                        logger.info(f"AdminWorkInfo created: {admin_work_info.working_id}")

                elif role_value == 'bank_coordinator':
                    user.save()
                    bank_coordinator_personal_info = BankCoordinatorPersonalInfo(
                        custom_user_id=user,
                        full_name=full_name,
                        mobile=mobile,
                        email=email,
                        dob=dob,
                        reporting_manager=reporting_manager,
                        employee_id=employee_id,
                        current_address=current_address,
                        permanent_address=permanent_address,
                        profile_photo_url=profile_photo_url,
                        created_by=created_by_admin,
                        updated_by=updated_by_admin
                    )
                    bank_coordinator_personal_info.save()
                    for mapping in work_info_mappings:
                        bank_coordinator_work_info = BankCoordinatorWorkInfo(
                            coordinator_id=bank_coordinator_personal_info,
                            date_of_joining=date_of_joining,
                            status=status,
                            
                            product_id=mapping.get('product_id'),
                            financial_institution_id=mapping.get('financial_institution_id'),
                            location_id=mapping.get('district_id')
                        )
                        bank_coordinator_work_info.save()
                        logger.info(f"BankCoordinatorWorkInfo created: {bank_coordinator_work_info.working_id}")

                elif role_value == 'credit_manager':
                    user.save()
                    credit_manager_personal_info = CreditManagerPersonalInfo(
                        custom_user_id=user,
                        full_name=full_name,
                        mobile=mobile,
                        email=email,
                        dob=dob,
                        reporting_manager=reporting_manager,
                        employee_id=employee_id,
                        current_address=current_address,
                        permanent_address=permanent_address,
                        created_by=created_by_admin,
                        updated_by=updated_by_admin
                    )
                    credit_manager_personal_info.save()
                    for mapping in work_info_mappings:
                        credit_manager_work_info = CreditManagerWorkInfo(
                            credit_manager=credit_manager_personal_info,
                            date_of_joining=date_of_joining,
                            status=status,
                           
                            product_id=mapping.get('product_id'),
                            financial_institution_id=mapping.get('financial_institution_id'),
                            location_id=mapping.get('district_id')
                        )
                        credit_manager_work_info.save()
                        logger.info(f"CreditManagerWorkInfo created: {credit_manager_work_info.working_id}")

                elif role_value == 'executive':
                    user.save()
                    executive_personal_info = ExecutivePersonalInfo(
                        custom_user_id=user,
                        full_name=full_name,
                        mobile=mobile,
                        email=email,
                        dob=dob,
                        reporting_manager=reporting_manager,
                        employee_id=employee_id,
                        current_address=current_address,
                        permanent_address=permanent_address,
                        created_by=created_by_admin,
                        updated_by=updated_by_admin
                    )
                    executive_personal_info.save()
                    for mapping in work_info_mappings:
                        executive_work_info = ExecutiveWorkInfo(
                            executive=executive_personal_info,
                            date_of_joining=date_of_joining,
                            status=status,
                            
                            product_id=mapping.get('product_id'),
                            financial_institution_id=mapping.get('financial_institution_id'),
                            location_id=mapping.get('district_id')
                        )
                        executive_work_info.save()
                        logger.info(f"ExecutiveWorkInfo created: {executive_work_info.working_id}")

                elif role_value == 'process_associate':
                    user.save()
                    process_associate_personal_info = ProcessAssociatePersonalInfo(
                        custom_user_id=user,
                        full_name=full_name,
                        mobile=mobile,
                        email=email,
                        dob=dob,
                        reporting_manager=reporting_manager,
                        employee_id=employee_id,
                        current_address=current_address,
                        permanent_address=permanent_address,
                        profile_photo_url=profile_photo_url,
                        created_by=created_by_admin,
                        updated_by=updated_by_admin
                    )
                    process_associate_personal_info.save()
                    for mapping in work_info_mappings:
                        process_associate_work_info = ProcessAssociateWorkInfo(
                            associate_id=process_associate_personal_info,
                            date_of_joining=date_of_joining,
                            status=status,
                            
                            product_id=mapping.get('product_id'),
                            financial_institution_id=mapping.get('financial_institution_id'),
                            location_id=mapping.get('district_id')
                        )
                        process_associate_work_info.save()
                        logger.info(f"ProcessAssociateWorkInfo created: {process_associate_work_info.working_id}")

                elif role_value == 'regional_sales_manager':
                    user.save()
                    regional_sales_manager_personal_info = RegionalSalesManagerPersonalInfo(
                        custom_user_id=user,
                        full_name=full_name,
                        mobile=mobile,
                        email=email,
                        reporting_manager=reporting_manager,
                        dob=dob,
                        employee_id=employee_id,
                        current_address=current_address,
                        permanent_address=permanent_address,
                        created_by=created_by_admin,
                        updated_by=updated_by_admin
                    )
                    regional_sales_manager_personal_info.save()
                    for mapping in work_info_mappings:
                        regional_sales_manager_work_info = RegionalSalesManagerWorkInfo(
                            regional_sales_manager=regional_sales_manager_personal_info,
                            date_of_joining=date_of_joining,
                            status=status,
                            
                            product_id=mapping.get('product_id'),
                            financial_institution_id=mapping.get('financial_institution_id'),
                            location_id=mapping.get('district_id')
                        )
                        regional_sales_manager_work_info.save()
                        logger.info(f"RegionalSalesManagerWorkInfo created: {regional_sales_manager_work_info.working_id}")

                elif role_value == 'national_sales_manager':
                    user.save()
                    national_sales_manager_personal_info = NationalSalesManagerPersonalInfo(
                        custom_user_id=user,
                        full_name=full_name,
                        mobile=mobile,
                        email=email,
                        dob=dob,
                        employee_id=employee_id,
                        current_address=current_address,
                        permanent_address=permanent_address,
                        profile_photo_url=profile_photo_url,
                        created_by=created_by_admin,
                        updated_by=updated_by_admin
                    )
                    national_sales_manager_personal_info.save()
                    for mapping in work_info_mappings:
                        national_sales_manager_work_info = NationalSalesManagerWorkInfo(
                            national_sales_manager=national_sales_manager_personal_info,
                            date_of_joining=date_of_joining,
                            status=status,
                            product_id=mapping.get('product_id'),
                            financial_institution_id=mapping.get('financial_institution_id'),
                            location_id=mapping.get('district_id')
                        )
                        national_sales_manager_work_info.save()
                        logger.info(f"NationalSalesManagerWorkInfo created: {national_sales_manager_work_info.working_id}")

                elif role_value == 'zonal_sales_manager':
                    user.save()
                    zonal_sales_manager_personal_info = ZonalSalesManagerPersonalInfo(
                        custom_user_id=user,
                        full_name=full_name,
                        mobile=mobile,
                        email=email,
                        dob=dob,
                        reporting_manager=reporting_manager,
                        employee_id=employee_id,
                        current_address=current_address,
                        permanent_address=permanent_address,
                        created_by=created_by_admin,
                        updated_by=updated_by_admin
                    )
                    zonal_sales_manager_personal_info.save()
                    for mapping in work_info_mappings:
                        zonal_sales_manager_work_info = ZonalSalesManagerWorkInfo(
                            zonal_sales_manager=zonal_sales_manager_personal_info,
                            date_of_joining=date_of_joining,
                            status=status,
                            
                            product_id=mapping.get('product_id'),
                            financial_institution_id=mapping.get('financial_institution_id'),
                            location_id=mapping.get('district_id')
                        )
                        zonal_sales_manager_work_info.save()
                        logger.info(f"ZonalSalesManagerWorkInfo created: {zonal_sales_manager_work_info.working_id}")

                elif role_value == 'loan_advisor':
                    user.save()
                    loan_advisor_personal_info = LoanAdvisorPersonalInfo(
                        custom_user_id=user,
                        full_name=full_name,
                        mobile=mobile,
                        email=email,
                        dob=dob,
                        reporting_manager=reporting_manager,
                        employee_id=employee_id,
                        current_address=current_address,
                        permanent_address=permanent_address,
                        profile_photo_url=profile_photo_url,
                        created_by=created_by_admin,
                        updated_by=updated_by_admin
                    )
                    loan_advisor_personal_info.save()
                    for mapping in work_info_mappings:
                        print(mapping.get('district_id'), 'district_id')
                        try:
                            product = AdminProductMasterModel.objects.get(product_id=mapping.get('product_id')) if mapping.get('product_id') else None
                            financial_institution = AdminFinancialInstitutionModel.objects.get(financial_institution_id=mapping.get('financial_institution_id')) if mapping.get('financial_institution_id') else None
                            location = District.objects.get(district_id=mapping.get('district_id')) if mapping.get('district_id') else None
                            loan_advisor_work_info = LoanAdvisorWorkInfo(
                                loan_advisor_id=loan_advisor_personal_info.loan_advisor_id,
                                date_of_joining=date_of_joining,
                                status=status,
                                
                                product=product,
                                financial_institution=financial_institution,
                                location=location
                            )
                            loan_advisor_work_info.save()
                            logger.info(f"LoanAdvisorWorkInfo created: {loan_advisor_work_info.working_id}")
                        except Exception as e:
                            logger.error(f"Error creating LoanAdvisorWorkInfo: {str(e)}")
                            raise

                # cache_key = f"user_temp_password_{user.Customuser_id}"
                # cache.set(cache_key, password, timeout=3600)
                # logger.info(f"Temporary password stored in database cache for user: {user.email}")

                # __________________________________________________ for smtp handling and creation customer welcome email error logs _______________________________________

                # try:
                #     if role_value == 'customer':
                #         user_full_name = f"{first_name} {last_name}"
                #         subject = "Your Login Credentials"
                #         context = {
                #             'user_full_name': user_full_name,
                #             'email': email,
                #             'password': password,
                #         }
                #         template_path = 'welcome_message_with_login_credentials.html'
                #     else:
                #         # Employee roles
                #         # user_full_name = full_name or f"{first_name} {last_name}"
                #         # subject = "Welcome to the Team - Your Login Credentials"
                #         # context = {
                #         #     'user_full_name': user_full_name,
                #         #     'email': email,
                #         #     'password': password,
                #         #     'role': role_value,
                #         # }
                #         # template_path = 'employee/welcome_employee_credentials.html'  
                #         pass

                #     try:
                #         html_content = render_to_string(template_path, context)
                #     except TemplateDoesNotExist as template_error:
                #         logger.error(f"Template not found at '{template_path}': {str(template_error)}")
                #         raise serializers.ValidationError(f"Email template not found: {str(template_error)}")
                #     except Exception as template_render_error:
                #         logger.error(f"Error rendering template '{template_path}': {str(template_render_error)}", exc_info=True)
                #         raise serializers.ValidationError(f"Error rendering email template: {str(template_render_error)}")

                #     # Call the utility function to send email and handle logging
                #     CustomerWelcomeEmailService.send_welcome_email(
                #         subject=subject,
                #         html_content=html_content,
                #         recipient_email=email,
                #         sender_email=settings.EMAIL_HOST_USER,
                #         mobile_number=phone_number
                #     )

                # except serializers.ValidationError:
                #     # Re-raise validation errors to fail the transaction
                #     raise
                # except Exception as e:
                #     logger.error(f"Unexpected error in email sending process for {email}: {str(e)}", exc_info=True)
                #     # Not raising an error to allow user creation to complete
                # logger.info(f"User created: {user.email}, ID: {user.Customuser_id}")
                # return user

                # ----------------------------------------------------------- Normal Flow of sending emails -----------------------------------------------------

                try:
                    user_full_name = f"{first_name} {last_name}" if role_value == 'customer' else full_name or f"{first_name} {last_name}"
                    subject = "Your Login Credentials"
                    context = {
                        'user_full_name': user_full_name,
                        'email': email,
                        'password': password,
                    }
                    try:
                        html_content = render_to_string('welcome_message_with_login_credentials.html', context)
                        
                    except TemplateDoesNotExist as template_error:
                        logger.error(f"Template not found at 'smtp_handling/welcome_message_with_login_credentials.html': {str(template_error)}")
                        raise serializers.ValidationError(f"Email template not found: {str(template_error)}")
                    except Exception as template_render_error:
                        logger.error(f"Error rendering template 'smtp_handling/welcome_message_with_login_credentials.html': {str(template_render_error)}", exc_info=True)
                        raise serializers.ValidationError(f"Error rendering email template: {str(template_render_error)}")
 
                    try:
                        email_message = EmailMultiAlternatives(
                            subject,
                            "Please view this email in an HTML-compatible email client.",
                            settings.EMAIL_HOST_USER,
                            [email]
                        )
                        email_message.attach_alternative(html_content, "text/html")
                        email_message.send()
                        logger.info(f"Login credentials email successfully sent to {email}")
                    except smtplib.SMTPException as smtp_error:
                        logger.error(f"SMTP error while sending email to {email}: {str(smtp_error)}", exc_info=True)
                        # Not raising an error to allow user creation to complete
                    except Exception as email_error:
                        logger.error(f"Unexpected error sending email to {email}: {str(email_error)}", exc_info=True)
                        # Not raising an error to allow user creation to complete
 
                except serializers.ValidationError:
                    # Re-raise validation errors to fail the transaction
                    raise
                except Exception as e:
                    logger.error(f"Unexpected error in email sending process for {email}: {str(e)}", exc_info=True)
                    # Not raising an error to allow user creation to complete
                logger.info(f"User created: {user.email}, ID: {user.Customuser_id}")
                return user


        except IntegrityError as e:
            error_message = str(e)
            logger.error(f"IntegrityError during user creation: {error_message}", exc_info=True)
            
            # Determine which unique field caused the error
            if 'email' in error_message:
                return {"error": "Email already exists. Please use a different email."}
            elif 'phone_number' in error_message:
                return {"error": "Phone number already exists. Please use a different number."}
            elif 'pan' in error_message:
                return {"error": "PAN already exists. Please verify your PAN."}
            else:
                return {"error": "Duplicate entry exists. Please check your data."}
        except Exception as e:
            
            logger.error(f"Unexpected error during user creation: {str(e)}", exc_info=True)
            return {"error": "An unexpected error occurred while creating the user."}




class CustomUserSerializer(serializers.ModelSerializer):
    pan = serializers.SerializerMethodField()

    gender = serializers.SerializerMethodField()
    date_of_birth = serializers.SerializerMethodField()
    residency_city = serializers.SerializerMethodField()

    class Meta:
        model = Customuser
        fields = [
            'Customuser_id',
            'email',
            'first_name',
            'last_name',
            'phone_number',
            'is_verified',
            'pan',
            
            'gender',
            'date_of_birth',
            'residency_city',
        ]

    def get_customer(self, obj):
        """Helper to fetch Customer record"""
        return Customer.objects.filter(custom_user_id=obj).first()

    def get_pan(self, obj):
        customer = self.get_customer(obj)
        return customer.pan if customer else None



    def get_gender(self, obj):
        customer = self.get_customer(obj)
        return customer.gender if customer else None

    def get_date_of_birth(self, obj):
        customer = self.get_customer(obj)
        return customer.dob if customer else None

    def get_residency_city(self, obj):
        customer = self.get_customer(obj)
        return customer.residency_city if customer else None
    

class CustomerCreateByRoleSerializer(serializers.ModelSerializer):
    created_by = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    created_by_role = serializers.SlugRelatedField(
        slug_field="role",
        queryset=Role.objects.all(),
        required=False
    )
    password = serializers.CharField(write_only=True, required=False)

    class Meta: 
        model = Customer
        fields = [
            
            
            "customer_name",
            "dob",
            "age",
            "pan",
            "aadhar",
            "companyname",
            "phone_number",
            "email",
            "salary",
            "current_address",
            "permanent_address",
            "residency_city",
            "gender",
            "profile_photo_url",
            "created_at",
            "updated_at",
            
            "postal_code",
            "region",
            "legal_copy_status",
            "user_consent",
            "qualification",
            "designation",
            "marital_status",
            "employment_type",
            "created_by",
            "created_by_role",
            "number_of_years_at_city",
            "alternative_mobile_number",
            "experience",
            "password"
        ]

    def validate(self, data):
        """
        ✅ Pre-validate for duplicates before attempting database insert.
        """
        email = data.get('email')
        phone = data.get('phone_number')
        pan = data.get('pan')

        errors = {}

        # 🔹 Check if email already exists
        if email and Customuser.objects.filter(email=email).exists():
            errors['email'] = 'This email is already registered. Please use a different email.'

        # 🔹 Check if phone number already exists
        if phone and Customuser.objects.filter(phone_number=phone).exists():
            errors['phone_number'] = 'This phone number is already registered. Please use a different number.'

        # 🔹 Check if PAN already exists
        if pan and Customer.objects.filter(pan=pan).exists():
            errors['pan'] = 'This PAN number is already registered with another customer.'

        if errors:
            raise serializers.ValidationError(errors)

        return data

    def create(self, validated_data):
        email = validated_data.get('email')
        phone = validated_data.get('phone_number')

        # ✅ Default password = phone number
        password = validated_data.pop('password', phone)
        if not password:
            raise serializers.ValidationError("Phone number is required to set default password.")

        # ✅ Extract creator info
        created_by = validated_data.pop('created_by', None)
        created_by_role = validated_data.pop('created_by_role', None)

        # ✅ Always set customer role for the new user
        customer_role_instance, _ = Role.objects.get_or_create(role='customer')

        try:
            # ✅ Create Customuser (Customer's login user)
            custom_user = Customuser.objects.create(
                email=email,
                phone_number=phone,
                first_name=validated_data.get('customer_name', '').split(' ')[0],
                last_name=validated_data.get('customer_name', '').split(' ')[-1],
                role=customer_role_instance,
                is_verified=True,
                is_active=True,
            )
            custom_user.set_password(password)
            custom_user.save()

            # ✅ Create Customer record
            customer = Customer.objects.create(
                custom_user_id=custom_user,
                created_by=created_by,
                created_by_role=created_by_role,
                **validated_data
            )

            return customer

        except IntegrityError as e:
            # In case of race conditions or DB-level uniqueness failures
            error_message = str(e)
            if 'email' in error_message:
                raise serializers.ValidationError({"email": "Email already exists. Please use a different one."})
            elif 'phone_number' in error_message:
                raise serializers.ValidationError({"phone_number": "Phone number already exists. Please use a different one."})
            elif 'pan' in error_message:
                raise serializers.ValidationError({"pan": "PAN already exists. Please use a different one."})
            else:
                raise serializers.ValidationError({"error": "Duplicate entry. Please verify your details and try again."})


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()

class ForgotPasswordRequestSerializer(serializers.ModelSerializer):
    token_expiry = serializers.SerializerMethodField()  # Dynamic field for expiry

    class Meta:
        model = ForgotPasswordRequestModel
        fields = '__all__'  # Includes the new method field
        read_only_fields = (
            'request_id', 'token', 'email_sent_status',
            'verification_status', 'password_reset_status', 'failure_message',
            'created_at', 'updated_at'
        )  # Removed token_expiry from read_only (it's now method field)

    def get_token_expiry(self, obj):
        """
        Returns computed expiry from JWT.
        """
        return obj.get_token_expiry()
    

class ForgetPasswordTokenSerializer(serializers.Serializer):
    token = serializers.CharField()



class UpdatePasswordSerializer(serializers.Serializer):
    
    new_password = serializers.CharField(required=True, min_length=6)


