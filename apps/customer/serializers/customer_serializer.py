from importlib.metadata import MetadataPathFinder
from rest_framework import serializers


from django.db import transaction,models
from django.utils.dateparse import parse_date
from apps.admins.models.admin_models import (
    AdminBankProductsModel, 
    AdminProductMasterModel,
    AdminCompanyModel,
    AdminPersonalInfo,
    District,
    ContactUsModel
)
from apps.customer.models.customer_models import (
    CustomerDocument,
    DocumentStatusHistory,
    CustomerCibilCheckHistory,
    CustomerCibilAssets,
    PayslipValidationResult,
    Customer,
    ApplicationDocuments,
    CustomerDocumentsThroughLoanAdvisor,
    DocumentProcessingTracking,
    CustomerApplicationsModel,
    ApplicationStatusHistoryModel,
    CustomerAppliedBanksModel,

    
    
)


from apps.admins.serializers.admin_serializers import (
    GetCardDetailsForAppliedBanksSerializer,
    GetAdminBankProductForLoanDetailsSerializer,
    GetLocationForWorkInfoSerializer,
    GetAdminProductForWorkInfoSerializer,

    
)
from apps.authentication.models.user_model import Role
from apps.loan_advisor.models.loan_advisor_models import LoanAdvisorPersonalInfo
from apps.process_associate.models.process_associate_models import ProcessAssociatePersonalInfo
from apps.executive.models.executive_models import ExecutivePersonalInfo
from apps.bank_coordinator.models.bank_coordinator_models import BankCoordinatorPersonalInfo


from apps.customer.utils import UserUtils
import logging
import os

logger = logging.getLogger(__name__)


class CustomerDocumentSerializer(serializers.ModelSerializer):
    document_file = serializers.FileField(write_only=True, required=False)

    class Meta:
        model = CustomerDocument
        fields = [
            'customer_document_id',
            'customer',
            'customer_document_url',
            'customer_document_type',
            'customer_document_extention_type',
            'created_at',
            'updated_at',
            'document_file'
        ]
        read_only_fields = [
            'customer_document_url', 
            'created_at', 
            'updated_at'
        ]

    def validate_document_file(self, value):
        """Validate file extension"""
        if value:
            ext = os.path.splitext(value.name)[1].lower()
            valid_extensions = [".jpg", ".jpeg", ".png", ".pdf"]
            if ext not in valid_extensions:
                raise serializers.ValidationError(
                    f"Unsupported file extension. Allowed: {', '.join(valid_extensions)}"
                )
        return value

class GetCustomerDetailsForLoansListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['customer_id','customer_name','pan','residency_city','phone_number']


ROLE_MODEL_MAP = {
        "admin": AdminPersonalInfo,
        "loan_advisor": LoanAdvisorPersonalInfo,

        
        "process_associate": ProcessAssociatePersonalInfo,
        "executive": ExecutivePersonalInfo,
        "bank_coordinator": BankCoordinatorPersonalInfo,
    }



class GetCustomerAppliedDocumentsSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    modified_by = serializers.SerializerMethodField()  # New field for modifier info

    class Meta:
        model = CustomerDocument
        fields = [
            'customer_document_id',
            'customer_document_url',
            'status',
            'created_at',
            'customer_document_type',
            'modified_by',
        ]

    def get_status(self, obj):
        """Fetch document status and rejection reason."""
        try:
            app_doc = ApplicationDocuments.objects.get(document=obj)
            status_data = {'status': app_doc.status}

            # If rejected or reupload, include latest reason
            if app_doc.status.lower() in ["rejected", "reupload"]:
                latest_history = (
                    DocumentStatusHistory.objects
                    .filter(application_document=app_doc)
                    .order_by('-created_at')
                    .first()
                )
                if latest_history:
                    status_data['rejection_reason'] = (
                        latest_history.modification_reason or "No reason provided"
                    )

            return status_data

        except ApplicationDocuments.DoesNotExist:
            return {"status": "not_submitted"}
        except Exception as e:
            logger.error(
                f"Error fetching document status for {obj.customer_document_id}: {e}",
                exc_info=True
            )
            return {"status": "error", "message": "Failed to fetch document status"}

    def get_modified_by(self, obj):
        """Fetch modifier info from the latest DocumentStatusHistory record."""
        try:
            app_doc = ApplicationDocuments.objects.filter(document=obj).first()
            if not app_doc:
                return None

            # Get the latest modification record
            latest_history = (
                DocumentStatusHistory.objects
                .filter(application_document=app_doc)
                .order_by('-created_at')
                .first()
            )
            if not latest_history:
                return None

            modified_by_id = latest_history.modified_by
            role_instance = latest_history.role  # ✅ already a Role instance

            return self.get_modified_by_info(modified_by_id, role_instance)

        except Exception as e:
            logger.error(
                f"Error fetching modified_by for document {obj.customer_document_id}: {e}",
                exc_info=True
            )
            return None

    def get_modified_by_info(self, modified_by_id, role_instance):
        """Fetch modifier name, email, mobile, and role dynamically."""
        try:


            if not (modified_by_id and role_instance):
                return None

            role_name = role_instance.role.lower().strip()
            model_class = ROLE_MODEL_MAP.get(role_name)

            if not model_class:
                return {
                    "id": modified_by_id,
                    "role": role_name,
                    "name": "Unknown",
                }

            # Try to find user in mapped model
            person = model_class.objects.filter(custom_user_id=modified_by_id).first()
            if not person:
                person = model_class.objects.filter(pk=modified_by_id).first()

            if person:
                return {
                    "id": modified_by_id,
                    "role": role_name,
                    "name": getattr(person, "full_name", "Unknown"),
                    "email": getattr(person, "email", None),
                    "mobile": getattr(person, "mobile", None),
                }

            return {"id": modified_by_id, "role": role_name, "name": "Unknown"}

        except Exception as e:
            logger.error(f"Error fetching modified_by info: {e}", exc_info=True)
            return None
        
class GetCustomerApplicationsSerializer(serializers.ModelSerializer):
    product_id = serializers.StringRelatedField()
    current_company = serializers.SerializerMethodField()

    class Meta:
        model = CustomerApplicationsModel
        fields = '__all__'

    def get_current_company(self, obj):
        
        if obj.current_company:
            try:
                company = AdminCompanyModel.objects.get(company_id=obj.current_company)
                return company.company_name
            except AdminCompanyModel.DoesNotExist:
                return None
        return None

class GetApplicationDocumentsDetailsForValidationApiSerializer(serializers.ModelSerializer):
    application = GetCustomerApplicationsSerializer(read_only=True)
    class Meta:
        model = ApplicationDocuments
        fields = [
            'application_doc_id', 
            'application', 
            'customer', 
            'document', 
            ]


class GetApplicationDocumentsSerializer(serializers.ModelSerializer):
    document_details = GetCustomerAppliedDocumentsSerializer(
        source='document', 
        read_only=True
    )
    
    class Meta:
        model = ApplicationDocuments
        fields = [
            'application_doc_id', 
            
            'all_documents_uploaded', 
            'created_at', 
            'updated_at',
            'document_details'
        ]


class CustomerAppliedBanksSerializer(serializers.ModelSerializer):
    bank_product = GetAdminBankProductForLoanDetailsSerializer(read_only=True)
    
    bank_product_id = serializers.PrimaryKeyRelatedField(
        queryset=AdminBankProductsModel.objects.all(),
        source='bank_product',
        write_only=True
    )

    class Meta:
        model = CustomerAppliedBanksModel
        fields = "__all__"




class GetCustomerAppliedBanksForApplicationsListSerializer(serializers.ModelSerializer):
    customer = GetCustomerDetailsForLoansListSerializer()
    applied_card = GetCardDetailsForAppliedBanksSerializer()

    class Meta:
        model = CustomerAppliedBanksModel
        fields = '__all__'

class CustomerApplicationsSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerApplicationsModel
        fields = "__all__"
        
        
        
class CustomerProfileSerializer(serializers.ModelSerializer):
  
   
    class Meta:
        model = Customer
        fields = '__all__'


class GetDocumentStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationDocuments
        fields = ['status']
 
# class GetCustomerAppliedDocumentsSerializer(serializers.ModelSerializer):
#     status = GetDocumentStatusSerializer(read_only=True,source='application_document')
#     class Meta:
#         model = CustomerDocument
#         fields = ['customer_document_id', 'customer_document_url', 'status','customer_document_type']
ROLE_MODEL_MAP = {
        "admin": AdminPersonalInfo,
        "loan_advisor": LoanAdvisorPersonalInfo,

        
        "process_associate": ProcessAssociatePersonalInfo,
        "executive": ExecutivePersonalInfo,
        "bank_coordinator": BankCoordinatorPersonalInfo,
    }



class GetCustomerAppliedDocumentsSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    modified_by = serializers.SerializerMethodField()  # New field for modifier info

    class Meta:
        model = CustomerDocument
        fields = [
            'customer_document_id',
            'customer_document_url',
            'status',
            'created_at',
            'customer_document_type',
            'modified_by',
        ]

    def get_status(self, obj):
        """Fetch document status and rejection reason."""
        try:
            app_doc = ApplicationDocuments.objects.get(document=obj)
            status_data = {'status': app_doc.status}

            # If rejected or reupload, include latest reason
            if app_doc.status.lower() in ["rejected", "reupload"]:
                latest_history = (
                    DocumentStatusHistory.objects
                    .filter(application_document=app_doc)
                    .order_by('-created_at')
                    .first()
                )
                if latest_history:
                    status_data['rejection_reason'] = (
                        latest_history.modification_reason or "No reason provided"
                    )

            return status_data

        except ApplicationDocuments.DoesNotExist:
            return {"status": "not_submitted"}
        except Exception as e:
            logger.error(
                f"Error fetching document status for {obj.customer_document_id}: {e}",
                exc_info=True
            )
            return {"status": "error", "message": "Failed to fetch document status"}

    def get_modified_by(self, obj):
        """Fetch modifier info from the latest DocumentStatusHistory record."""
        try:
            app_doc = ApplicationDocuments.objects.filter(document=obj).first()
            if not app_doc:
                return None

            # Get the latest modification record
            latest_history = (
                DocumentStatusHistory.objects
                .filter(application_document=app_doc)
                .order_by('-created_at')
                .first()
            )
            if not latest_history:
                return None

            modified_by_id = latest_history.modified_by
            role_instance = latest_history.role  # ✅ already a Role instance

            return self.get_modified_by_info(modified_by_id, role_instance)

        except Exception as e:
            logger.error(
                f"Error fetching modified_by for document {obj.customer_document_id}: {e}",
                exc_info=True
            )
            return None

    def get_modified_by_info(self, modified_by_id, role_instance):
        """Fetch modifier name, email, mobile, and role dynamically."""
        try:


            if not (modified_by_id and role_instance):
                return None

            role_name = role_instance.role.lower().strip()
            model_class = ROLE_MODEL_MAP.get(role_name)

            if not model_class:
                return {
                    "id": modified_by_id,
                    "role": role_name,
                    "name": "Unknown",
                }

            # Try to find user in mapped model
            person = model_class.objects.filter(custom_user_id=modified_by_id).first()
            if not person:
                person = model_class.objects.filter(pk=modified_by_id).first()

            if person:
                return {
                    "id": modified_by_id,
                    "role": role_name,
                    "name": getattr(person, "full_name", "Unknown"),
                    "email": getattr(person, "email", None),
                    "mobile": getattr(person, "mobile", None),
                }

            return {"id": modified_by_id, "role": role_name, "name": "Unknown"}

        except Exception as e:
            logger.error(f"Error fetching modified_by info: {e}", exc_info=True)
            return None



class GetCustomerCibilDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerCibilAssets
        fields = '__all__'


