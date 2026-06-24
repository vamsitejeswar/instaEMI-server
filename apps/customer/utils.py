
import logging,requests,os,uuid

from django.db.models import Q
from django.db import transaction,IntegrityError

from apps.admins.models.admin_models import AdminCompanyModel

from apps.customer.models.customer_models import (
    CustomerCibilCheckHistory,
    ApplicationDocuments,
    DocumentProcessingTracking,
    CustomerApplicationsModel
)
from apps.authentication.serializers.authentication_serializer import (
    RegisterWithoutEmailVerificationSerializer,
    CustomUserSerializer
)
from apps.authentication.models.user_model import Customuser
from apps.customer.models.customer_models import Customer
from django.core.mail import send_mail
from django.conf import settings    
from datetime import datetime
from django.utils import timezone
from django.apps import apps

import logging
logger = logging.getLogger(__name__)


class ExistingCustomerCheckService:
    @staticmethod
    def is_existing_customer(phone_number, pan=None, email=None, purpose='application'):
        """
        Check if a customer exists based on phone number and optionally PAN.
        If a customer is found with the phone number but the PAN does not match, return a specific error.
        """
        print(f"DEBUG: Checking for existing customer with phone_number={phone_number}, pan={pan}, email={email}, purpose={purpose}")
        
        if not phone_number:
            logger.warning("Missing required field for customer check: phone_number")
            print("DEBUG: Missing phone_number in is_existing_customer")
            return {'exists': False, 'customer': None, 'message': 'Phone number is required', 'code': 400}

        try:
            query = Q(phone_number=phone_number)
            customer = Customer.objects.filter(query).first()
            
            if customer:
                print(f"DEBUG: Found customer with ID={customer.customer_id}, phone_number={phone_number}, PAN={customer.pan}")
                if pan and customer.pan != pan:
                    logger.warning(f"PAN mismatch for phone_number={phone_number}: provided PAN={pan}, customer PAN={customer.pan}")
                    print(f"DEBUG: PAN mismatch: provided PAN={pan}, customer PAN={customer.pan}")
                    return {
                        'exists': False,
                        'customer': None,
                        'message': f'Customer exists with phone number {phone_number} but provided PAN ({pan}) does not match customer PAN ({customer.pan})',
                        'code': 400
                    }
                logger.info(f"Existing customer found: ID={customer.customer_id}, Phone={phone_number}, PAN={pan if pan else 'Not provided'}")
                print(f"DEBUG: Customer exists: ID={customer.customer_id}, Phone={phone_number}, PAN={pan if pan else 'Not provided'}")
                return {'exists': True, 'customer': customer, 'message': 'Customer exists', 'code': 200}
            else:
                logger.info(f"No customer found for Phone={phone_number}, PAN={pan if pan else 'Not provided'}")
                print(f"DEBUG: No customer found for Phone={phone_number}, PAN={pan if pan else 'Not provided'}")
                return {'exists': False, 'customer': None, 'message': 'New customer', 'code': 200}
        except Exception as e:
            logger.error(f"Error checking existing customer: {str(e)}", exc_info=True)
            print(f"DEBUG: Error in is_existing_customer: {str(e)}")
            return {'exists': False, 'customer': None, 'message': 'Internal error during customer check', 'code': 500}