class GetCustomerProfileWithDocsAndCibilSerializer(serializers.ModelSerializer):
    applied_documents = GetCustomerAppliedDocumentsSerializer(many=True,read_only=True,source='documents')
    cibil_data = GetCustomerCibilDataSerializer(many=True,read_only=True,source='customer_cibil_assets')
   
    class Meta:
        model = Customer
        fields = '__all__'

class GetCustomerProfileSerializer(serializers.ModelSerializer):
    applied_documents = GetCustomerAppliedDocumentsSerializer(many=True,read_only=True,source='documents')
    
   
    class Meta:
        model = Customer
        fields = '__all__'

class ApplicationDocumentsSerializer(serializers.ModelSerializer):
    document_file = serializers.FileField(write_only=True, required=False)

    class Meta:
        model = ApplicationDocuments
        fields = [
            'application_doc_id',
            'application',
            'customer',
            'document',
            'status',
            'all_documents_uploaded',
            'created_at',
            'updated_at',
            'document_file'
        ]
        read_only_fields = ['created_at', 'updated_at']

class CustomerApplicationsSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerApplicationsModel
        fields = '__all__'

    def to_internal_value(self, data):
        data = data.copy()
        optional_fields = [
            'company_latest_year_profit',
            'company_latest_year_turn_over',
            'date_of_incorporation',
            'business_company_name',
            'business_company_pan_number',
            'business_type',
            'monthly_net_income',
            'current_company',
            'other_current_company',
            'existing_emi',
            'street_address',
            'postal_code',
            'region',
            'loan_purpose',
            'residency_type',
            'annual_net_income',
            'secured',
            'unsecured',
            'business_loan_type',
            'experience'
        ]
        for field in optional_fields:
            if data.get(field) == '':
                data[field] = None

        is_secured = data.get('secured_loan')
        is_unsecured = data.get('unsecured_loan')

        if is_secured is not None:
            if isinstance(is_secured, str):
                is_secured = is_secured.lower() in ('true', 't', '1', 'yes')
            data['secured'] = bool(is_secured)
            data['unsecured'] = not bool(is_secured)
        elif is_unsecured is not None:
            if isinstance(is_unsecured, str):
                is_unsecured = is_unsecured.lower() in ('true', 't', '1', 'yes')
            data['unsecured'] = bool(is_unsecured)
            data['secured'] = not bool(is_unsecured)

        return super().to_internal_value(data)

    def validate_product_id(self, value):
        try:
            if not AdminProductMasterModel.objects.filter(product_id=value.product_id).exists():
                logger.error(f"Product ID {value.product_id} does not exist")
                raise serializers.ValidationError('Invalid product ID.')
        except Exception as e:
            logger.error(f"Error validating product_id: {str(e)}")
            raise
        return value

    def validate_current_company(self, value):
        try:
            if value is None:
                if not self.initial_data.get("other_current_company"):
                    logger.error("current_company is missing and no other_current_company provided")
                    raise serializers.ValidationError(
                        "Either current_company or other_current_company is required."
                    )
                return value
            if not AdminCompanyModel.objects.filter(company_id=value).exists():
                logger.error(f"current_company {value} does not exist in AdminCompanyModel")
                raise serializers.ValidationError("Invalid current_company.")
        except serializers.ValidationError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error validating current_company: {str(e)}")
            raise serializers.ValidationError("Error while validating current_company.")
        return value
    
    def validate_gender(self, value):
        if value and value not in ['male', 'female', 'other']:
            logger.error(f"Invalid gender: {value}")
            raise serializers.ValidationError('Gender must be one of: Male, Female, Other')
        return value

    def validate_residency_type(self, value):
        if value and value not in ['other','company_provided','paying_guest/hotel','rented_with_family/stay_alone','owned_by_parents/siblings','owned_by_self/spouse']:
            logger.error(f"Invalid residency_type: {value}")
            raise serializers.ValidationError('Residency type must be one of: Owned, Rented, Company Provided, Living with Parents')
        return value

    def validate_employment_type(self, value):
        if value and value not in ['salaried', 'self_employed_business', 'self_employed_professional']:
            logger.error(f"Invalid employment_type: {value}")
            raise serializers.ValidationError('Employment type must be one of: Salaried, Self Employed Business, Self Employed Professional')
        return value

    def validate_property_type(self, value):
        if value and value not in ['apartment', 'independent_house', 'plot', 'commercial_building']:
            logger.error(f"Invalid property_type: {value}")
            raise serializers.ValidationError('Property type must be one of: Apartment, Independent House, Plot, Commercial Building')
        return value

    def validate_property_location(self, value):
        if value:
            try:
                if not District.objects.filter(district_id=value.district_id).exists():
                    logger.error(f"Invalid property_location: {value}")
                    raise serializers.ValidationError('Invalid property location.')
            except Exception as e:
                logger.error(f"Error validating property_location: {str(e)}")
                raise
        return value
    
    
    # def validate_property_location(self, value):
    #     """
    #     Validate property location
    #     """
    #     # ✅ SIMPLE FIX: Just return the value
    #     # DRF already handles FK validation
    #     return value
    
    # def to_internal_value(self, data):
    #     """Override to handle property_location properly"""
    #     # Log the incoming data for debugging
    #     logger.info(f"Validating property_location: {data.get('property_location')}")
        
    #     try:
    #         return super().to_internal_value(data)
    #     except Exception as e:
    #         logger.error(f"Error validating property_location: {e}")
    #         raise

    def validate(self, data):
        try:
            common_required_fields = [
                'first_name', 'last_name', 'phone_number', 'email',
                'residence_city', 'dob', 'pan', 'gender'
            ]
            for field in common_required_fields:
                if not data.get(field):
                    logger.error(f"Missing required field: {field}")
                    raise serializers.ValidationError({field: f'{field} is required.'})

            if len(data.get('pan', '')) != 10 or not data.get('pan').isalnum():
                logger.error(f"Invalid PAN: {data.get('pan')}")
                raise serializers.ValidationError({'pan': 'PAN must be 10 alphanumeric characters.'})

            if len(data.get('phone_number', '')) != 10 or not data.get('phone_number').isdigit():
                logger.error(f"Invalid phone number: {data.get('phone_number')}")
                raise serializers.ValidationError({'phone_number': 'Phone number must be 10 digits.'})

            legal_status = data.get('legal_copy_status')
            if isinstance(legal_status, str):
                if legal_status.lower() in ['true', 'accept', 'yes', '1']:
                    data['legal_copy_status'] = True
                elif legal_status.lower() in ['false', 'decline', 'no', '0']:
                    data['legal_copy_status'] = False
                else:
                    logger.error(f"Invalid legal_copy_status: {legal_status}")
                    raise serializers.ValidationError({'legal_copy_status': 'Invalid value for legal_copy_status. Must be boolean.'})

            secured = data.get('secured')
            unsecured = data.get('unsecured')
            if secured and unsecured:
                logger.error("Both secured and unsecured cannot be true")
                raise serializers.ValidationError({'secured': 'A loan cannot be both secured and unsecured.'})

            product_id = data.get('product_id')
            product = AdminProductMasterModel.objects.filter(product_id=product_id.product_id).first()
            if not product:
                logger.error(f"Product ID {product_id.product_id} not found")
                raise serializers.ValidationError({'product_id': 'Invalid product ID.'})

            product_name = product.product_name

            if str(product_id.product_id) == '3737da86-c187-45dc-a7b2-dc178628048a':  # Personal Loan
                required_fields = ['monthly_net_income', 'experience', 'loan_amount']
                current_company = data.get('current_company')
                other_company = data.get('other_current_company')
                if not current_company and not other_company:
                    logger.error("Both current_company and other_company are missing")
                    raise serializers.ValidationError({
                        'current_company': 'Either current_company or other_current_company is required for Personal Loan.'
                    })

                for field in required_fields:
                    if data.get(field) is None:
                        logger.error(f"Missing required field for Personal Loan: {field}")
                        raise serializers.ValidationError({field: f'{field} is required for Personal Loan.'})

                    

            elif str(product_id.product_id) in ['2d314b9e-8703-419a-a027-5f47cddb76e7', '1342ad87-bc48-4574-8c7c-9b613d035c87', 'f2133a7d-e417-4485-b94b-8b2741124603']:  # Home/Mortgage Loan or Credit Card
                if str(product_id.product_id) in ['2d314b9e-8703-419a-a027-5f47cddb76e7', '1342ad87-bc48-4574-8c7c-9b613d035c87']:  # Home/Mortgage Loan
                    required_fields = ['employment_type', 'property_type', 'property_location', 'property_value', 'loan_amount']
                    for field in required_fields:
                        if data.get(field) is None:
                            logger.error(f"Missing required field for Home/Mortgage Loan: {field}")
                            raise serializers.ValidationError({field: f'{field} is required for Home/Mortgage Loan.'})
                        if field == 'property_value' and not isinstance(data.get(field), (int, float)):
                            logger.error(f"Invalid property_value: {data.get(field)}")
                            raise serializers.ValidationError({'property_value': 'Property value must be a valid number.'})

                if data.get('employment_type') == 'salaried':
                    if data.get('annual_net_income') is None:
                        logger.error("Missing annual_net_income for Salaried employment type")
                        raise serializers.ValidationError({'annual_net_income': 'Annual net income is required for Salaried employment type.'})
                    if data.get('experience') is None:
                        logger.error("Missing experience for Salaried employment type")
                        raise serializers.ValidationError({'experience': 'Experience is required for Salaried employment type.'})
                    if not isinstance(data.get('experience'), int):
                        logger.error(f"Invalid experience for Salaried: {data.get('experience')}")
                        raise serializers.ValidationError({'experience': 'Experience must be a valid integer for Salaried employment type.'})

                elif data.get('employment_type') in ['self_employed_business', 'self_employed_professional']:
                    extra_required = ['company_latest_year_profit', 'company_latest_year_turn_over', 'date_of_incorporation', 'business_company_name', 'business_type', 'business_company_pan_number']
                    for field in extra_required:
                        if data.get(field) is None:
                            logger.error(f"Missing required field for Self-Employed: {field}")
                            raise serializers.ValidationError({field: f'{field} is required for Self-Employed.'})
                        if field in ['company_latest_year_profit', 'company_latest_year_turn_over']:
                            if not isinstance(data.get(field), (int, float)):
                                logger.error(f"Invalid {field}: {data.get(field)}")
                                raise serializers.ValidationError({field: f'{field} must be a valid number.'})
                        if field == 'date_of_incorporation':
                            try:
                                parse_date(str(data.get(field)))
                            except ValueError:
                                logger.error(f"Invalid date_of_incorporation: {data.get(field)}")
                                raise serializers.ValidationError({field: 'Date has wrong format. Use YYYY-MM-DD.'})

            elif str(product_id.product_id) == '94aa417e-437c-4423-aed8-11aa72ac4e74':  # Business Loan
                required_fields = ['company_latest_year_profit', 'company_latest_year_turn_over', 'date_of_incorporation', 'loan_amount']
                for field in required_fields:
                    if data.get(field) is None:
                        logger.error(f"Missing required field for Business Loan: {field}")
                        raise serializers.ValidationError({field: f'{field} is required for Business Loan.'})
                    if field in ['company_latest_year_profit', 'company_latest_year_turn_over']:
                        if not isinstance(data.get(field), (int, float)):
                            logger.error(f"Invalid {field}: {data.get(field)}")
                            raise serializers.ValidationError({field: f'{field} must be a valid number.'})
                    if field == 'date_of_incorporation':
                        try:
                            parse_date(str(data.get(field)))
                        except ValueError:
                            logger.error(f"Invalid date_of_incorporation: {data.get(field)}")
                            raise serializers.ValidationError({field: 'Date has wrong format. Use YYYY-MM-DD.'})

                business_loan_type = data.get('business_loan_type')
                secured = data.get('secured')
                unsecured = data.get('unsecured')
                
                if business_loan_type is not None:
                    valid_loan_types = [
                        'working_capital_loan', 'term_loan', 'meme_loan', 'machinery_loan',
                        'infrastructure_development_loan', 'start_up_loan'
                    ]
                    if business_loan_type not in valid_loan_types:
                        logger.error(f"Invalid business_loan_type: {business_loan_type}")
                        raise serializers.ValidationError({
                            'business_loan_type': 'Business loan type must be one of: Working Capital Loan, Term Loan, MEME Loan, Machinery Loan, Infrastructure Development Loan, Start Up Loan.'
                        })

                    unsecured_loan_types = ['working_capital_loan', 'term_loan', 'meme_loan', 'machinery_loan']
                    secured_loan_types = ['infrastructure_development_loan', 'term_loan', 'meme_loan', 'machinery_loan', 'start_up_loan']
                    
                    if secured and business_loan_type not in secured_loan_types:
                        logger.error(f"Invalid business_loan_type {business_loan_type} for secured loan")
                        raise serializers.ValidationError({
                            'business_loan_type': f'{business_loan_type} is not a valid secured loan type.'
                        })
                    if unsecured and business_loan_type not in unsecured_loan_types:
                        logger.error(f"Invalid business_loan_type {business_loan_type} for unsecured loan")
                        raise serializers.ValidationError({
                            'business_loan_type': f'{business_loan_type} is not a valid unsecured loan type.'
                        })

                if (secured or unsecured) and business_loan_type is None:
                    logger.error("Missing business_loan_type for Business Loan")
                    raise serializers.ValidationError({
                        'business_loan_type': 'Business loan type is required when secured or unsecured is specified.'
                    })

        except Exception as e:
            logger.error(f"Error in validate: {str(e)}")
            raise
        return data

    def create(self, validated_data):
            logger.info("=== Starting CustomerApplicationsSerializer create ===")
            logger.info(f"Validated data: {validated_data}")

            try:
                with transaction.atomic():
                    application = CustomerApplicationsModel(**validated_data)
                    application.save()

                    return {
                        'application': application,
                        'user': None
                    }
            except Exception as e:
                logger.error(f"Error in create: {str(e)}")
                raise


class CustomerApplicationsSerializerUpdate(serializers.ModelSerializer):
    class Meta:
        model = CustomerApplicationsModel
        fields = '__all__'


class GetCustomerAppliedBanksWithApplicationSerailizer(serializers.ModelSerializer):
    bank_product = GetAdminBankProductForLoanDetailsSerializer(read_only=True)
    created_by_details = serializers.SerializerMethodField()
    applied_card = serializers.SerializerMethodField() 
    class Meta:
        model = CustomerAppliedBanksModel
        fields = '__all__'

    def get_created_by_details(self, obj):
        # obj.created_by stores the personal_id of the user
        return UserUtils.get_user_details(obj.created_by)
    
    def get_applied_card(self, obj):
        if obj.applied_card:  # 👈 if not None
            return GetCardDetailsForAppliedBanksSerializer(obj.applied_card).data
        return None

class ApplicationStatusHistorySerializer(serializers.ModelSerializer):
    modified_by_details = serializers.SerializerMethodField()
    applied_loan = GetCustomerAppliedBanksWithApplicationSerailizer(read_only=True)

    class Meta:
        model = ApplicationStatusHistoryModel
        fields = [
            "history_id",
            "application_id",
            "previous_status",
            
            "new_status",
            "comments",
            "changed_at",
            "modified_by_details",
            "applied_loan",
        ]

    def get_modified_by_details(self, obj):
        # obj.modified_by stores the personal_id of the user
        return UserUtils.get_user_details(obj.modified_by)