class UserUtilityService:
    @staticmethod
    def _prepare_register_data(data, purpose, history_id=None):
        print(f"DEBUG: Preparing register data with data: {data}, purpose: {purpose}, history_id: {history_id}")
        """
        Prepare registration data based on purpose using phone number or history_id from data.
        """
        phone_number = data.get('phone_number')
        if not phone_number and purpose != "credit_score":
            print(f"DEBUG: Phone number is required for data preparation")
            return {"error": "Phone number is required for data preparation"}

        try:
            with transaction.atomic():
                if purpose == "application":
                    application = CustomerApplicationsModel.objects.filter(phone_number=phone_number).order_by('-created_at').first()
                    if not application:
                        print(f"DEBUG: No application found for phone_number: {phone_number}")
                        return {"error": "No application found for provided phone number"}

                    company_name = None
                    if application.current_company:
                        company_name_obj = AdminCompanyModel.objects.filter(company_id=application.current_company).first()
                        company_name = company_name_obj.company_name if company_name_obj else application.other_current_company
                    else:
                        company_name = application.other_current_company

                    return {
                        'role': 'customer',
                        'email': application.email,
                        'phone_number': application.phone_number,
                        'first_name': application.first_name.strip(),
                        'last_name': application.last_name,
                        'password': "123456",
                        'dob': application.dob,
                        'pan': application.pan,
                        'salary': application.monthly_net_income,
                        'age': UserUtilityService._calculate_age(application.dob),
                        'companyname': company_name,
                        'current_address': application.street_address,
                        'residency_city': application.residence_city,
                        'gender': application.gender,
                        'postal_code': application.postal_code,
                        'region': str(application.region),
                        'legal_copy_status': application.legal_copy_status,
                        'user_consent': application.user_consent
                    }

                elif purpose == "credit_score":
                    credit_history = CustomerCibilCheckHistory.objects.filter(
                        customer_cibil_check_history_id=history_id
                    ).first() if history_id else CustomerCibilCheckHistory.objects.filter(
                        mobile_number=phone_number
                    ).order_by('-created_at').first()
                    if not credit_history:
                        print(f"DEBUG: No credit history found for phone_number: {phone_number} or history_id: {history_id}")
                        return {"error": "No credit history found for provided phone number or history ID"}

                    return {
                        'role': 'customer',
                        'email': credit_history.email,
                        'phone_number': credit_history.mobile_number,
                        'first_name': credit_history.first_name.strip() if credit_history.first_name else None,
                        'last_name': credit_history.last_name,
                        'password': '123456',
                        'dob': credit_history.dob,
                        'pan': credit_history.pan,
                        'salary': None,
                        'age': UserUtilityService._calculate_age(credit_history.dob) if credit_history.dob else None,
                        'companyname': None,
                        'street_address': credit_history.street_address,
                        'residency_city': credit_history.city,
                        'gender': credit_history.gender,
                        'postal_code': credit_history.pincode,
                        'region': str(credit_history.region_code) if credit_history.region_code else None,
                        'legal_copy_status': credit_history.legal_copy_status,
                        'user_consent': credit_history.consent_for_data_sharing
                    }

                else:
                    print(f"DEBUG: Invalid purpose: {purpose}")
                    return {"error": f"Invalid purpose: {purpose}"}

        except Exception as e:
            print(f"DEBUG: Error preparing register data: {str(e)}")
            return {"error": "Internal error during data preparation"}
        
        
    @staticmethod
    def _create_new_user(register_data):
        """
        Create a new user using RegisterWithoutEmailVerificationSerializer.
        Returns either the user instance or a dictionary with an error key.
        """
        try:
            with transaction.atomic():
                # Calculate age if DOB is provided
                if register_data.get('dob') and not register_data.get('age'):
                    register_data['age'] = UserUtilityService._calculate_age(register_data['dob'])

      

                serializer = RegisterWithoutEmailVerificationSerializer(data=register_data)

                if serializer.is_valid():
                    try:
                        user = serializer.save()
                        # Check type before logging
                        if hasattr(user, "Customuser_id"):
                            logger.info(f"New user created: {user.Customuser_id}")
                        else:
                            logger.warning(f"Serializer save returned non-model object: {user}")
                        # Return the user instance
                        return user
                    except IntegrityError as e:
                        error_message = str(e)
                        logger.error(f"IntegrityError during user creation: {error_message}", exc_info=True)

                        # Determine which unique field caused the error
                        if "email_key" in error_message:
                            return {"error": f"Email '{register_data.get('email')}' already exists."}
                        elif "phone_number_key" in error_message:
                            return {"error": f"Phone number '{register_data.get('phone_number')}' already exists."}
                        elif "pan_key" in error_message:
                            return {"error": f"PAN '{register_data.get('pan')}' already exists."}
                        else:
                            return {"error": "Duplicate entry exists. Please check your data."}

                else:
                    # Serializer validation failed
                    logger.error(f"Serializer validation errors: {serializer.errors}")
                    return {"error": serializer.errors}

        except Exception as e:
            logger.error(f"Unexpected error creating user: {str(e)}", exc_info=True)
            return {"error": f"Unexpected error: {str(e)}"}



    @staticmethod
    def _calculate_age(dob):
        """
        Calculate age from date of birth.
        """
        if not dob:
            return None
        try:
            today = datetime.now().date()
            dob_date = datetime.strptime(str(dob), '%Y-%m-%d').date()
            age = today.year - dob_date.year - ((today.month, today.day) < (dob_date.month, dob_date.day))
            return str(age)  # Convert to string to match Customer model schema
        except ValueError as e:
            logger.error(f"Error calculating age from dob {dob}: {str(e)}")
            return None

    @staticmethod
    def _send_login_credentials(user, password):
        """
        Send login credentials to the user via email.
        """
        try:
            subject = "Your Wealthhunt Account Login Credentials"
            message = (
                f"Dear {user.first_name} {user.last_name},\n\n"
                f"Your account has been successfully created. Below are your login credentials:\n\n"
                f"Email: {user.email}\n"
                f"Temporary Password: {password}\n\n"
                f"Please use these credentials to log in and change your password at your earliest convenience.\n\n"
                f"Best regards,\nWealthhunt Team"
            )
            from_email = settings.DEFAULT_FROM_EMAIL
            recipient_list = [user.email]

            send_mail(
                subject=subject,
                message=message,
                from_email=from_email,
                recipient_list=recipient_list,
                fail_silently=False,
            )
            logger.info(f"Login credentials sent to {user.email}")
            return True
        except Exception as e:
            logger.error(f"Failed to send login credentials to {user.email}: {str(e)}")
            return False

    @staticmethod
    def _link_user_to_model(client_key, user, purpose):
        """
        Link the user to the purpose-specific model (CustomerApplicationsModel or CustomerCibilCheckHistory).
        """
        try:
            with transaction.atomic():
                customer = Customer.objects.get(custom_user_id=user.Customuser_id)
                
                
                if purpose == "application":
                    application = CustomerApplicationsModel.objects.filter(
                        phone_number=customer.phone_number
                    ).order_by('-created_at').first()

                    # Link application to customer if not already linked
                    application.customer_id = customer
                    application.save()

                    # Determine company name
                    if application.current_company:
                        company_name = AdminCompanyModel.objects.get(
                            company_id=application.current_company
                        ).company_name
                    else:
                        company_name = application.other_current_company

                    # Determine salary
                    if application.monthly_net_income:
                        salary = application.monthly_net_income
                    elif application.company_latest_year_profit:
                        salary = (application.company_latest_year_profit) // 12
                    else:
                        salary = None

                    # 🔹 Always update company name and salary
                    customer.companyname = company_name or customer.companyname
                    customer.salary = salary or customer.salary

                    # 🔹 Always update employment type and experience if available

                    if application.employment_type:                        
                        customer.employment_type = application.employment_type

                    if application.experience is not None:
                        customer.experience = application.experience

                    # Save all updates
                    customer.save()
                    logger.info(f"Linked customer {customer.customer_id} to application for client_key: {client_key}")
                elif purpose == "credit_score":
                    credit_history = CustomerCibilCheckHistory.objects.filter(mobile_number = customer.phone_number).order_by('-created_at').first()
                    credit_history.customer_id = customer
                    credit_history.save()
                    logger.info(f"Linked customer {customer.customer_id} to credit score history for client_key: {client_key}")
                else:
                    return {"success": False, "error": f"Invalid purpose: {purpose}"}
                return {"success": True}
        except (Customer.DoesNotExist, CustomerApplicationsModel.DoesNotExist, CustomerCibilCheckHistory.DoesNotExist) as e:
            logger.error(f"Error linking user to model: {str(e)}")
            return {"success": False, "error": str(e)}
        except Exception as e:
            logger.error(f"Unexpected error linking user to model: {str(e)}")
            return {"success": False, "error": str(e)}
        


def get_past_three_months_payslips():
    """Get past 3 months payslip keys"""
    today = timezone.now()
    month_names = ['january', 'february', 'march', 'april', 'may', 'june', 
                   'july', 'august', 'september', 'october', 'november', 'december']
    current_month = today.month
    current_year = today.year
    payslip_keys = []
    
    for i in range(1, 4):
        prev_month = current_month - i
        prev_year = current_year
        if prev_month <= 0:
            prev_month += 12
            prev_year -= 1
        month_name = month_names[prev_month - 1]
        key = f"{month_name}_payslip"
        payslip_keys.append(key)
    
    return payslip_keys



class UserUtils:
    """
    Utility class to resolve Customuser and profile details
    from a given personal_id (created_by / modified_by fields).
    """

    # Role → (app_label, ModelName, id_field, name_field, fk_field)
    ROLE_MODEL_MAP = {
        "admin": ("admins", "AdminPersonalInfo", "admin_id", "full_name", "custom_user_id"),
        "customer": ("customer", "Customer", "customer_id", "customer_name", "custom_user_id"),
        "loan_advisor": ("loan_advisor", "LoanAdvisorPersonalInfo", "loan_advisor_id", "full_name", "custom_user_id"),
        "bank_coordinator": ("bank_coordinator", "BankCoordinatorPersonalInfo", "coordinator_id", "full_name", "custom_user_id"),
        "credit_manager": ("credit_manager", "CreditManagerPersonalInfo", "credit_manager_id", "full_name", "custom_user_id"),
        "executive": ("executive", "ExecutivePersonalInfo", "executive_id", "full_name", "custom_user_id"),
        "process_associate": ("process_associate", "ProcessAssociatePersonalInfo", "associate_id", "full_name", "custom_user_id"),
        "regional_sales_manager": ("regional_sales_manager", "RegionalSalesManagerPersonalInfo", "regional_sales_manager_id", "full_name", "custom_user_id"),
        "sales_manager": ("national_sales_manager", "NationalSalesManagerPersonalInfo", "national_sales_manager_id", "full_name", "custom_user_id"),
        "zonal_sales_manager": ("zonal_sales_manager", "ZonalSalesManagerPersonalInfo", "zonal_sales_manager_id", "full_name", "custom_user_id"),
    }

    @classmethod
    def get_user_details(cls, personal_id):
        """
        Given a personal_id, return standardized user details.
        """
        if not personal_id:
            return None

        try:
            for role, (app_label, model_name, id_field, name_field, fk_field) in cls.ROLE_MODEL_MAP.items():
                Model = apps.get_model(app_label, model_name)
                profile = Model.objects.filter(**{id_field: personal_id}).select_related(fk_field).first()
                if profile:
                    user = getattr(profile, fk_field, None)
                    if not user:
                        return None

                    return {
                        "customuser_id": str(user.Customuser_id),
                        "email": user.email,
                        "name": user.get_full_name() or user.username,
                        "role": role,
                        "personal_id": getattr(profile, id_field, None),
                        "full_name": getattr(profile, name_field, None),
                    }

            return None
        except Exception as e:
            print(f"[UserUtils] Error resolving user for personal_id={personal_id}: {str(e)}")
            return None

class EMailContent:
    @staticmethod
    def contact_us_email_content_for_advisor(instance):
        return f"""

                You have received a new contact request from a potential customer on InstaEMI.

                Here are the details:

                Name       : {instance.name}
                Email      : {instance.email}
                Phone      : {instance.phone or 'N/A'}
                Message    : {instance.message or 'No message provided'}

                Please follow up with them at your earliest convenience.

                Thank you,
                InstaEMI Team
    """
    @staticmethod
    def contact_us_email_content_for_customer(instance):
        return f"""
                Hello {instance.name},

                Thank you for showing interest in InstaEMI. We have received your message and one of our loan advisors
                will get in touch with you shortly.

                Your Message:
                {instance.message or 'No message provided'}

                We’re excited to help you explore our services!

                Best regards,
                InstaEMI Team
    """