class GetCustomerApplicationDetailsSerializer(serializers.ModelSerializer):
    
    property_location = GetLocationForWorkInfoSerializer()
    customer_id = GetCustomerProfileWithDocsAndCibilSerializer(read_only=True)
    appliedbanks = GetCustomerAppliedBanksWithApplicationSerailizer(many=True,read_only=True,source='applied_banks')
    product_id = GetAdminProductForWorkInfoSerializer()
    current_company = serializers.SerializerMethodField()
    class Meta:
        model = CustomerApplicationsModel
        fields = '__all__'

    def get_current_company(self, obj):
        if not obj.current_company:
            return None
        try:
            company = AdminCompanyModel.objects.get(company_id=obj.current_company)
            return company.company_name
        except AdminCompanyModel.DoesNotExist:
            return "Unknown Company"
        except Exception:
            return None
        

class ContactUsSerializer(serializers.ModelSerializer):
    class Meta:
        model=ContactUsModel
        fields="__all__"



class CustomerDocumentThroughLoanAdvisorSerializer(serializers.ModelSerializer):
    application_count = serializers.SerializerMethodField()
    processing_status = serializers.SerializerMethodField()
    estimated_time_seconds = serializers.SerializerMethodField()
    pending_tasks = serializers.SerializerMethodField()

    class Meta:
        model = CustomerDocumentsThroughLoanAdvisor
        fields = [
            'document_id', 'phone_number', 'customer_id', 'document_url', 'is_doc_valid',
            'document_extension', 'document_type', 'application_count', 'processing_status',
            'estimated_time_seconds', 'pending_tasks', 'updated_at', 'created_at','company_name'
        ]

    def get_application_count(self, obj):
        """Returns the count of applications linked by phone_number."""
        try:
            if not obj.phone_number:
                return 0
            return CustomerApplicationsModel.objects.filter(
                phone_number=obj.phone_number
            ).count()
        except Exception as e:
            logger.error(f"[SERIALIZER_ERROR] Failed to get application count for document {obj.document_id}: {e}")
            return 0

    def get_processing_status(self, obj):
        """Returns the latest status from DocumentProcessingTracking."""
        try:
            tracking = (
                DocumentProcessingTracking.objects
                .filter(document_id=obj.document_id, is_latest=True)
                .order_by("-created_at")
                .first()
            )
            return tracking.status if tracking else "unknown"
        except Exception as e:
            logger.error(f"[SERIALIZER_ERROR] Failed to get processing status for document {obj.document_id}: {e}")
            return "unknown"

    def get_estimated_time_seconds(self, obj):
        """Returns the estimated processing time in seconds from tracking model."""
        try:
            tracking = (
                DocumentProcessingTracking.objects
                .filter(document_id=obj.document_id, is_latest=True)
                .order_by("-created_at")
                .first()
            )
            return tracking.estimated_time_seconds if tracking else 0
        except Exception as e:
            logger.error(f"[SERIALIZER_ERROR] Failed to get estimated time for document {obj.document_id}: {e}")
            return 0

    def get_pending_tasks(self, obj):
        """Returns the pending tasks from DocumentProcessingTracking."""
        try:
            tracking = (
                DocumentProcessingTracking.objects
                .filter(document_id=obj.document_id, is_latest=True)
                .order_by("-created_at")
                .first()
            )
            return tracking.pending_tasks if tracking and tracking.pending_tasks is not None else []
        except Exception as e:
            logger.error(f"[SERIALIZER_ERROR] Failed to get pending tasks for document {obj.document_id}: {e}")
            return []
        


class DocumentProcessingTrackingStatusSerializer(serializers.Serializer):
    document_id = serializers.CharField()
    job_id = serializers.CharField()
    status = serializers.CharField()
    completed_stages = serializers.IntegerField()
    total_stages = serializers.IntegerField()
    pending_stages = serializers.ListField(child=serializers.CharField())
    estimated_remaining_seconds = serializers.IntegerField()
    estimated_remaining_time = serializers.CharField()
    updated_at = serializers.DateTimeField(allow_null=True)