class CustomUserService:
    @staticmethod
    def get_user_by_phone_pan_email(phone_number: str = None, pan: str = None, email: str = None):
        print(f"Verifying user with phone: {phone_number}, PAN: {pan}, email: {email}")
        try:
            # Case 1: At least one parameter must be provided
            if not (phone_number or pan or email):
                return {
                    "status": "error",
                    "message": "At least one of phone number, PAN, or email must be provided"
                }

            # Case 2: All three provided (phone, PAN, and email)
            if phone_number and pan and email:
                user_by_all = Customer.objects.filter(phone_number=phone_number, pan=pan, email=email).first()
                if user_by_all:
                    customuser = Customuser.objects.get(Customuser_id=user_by_all.custom_user_id.Customuser_id)
                    if not customuser:
                        return {
                            "status": "error",
                            "message": f"No Customuser found for customer with custom_user_id {user_by_all.custom_user_id}"
                        }
                    serializer = CustomUserSerializer(customuser)
                    return {
                        "status": "success",
                        "message": "User verified successfully with phone, PAN, and email",
                        "data": serializer.data
                    }

                # Check for partial matches
                user_by_phone = Customer.objects.filter(phone_number=phone_number).first()
                user_by_pan = Customer.objects.filter(pan=pan).first()
                user_by_email = Customer.objects.filter(email=email).first()

                # All exist but don't match the same user
                if user_by_phone and user_by_pan and user_by_email:
                    if user_by_phone != user_by_pan or user_by_phone != user_by_email or user_by_pan != user_by_email:
                        return {
                            "status": "partial_match",
                            "message": "User exists with given phone, PAN, and email separately, but they belong to different users"
                        }

                # Check individual mismatches
                mismatch_messages = []
                if user_by_phone and (not user_by_pan and not user_by_email):
                    mismatch_messages.append(f"User exists with phone {phone_number}, but PAN and email do not match")
                if user_by_pan and (not user_by_phone and not user_by_email):
                    mismatch_messages.append(f"User exists with PAN {pan}, but phone and email do not match")
                if user_by_email and (not user_by_phone and not user_by_pan):
                    mismatch_messages.append(f"User exists with email {email}, but phone and PAN do not match")
                if user_by_phone and user_by_pan and not user_by_email:
                    if user_by_phone != user_by_pan:
                        mismatch_messages.append(f"User exists with phone {phone_number} and PAN {pan} separately, but they belong to different users")
                    else:
                        mismatch_messages.append(f"User exists with phone {phone_number} and PAN {pan}, but email {email} does not match")
                if user_by_phone and user_by_email and not user_by_pan:
                    if user_by_phone != user_by_email:
                        mismatch_messages.append(f"User exists with phone {phone_number} and email {email} separately, but they belong to different users")
                    else:
                        mismatch_messages.append(f"User exists with phone {phone_number} and email {email}, but PAN {pan} does not match")
                if user_by_pan and user_by_email and not user_by_phone:
                    if user_by_pan != user_by_email:
                        mismatch_messages.append(f"User exists with PAN {pan} and email {email} separately, but they belong to different users")
                    else:
                        mismatch_messages.append(f"User exists with PAN {pan} and email {email}, but phone {phone_number} does not match")

                if mismatch_messages:
                    return {
                        "status": "partial_match",
                        "message": "; ".join(mismatch_messages)
                    }

                return {
                    "status": "not_found",
                    "message": f"No user found with phone {phone_number}, PAN {pan}, and email {email}"
                }

            # Case 3: Only two parameters provided
            if phone_number and pan and not email:
                user_by_phone_pan = Customer.objects.filter(phone_number=phone_number, pan=pan).first()
                if user_by_phone_pan:
                    customuser = Customuser.objects.get(Customuser_id=user_by_phone_pan.custom_user_id.Customuser_id)
                    if not customuser:
                        return {
                            "status": "error",
                            "message": f"No Customuser found for customer with custom_user_id {user_by_phone_pan.custom_user_id}"
                        }
                    serializer = CustomUserSerializer(customuser)
                    return {
                        "status": "success",
                        "message": "User verified successfully with phone and PAN",
                        "data": serializer.data
                    }

                user_by_phone = Customer.objects.filter(phone_number=phone_number).first()
                user_by_pan = Customer.objects.filter(pan=pan).first()

                if user_by_phone and not user_by_pan:
                    return {
                        "status": "partial_match",
                        "message": f"User exists with phone {phone_number}, but PAN {pan} does not match"
                    }
                if user_by_pan and not user_by_phone:
                    return {
                        "status": "partial_match",
                        "message": f"User exists with PAN {pan}, but phone {phone_number} does not match"
                    }
                if user_by_phone and user_by_pan:
                    return {
                        "status": "partial_match",
                        "message": "User exists with given phone and PAN separately, but they belong to different users"
                    }
                return {
                    "status": "not_found",
                    "message": f"No user found with phone {phone_number} and PAN {pan}"
                }

            if phone_number and email and not pan:
                user_by_phone_email = Customer.objects.filter(phone_number=phone_number, email=email).first()
                if user_by_phone_email:
                    customuser = Customuser.objects.get(Customuser_id=user_by_phone_email.custom_user_id.Customuser_id)
                    if not customuser:
                        return {
                            "status": "error",
                            "message": f"No Customuser found for customer with custom_user_id {user_by_phone_email.custom_user_id}"
                        }
                    serializer = CustomUserSerializer(customuser)
                    return {
                        "status": "success",
                        "message": "User verified successfully with phone and email",
                        "data": serializer.data
                    }

                user_by_phone = Customer.objects.filter(phone_number=phone_number).first()
                user_by_email = Customer.objects.filter(email=email).first()

                if user_by_phone and not user_by_email:
                    return {
                        "status": "partial_match",
                        "message": f"User exists with phone {phone_number}, but email {email} does not match"
                    }
                if user_by_email and not user_by_phone:
                    return {
                        "status": "partial_match",
                        "message": f"User exists with email {email}, but phone {phone_number} does not match"
                    }
                if user_by_phone and user_by_email:
                    return {
                        "status": "partial_match",
                        "message": "User exists with given phone and email separately, but they belong to different users"
                    }
                return {
                    "status": "not_found",
                    "message": f"No user found with phone {phone_number} and email {email}"
                }

            if pan and email and not phone_number:
                user_by_pan_email = Customer.objects.filter(pan=pan, email=email).first()
                if user_by_pan_email:
                    customuser = Customuser.objects.get(Customuser_id=user_by_pan_email.custom_user_id.Customuser_id)
                    if not customuser:
                        return {
                            "status": "error",
                            "message": f"No Customuser found for customer with custom_user_id {user_by_pan_email.custom_user_id}"
                        }
                    serializer = CustomUserSerializer(customuser)
                    return {
                        "status": "success",
                        "message": "User verified successfully with PAN and email",
                        "data": serializer.data
                    }

                user_by_pan = Customer.objects.filter(pan=pan).first()
                user_by_email = Customer.objects.filter(email=email).first()

                if user_by_pan and not user_by_email:
                    return {
                        "status": "partial_match",
                        "message": f"User exists with PAN {pan}, but email {email} does not match"
                    }
                if user_by_email and not user_by_pan:
                    return {
                        "status": "partial_match",
                        "message": f"User exists with email {email}, but PAN {pan} does not match"
                    }
                if user_by_pan and user_by_email:
                    return {
                        "status": "partial_match",
                        "message": "User exists with given PAN and email separately, but they belong to different users"
                    }
                return {
                    "status": "not_found",
                    "message": f"No user found with PAN {pan} and email {email}"
                }

            # Case 4: Only one parameter provided
            if phone_number and not (pan or email):
                user_by_phone = Customer.objects.filter(phone_number=phone_number).first()
                if user_by_phone:
                    customuser = Customuser.objects.get(Customuser_id=user_by_phone.custom_user_id.Customuser_id)
                    if not customuser:
                        return {
                            "status": "error",
                            "message": f"No Customuser found for customer with custom_user_id {user_by_phone.custom_user_id}"
                        }
                    serializer = CustomUserSerializer(customuser)
                    return {
                        "status": "success",
                        "message": "User verified successfully with phone",
                        "data": serializer.data
                    }
                return {
                    "status": "not_found",
                    "message": f"No user found with phone {phone_number}"
                }

            if pan and not (phone_number or email):
                user_by_pan = Customer.objects.filter(pan=pan).first()
                if user_by_pan:
                    customuser = Customuser.objects.get(Customuser_id=user_by_pan.custom_user_id.Customuser_id)
                    if not customuser:
                        return {
                            "status": "error",
                            "message": f"No Customuser found for customer with custom_user_id {user_by_pan.custom_user_id}"
                        }
                    serializer = CustomUserSerializer(customuser)
                    return {
                        "status": "success",
                        "message": "User verified successfully with PAN",
                        "data": serializer.data
                    }
                return {
                    "status": "not_found",
                    "message": f"No user found with PAN {pan}"
                }

            if email and not (phone_number or pan):
                user_by_email = Customer.objects.filter(email=email).first()
                if user_by_email:
                    customuser = Customuser.objects.get(Customuser_id=user_by_email.custom_user_id.Customuser_id)
                    if not customuser:
                        return {
                            "status": "error",
                            "message": f"No Customuser found for customer with custom_user_id {user_by_email.custom_user_id}"
                        }
                    serializer = CustomUserSerializer(customuser)
                    return {
                        "status": "success",
                        "message": "User verified successfully with email",
                        "data": serializer.data
                    }
                return {
                    "status": "not_found",
                    "message": f"No user found with email {email}"
                }

        except Exception as e:
            return {
                "status": "error",
                "message": str(e)
            }
        

''' --------------------------------------------------------------------- new utility class to call external api for document processing 
both purposes loan advisor and customer uploaded documents '''

class UnifiedDocumentProcessingUtility:
    """
    Unified document processing utility with full structured logging.
    Handles both:
      - Customer documents (Payslip + Bank Statement)
      - Loan Advisor documents (Bank Statement + CIBIL)
    Silently skips unsupported documents and manages priorities dynamically.
    """

    BASE_URL = os.getenv("DOCUMENT_PROCESSING_API_BASE_URL")  # e.g., http://192.168.1.66:8001/api/v1
    CALLBACK_BASE_URL = os.getenv("CALLBACK_BACKEND_BASE_URL")  # e.g., http://192.168.1.66:8000
    CALLBACK_PATH = "/api/customer/document-processing-callback/"
    CALLBACK_URL = f"{CALLBACK_BASE_URL}{CALLBACK_PATH}"
    PROCESS_API_PATH = "/process-application-documents/"
    VALID_EXTENSIONS = {"jpg", "jpeg", "png", "pdf"}

    VALID_CUSTOMER_DOC_TYPES = {"payslip", "bank_statement"}
    VALID_ADVISOR_DOC_TYPES = {"bank_statement", "cibil"}

    # ------------------------------------------------------------------ #
    @staticmethod
    def filter_supported_documents(documents, is_advisor=False):
        """Filter supported documents silently, with detailed logs."""
        valid_set = (
            UnifiedDocumentProcessingUtility.VALID_ADVISOR_DOC_TYPES
            if is_advisor
            else UnifiedDocumentProcessingUtility.VALID_CUSTOMER_DOC_TYPES
        )

        logger.debug(f"[FILTER_START] AdvisorFlow={is_advisor}, ValidTypes={valid_set}")

        filtered = []
        for doc in documents:
            doc_type = getattr(doc, "customer_document_type", getattr(doc, "document_type", "")).lower()
            if any(v in doc_type for v in valid_set):
                logger.debug(f"[FILTER_KEEP] {doc_type}")
                filtered.append(doc)
            else:
                logger.info(f"[FILTER_SKIP] Unsupported doc type: '{doc_type}' (allowed={valid_set})")

        logger.info(f"[FILTER_RESULT] {len(filtered)}/{len(documents)} valid documents retained.")
        return filtered

    # ------------------------------------------------------------------ #
    @staticmethod
    def detect_document_types(documents):
        """Detect all document types and log them."""
        found_types = set()
        for doc in documents:
            doc_type = getattr(doc, "customer_document_type", getattr(doc, "document_type", "")).lower()
            if "payslip" in doc_type:
                found_types.add("payslip")
            elif "bank" in doc_type:
                found_types.add("bank_statement")
            elif "cibil" in doc_type:
                found_types.add("cibil")

        logger.info(f"[DETECT] Document types found: {found_types}")
        return found_types

    # ------------------------------------------------------------------ #
    @staticmethod
    def assign_priority(doc_type, all_types):
        """Determine priority dynamically and log the logic."""
        doc_type = doc_type.lower()

        if "payslip" in all_types and "bank_statement" in all_types:
            priority = 1 if "payslip" in doc_type else 2
        elif "bank_statement" in all_types and "cibil" in all_types:
            priority = 1 if "bank_statement" in doc_type else 2
        elif "payslip" in all_types:
            priority = 1
        elif "bank_statement" in all_types:
            priority = 1
        elif "cibil" in all_types:
            priority = 1
        else:
            priority = 3  # fallback

        logger.debug(f"[PRIORITY] doc_type={doc_type}, all_types={all_types}, assigned={priority}")
        return priority

    # ------------------------------------------------------------------ #
    @staticmethod
    def prepare_payload(document, all_types, customer_id=None, application_id=None, is_advisor=False, company_name=None):
        """Prepare payload and log all key attributes."""
        try:
            # Customer flow
            if hasattr(document, "customer_document_type"):
                doc_id = str(document.customer_document_id)
                doc_type = document.customer_document_type.lower()
                doc_url = document.customer_document_url.url
                doc_ext = document.customer_document_extention_type.lower()

                app_doc = ApplicationDocuments.objects.filter(document=document).first()
                if not app_doc:
                    logger.warning(f"[PREPARE_SKIP] No linked ApplicationDocument for {doc_id}")
                    return None

                customer_id = str(app_doc.customer.customer_id)
                application_id = str(app_doc.application.application_id)

            # Loan advisor flow
            else:
                doc_id = str(document.document_id)
                doc_type = document.document_type.lower()
                doc_url = document.document_url.url
                doc_ext = document.document_extension.lower()

                if not (customer_id and application_id):
                    logger.warning(f"[PREPARE_SKIP] Missing customer/application for {doc_id}")
                    return None

            if doc_ext not in UnifiedDocumentProcessingUtility.VALID_EXTENSIONS:
                logger.error(f"[PREPARE_ERROR] Invalid extension '{doc_ext}' for {doc_id}")
                return None

            priority = UnifiedDocumentProcessingUtility.assign_priority(doc_type, all_types)

            payload = {
                "document_id": doc_id,
                "application_id": str(application_id),
                "customer_id": str(customer_id),
                "document_type": doc_type,
                "document_url": doc_url,
                "document_extension": doc_ext,
                "priority": priority,
                "callback_url": UnifiedDocumentProcessingUtility.CALLBACK_URL,
            }

            # Include company_name for bank statements
            if doc_type in ['bank_statement', 'three_months_bank_statement'] and company_name:
                payload['company_name'] = company_name

            logger.info(f"[PREPARE_OK] doc_id={doc_id} | type={doc_type} | priority={priority} | company_name={company_name}")
            return payload

        except Exception as e:
            logger.exception(f"[PREPARE_EXCEPTION] Error preparing payload: {e}")
            return None

    # ------------------------------------------------------------------ #
    @staticmethod
    def send_to_external_api(payloads, application_id, customer_id):
        """Send request to unified API with robust logging."""
        if not payloads:
            logger.warning("[SEND_SKIP] No payloads to send.")
            return None

        api_url = f"{UnifiedDocumentProcessingUtility.BASE_URL}{UnifiedDocumentProcessingUtility.PROCESS_API_PATH}"
        headers = {"Content-Type": "application/json"}

        final_payload = {
            "application_id": str(application_id),
            "customer_id": str(customer_id),
            "callback_url": UnifiedDocumentProcessingUtility.CALLBACK_URL,
            "documents": payloads,
        }

        try:
            logger.info(f"[SEND_START] Sending {len(payloads)} doc(s) → {api_url}")
            response = requests.post(api_url, json=final_payload, headers=headers, timeout=90)
            print(response.json(),'response from document processing external api calling')

            if response.status_code == 202:
                print(f"[SEND_SUCCESS] API accepted payloads: {response.json()}")
                return response.json()
            else:
                logger.error(f"[SEND_FAIL] Code={response.status_code} | Body={response.text}")
                return None

        except Exception as e:
            logger.exception(f"[SEND_EXCEPTION] {e}")
            return None

    # ------------------------------------------------------------------ #
    @staticmethod
    def process_documents(documents, customer_id=None, application_id=None, is_advisor=False, company_name=None):
        """
        Unified entry point for processing:
        """
        logger.info(
            f"[PROCESS_START] TotalDocs={len(documents)} | AdvisorFlow={is_advisor} "
            f"| AppID={application_id} | CustID={customer_id} | CompanyName={company_name}"
        )

        # Step 1: Filter
        documents = UnifiedDocumentProcessingUtility.filter_supported_documents(documents, is_advisor)
        if not documents:
            logger.warning("[PROCESS_END] No valid docs to process — all skipped.")
            return {"status": "skipped", "message": "No valid documents to process."}

        # Step 2: Detect
        all_types = UnifiedDocumentProcessingUtility.detect_document_types(documents)

        # Step 3: Prepare payloads
        payloads = []
        for doc in documents:
            # Use document-specific company_name if available (for advisor flow)
            doc_company_name = getattr(doc, 'company_name', company_name) if is_advisor else company_name
            payload = UnifiedDocumentProcessingUtility.prepare_payload(
                document=doc,
                all_types=all_types,
                customer_id=customer_id,
                application_id=application_id,
                is_advisor=is_advisor,
                company_name=doc_company_name,
            )
            if payload:
                payloads.append(payload)

        if not payloads:
            logger.warning("[PROCESS_END] No payloads prepared after filtering.")
            return {"status": "skipped", "message": "No valid payloads prepared."}

        # Step 4: Send & Track
        def execute():
            logger.debug("[PROCESS_COMMIT] Transaction committed, triggering API call.")
            api_response = UnifiedDocumentProcessingUtility.send_to_external_api(
                payloads=payloads,
                application_id=application_id,
                customer_id=customer_id,
            )

            if api_response:
                UnifiedDocumentProcessingUtility.store_tracking_information(api_response)
            else:
                logger.warning("[PROCESS_WARNING] API response was empty — no tracking created.")

            logger.info("[PROCESS_COMPLETE] Unified document processing finished.")
            return api_response

        return transaction.on_commit(execute)
    
    
    
    
  # ------------------------------------------------------------------ #
    @staticmethod
    def store_tracking_information(api_response):
        """Persist tracking info with logs for each job, including pending tasks and estimated time."""
        try:
            if not api_response:
                logger.warning("[TRACKING_SKIP] Empty API response.")
                return

            app_job = api_response.get("app_job", {})
            jobs = api_response.get("document_jobs", [])

            logger.info(f"[TRACKING_START] Total jobs received: {len(jobs)}")

            for job in jobs:
                try:
                    DocumentProcessingTracking.objects.create(
                        tracking_id=str(uuid.uuid4()),
                        job_id=job.get("job_id"),
                        document_id=job.get("document_id"),
                        document_type=job.get("document_type"),
                        document_extension=job.get("document_extension", None),
                        customer_id=str(app_job.get("customer_id")) if app_job.get("customer_id") else None,
                        application_id=str(app_job.get("application_id")) if app_job.get("application_id") else None,
                        callback_url=UnifiedDocumentProcessingUtility.CALLBACK_URL,
                        estimated_time_seconds=job.get("estimated_seconds", 0),
                        pending_tasks=job.get("pending_tasks", []),
                        status=job.get("status", "queued"),
                        priority=job.get("priority", 2),
                    )
                    logger.info(f"[TRACKING_OK] Job={job.get('job_id')} stored successfully with pending_tasks.")
                except Exception as e:
                    logger.exception(f"[TRACKING_ERROR] Failed to store job {job.get('job_id')}: {e}")
            logger.info("[TRACKING_END] All available jobs processed.")

        except Exception as e:
            logger.exception(f"[TRACKING_FATAL] Unexpected error: {e}")
 
 
 
 
 
# ---------------------------------------------------------- old utils for document processing external project calling ---------------------------------
class DocumentProcessingUtility:
    """
    Handles sending documents to external API and preparing payloads.
    Prioritizes payslips (priority 1) and bank statements (priority 2).
    """
    CALLBACK_PATH = "/api/customer/document-processing-callback/"
    CALLBACK_BASE_URL = os.getenv('CALLBACK_BACKEND_BASE_URL')
    CALLBACK_URL = f"{CALLBACK_BASE_URL}{CALLBACK_PATH}"

    @staticmethod
    def prepare_payloads(documents):
        """
        Prepare payloads for a list of CustomerDocument instances.

        Args:
            documents: List of CustomerDocument instances.

        Returns:
            list: List of payloads for API call or empty list if no valid documents.
        """
        payloads = []
        for doc in documents:
            doc_type = doc.customer_document_type.lower()
            priority = 1 if 'payslip' in doc_type else 2 if doc_type == 'three_months_bank_statement' else None

            if not priority:
                logger.info(
                    f"Skipping document {doc.customer_document_id} "
                    f"with type {doc.customer_document_type} "
                    "(not a payslip or bank statement)"
                )
                continue

            try:
                app_doc = ApplicationDocuments.objects.filter(document=doc).first()
                if not app_doc:
                    logger.error(f"No ApplicationDocuments for document {doc.customer_document_id}")
                    continue

                payload = {
                    "document_id": str(doc.customer_document_id),
                    "application_id": str(app_doc.application.application_id),
                    "customer_id": str(app_doc.customer.customer_id),
                    "document_type": doc.customer_document_type,
                    "document_url": doc.customer_document_url.url,
                    "document_extension": doc.customer_document_extention_type,
                    "priority": priority,
                    "callback_url": DocumentProcessingUtility.CALLBACK_URL
                }
                payloads.append(payload)
                logger.info(f"Prepared payload for document {doc.customer_document_id} with callback {DocumentProcessingUtility.CALLBACK_URL}")
            except Exception as e:
                logger.error(f"Error preparing payload for document {doc.customer_document_id}: {e}")
                continue

        return payloads

    @staticmethod
    def send_to_external_api(payloads):
        """
        Send document payloads to external API.

        Args:
            payloads: List of document payloads or single payload.

        Returns:
            dict: API response JSON or None if the request fails.
        """
        base_url = os.getenv('DOCUMENT_PROCESSING_API_BASE_URL')
        logger.debug(f"Using DOCUMENT_PROCESSING_API_BASE_URL: {base_url}")
        headers = {'Content-Type': 'application/json'}

        if not payloads:
            logger.warning("No payloads to send to external API")
            return None

        try:
            if len(payloads) == 1:
                api_url = f"{base_url}/documents/process/"
                payload = payloads[0]
                logger.info(f"Sending single document POST to {api_url} for {payload['document_id']}")
                response = requests.post(api_url, json=payload, headers=headers, timeout=60)
            else:
                api_url = f"{base_url}/documents/process/bulk/"
                payload = {"documents": payloads}
                logger.info(f"Sending bulk POST to {api_url} for {len(payloads)} documents")
                response = requests.post(api_url, json=payload, headers=headers, timeout=60)

            if response.status_code == 202:
                logger.info(f"Successfully queued documents: {response.json()}")
                return response.json()
            else:
                logger.error(f"API call failed: {response.status_code} - {response.text}")
                return None

        except Exception as e:
            logger.error(f"Error sending API request: {e}", exc_info=True)
            return None

    @staticmethod
    def process_documents(documents):
        """
        Process a list of documents by preparing payloads, sending to external API, and storing tracking information.

        Args:
            documents: List of CustomerDocument instances.

        Returns:
            dict: Dictionary containing processing_jobs list.
        """
        payloads = DocumentProcessingUtility.prepare_payloads(documents)
        if not payloads:
            logger.warning("No valid documents to process")
            return {"processing_jobs": []}

        def execute():
            api_response = DocumentProcessingUtility.send_to_external_api(payloads)
            processing_jobs = DocumentStatusCallbackUtility.store_tracking_information(api_response)
            return {"processing_jobs": processing_jobs}

        return transaction.on_commit(execute)


class DocumentStatusCallbackUtility:
    """
    Handles storing tracking information and updating job statuses from external API callbacks.
    """

    @staticmethod
    def store_tracking_information(api_response):
        """
        Store tracking information from API response in DocumentProcessingTracking model.

        Args:
            api_response: Response from the external API.

        Returns:
            list: List of processing job details.
        """
        processing_jobs = []
        print("Storing tracking information from API response:", api_response)
        if api_response and api_response.get('status') in ['success', 'partial_success']:
            for job in api_response.get('jobs', []):
                try:
                    app_doc = ApplicationDocuments.objects.get(
                        document__customer_document_id=job['document_id'],
                        application__application_id=job['application_id'],
                        customer__customer_id=job['customer_id']
                    )
                    DocumentProcessingTracking.objects.create(
                        tracking_id=uuid.uuid4(),
                        job_id=job['job_id'],
                        application_doc=app_doc,
                        status=job['status'],
                        estimated_time_seconds=job['estimated_time_seconds']
                    )
                    processing_jobs.append({
                        'job_id': job['job_id'],
                        'document_id': job['document_id'],
                        'application_id': job['application_id'],
                        'customer_id': job['customer_id'],
                        'application_doc_id': str(app_doc.application_doc_id),
                        'status': job['status'],
                        'estimated_time_seconds': job['estimated_time_seconds']
                    })
                except ApplicationDocuments.DoesNotExist:
                    logger.error(f"No ApplicationDocuments found for job {job['job_id']}")
                    continue
            if api_response.get('failed_documents'):
                logger.warning(f"Failed documents: {api_response['failed_documents']}")
        return processing_jobs

    
    
    @staticmethod
    def update_status_from_callback(payload):
        """
        Update DocumentProcessingTracking status from external callback.

        Args:
            payload: Callback payload containing job_id and status.

        Returns:
            dict: Result of the status update.
        """
        job_id = payload.get('job_id')
        new_status = payload.get('status', '').lower()

        if not job_id or new_status not in ['queued', 'processing', 'completed', 'failed']:
            logger.error(f"Invalid callback payload: {payload}")
            return {'status': 'error', 'message': 'Invalid data'}

        try:
            with transaction.atomic():
                tracking = DocumentProcessingTracking.objects.select_for_update().get(job_id=job_id)
                tracking.status = new_status
                tracking.save(update_fields=['status'])
                logger.info(f"Job {job_id} status updated to {new_status} via callback")
                return {
                    'status': 'success',
                    'job_id': str(tracking.job_id),
                    'application_doc_id': str(tracking.application_doc.application_doc_id),
                    'new_status': tracking.status
                }
        except DocumentProcessingTracking.DoesNotExist:
            logger.error(f"Tracking not found for job_id: {job_id}")
            return {'status': 'error', 'message': 'Job not found'}
        except Exception as e:
            logger.error(f"Callback update failed for job {job_id}: {e}")
            return {'status': 'error', 'message': str(e)}
        

class DocumentThroughLoanAdvisorProcessingUtility:
    """
    Handles sending documents to external API and preparing payloads.
    """
    CALLBACK_PATH = "/api/customer/bankstatement-processing-callback/"
    CALLBACK_BASE_URL = os.getenv('CALLBACK_BACKEND_BASE_URL')
    CALLBACK_URL = f"{CALLBACK_BASE_URL}{CALLBACK_PATH}"

    @staticmethod
    def get_callback_url():
        """
        Return the callback URL for external API.
        """
        return DocumentThroughLoanAdvisorProcessingUtility.CALLBACK_URL

    @staticmethod
    def prepare_payloads(documents, customer_id, application_id):
        """
        Prepare payloads for a list of CustomerDocumentsThroughLoanAdvisor instances.
        """
        payloads = []
        for doc in documents:
            if doc.document_type != 'three_months_bank_statement':
                logger.info(f"Skipping document {doc.document_id} with type {doc.document_type}")
                continue

            try:
                payload = {
                    "document_id": doc.document_id,
                    "customer_id": customer_id,
                    "application_id": application_id,
                    "document_type": doc.document_type,
                    "document_url": doc.document_url.url,
                    "document_extension": doc.document_extension,
                    "priority": 2,
                    "callback_url": DocumentThroughLoanAdvisorProcessingUtility.CALLBACK_URL
                }
                payloads.append(payload)
                logger.info(f"Prepared payload for document {doc.document_id}")
            except Exception as e:
                logger.error(f"Error preparing payload for document {doc.document_id}: {e}")
                continue

        return payloads

    @staticmethod
    def send_to_external_api(payloads):
        """
        Send document payloads to external API (no retry mechanism).
        """
        base_url = os.getenv('DOCUMENT_PROCESSING_API_BASE_URL')
        headers = {'Content-Type': 'application/json'}

        if not payloads:
            logger.warning("No payloads to send to external API")
            return None

        try:
            if len(payloads) == 1:
                api_url = f"{base_url}/documents/process/"
                payload = payloads[0]
                logger.info(f"Sending single document POST to {api_url} for {payload['document_id']}")
                response = requests.post(api_url, json=payload, headers=headers, timeout=60)
            else:
                api_url = f"{base_url}/documents/process/bulk/"
                payload = {"documents": payloads}
                logger.info(f"Sending bulk POST to {api_url} for {len(payloads)} documents")
                response = requests.post(api_url, json=payload, headers=headers, timeout=60)

            if response.status_code == 202:
                logger.info(f"Successfully queued documents: {response.json()}")
                return response.json()
            else:
                logger.error(f"API call failed: {response.status_code} - {response.text}")
                return None

        except Exception as e:
            logger.error(f"Error sending API request: {e}", exc_info=True)
            return None


        