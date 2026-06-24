from datetime import datetime, timedelta
from re import search
from urllib import response
from venv import create
from django.db.models.functions import TruncMonth
from django.utils.dateformat import DateFormat
import inspect
import logging
from django.utils.dateparse import parse_date
from django.utils import timezone
from django.db.utils import IntegrityError
from django.db.models import Q,Count
from django.db import transaction
from decimal import Decimal,InvalidOperation
from rest_framework.request import Request
from uuid import UUID
from apps.admins.models.admin_models import (
    AdminFinancialInstitutionModel,
    AdminLoanAmountRangeMasterModel,
    AdminProductMasterModel,
    AdminPayoutSlabsJunctionModel,
    AdminCompanyProductJunctionModel,
    AdminMultiplierJunctionModel,
    AdminFOIRJunctionModel,
    AdminSalaryRangeModel,
    AdminAgeRequirementModel,
    AdminCategoryMasterModel,
    AdminPayoutSlabsModel,
    AdminBankProductCategoryModel,
    AdminMultiplierModel,
    AdminFOIRModel,
    AdminBankProductsModel,
    AdminCompanyModel,
    AdminExperienceModel,
    AdminExperienceJunctionModel,
    TenureModel,
    AdminPersonalInfo,
    TenureJunctionModel,
    AdminCIBILScoreRequirementJunctionModel,
    AdminCIBILScoreRequirementModel,
    AdminRateOfInterestModel,
    AdminRateOfInterestJunctionModel,
    AdminAmountBasedROIModel,
    AdminAmountBasedROIJunctionModel,
    AdminBalanceTransferROIModel,
    AdminBalanceTransferROIJunctionModel,
    AdminSalaryRangeJunctionModel,
    Cards,
    AdminWorkInfo,
    AdminSalaryRangeMasterModel,
    AdminSalaryIncomeNormsModel,
    CibilWithdrawalLog,
    CibilWithdrawalRequest,
    PostOffice,
    StateCircleJunctionModel,
    District,
    ActivityLog

)
from apps.admins.serializers.admin_serializers import (
    AdminFinancialInstitutionSerializer,
    AdminLoanAmountRangeSerializer,
    AdminProductSerializer,
    AdminBankProductSerializer,
    GetAdminCompanySerializer,
    GetAdminExperienceSerializer,
    GetAdminExperienceJunctionSerializer,
    GetTenureJunctionSerializer,
    GetTenureSerializer,
    AdminPersonalInfoSerializer,
    AdminAgeRequirementSerializer,
    AdminCategoryMasterSerializer,
    AdminPayoutSlabsSerializer,
    AdminBankProductCategorySerializer,
    AdminMultiplierSerializer,
    AdminFOIRSerializer,
    AdminProductSerializer,
    GetAdminProductSerializer,
    GetAdminBankProductSerializer,
    AdminCompanySerializer,
    AdminExperienceSerializer,
    AdminExperienceJunctionSerializer,
    TenureSerializer,
    GetAdminSalaries,
    TenureJunctionSerializer,
    AdminCIBILScoreRequirementSerializer,
    AdminCIBILScoreRequirementJunctionSerializer,
    AdminRateOfInterestSerializer,
    AdminRateOfInterestJunctionSerializer,
    AdminAmountBasedROISerializer,
    AdminAmountBasedROIJunctionSerializer,
    AdminPayoutSlabsJunctionSerializer,
    AdminMultiplierJunctionSearilizer,
    AdminFoirJunctionSerailizer,
    AdminBalanceTransferROIJunctionSerializer,
    AdminSalaryRangeJunctionSerializer,
    GetAdminPersonalInfoSerializer,
    GetAdminSalaryRangeMasterSerializer,
    GetAdminCibilValuesSerilaizer,
    AdminBalanceTransferROISerializer,
    CreditCardSerializer,
    GetCreditCardSerializer,
    AdminSalaryRangeSerializer,
    GetAdminCompanyJunctionSerializer,
    AdminCompanyJunctionSerializer,
    AdminSalaryRangeMasterSerializer,
    GetAdminSalaryIncomeNormsSerializer,
    AdminSalaryIncomeNormsSerializer,
    RoleSerializer,
    CibilWithdrawalLogSerializer

)
from django.core.exceptions import ObjectDoesNotExist


from apps.regional_sales_manager.models.regional_sales_manager_models import (
    RegionalSalesManagerPersonalInfo,
    RegionalSalesManagerWorkInfo
)
from apps.zonal_sales_manager.models.zonal_sales_manager_models import (
    ZonalSalesManagerPersonalInfo
)
from apps.national_sales_manager.models.national_sales_manager_models import (
    NationalSalesManagerPersonalInfo,
    NationalSalesManagerWorkInfo,
    ZonalSalesManagerWorkInfo
)
from apps.bank_coordinator.models.bank_coordinator_models import (
    BankCoordinatorPersonalInfo,
    BankCoordinatorWorkInfo
)
from apps.credit_manager.models.credit_manager_models import (
    CreditManagerPersonalInfo,
    CreditManagerWorkInfo
)
from apps.executive.models.executive_models import (
    ExecutivePersonalInfo,
    ExecutiveWorkInfo
)
from apps.process_associate.models.process_associate_models import (
    ProcessAssociatePersonalInfo,
    ProcessAssociateWorkInfo
)
from apps.loan_advisor.models.loan_advisor_models import (
    LoanAdvisorPersonalInfo,
    LoanAdvisorWorkInfo
)
from apps.customer.models.customer_models import (
    Customer,
    CustomerCibilAssets,
    CustomerApplicationsModel,
    CustomerAppliedBanksModel
)
from apps.cibil_integration.models.cibil_intigration_models import (
    CustomerCibilAssetDetails,
    BorrowerAddressDetails,
    BorrowerContactDetails,
    BorrowerPersonalDetails,
    BorrowerEmploymentDetails,
    CreditScoreFactor,
    IdentifierDetails,
    CreditStatementDetails,
    PaymentHistory,
    LoanDetails,
    Tradeline,

)
from django.db.models import Q,Count, Sum
from apps.authentication.models.user_model import Role,Customuser
from django.db import models
import uuid
from django.core.exceptions import FieldDoesNotExist
from apps.cibil_integration.models.cibil_intigration_models import CibilEnquiryLogModel
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.template import TemplateDoesNotExist
from rest_framework import status
from typing import Dict

logger=logging.getLogger('admin')



logger = logging.getLogger(__name__)


class AdminFinancialInstitutionService:

    @staticmethod
    def get_all_institutions(search=None, ordering=None, status=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminFinancialInstitutionModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if status:
                queryset = queryset.filter(status=status)

            if search:
                queryset = queryset.filter(
                    Q(bank_name__icontains=search) |
                    Q(short_name__icontains=search) |
                    Q(dsa_code__icontains=search) |
                    Q(locations__icontains=search) |
                    Q(pincodes__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching institutions: {e}")
            logger.error(f"❌ Error fetching institutions: {e} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminFinancialInstitutionModel.objects.none()

    
    
    @staticmethod
    def get_institution_by_id(institution_id):
        try:
            instance = AdminFinancialInstitutionModel.objects.get(financial_institution_id=institution_id)
            try:
                serializer = AdminFinancialInstitutionSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminFinancialInstitutionModel.DoesNotExist:
            return {"status": "error", "message": "Institution not found"}
        except Exception as e:
            logger.error(f"Error fetching institution by ID at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_institution(data):
        print(data)
        serializer = AdminFinancialInstitutionSerializer(data=data)
        print(data,'data after creeartion')
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": serializer.data}
        return {"status": "error", "message": serializer.errors}

   
   
    @staticmethod
    def update_institution(institution_id, data):
        print('before the update request data ',data)
        try:
            instance = AdminFinancialInstitutionModel.objects.get(financial_institution_id=institution_id)
            serializer = AdminFinancialInstitutionSerializer(instance, data=data, partial=True)
          
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminFinancialInstitutionModel.DoesNotExist:
            return {"status": "error", "message": "Institution not found"}
        except Exception as e:
            logger.error(f" Update error: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_institution(institution_id):
        try:
            instance = AdminFinancialInstitutionModel.objects.get(financial_institution_id=institution_id)
            instance.delete()
            return {"status": "success", "message": "Institution deleted successfully"}
        except AdminFinancialInstitutionModel.DoesNotExist:
            return {"status": "error", "message": "Institution not found"}
        except Exception as e:
            logger.error(f"Error deleting institution at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}
        



class AdminLoanAmountRangeService:

    @staticmethod
    def get_all_loanAmountRange(search=None, ordering=None, status=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminLoanAmountRangeMasterModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if status:
                queryset = queryset.filter(status=status)

            if search:
                queryset = queryset.filter(
                    Q(min_loan_amount__icontains=search) |
                    Q(max_loan_amount__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching Loan Amount Range: {e}")
            logger.error(f"Error fetching Loan Amount Range at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return AdminLoanAmountRangeMasterModel.objects.none()
        
    @staticmethod
    def get_loanAmountRange_by_id(loan_amount_range_id):
        try:
            instance = AdminLoanAmountRangeMasterModel.objects.get(loan_amount_range_id=loan_amount_range_id)
            try:
                serializer = AdminLoanAmountRangeSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminLoanAmountRangeMasterModel.DoesNotExist:
            return {"status": "error", "message": "Loan Amount Range not found"}
        except Exception as e:
            logger.error(f"Error fetching Loan Amount Range by ID at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}
        
    @staticmethod
    def create_LoanAmountRange(data):
        print(data)
        serializer = AdminLoanAmountRangeSerializer(data=data)
        print(data,'data after creation')
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": serializer.data}
        return {"status": "error", "message": serializer.errors}

    @staticmethod
    def update_loanAmountRange(loan_amount_range_id,data):
        print('before the update request data ',data)
        try:
            instance = AdminLoanAmountRangeMasterModel.objects.get(loan_amount_range_id=loan_amount_range_id)
            serializer = AdminLoanAmountRangeSerializer(instance, data=data)

            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminLoanAmountRangeMasterModel.DoesNotExist:
            return {"status": "error", "message": "Loan Amount Range not found"}
        except Exception as e:
            logger.error(f"Error updating Loan Amount Range at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}
        
    @staticmethod
    def delete_loanAmountRange(loan_amount_range_id):
        try:
            instance = AdminLoanAmountRangeMasterModel.objects.get(loan_amount_range_id=loan_amount_range_id)
            instance.delete()
            return {"status": "success", "message": "Loan Amount Range deleted successfully"}
        except AdminLoanAmountRangeMasterModel.DoesNotExist:
            return {"status": "error", "message": "Loan Amount Range not found"}
        except Exception as e:
            logger.error(f"Error deleting Loan Amount Range at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}
        

class AdminProductService:
    @staticmethod
    def get_all_products(search_query=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            products = AdminProductMasterModel.objects.all()

            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                products = products.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                products = products.filter(created_at__date__gte=from_date)
            elif end_date:
                products = products.filter(created_at__date__lte=end_date)

            if search_query:
                products = products.filter(
                    Q(product_name__icontains=search_query) |
                    Q(product_type__icontains=search_query)
                )

            if ordering:
                products = products.order_by(ordering)
            else:
                products = products.order_by('-created_at')

            return products
        except Exception as e:
            print(f"[ERROR] Fetching products: {e}")
            logger.error(f"Error fetching products at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return AdminProductMasterModel.objects.none()

    @staticmethod
    def get_product(product_id):
        try:
            product = AdminProductMasterModel.objects.get(product_id=product_id)
            try:
                serializer = GetAdminProductSerializer(product)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminProductMasterModel.DoesNotExist:
            return {"status": "error", "message": "Product not found"}
        except Exception as e:
            logger.error(f"Error fetching product at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_product(data):
        try:
            serializer = AdminProductSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminFinancialInstitutionModel.DoesNotExist:
            return {"status": "error", "message": "Institution not found"}
        except Exception as e:
            logger.error(f"Error creating product at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_product(product_id, data):
        try:
            product = AdminProductMasterModel.objects.get(product_id=product_id)
            serializer = AdminProductSerializer(product, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminProductMasterModel.DoesNotExist:
            return {"status": "error", "message": "Product not found"}
        except Exception as e:
            print(f"[ERROR] Updating product: {e}")
            logger.error(f"Error updating product at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": "Error updating product"}
    @staticmethod
    def delete_product(product_id):
        try:
            product = AdminProductMasterModel.objects.get(product_id=product_id)
            product.delete()
            return {"status": "success", "message": "Product deleted successfully"}
        except AdminProductMasterModel.DoesNotExist:
            return {"status": "error", "message": "Product not found"}
        except Exception as e:
            print(f"[ERROR] Deleting product: {e}")
            logger.error(f"Error deleting product at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": "Error deleting product"}
        
    @staticmethod
    def get_all_product_names(search=None):
        try:
            queryset = AdminProductMasterModel.objects.all().only('product_id', 'product_name')
            
           
            return queryset.order_by('product_name')
        except Exception as e:
            logger.error(f"Error fetching product names at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return AdminProductMasterModel.objects.none()

    @staticmethod
    def get_all_product_names_for_customer(customer_id, search=None):
        try:
            # Get all product IDs linked to this customer
            product_ids = CustomerApplicationsModel.objects.filter(
                customer_id=customer_id
            ).values_list("product_id", flat=True)

            # Fetch products only for those IDs
            queryset = AdminProductMasterModel.objects.filter(
                product_id__in=product_ids
            ).only("product_id", "product_name")

            # Optional search filter
            if search:
                queryset = queryset.filter(product_name__icontains=search)

            return queryset.order_by("product_name")

        except Exception as e:
            logger.error(
                f"Error fetching product names at line {inspect.currentframe().f_lineno}: {e}",
                exc_info=True,
            )
            return AdminProductMasterModel.objects.none()
        

   
# age
class AdminAgeRequirementService:
    @staticmethod
    def get_all_age_requirements(search=None, ordering=None, bank_product_id=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminAgeRequirementModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if ordering:
                queryset = queryset.order_by(ordering)
            
            if bank_product_id:
                queryset = queryset.filter(bank_product__bank_product_id=bank_product_id)

            return queryset
        except Exception as e:
            print(f"Error fetching age requirements: {e}")
            logger.error(f"Error fetching age requirements at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return AdminAgeRequirementModel.objects.none()

    @staticmethod
    def get_age_requirement_by_id(age_requirement_id):
        try:
            instance = AdminAgeRequirementModel.objects.get(age_requirement_id=age_requirement_id)
            try:
                serializer = AdminAgeRequirementSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminAgeRequirementModel.DoesNotExist:
            return {"status": "error", "message": "Age requirement not found"}
        except Exception as e:
            logger.error(f"Error fetching age requirement at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_age_requirement(data, bank_product_id):
        print(data,'data before creation of age requirement')
        try:
            with transaction.atomic():
                # Check if bank_product_id exists in AdminBankProductsModel
                try:
                    bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
                except AdminBankProductsModel.DoesNotExist:
                    return {"status": "error", "message": "Bank product not found"}

                # Check if an age requirement already exists for the bank_product_id
                if AdminAgeRequirementModel.objects.filter(bank_product_id=bank_product_id).exists():
                    return {
                        "status": "error",
                        "message": "An age requirement already exists for this bank product. Please update the existing requirement."
                    }

                # Ensure data is a dictionary and add bank_product (ForeignKey field)
                if isinstance(data, list):
                    return {"status": "error", "message": "Only a single age requirement is supported per bank product"}

                # Add bank_product to data for the ForeignKey field
                data['bank_product'] = bank_product_id
                print(data, 'data after creation')
                serializer = AdminAgeRequirementSerializer(data=data)
                if serializer.is_valid():
                    serializer.save()
                    return {"status": "success", "data": serializer.data}
                return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"❌ Error creating age requirement: {e}")
            logger.error(f"Error creating age requirement at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_age_requirement(age_requirement_id, data):
        try:
            instance = AdminAgeRequirementModel.objects.get(age_requirement_id=age_requirement_id)
            serializer = AdminAgeRequirementSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminAgeRequirementModel.DoesNotExist:
            return {"status": "error", "message": "Age requirement not found"}
        except Exception as e:
            logger.error(f"Error updating age requirement at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_age_requirement(age_requirement_id):
        try:
            instance = AdminAgeRequirementModel.objects.get(age_requirement_id=age_requirement_id)
            instance.delete()
            return {"status": "success", "message": "Age requirement deleted successfully"}
        except AdminAgeRequirementModel.DoesNotExist:
            return {"status": "error", "message": "Age requirement not found"}
        except Exception as e:
            logger.error(f"Error deleting age requirement at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}
        
#category master
class AdminCategoryMasterService:
    @staticmethod
    def get_all_categories(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminCategoryMasterModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(category_name__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching categories: {e}")
            logger.error(f"Error fetching categories at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return AdminCategoryMasterModel.objects.none()

    @staticmethod
    def get_category_by_id(category_id):
        try:
            instance = AdminCategoryMasterModel.objects.get(category_id=category_id)
            try:
                serializer = AdminCategoryMasterSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminCategoryMasterModel.DoesNotExist:
            return {"status": "error", "message": "Category not found"}
        except Exception as e:
            logger.error(f"Error fetching category by ID at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_category(data):
        print(data)
        serializer = AdminCategoryMasterSerializer(data=data)
        print(data, 'data after creation')
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": serializer.data}
        return {"status": "error", "message": serializer.errors}

    @staticmethod
    def update_category(category_id, data):
        print('before the update request data ', data)
        try:
            instance = AdminCategoryMasterModel.objects.get(category_id=category_id)
            serializer = AdminCategoryMasterSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminCategoryMasterModel.DoesNotExist:
            return {"status": "error", "message": "Category not found"}
        except Exception as e:
            logger.error(f"Error updating category at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_category(category_id):
        try:
            instance = AdminCategoryMasterModel.objects.get(category_id=category_id)
            instance.delete()
            return {"status": "success", "message": "Category deleted successfully"}
        except AdminCategoryMasterModel.DoesNotExist:
            return {"status": "error", "message": "Category not found"}
        except Exception as e:
            logger.error(f"Error deleting category at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}




#payout slabs 
class AdminPayoutSlabsService:
    @staticmethod
    def get_all_slabs(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminPayoutSlabsModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(bank_product__financial_institution__bank_name__icontains=search) |
                    Q(bank_product__product__product_name__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching slabs: {e}")
            logger.error(f"Error fetching slabs at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            
            return AdminPayoutSlabsModel.objects.none()

    @staticmethod
    def get_slab_by_id(slab_id):
        try:
            instance = AdminPayoutSlabsModel.objects.get(slab_id=slab_id)
            try:
                serializer = AdminPayoutSlabsSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminPayoutSlabsModel.DoesNotExist:
            return {"status": "error", "message": "Payout slab not found"}
        except Exception as e:
            logger.error(f"Error fetching slab by ID at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_slab(data):
        logger.info(f"Data before creation at line {inspect.currentframe().f_lineno}: {data}")
        print(data)
        serializer = AdminPayoutSlabsSerializer(data=data)
        logger.info(f"Data after serializer init at line {inspect.currentframe().f_lineno}: {data}")
        print(data, 'data after creation')
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": serializer.data}
        return {"status": "error", "message": serializer.errors}

    @staticmethod
    def update_slab(slab_id, data):
        logger.info(f"Before update request at line {inspect.currentframe().f_lineno}: {data}")
        print('before the update request data ', data)
        try:
            instance = AdminPayoutSlabsModel.objects.get(slab_id=slab_id)
            serializer = AdminPayoutSlabsSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminPayoutSlabsModel.DoesNotExist:
            return {"status": "error", "message": "Payout slab not found"}
        except Exception as e:
            logger.error(f"Error updating slab at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_slab(slab_id):
        try:
            instance = AdminPayoutSlabsModel.objects.get(slab_id=slab_id)
            instance.delete()
            return {"status": "success", "message": "Payout slab deleted successfully"}
        except AdminPayoutSlabsModel.DoesNotExist:
            return {"status": "error", "message": "Payout slab not found"}
        except Exception as e:
            logger.error(f"Error deleting slab at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}
        



#BankProductCategory
class AdminBankProductCategoryService:
    @staticmethod
    def get_all_bank_product_categories(financial_institute_id , search=None, ordering=None, bank_product_id=None, from_date=None, end_date=None, days=None):
        print(bank_product_id,'bank product id in service')
        try:
            queryset = AdminBankProductCategoryModel.objects.all()

            if financial_institute_id:
                queryset = queryset.filter(
                    bank_product__financial_institution__financial_institution_id=str(financial_institute_id).strip()
                )
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(category__category_name__icontains=search) |
                    Q(bank_product__financial_institution__short_name__icontains=search) |
                    Q(bank_product__product__product_name__icontains=search)
                )
            if bank_product_id:
                # print(bank_product_id,'inside the if condition of bank product id')
                queryset = queryset.filter(bank_product__bank_product_id=bank_product_id)
                print(queryset,'queryset after filter')

            
            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching bank product categories: {e}")
            logger.error(f"Error fetching bank product categories at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return AdminBankProductCategoryModel.objects.none()

    @staticmethod
    def get_bank_product_category_by_id(bank_product_category_id):
        try:
            instance = AdminBankProductCategoryModel.objects.get(bank_product_category_id=bank_product_category_id)
            try:
                serializer = AdminBankProductCategorySerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminBankProductCategoryModel.DoesNotExist:
            return {"status": "error", "message": "Bank product category not found"}
        except Exception as e:
            logger.error(f"Error fetching bank product category by ID at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_bank_product_category(data, bank_product_id):
        logger.info(f"Data in category mapping at line {inspect.currentframe().f_lineno}: {data}")
        category_name = data.get("category_name")
        add_master_category = data.get("add_master_category", False)

        if not category_name:
            return {"status": "error", "message": "Category name is required."}

        # Step 1: Check if category exists in master
        try:
            category = AdminCategoryMasterModel.objects.get(category_name__iexact=category_name)
            logger.info(f"Category found in master: {category.category_name}")

        except AdminCategoryMasterModel.DoesNotExist:
            if add_master_category:  
                # Create new category in master
                category = AdminCategoryMasterModel.objects.create(category_name=category_name)
                logger.info(f"New category created in master: {category.category_name}")
            else:
                return {
                    "status": "error",
                    "message": (
                        f"We were unable to find the category '{category_name}' in our master model. "
                        f"Do you want to create it in the master model and map it to this Bank Product?"
                    )
                }

        # Step 2: Check if this bank_product_id already has this category
        if AdminBankProductCategoryModel.objects.filter(bank_product_id=bank_product_id, category=category).exists():
            return {
                "status": "error",
                "message": f"Category '{category_name}' is already mapped to this Bank Product."
            }

        # Step 3: Create mapping
        new_data = {
            "bank_product": bank_product_id,
            "category": category.category_id
        }
        serializer = AdminBankProductCategorySerializer(data=new_data)
        if serializer.is_valid():
            serializer.save()

            if add_master_category and not AdminCategoryMasterModel.objects.filter(
                category_name__iexact=category_name
            ).exclude(category_id=category.category_id).exists():
                # This means we just created the master category and mapped it
                return {
                    "status": "success",
                    "message": f"Master category '{category_name}' created successfully and mapped to Bank Product.",
                    "data": serializer.data
                }
            else:
                return {
                    "status": "success",
                    "message": f"Category '{category_name}' mapped to Bank Product successfully.",
                    "data": serializer.data
                }

        return {"status": "error", "message": serializer.errors}


    @staticmethod
    def update_bank_product_category(bank_product_category_id, data):
        print('before the update request data ', data)
        try:
            instance = AdminBankProductCategoryModel.objects.get(bank_product_category_id=bank_product_category_id)
            print(instance,'instance')
            serializer = AdminBankProductCategorySerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminBankProductCategoryModel.DoesNotExist:
            return {"status": "error", "message": "Bank product category not found"}
        except Exception as e:
            logger.error(f"Error updating bank product category at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)

            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_bank_product_category(bank_product_category_id):
        try:
            instance = AdminBankProductCategoryModel.objects.get(bank_product_category_id=bank_product_category_id)
            instance.delete()
            return {"status": "success", "message": "Bank product category deleted successfully"}
        except AdminBankProductCategoryModel.DoesNotExist:
            return {"status": "error", "message": "Bank product category not found"}
        except Exception as e:
            logger.error(f"Error deleting bank product category at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}
        
    

#Multiplier 
class AdminMultiplierService:
    @staticmethod
    def get_all_multipliers(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminMultiplierModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(bank_product__financial_institution__bank_name__icontains=search) |
                    Q(bank_product__product__product_name__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('-created_at')

            return queryset
        except Exception as e:
            print(f"❌ Error fetching multipliers: {e}")
            logger.error(f"❌ Error fetching multipliers: {e} | Line: {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminMultiplierModel.objects.none()

    @staticmethod
    def get_multiplier_by_id(multiplier_id):
        try:
            instance = AdminMultiplierModel.objects.get(multiplier_id=multiplier_id)
            try:
                serializer = AdminMultiplierSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminMultiplierModel.DoesNotExist:
            return {"status": "error", "message": "Multiplier not found"}

    @staticmethod
    def create_multiplier(data):
        print(data)
        serializer = AdminMultiplierSerializer(data=data)
        print(data, 'data after creation')
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": serializer.data}
        logger.error(f"Failed to create multiplier: {serializer.errors} | Line: {inspect.currentframe().f_lineno}")
        return {"status": "error", "message": serializer.errors}

    @staticmethod
    def update_multiplier(multiplier_id, data):
        print('before the update request data ', data)
        try:
            instance = AdminMultiplierModel.objects.get(multiplier_id=multiplier_id)
            serializer = AdminMultiplierSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminMultiplierModel.DoesNotExist:
            return {"status": "error", "message": "Multiplier not found"}
        except Exception as e:
            logger.error(f"❌ Error updating multiplier {multiplier_id}: {e} | Line: {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_multiplier(multiplier_id):
        try:
            instance = AdminMultiplierModel.objects.get(multiplier_id=multiplier_id)
            instance.delete()
            return {"status": "success", "message": "Multiplier deleted successfully"}
        except AdminMultiplierModel.DoesNotExist:
            return {"status": "error", "message": "Multiplier not found"}
        except Exception as e:
            logger.error(f"❌ Error deleting multiplier {multiplier_id}: {e} | Line: {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}
        


#Foir
class AdminFOIRService:
    @staticmethod
    def get_all_foirs(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminFOIRModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(bank_product__financial_institution__bank_name__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching FOIRs: {e}")
            logger.error(f"❌ Error fetching FOIRs: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return AdminFOIRModel.objects.none()

    @staticmethod
    def get_foir_by_id(foir_id):
        try:
            instance = AdminFOIRModel.objects.get(foir_id=foir_id)
            try:
                serializer = AdminFOIRSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminFOIRModel.DoesNotExist:
            logger.warning(f"FOIR not found for ID: {foir_id}")
            return {"status": "error", "message": "FOIR not found"}

    @staticmethod
    def create_foir(data):
        print(data)
        serializer = AdminFOIRSerializer(data=data)
        print(data, 'data after creation')
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": serializer.data}
        logger.warning(f"FOIR creation failed: {serializer.errors}")
        return {"status": "error", "message": serializer.errors}

    @staticmethod
    def update_foir(foir_id, data):
        print('before the update request data ', data)
        try:
            instance = AdminFOIRModel.objects.get(foir_id=foir_id)
            serializer = AdminFOIRSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminFOIRModel.DoesNotExist:
            logger.warning(f"FOIR not found for update | ID: {foir_id}")
            return {"status": "error", "message": "FOIR not found"}
        except Exception as e:
            logger.error(f"❌ Error updating FOIR {foir_id}: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_foir(foir_id):
        try:
            instance = AdminFOIRModel.objects.get(foir_id=foir_id)
            instance.delete()
            return {"status": "success", "message": "FOIR deleted successfully"}
        except AdminFOIRModel.DoesNotExist:
            return {"status": "error", "message": "FOIR not found"}
        except AdminProductMasterModel.DoesNotExist:
            return {"status": "error", "message": "Product not found"}
        except Exception as e:
            print(f"[ERROR] Updating product: {e}")
            logger.error(f"❌ Error deleting FOIR {foir_id}: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error updating product"}
    

        
class AdminBankProductService:
    @staticmethod
    def get_all_bank_products(search_query_param=None, ordering_param=None, from_date=None, end_date=None, days=None,bank_id = None,product_id=None):
    
        try:
            bank_products = AdminBankProductsModel.objects.select_related('product', 'financial_institution').all()

            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                bank_products = bank_products.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                bank_products = bank_products.filter(created_at__date__gte=from_date)
            elif end_date:
                bank_products = bank_products.filter(created_at__date__lte=end_date)

            if search_query_param:
                bank_products = bank_products.filter(
                    Q(product__product_name__icontains=search_query_param) |
                    Q(financial_institution__bank_name__icontains=search_query_param)
                )

            if ordering_param:
                bank_products = bank_products.order_by(ordering_param)
            else:
                bank_products = bank_products.order_by('-created_at')

            if bank_id:
                bank_products = bank_products.filter(financial_institution__financial_institution_id=bank_id)

            if product_id:
                
                bank_products = bank_products.filter(product__product_id=product_id)


            return bank_products
        except Exception as e:
            print(f"[ERROR] Fetching bank products: {e}")
            logger.error(f"❌ Error fetching bank products at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return AdminBankProductsModel.objects.none()

    @staticmethod
    def get_bank_product(bank_product_id):
        try:
            bank_product = AdminBankProductsModel.objects.select_related('product', 'financial_institution').get(bank_product_id=bank_product_id)
            try:
                serializer = GetAdminBankProductSerializer(bank_product)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminBankProductsModel.DoesNotExist:
            logger.warning(f"Bank product not found | ID: {bank_product_id} | Line: {inspect.currentframe().f_lineno}")
            return {"status": "error", "message": "Bank product not found"}
        except Exception as e:
            logger.error(f"❌ Error fetching bank product by ID at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_bank_product(data):
        try:
            serializer = AdminBankProductSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetAdminBankProductSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"[ERROR] Creating bank product: {e}")
            logger.error(f"❌ Error creating bank product at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": "Error creating bank product"}

    @staticmethod
    def update_bank_product(bank_product_id, data):
        try:
            bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
            serializer = AdminBankProductSerializer(bank_product, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetAdminBankProductSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except AdminBankProductsModel.DoesNotExist:
            return {"status": "error", "message": "Bank product not found"}
        except Exception as e:
            print(f"[ERROR] Updating bank product: {e}")
            logger.error(f"❌ Error updating bank product at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": "Error updating bank product"}

    @staticmethod
    def delete_bank_product(bank_product_id):
        try:
            bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
            bank_product.delete()
            return {"status": "success", "message": "Bank product deleted successfully"}
        except AdminBankProductsModel.DoesNotExist:
            return {"status": "error", "message": "Bank product not found"}
        except Exception as e:
            print(f"[ERROR] Deleting bank product: {e}")
            logger.error(f"❌ Error deleting bank product at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": "Error deleting bank product"}

class AdminCompanyService:
    

    @staticmethod
    def get_all_companies(search_query_param=None, ordering_param=None, from_date=None, end_date=None, days=None):
        try:
            companies = AdminCompanyModel.objects.all()

            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                companies = companies.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                companies = companies.filter(created_at__date__gte=from_date)
            elif end_date:
                companies = companies.filter(created_at__date__lte=end_date)

            if search_query_param:
                companies = companies.filter(
                    Q(company_name__icontains=search_query_param) |
                    Q(cin__icontains=search_query_param) |
                    Q(company_type__icontains=search_query_param)
                )

            if ordering_param:
                companies = companies.order_by(ordering_param)
            else:
                companies = companies.order_by('-created_at')

            return companies
        except Exception as e:
            print(f"[ERROR] Fetching companies: {e}")
            logger.error(
                f"[ERROR] Fetching companies: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return AdminCompanyModel.objects.none()

    @staticmethod
    def get_company(company_id):
        try:
            company = AdminCompanyModel.objects.get(company_id=company_id)
            try:
                serializer = GetAdminCompanySerializer(company)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": serializer.errors}
        except AdminCompanyModel.DoesNotExist:
            return {"status": "error", "message": "Company not found"}

    @staticmethod
    def create_company(data):
        try:
            serializer = AdminCompanySerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetAdminCompanySerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"[ERROR] Creating company: {e}")
            logger.error(
                f"[ERROR] Creating company: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": "Error creating company"}

    @staticmethod
    def update_company(company_id, data):
        try:
            company = AdminCompanyModel.objects.get(company_id=company_id)
            serializer = AdminCompanySerializer(company, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetAdminCompanySerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except AdminCompanyModel.DoesNotExist:
            return {"status": "error", "message": "Company not found"}
        except Exception as e:
            print(f"[ERROR] Updating company: {e}")
            logger.error(
                f"[ERROR] Updating company: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": "Error updating company"}

    @staticmethod
    def delete_company(company_id):
        try:
            company = AdminCompanyModel.objects.get(company_id=company_id)
            company.delete()
            return {"status": "success", "message": "Company deleted successfully"}
        except AdminCompanyModel.DoesNotExist:
            return {"status": "error", "message": "Company not found"}
        except Exception as e:
            print(f"[ERROR] Deleting company: {e}")
            logger.error(
                f"[ERROR] Deleting company: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": "Error deleting company"}
        

    @staticmethod
    def get_company_names(search=None):
        try:
            queryset = AdminCompanyModel.objects.all().only("company_id", "company_name", "search_count")

            if search and len(search) >= 3:
                # When search text provided → filter and order by search_count (popularity)
                
                      
                queryset = queryset.filter(company_name__icontains=search).order_by("-search_count", "company_name")
            else:
                # When no search → show popular first, then alphabetical
                queryset = queryset.order_by("-search_count", "company_name")

            return queryset

        except Exception as e:
            logger.exception("❌ Error in AdminCompanyService.get_company_names")
            raise








class AdminExperienceService:

    @staticmethod
    def get_all_experiences(search_query_param=None, ordering_param=None, from_date=None, end_date=None, days=None):
        try:
            experiences = AdminExperienceModel.objects.select_related('bank_product__financial_institution', 'bank_product__product').all()

            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                experiences = experiences.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                experiences = experiences.filter(created_at__date__gte=from_date)
            elif end_date:
                experiences = experiences.filter(created_at__date__lte=end_date)

            if search_query_param:
                experiences = experiences.filter(
                    Q(bank_product__financial_institution__bank_name__icontains=search_query_param) |
                    Q(bank_product__product__product_name__icontains=search_query_param)
                )

            if ordering_param:
                experiences = experiences.order_by(ordering_param)
            else:
                experiences = experiences.order_by('-created_at')

            return experiences
        except Exception as e:
            print(f"[ERROR] Fetching experiences: {e}")
            logger.error(
                f"❌ Error fetching experiences: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return AdminExperienceModel.objects.none()

    @staticmethod
    def get_experience(experience_id):
        try:
            experience = AdminExperienceModel.objects.select_related('bank_product__financial_institution', 'bank_product__product').get(experience_id=experience_id)
            try:
                serializer = GetAdminExperienceSerializer(experience)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminExperienceModel.DoesNotExist:
            return {"status": "error", "message": "Experience not found"}
        except Exception as e:
            logger.error(
                f"❌ Error fetching experience by ID: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_experience(data):
        try:
            serializer = AdminExperienceSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetAdminExperienceSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"[ERROR] Creating experience: {e}")
            logger.error(
                f"❌ Error creating experience: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": "Error creating experience"}

    @staticmethod
    def update_experience(experience_id, data):
        try:
            experience = AdminExperienceModel.objects.get(experience_id=experience_id)
            serializer = AdminExperienceSerializer(experience, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetAdminExperienceSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except AdminExperienceModel.DoesNotExist:
            return {"status": "error", "message": "Experience not found"}
        except Exception as e:
            print(f"[ERROR] Updating experience: {e}")
            logger.error(
                f"❌ Update error: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": "Error updating experience"}

    @staticmethod
    def delete_experience(experience_id):
        try:
            experience = AdminExperienceModel.objects.get(experience_id=experience_id)
            experience.delete()
            return {"status": "success", "message": "Experience deleted successfully"}
        except AdminExperienceModel.DoesNotExist:
            return {"status": "error", "message": "Experience not found"}
        except Exception as e:
            print(f"[ERROR] Deleting experience: {e}")
            logger.error(
                f"❌ Error deleting experience: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": "Error deleting experience"}


class AdminExperienceJunctionService:
    @staticmethod
    def get_all_junctions(search=None, ordering=None, bank_product_id=None, from_date=None, end_date=None, days=None, experience_range=None):
        try:
            queryset = AdminExperienceJunctionModel.objects.select_related('experience', 'bank_product_category').all()

            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            # Experience range filtering logic
            if experience_range:
                try:
                    min_months, max_months = map(str.strip, experience_range.split('-'))
                    min_months = int(min_months) if min_months else None
                    max_months = int(max_months) if max_months else None

                    if min_months is not None:
                        queryset = queryset.filter(min_experience_months=min_months)
                    if max_months is not None:
                        queryset = queryset.filter(max_experience_months=max_months)
                    else:
                        queryset = queryset.filter(max_experience_months__isnull=True)
                except ValueError:
                    return {"status": "error", "message": "Invalid experience range format. Use 'min-max' (e.g., '6-8')."}

            if search:
                queryset = queryset.filter(
                    Q(experience_id__icontains=search) |
                    Q(bank_product_category_id__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('min_experience_months')  # Default ordering

            if bank_product_id:
                queryset = queryset.filter(experience__bank_product_id=bank_product_id)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching experience junctions: {e}")
            logger.error(
                f"❌ Error fetching experience junctions: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return AdminExperienceJunctionModel.objects.none()



    @staticmethod
    def get_junction_by_id(junction_id):
        try:
            instance = AdminExperienceJunctionModel.objects.select_related('experience', 'bank_product_category').get(experience_junction_id=junction_id)
            try:
                serializer = AdminExperienceJunctionSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminExperienceJunctionModel.DoesNotExist:
            return {"status": "error", "message": "Experience junction not found"}
        except Exception as e:
            logger.error(
                f"❌ Error fetching experience junction by ID: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_junctions(data, bank_product_id):
        print(bank_product_id, 'data before creation')
        try:
            with transaction.atomic():
                # ✅ Check if the bank product exists
                try:
                    bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
                except AdminBankProductsModel.DoesNotExist:
                    return {"status": "error", "message": "Bank product not found"}

                # ✅ Ensure experience exists for the bank product
                experience = AdminExperienceModel.objects.filter(bank_product=bank_product).first()
                if not experience:
                    experience_data = {"bank_product": str(bank_product.bank_product_id)}
                    print("Experience data to serializer:", experience_data)

                    experience_serializer = AdminExperienceSerializer(data=experience_data)
                    if experience_serializer.is_valid():
                        experience = experience_serializer.save()
                    else:
                        return {"status": "error", "message": experience_serializer.errors}

                created_junctions = []
                data = [data] if not isinstance(data, list) else data  # Ensure list
                print(data, 'data before creation of junctions')

                for junction_data in data:
                    categories = junction_data.get("categories", [])
                    created_by = junction_data.get("created_by", None)

                    # If no categories, still process once with category=None
                    categories = categories or [None]

                    for category in categories:
                        single_junction_data = {
                            "bank_product_category": (
                                category.get("bank_product_category_id") if category else None
                            ),
                            "experience": str(experience.experience_id),
                            "min_experience_months": (
                                category.get("min_experience_months") if category else junction_data.get("min_experience_months")
                            ),
                            "max_experience_months": (
                                category.get("max_experience_months") if category else junction_data.get("max_experience_months")
                            ),
                            "created_by": (
                                category.get("created_by") if category else created_by
                            ),
                        }

                        print(single_junction_data, 'junction data before creation')

                        serializer = AdminExperienceJunctionSerializer(data=single_junction_data)
                        if serializer.is_valid():
                            junction = serializer.save()
                            created_junctions.append(serializer.data)
                            print(created_junctions, 'created junctions after creation')
                        else:
                            return {"status": "error", "message": serializer.errors}

                print(created_junctions, 'created junctions')
                return {"status": "success", "data": created_junctions}

        except Exception as e:
            return {"status": "error", "message": str(e)}


        except Exception as e:
            print(f"❌ Error creating experience junctions: {e}")
            logger.error(
                f"❌ Error creating experience junctions: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_junctions(data):
        print(data, "data in experience junction bulk update service")
        try:
            categories = data.get("categories", [])
            if not categories:
                return {"status": "error", "message": "No categories provided for update"}

            updated_junctions = []

            with transaction.atomic():
                for category_data in categories:
                    junction_id = category_data.get("experience_junction_id")
                    bank_product_category_id = category_data.get("bank_product_category_id")

                    if junction_id:
                        try:
                            instance = AdminExperienceJunctionModel.objects.get(
                                experience_junction_id=junction_id
                            )
                            category_data['bank_product_category'] = category_data['bank_product_category_id']
                            serializer = AdminExperienceJunctionSerializer(
                                instance, data=category_data, partial=True
                            )
                            if serializer.is_valid():
                                serializer.save()
                                updated_junctions.append(serializer.data)
                                print("✅ updated experience junction:", serializer.data)
                            else:
                                raise ValueError(serializer.errors)
                        except AdminExperienceJunctionModel.DoesNotExist:
                            # If junction_id is provided but not found, proceed to create
                            pass
                    # If no junction_id or junction not found, create a new junction
                    if not junction_id or 'instance' not in locals():
                        if not bank_product_category_id:
                            raise ValueError("bank_product_category_id missing for creating new junction")
                        
                        try:
                            bank_product_category = AdminBankProductCategoryModel.objects.filter(
                                bank_product_category_id=bank_product_category_id
                            ).first()
                            if not bank_product_category:
                                raise ValueError(f"Bank product category {bank_product_category_id} not found")
                            bank_product_id = bank_product_category.bank_product_id
                        except Exception as e:
                            raise ValueError(f"Error retrieving bank product: {str(e)}")

                        # Prepare data for creation, using updated_by as created_by
                        create_data = {
                            "categories": [category_data],
                            "created_by": category_data.get("updated_by")
                        }
                        
                        # Call create method
                        create_result = AdminExperienceJunctionService.create_junctions(
                            create_data, bank_product_id
                        )
                        
                        if create_result["status"] == "success":
                            updated_junctions.extend(create_result["data"])
                        else:
                            raise ValueError(create_result["message"])

                return {"status": "success", "data": updated_junctions}

        except Exception as e:
            print(f"❌ Error updating experience junctions: {e}")
            logger.error(
                f"[ERROR] updating experience junctions: {str(e)} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}


    @staticmethod
    def delete_junction(junction_ids):
        try:
            with transaction.atomic():
                # Convert single ID to list for uniform processing
                if isinstance(junction_ids, str):
                    junction_ids = [junction_ids]

                # Filter and delete junctions
                deleted_count, _ = AdminExperienceJunctionModel.objects.filter(
                    experience_junction_id__in=junction_ids
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "No experience junctions found for the provided IDs"}

                return {
                    "status": "success",
                    "message": f"Successfully deleted {deleted_count} experience junction(s)"
                }

        except Exception as e:
            print(f"❌ Error deleting experience junction: {e}")
            logger.error(
                f"❌ Error deleting experience junction: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}


 
class AdminTenureService:
    @staticmethod
    def get_all_tenures(search_query_param=None, ordering_param=None, from_date=None, end_date=None, days=None):
        try:
            tenures = TenureModel.objects.select_related('bank_product__financial_institution', 'bank_product__product').all()

            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                tenures = tenures.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                tenures = tenures.filter(created_at__date__gte=from_date)
            elif end_date:
                tenures = tenures.filter(created_at__date__lte=end_date)

            if search_query_param:
                tenures = tenures.filter(
                    Q(bank_product__financial_institution__bank_name__icontains=search_query_param) |
                    Q(bank_product__product__product_name__icontains=search_query_param)
                )

            if ordering_param:
                tenures = tenures.order_by(ordering_param)
            else:
                tenures = tenures.order_by('-created_at')

            return tenures
        except Exception as e:
            print(f"[ERROR] Fetching tenures: {e}")
            logger.error(
                f"❌ Error fetching tenures: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return TenureModel.objects.none()

    @staticmethod
    def get_tenure(tenure_id):
        try:
            tenure = TenureModel.objects.select_related('bank_product__financial_institution', 'bank_product__product').get(tenure_id=tenure_id)
            try:
                serializer = GetTenureSerializer(tenure)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except TenureModel.DoesNotExist:
            return {"status": "error", "message": "Tenure not found"}
        except Exception as e:
            logger.error(
                f"❌ Error fetching tenure by ID at line {inspect.currentframe().f_lineno}: {e}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_tenure(data):
        try:
            serializer = TenureSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetTenureSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"[ERROR] Creating tenure: {e}")
            logger.error(
                f"❌ Error creating tenure at line {inspect.currentframe().f_lineno}: {e}",
                exc_info=True
            )
            return {"status": "error", "message": "Error creating tenure"}

    @staticmethod
    def update_tenure(tenure_id, data):
        try:
            tenure = TenureModel.objects.get(tenure_id=tenure_id)
            serializer = TenureSerializer(tenure, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetTenureSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except TenureModel.DoesNotExist:
            return {"status": "error", "message": "Tenure not found"}
        except Exception as e:
            print(f"[ERROR] Updating tenure: {e}")
            logger.error(
                f"❌ Error updating tenure at line {inspect.currentframe().f_lineno}: {e}",
                exc_info=True
            )
            return {"status": "error", "message": "Error updating tenure"}

    @staticmethod
    def delete_tenure(tenure_id):
        try:
            tenure = TenureModel.objects.get(tenure_id=tenure_id)
            tenure.delete()
            return {"status": "success", "message": "Tenure deleted successfully"}
        except TenureModel.DoesNotExist:
            return {"status": "error", "message": "Tenure not found"}
        except Exception as e:
            print(f"[ERROR] Deleting tenure: {e}")
            logger.error(
                f"❌ Error deleting tenure at line {inspect.currentframe().f_lineno}: {e}",
                exc_info=True
            )
            return {"status": "error", "message": "Error deleting tenure"}
        
        

class AdminTenureJunctionService:
    @staticmethod
    def get_all_tenure_junctions(search_query_param=None, ordering_param=None, from_date=None, end_date=None, days=None, bank_product_id=None, bank_product_category_id=None, min_salaries=None, tenure_ranges=None):
        try:
            queryset = TenureJunctionModel.objects.select_related('tenure__bank_product__financial_institution', 'tenure__bank_product__product', 'bank_product_category').all()

            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            # Min salaries filtering logic
            if min_salaries:
                try:
                    min_salaries = int(min_salaries)
                    queryset = queryset.filter(min_salaries=min_salaries)
                except ValueError:
                    return {"status": "error", "message": "Invalid min_salaries format. Use an integer (e.g., '15000')."}

            # Tenure ranges filtering logic
            if tenure_ranges:
                try:
                    min_tenures, max_tenures = map(str.strip, tenure_ranges.split('-'))
                    min_tenures = int(min_tenures) if min_tenures else None
                    max_tenures = int(max_tenures) if max_tenures else None

                    if min_tenures is not None:
                        queryset = queryset.filter(min_tenures=min_tenures)
                    if max_tenures is not None:
                        queryset = queryset.filter(max_tenures=max_tenures)
                    else:
                        queryset = queryset.filter(max_tenures__isnull=True)
                except ValueError:
                    return {"status": "error", "message": "Invalid tenure_ranges format. Use 'min-max' (e.g., '11-24') or 'min-' for null max_tenures."}

            # Search filter
            if search_query_param:
                queryset = queryset.filter(
                    Q(tenure_id__icontains=search_query_param) |
                    Q(bank_product_category_id__icontains=search_query_param) |
                    Q(min_salaries__icontains=search_query_param) |
                    Q(min_tenures__icontains=search_query_param) |
                    Q(max_tenures__icontains=search_query_param) |
                    Q(tenure__bank_product__product__product_name__icontains=search_query_param)
                )

            # Bank product category ID filter
            if bank_product_category_id:
                queryset = queryset.filter(bank_product_category_id=bank_product_category_id)

            # Bank product ID filter
            if bank_product_id:
                queryset = queryset.filter(tenure__bank_product_id=bank_product_id)

            # Ordering
            if ordering_param:
                queryset = queryset.order_by(ordering_param)
            else:
                queryset = queryset.order_by('min_tenures')  # Default ordering

            return queryset
        except Exception as e:
            print(f"[ERROR] Fetching tenure junctions: {e}")
            logger.error(f"❌ Error fetching tenure junctions: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)

            return TenureJunctionModel.objects.none()

    @staticmethod
    def get_tenure_junction(tenure_junction_id):
        try:
            tenure_junction = TenureJunctionModel.objects.select_related('tenure__bank_product__financial_institution', 'tenure__bank_product__product', 'bank_product_category').get(tenure_junction_id=tenure_junction_id)
            try:
                serializer = GetTenureJunctionSerializer(tenure_junction)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except TenureJunctionModel.DoesNotExist:
            return {"status": "error", "message": "Tenure junction not found"}
        except Exception as e:
            logger.error(f"❌ Error fetching tenure junction by ID: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_tenure_junctions(data, bank_product_id):
        print(data,'data in create tenure junctions')
        try:
            with transaction.atomic():
                # ✅ Ensure tenure exists for this bank_product
                tenure = TenureModel.objects.filter(bank_product_id=bank_product_id).first()
                if not tenure:
                    tenure = TenureModel.objects.create(bank_product_id=bank_product_id)
                    print("✅ Tenure created with ID:", tenure.tenure_id)

                # ✅ Normalize input into list
                data = [data] if not isinstance(data, list) else data
                print(data, "data before creation in tenure creation")

                created_junctions = []

                for junction_data in data:
                    categories = junction_data.get("categories", [])
                    

                    # ✅ If no categories, process once with None
                    categories = categories or [None]

                    for category in categories:
                        single_junction_data = {
                            "tenure": str(tenure.tenure_id),
                            "bank_product_category": (
                                category.get("bank_product_category_id") if category else None
                            ),
                            "min_salaries": (
                                category.get("min_salaries") if category else junction_data.get("min_salaries")
                            ),
                            "min_tenures": (
                                category.get("min_tenures") if category else junction_data.get("min_tenures")
                            ),
                            "max_tenures": (
                                category.get("max_tenures") if category else junction_data.get("max_tenures")
                            ),
                            "created_by": category.get("created_by") if category else junction_data.get("created_by")
                        }

                        print(single_junction_data, "junction data before creation")

                        serializer = TenureJunctionSerializer(data=single_junction_data)
                        if serializer.is_valid():
                            serializer.save()
                            created_junctions.append(serializer.data)
                        else:
                            return {"status": "error", "message": serializer.errors}

                return {"status": "success", "data": created_junctions}

        except Exception as e:
            print("🔥 Unexpected error:", str(e))
            logger.error(
                f"🔥 Unexpected error in create_tenure_junctions: {e} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_tenure_junction(data):
        try:
            categories = data.get("categories", [])
            if not categories:
                return {"status": "error", "message": "No categories provided for update"}

            updated_junctions = []

            with transaction.atomic():
                for category_data in categories:
                    junction_id = category_data.get("tenure_junction_id")
                    bank_product_category_id = category_data.get("bank_product_category_id")

                    if junction_id:
                        try:
                            instance = TenureJunctionModel.objects.get(
                                tenure_junction_id=junction_id
                            )
                            category_data['bank_product_category'] = category_data['bank_product_category_id']
                            serializer = TenureJunctionSerializer(
                                instance, data=category_data, partial=True
                            )
                            if serializer.is_valid():
                                serializer.save()
                                updated_junctions.append(serializer.data)
                            else:
                                raise ValueError(serializer.errors)
                        except TenureJunctionModel.DoesNotExist:
                            # If junction_id is provided but not found, proceed to create
                            pass
                    # If no junction_id or junction not found, create a new junction
                    if not junction_id or 'instance' not in locals():
                        if not bank_product_category_id:
                            raise ValueError("bank_product_category_id missing for creating new junction")
                        
                        try:
                            bank_product_category = AdminBankProductCategoryModel.objects.filter(
                                bank_product_category_id=bank_product_category_id
                            ).first()
                            if not bank_product_category:
                                raise ValueError(f"Bank product category {bank_product_category_id} not found")
                            bank_product_id = bank_product_category.bank_product_id
                        except Exception as e:
                            raise ValueError(f"Error retrieving bank product: {str(e)}")

                        # Prepare data for creation
                        create_data = {
                            "categories": [category_data],
                            "created_by": category_data.get("updated_by")
                        }
                        
                        # Call create method
                        create_result = AdminTenureJunctionService.create_tenure_junctions(
                            create_data, bank_product_id
                        )
                        
                        if create_result["status"] == "success":
                            updated_junctions.extend(create_result["data"])
                        else:
                            raise ValueError(create_result["message"])

                return {"status": "success", "data": updated_junctions}

        except Exception as e:
            print(f"❌ Error updating tenure junctions: {e}")
            logger.error(
                f"[ERROR] updating tenure junctions: {str(e)} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_tenure_junction(junction_ids):
        try:
            with transaction.atomic():
                # Convert single ID to list for uniform processing
                if isinstance(junction_ids, str):
                    junction_ids = [junction_ids]

                # Filter and delete junctions
                deleted_count, _ = TenureJunctionModel.objects.filter(
                    tenure_junction_id__in=junction_ids
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "No tenure junctions found for the provided IDs"}

                return {
                    "status": "success",
                    "message": f"Successfully deleted {deleted_count} tenure junction(s)"
                }

        except Exception as e:
            print(f"[ERROR] Deleting tenure junction: {e}")
            logger.error(f"❌ Error deleting tenure junction: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}




class AdminCIBILScoreRequirementService:
    @staticmethod
    def get_all_requirements(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminCIBILScoreRequirementModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(bank_product__financial_institution__bank_name__icontains=search) |
                    Q(bank_product__product__product_name__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            logger.error(f"❌ Error fetching CIBIL score requirements: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return AdminCIBILScoreRequirementModel.objects.none()

    @staticmethod
    def get_requirement_by_id(requirement_id):
        try:
            instance = AdminCIBILScoreRequirementModel.objects.get(cibil_score_requirement_id=requirement_id)
            try:
                serializer = AdminCIBILScoreRequirementSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminCIBILScoreRequirementModel.DoesNotExist:
            return {"status": "error", "message": "CIBIL score requirement not found"}
        except Exception as e:
            logger.error(f"Error fetching CIBIL score requirement by ID at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_requirement(data):
        serializer = AdminCIBILScoreRequirementSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": serializer.data}
        return {"status": "error", "message": serializer.errors}

    @staticmethod
    def update_requirement(requirement_id, data):
        print(data, 'data in cibil score requirement update service')
        try:
            instance = AdminCIBILScoreRequirementModel.objects.get(cibil_score_requirement_id=requirement_id)
            serializer = AdminCIBILScoreRequirementSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminCIBILScoreRequirementModel.DoesNotExist:
            return {"status": "error", "message": "CIBIL score requirement not found"}
        except Exception as e:
            logger.error(f"[ERROR] delting cibil score requirements: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_requirement(requirement_id):
        try:
            instance = AdminCIBILScoreRequirementModel.objects.get(cibil_score_requirement_id=requirement_id)
            instance.delete()
            return {"status": "success", "message": "CIBIL score requirement deleted successfully"}
        except AdminCIBILScoreRequirementModel.DoesNotExist:
            return {"status": "error", "message": "CIBIL score requirement not found"}
        except Exception as e:
            logger.error(f"Error deleting CIBIL score requirement at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

class AdminCIBILScoreRequirementJunctionService:
    @staticmethod
    def get_all_junctions(search=None, ordering=None, bank_product_id=None, from_date=None, end_date=None, days=None, cibil_range=None, age_limit=None):
        print(bank_product_id, 'bank product id in junction service')
        try:
            queryset = AdminCIBILScoreRequirementJunctionModel.objects.all()

            # Existing date filters...
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            # Search by category name
            if search:
                queryset = queryset.filter(
                    Q(bank_product_category__category__category_name__icontains=search)
                )

            # Filter by bank product
            if bank_product_id:
                print('filtering by bank product id:', bank_product_id)
                queryset = queryset.filter(
                    cibil_score_requirement__bank_product__bank_product_id=bank_product_id
                )
                print('queryset after bank product filter:', queryset)
            if cibil_range and "-" in cibil_range:
                try:
                    cibil_parts = cibil_range.split("-")
                    min_cibil = int(cibil_parts[0])  # Always expect a min_cibil value
                    max_cibil = int(cibil_parts[1]) if cibil_parts[1] else None  # Handle empty max_cibil
                    queryset = queryset.filter(min_cibil_score=min_cibil, max_cibil_score=max_cibil)
                except ValueError:
                    pass  # Invalid format, skip filtering

            # ✅ Filter by age limit (assuming stored as string like "20-40")
            if age_limit:
                queryset = queryset.filter(age_requirement=age_limit)

            # Ordering
            if ordering:
                queryset = queryset.order_by(ordering)  

            return queryset
        except Exception as e:
            logger.error(f"[ERROR] fetching cibil score requirements junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminCIBILScoreRequirementJunctionModel.objects.none()



    @staticmethod
    def get_junction_by_id(junction_id):
        try:
            instance = AdminCIBILScoreRequirementJunctionModel.objects.get(cibil_score_requirement_junction_id=junction_id)
            try:
                serializer = AdminCIBILScoreRequirementJunctionSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminCIBILScoreRequirementJunctionModel.DoesNotExist:
            return {"status": "error", "message": "CIBIL score requirement junction not found"}

    @staticmethod
    def create_junctions(data, bank_product_id):
        try:
            with transaction.atomic():
                # ✅ Ensure CIBIL requirement exists
                cibil_requirement = AdminCIBILScoreRequirementModel.objects.filter(
                    bank_product__bank_product_id=bank_product_id
                ).first()

                if not cibil_requirement:
                    bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
                    cibil_data = {"bank_product": bank_product_id}
                    cibil_serializer = AdminCIBILScoreRequirementSerializer(data=cibil_data)

                    if cibil_serializer.is_valid():
                        cibil_requirement = cibil_serializer.save()
                    else:
                        return {"status": "error", "message": cibil_serializer.errors}

                # ✅ Normalize input into list
                data = [data] if not isinstance(data, list) else data
                print(data, "data before creation")

                created_junctions = []

                for junction_data in data:
                    categories = junction_data.get("categories", [])
                    created_by = junction_data.get("created_by")

                    # ✅ If no categories, process once with None
                    categories = categories or [None]

                    for category in categories:
                        single_junction_data = {
                            "bank_product_category": (
                                category.get("bank_product_category_id") if category else None
                            ),
                            "age_requirement": (
                                category.get("age_requirement") if category else junction_data.get("age_requirement")
                            ),
                            "min_cibil_score": (
                                category.get("min_cibil_score") if category else junction_data.get("min_cibil_score")
                            ),
                            "max_cibil_score": (
                                category.get("max_cibil_score") if category else junction_data.get("max_cibil_score")
                            ),
                            "cibil_score_requirement": str(cibil_requirement.cibil_score_requirement_id),
                            "created_by": (category.get("created_by") if category else junction_data.get("created_by")) ,
                        }

                        print(single_junction_data, "junction data before creation")

                        serializer = AdminCIBILScoreRequirementJunctionSerializer(data=single_junction_data)
                        if serializer.is_valid():
                            serializer.save()
                            created_junctions.append(serializer.data)
                        else:
                            return {"status": "error", "message": serializer.errors}

                return {"status": "success", "data": created_junctions}

        except AdminBankProductsModel.DoesNotExist:
            return {"status": "error", "message": "Bank product not found"}
        except Exception as e:
            logger.error(
                f"[ERROR] creating cibil score requirements junction: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}



    @staticmethod
    def update_junctions(data):
        print(data, "data in cibil score requirement junction bulk update service")
        try:
            categories = data.get("categories", [])
            if not categories:
                return {"status": "error", "message": "No categories provided for update"}

            updated_junctions = []

            with transaction.atomic():
                for category_data in categories:
                    junction_id = category_data.get("cibil_score_requirement_junction_id")
                    bank_product_category_id = category_data.get("bank_product_category_id")

                    if junction_id:
                        try:
                            instance = AdminCIBILScoreRequirementJunctionModel.objects.get(
                                cibil_score_requirement_junction_id=junction_id
                            )
                            category_data['bank_product_category'] = category_data['bank_product_category_id']
                            serializer = AdminCIBILScoreRequirementJunctionSerializer(
                                instance, data=category_data, partial=True
                            )
                            if serializer.is_valid():
                                serializer.save()
                                updated_junctions.append(serializer.data)
                                print("updated junction:", serializer.data)
                            else:
                                raise ValueError(serializer.errors)
                        except AdminCIBILScoreRequirementJunctionModel.DoesNotExist:
                            # If junction_id is provided but not found, proceed to create
                            pass
                    # If no junction_id or junction not found, create a new junction
                    if not junction_id or 'instance' not in locals():
                        if not bank_product_category_id:
                            raise ValueError("bank_product_category_id missing for creating new junction")
                        
                        try:
                            bank_product_category = AdminBankProductCategoryModel.objects.filter(
                                bank_product_category_id=bank_product_category_id
                            ).first()
                            if not bank_product_category:
                                raise ValueError(f"Bank product category {bank_product_category_id} not found")
                            bank_product_id = bank_product_category.bank_product_id
                        except Exception as e:
                            raise ValueError(f"Error retrieving bank product: {str(e)}")

                        # Prepare data for creation
                        create_data = {
                            "categories": [category_data],
                            "created_by": category_data.get("updated_by")
                        }
                        
                        # Call create method
                        create_result = AdminCIBILScoreRequirementJunctionService.create_junctions(
                            create_data, bank_product_id
                        )
                        
                        if create_result["status"] == "success":
                            updated_junctions.extend(create_result["data"])
                        else:
                            raise ValueError(create_result["message"])

                return {"status": "success", "data": updated_junctions}

        except Exception as e:
            print(f"❌ Error updating cibil score requirement junctions: {e}")
            logger.error(
                f"[ERROR] bulk updating cibil score requirement junctions: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}


    @staticmethod
    def delete_junction(junction_ids):
        try:
            with transaction.atomic():
                if isinstance(junction_ids, str):
                    junction_ids = [junction_ids]

                deleted_count, _ = AdminCIBILScoreRequirementJunctionModel.objects.filter(
                    cibil_score_requirement_junction_id__in=junction_ids
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "No CIBIL score requirement junctions found for the provided IDs"}

                return {
                    "status": "success",
                    "message": f"Successfully deleted {deleted_count} CIBIL score requirement junction(s)"
                }

        except Exception as e:
            logger.error(f"[ERROR] deleting cibilscorerequirements junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}
        


class AdminRateOfInterestService:
    @staticmethod
    def get_all_rates(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminRateOfInterestModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(bank_product__financial_institution__bank_name__icontains=search) |
                    Q(bank_product__product__product_name__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            logger.error(f"[ERROR] fetching rate of interest : {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminRateOfInterestModel.objects.none()

    @staticmethod
    def get_rate_by_id(rate_id):
        try:
            instance = AdminRateOfInterestModel.objects.get(rate_of_interest_id=rate_id)
            try:
                serializer = AdminRateOfInterestSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminRateOfInterestModel.DoesNotExist:
            return {"status": "error", "message": "Rate of interest not found"}

    @staticmethod
    def create_rate(data):
        serializer = AdminRateOfInterestSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": serializer.data}
        return {"status": "error", "message": serializer.errors}

    @staticmethod
    def update_rate(rate_id, data):
        try:
            instance = AdminRateOfInterestModel.objects.get(rate_of_interest_id=rate_id)
            serializer = AdminRateOfInterestSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminRateOfInterestModel.DoesNotExist:
            return {"status": "error", "message": "Rate of interest not found"}
        except Exception as e:
            logger.error(f"[ERROR] rate of intrerest not found: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_rate(rate_id):
        try:
            instance = AdminRateOfInterestModel.objects.get(rate_of_interest_id=rate_id)
            instance.delete()
            return {"status": "success", "message": "Rate of interest deleted successfully"}
        except AdminRateOfInterestModel.DoesNotExist:
            return {"status": "error", "message": "Rate of interest not found"}

class AdminRateOfInterestJunctionService:
    @staticmethod
    def get_all_junctions(search=None, ordering=None, bank_product_id=None, from_date=None, end_date=None, days=None, salary_range=None, loan_amount_range=None, cibil_score=None, rate_of_interest=None, processing_fee=None):
        try:
            queryset = AdminRateOfInterestJunctionModel.objects.select_related('rate_of_interest_id', 'bank_product_category').all()

            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            # Salary range filtering logic
            if salary_range:
                try:
                    queryset = queryset.filter(salary_range=salary_range)
                except ValueError:
                    return {"status": "error", "message": "Invalid salary range format. Use 'min-max' (e.g., '10000-50000')."}

            # Loan amount range filtering logic
            if loan_amount_range:
                try:
                    queryset = queryset.filter(loan_amount_range=loan_amount_range)
                except ValueError:
                    return {"status": "error", "message": "Invalid loan amount range format. Use 'min-max' (e.g., '500000-1000000')."}

            # CIBIL score filtering logic
            if cibil_score:
                try:
                    queryset = queryset.filter(cibil_score=cibil_score)
                except ValueError:
                    return {"status": "error", "message": "Invalid CIBIL score range format. Use 'min-max' (e.g., '600-800')."}

            # Rate of interest filtering logic
            if rate_of_interest:
                try:
                    rate_of_interest = Decimal(rate_of_interest)
                    queryset = queryset.filter(rate_of_interest=rate_of_interest)
                except (ValueError, InvalidOperation):
                    return {"status": "error", "message": "Invalid rate of interest format. Use a decimal number (e.g., '5.50')."}

            # Processing fee filtering logic
            if processing_fee:
                try:
                    processing_fee = Decimal(processing_fee)
                    queryset = queryset.filter(processing_fee=processing_fee)
                except (ValueError, InvalidOperation):
                    return {"status": "error", "message": "Invalid processing fee format. Use a decimal number (e.g., '1000.00')."}

            if search:
                queryset = queryset.filter(
                    Q(bank_product_category__category__category_name__icontains=search) |
                    Q(salary_range__icontains=search) |
                    Q(loan_amount_range__icontains=search) |
                    Q(cibil_score__icontains=search) |
                    Q(rate_of_interest__icontains=search) |
                    Q(processing_fee__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('rate_of_interest')  # Default ordering

            if bank_product_id:
                queryset = queryset.filter(rate_of_interest_id__bank_product__bank_product_id=bank_product_id)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching rate of interest junctions: {e}")
            logger.error(f"[ERROR] error fetching rate of interest junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminRateOfInterestJunctionModel.objects.none()

    @staticmethod
    def get_junction_by_id(junction_id):
        try:
            instance = AdminRateOfInterestJunctionModel.objects.get(rate_of_interest_junction_id=junction_id)
            try:
                serializer = AdminRateOfInterestJunctionSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminRateOfInterestJunctionModel.DoesNotExist:
            return {"status": "error", "message": "Rate of interest junction not found"}

    @staticmethod
    def create_rate_of_interest_junctions(data, bank_product_id):
        try:
            with transaction.atomic():
                # ✅ Ensure Rate of Interest exists for this bank product
                rate_of_interest = AdminRateOfInterestModel.objects.filter(
                    bank_product__bank_product_id=bank_product_id
                ).first()

                if not rate_of_interest:
                    bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
                    rate_data = {"bank_product": str(bank_product.bank_product_id)}
                    rate_serializer = AdminRateOfInterestSerializer(data=rate_data)

                    if rate_serializer.is_valid():
                        rate_of_interest = rate_serializer.save()
                    else:
                        return {"status": "error", "message": rate_serializer.errors}

                # ✅ Normalize input
                data = [data] if not isinstance(data, list) else data
                created_junctions = []

                for junction_data in data:
                    categories = junction_data.get("categories", [])
                    created_by = junction_data.get("created_by")
                    categories = categories or [None]  # Handle no categories

                    for category in categories:
                        single_junction_data = {
                            "bank_product_category": (
                                category.get("bank_product_category_id") if category else None
                            ),
                            "cibil_score": (
                                category.get("cibil_score") if category else junction_data.get("cibil_score")
                            ),
                            "loan_amount_range": (
                                category.get("loan_amount_range") if category else junction_data.get("loan_amount_range")
                            ),
                            "rate_of_interest": (
                                category.get("rate_of_interest") if category else junction_data.get("rate_of_interest")
                            ),
                            "processing_fee": (
                                category.get("processing_fee") if category else junction_data.get("processing_fee")
                            ),
                             "processing_fee_type": (
                                category.get("processing_fee_type") if category else junction_data.get("processing_fee_type")
                            ),
                            "salary_range": (
                                category.get("salary_range") if category else junction_data.get("salary_range")
                            ),
                            "rate_of_interest_id": str(rate_of_interest.rate_of_interest_id),
                            "created_by": (category.get("created_by") if category else created_by)
                        }

                        print("➡️ Junction data before creation:", single_junction_data)

                        serializer = AdminRateOfInterestJunctionSerializer(data=single_junction_data)
                        if serializer.is_valid():
                            serializer.save()
                            created_junctions.append(serializer.data)
                        else:
                            return {"status": "error", "message": serializer.errors}

                return {"status": "success", "data": created_junctions}

        except AdminBankProductsModel.DoesNotExist:
            return {"status": "error", "message": "Bank product not found"}
        except Exception as e:
            print(f"❌ Error creating Rate of Interest junctions: {e}")
            logger.error(
                f"[ERROR] creating Rate of Interest junctions: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True,
            )
            return {"status": "error", "message": str(e)}


    @staticmethod
    def update_rate_of_interest_junctions(data):
        try:
            categories = data.get("categories", [])
            if not categories:
                return {"status": "error", "message": "No categories provided for update"}

            updated_junctions = []

            with transaction.atomic():
                for category_data in categories:
                    junction_id = category_data.get("rate_of_interest_junction_id")
                    bank_product_category_id = category_data.get("bank_product_category_id")

                    if junction_id:
                        try:
                            instance = AdminRateOfInterestJunctionModel.objects.get(
                                rate_of_interest_junction_id=junction_id
                            )
                            category_data['bank_product_category'] = category_data['bank_product_category_id']
                            serializer = AdminRateOfInterestJunctionSerializer(
                                instance, data=category_data, partial=True
                            )
                            if serializer.is_valid():
                                serializer.save()
                                updated_junctions.append(serializer.data)
                            else:
                                raise ValueError(serializer.errors)
                        except AdminRateOfInterestJunctionModel.DoesNotExist:
                            # If junction_id is provided but not found, proceed to create
                            pass
                    # If no junction_id or junction not found, create a new junction
                    if not junction_id or 'instance' not in locals():
                        if not bank_product_category_id:
                            raise ValueError("bank_product_category_id missing for creating new junction")
                        
                        try:
                            bank_product_category = AdminBankProductCategoryModel.objects.filter(
                                bank_product_category_id=bank_product_category_id
                            ).first()
                            if not bank_product_category:
                                raise ValueError(f"Bank product category {bank_product_category_id} not found")
                            bank_product_id = bank_product_category.bank_product_id
                        except Exception as e:
                            raise ValueError(f"Error retrieving bank product: {str(e)}")

                        # Prepare data for creation
                        create_data = {
                            "categories": [category_data],
                            "created_by": category_data.get("updated_by")
                        }
                        
                        # Call create method
                        create_result = AdminRateOfInterestJunctionService.create_rate_of_interest_junctions(
                            create_data, bank_product_id
                        )
                        
                        if create_result["status"] == "success":
                            updated_junctions.extend(create_result["data"])
                        else:
                            raise ValueError(create_result["message"])

                return {"status": "success", "data": updated_junctions}

        except Exception as e:
            print(f"❌ Error updating rate of interest junctions: {e}")
            logger.error(
                f"[ERROR] updating rate of interest junctions: {str(e)} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_junction(junction_ids):
        try:
            with transaction.atomic():
                # Convert single ID to list for uniform processing
                if isinstance(junction_ids, str):
                    junction_ids = [junction_ids]

                # Filter and delete junctions
                deleted_count, _ = AdminRateOfInterestJunctionModel.objects.filter(
                    rate_of_interest_junction_id__in=junction_ids
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "No rate of interest junctions found for the provided IDs"}

                return {
                    "status": "success",
                    "message": f"Successfully deleted {deleted_count} rate of interest junction(s)"
                }

        except Exception as e:
            print(f"❌ Error deleting rate of interest junction: {e}")
            logger.error(f"[ERROR] deleting rate of interest junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}
        



class AdminAmountBasedROIService:
    @staticmethod
    def get_all_rois(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminAmountBasedROIModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(bank_product__financial_institution__bank_name__icontains=search) |
                    Q(bank_product__product__product_name__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching amount-based ROI records: {e}")
            logger.error(f"[ERROR] fetching amount based roi records: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminAmountBasedROIModel.objects.none()

    @staticmethod
    def get_roi_by_id(roi_id):
        try:
            instance = AdminAmountBasedROIModel.objects.get(amount_based_roi_id=roi_id)
            try:
                serializer = AdminAmountBasedROISerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminAmountBasedROIModel.DoesNotExist:
            return {"status": "error", "message": "Amount-based ROI not found"}

    @staticmethod
    def create_roi(data):
        serializer = AdminAmountBasedROISerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": serializer.data}
        return {"status": "error", "message": serializer.errors}

    @staticmethod
    def update_roi(roi_id, data):
        try:
            instance = AdminAmountBasedROIModel.objects.get(amount_based_roi_id=roi_id)
            serializer = AdminAmountBasedROISerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except AdminAmountBasedROIModel.DoesNotExist:
            return {"status": "error", "message": "Amount-based ROI not found"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_roi(roi_id):
        try:
            instance = AdminAmountBasedROIModel.objects.get(amount_based_roi_id=roi_id)
            instance.delete()
            return {"status": "success", "message": "Amount-based ROI deleted successfully"}
        except AdminAmountBasedROIModel.DoesNotExist:
            return {"status": "error", "message": "Amount-based ROI not found"}
        

class AdminAmountBasedROIJunctionService:
    @staticmethod
    def get_all_junctions(search=None, ordering=None,  from_date=None, end_date=None, days=None, loan_amount_range=None, cibil_range=None, rate_of_interest=None,bank_product_id=None):
        print(bank_product_id,'bank product id in get all amount based rois ')
        try:
            queryset = AdminAmountBasedROIJunctionModel.objects.select_related('amount_based_roi_id', 'bank_product_category').all()

            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if bank_product_id:
                print(bank_product_id,'bank product id in servcie in amount based roi')
                queryset = queryset.filter(amount_based_roi_id__bank_product__bank_product_id=bank_product_id)

            # Loan amount range filtering logic
            if loan_amount_range:
                try:
                    queryset = queryset.filter(loan_amount_range=loan_amount_range)
                except ValueError:
                    return {"status": "error", "message": "Invalid loan amount range format. Use 'min-max' (e.g., '500000-1000000')."}

            # CIBIL range filtering logic
            if cibil_range:
                try:
                    queryset = queryset.filter(cibil_range=cibil_range)
                except ValueError:
                    return {"status": "error", "message": "Invalid CIBIL range format. Use 'min-max' (e.g., '600-800')."}

            # Rate of interest filtering logic
            if rate_of_interest:
                try:
                    rate_of_interest = Decimal(rate_of_interest)
                    queryset = queryset.filter(rate_of_interest=rate_of_interest)
                except (ValueError, InvalidOperation):
                    return {"status": "error", "message": "Invalid rate of interest format. Use a decimal number (e.g., '5.50')."}

            if search:
                queryset = queryset.filter(
                    Q(bank_product_category__category__category_name__icontains=search) |
                    Q(loan_amount_range__icontains=search) |
                    Q(cibil_range__icontains=search) |
                    Q(rate_of_interest__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('rate_of_interest')  # Default ordering

            
               

            return queryset
        except Exception as e:
            print(f"❌ Error fetching amount-based ROI junctions: {e}")
            logger.error(f"[ERROR] fetching amount based roi junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminAmountBasedROIJunctionModel.objects.none()



    @staticmethod
    def get_junction_by_id(junction_id):
        try:
            instance = AdminAmountBasedROIJunctionModel.objects.get(amount_based_roi_junction_id=junction_id)
            try:
                serializer = AdminAmountBasedROIJunctionSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminAmountBasedROIJunctionModel.DoesNotExist:
            return {"status": "error", "message": "Amount-based ROI junction not found"}

    @staticmethod
    def create_amount_based_roi_junctions(data, bank_product_id):
        print(data,'data in creation of amount based roi')
        try:
            with transaction.atomic():
                # ✅ Ensure Amount-Based ROI exists for this bank product
                amount_based_roi = AdminAmountBasedROIModel.objects.filter(
                    bank_product_id=bank_product_id
                ).first()

                if not amount_based_roi:
                    bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
                    roi_data = {"bank_product": str(bank_product.bank_product_id)}
                    roi_serializer = AdminAmountBasedROISerializer(data=roi_data)
                    if roi_serializer.is_valid():
                        amount_based_roi = roi_serializer.save()
                    else:
                        return {"status": "error", "message": roi_serializer.errors}

                # Normalize input into a list
                if not isinstance(data, list):
                    data = [data]

                created_junctions = []

                for junction_data in data:
                    categories = junction_data.get("categories", [])
                    created_by = junction_data.get("created_by")
                    categories = categories or [None]  # Handle empty categories

                    for category in categories:
                        single_junction_data = {
                            "bank_product_category": (
                                category.get("bank_product_category_id") if category else None
                            ),
                            "cibil_range": (
                                category.get("cibil_range") if category else junction_data.get("cibil_range")
                            ),
                            "loan_amount_range": (
                                category.get("loan_amount_range") if category else junction_data.get("loan_amount_range")
                            ),
                            "rate_of_interest": (
                                category.get("rate_of_interest") if category else junction_data.get("rate_of_interest")
                            ),
                            "amount_based_roi_id": str(amount_based_roi.amount_based_roi_id),
                            "created_by": (
                                category.get("created_by") if category else created_by
                            ),
                        }

                        serializer = AdminAmountBasedROIJunctionSerializer(data=single_junction_data)
                        if serializer.is_valid():
                            serializer.save()
                            created_junctions.append(serializer.data)
                        else:
                            return {"status": "error", "message": serializer.errors}

                return {"status": "success", "data": created_junctions}

        except AdminBankProductsModel.DoesNotExist:
            return {"status": "error", "message": "Bank product not found"}
        except Exception as e:
            logger.error(
                f"[ERROR] creating amount-based ROI junctions: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}

        

    @staticmethod
    def update_amount_based_roi_junctions(data):
        try:
            categories = data.get("categories", [])
            if not categories:
                return {"status": "error", "message": "No categories provided for update"}

            updated_junctions = []

            with transaction.atomic():
                for category_data in categories:
                    junction_id = category_data.get("amount_based_roi_junction_id")
                    bank_product_category_id = category_data.get("bank_product_category_id")

                    if junction_id:
                        try:
                            instance = AdminAmountBasedROIJunctionModel.objects.get(
                                amount_based_roi_junction_id=junction_id
                            )
                            category_data['bank_product_category'] = category_data['bank_product_category_id']
                            serializer = AdminAmountBasedROIJunctionSerializer(
                                instance, data=category_data, partial=True
                            )
                            if serializer.is_valid():
                                serializer.save()
                                updated_junctions.append(serializer.data)
                            else:
                                raise ValueError(serializer.errors)
                        except AdminAmountBasedROIJunctionModel.DoesNotExist:
                            # If junction_id is provided but not found, proceed to create
                            pass
                    # If no junction_id or junction not found, create a new junction
                    if not junction_id or 'instance' not in locals():
                        if not bank_product_category_id:
                            raise ValueError("bank_product_category_id missing for creating new junction")
                        
                        try:
                            bank_product_category = AdminBankProductCategoryModel.objects.filter(
                                bank_product_category_id=bank_product_category_id
                            ).first()
                            if not bank_product_category:
                                raise ValueError(f"Bank product category {bank_product_category_id} not found")
                            bank_product_id = bank_product_category.bank_product_id
                        except Exception as e:
                            raise ValueError(f"Error retrieving bank product: {str(e)}")

                        # Prepare data for creation
                        create_data = {
                            "categories": [category_data],
                            "created_by": category_data.get("updated_by")
                        }
                        
                        # Call create method
                        create_result = AdminAmountBasedROIJunctionService.create_amount_based_roi_junctions(
                            create_data, bank_product_id
                        )
                        
                        if create_result["status"] == "success":
                            updated_junctions.extend(create_result["data"])
                        else:
                            raise ValueError(create_result["message"])

                return {"status": "success", "data": updated_junctions}

        except Exception as e:
            print(f"❌ Error updating amount-based ROI junctions: {e}")
            logger.error(
                f"[ERROR] updating amount-based ROI junctions: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}


    @staticmethod
    def delete_junction(junction_ids):
        try:
            with transaction.atomic():
                # Convert single ID to list for uniform processing
                if isinstance(junction_ids, str):
                    junction_ids = [junction_ids]

                # Filter and delete junctions
                deleted_count, _ = AdminAmountBasedROIJunctionModel.objects.filter(
                    amount_based_roi_junction_id__in=junction_ids
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "No amount-based ROI junctions found for the provided IDs"}

                return {
                    "status": "success",
                    "message": f"Successfully deleted {deleted_count} amount-based ROI junction(s)"
                }

        except Exception as e:
            print(f"❌ Error deleting amount-based ROI junction: {e}")
            logger.error(f"[ERROR] deleting amount based roiu junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}

# balance transfer roi
class BalanceTransferROIService:
    @staticmethod
    def get_categories_by_bank_product(bank_product_id):
        try:
            categories = AdminBankProductCategoryModel.objects.filter(bank_product_id=bank_product_id)
            try:
                serializer = AdminBankProductCategorySerializer(categories, many=True)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"❌ Error fetching categories: {e}")
            logger.error(f"[ERROR] fetching categories: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def get_all_balance_transfer_rois(search=None, ordering=None, bank_product_id=None, from_date=None, end_date=None, days=None, loan_amount_range=None, rate_of_interest=None, processing_fee_type=None, processing_fee_value=None, minimum_emis_completed=None):
        try:
            queryset = AdminBalanceTransferROIJunctionModel.objects.select_related('balance_transfer_roi', 'bank_product_category').all()

            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if bank_product_id:
                queryset = queryset.filter(balance_transfer_roi__bank_product_id=bank_product_id)

            # Loan amount range filtering logic
            if loan_amount_range:
                try:
                    queryset = queryset.filter(loan_amount_range=loan_amount_range)
                except ValueError:
                    return {"status": "error", "message": "Invalid loan amount range format. Use 'min-max' (e.g., '500000-1000000')."}

            # Rate of interest filtering logic
            if rate_of_interest:
                try:
                    rate_of_interest = Decimal(rate_of_interest)
                    queryset = queryset.filter(rate_of_interest=rate_of_interest)
                except (ValueError, InvalidOperation):
                    return {"status": "error", "message": "Invalid rate of interest format. Use a decimal number (e.g., '5.50')."}

            # Processing fee type filtering logic
            if processing_fee_type:
                if processing_fee_type not in ['amount', 'percentage']:
                    return {"status": "error", "message": "Invalid processing fee type. Use 'amount' or 'percentage'."}
                queryset = queryset.filter(processing_fee_type=processing_fee_type)

            # Processing fee value filtering logic
            if processing_fee_value:
                try:
                    processing_fee_value = Decimal(processing_fee_value)
                    queryset = queryset.filter(processing_fee_value=processing_fee_value)
                except (ValueError, InvalidOperation):
                    return {"status": "error", "message": "Invalid processing fee value format. Use a decimal number (e.g., '1000.00')."}

            # Minimum EMIs completed filtering logic
            if minimum_emis_completed:
                try:
                    minimum_emis_completed = int(minimum_emis_completed)
                    queryset = queryset.filter(minimum_emis_completed=minimum_emis_completed)
                except ValueError:
                    return {"status": "error", "message": "Invalid minimum EMIs completed format. Use an integer (e.g., '6')."}
                # Handle explicit null for minimum_emis_completed
            elif minimum_emis_completed == "null":
                queryset = queryset.filter(minimum_emis_completed__isnull=True)

            # Search filter
            if search:
                queryset = queryset.filter(
                    Q(bank_product_category__category__category_name__icontains=search) |
                    Q(loan_amount_range__icontains=search) |
                    Q(rate_of_interest__icontains=search) |
                    Q(processing_fee_type__icontains=search) |
                    Q(processing_fee_value__icontains=search) |
                    Q(minimum_emis_completed__icontains=search) |
                    Q(balance_transfer_roi__bank_product__product__product_name__icontains=search)
                )

            # Bank product ID filter


            # Ordering
            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('rate_of_interest')  # Default ordering

            return queryset
        except Exception as e:
            print(f"❌ Error fetching balance transfer ROI junctions: {e}")
            logger.error(f"[ERROR] error fetching balance tranfer roi junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminBalanceTransferROIJunctionModel.objects.none()

    @staticmethod
    def get_balance_transfer_roi_by_id(balance_transfer_roi_junction_id):
        try:
            instance = AdminBalanceTransferROIJunctionModel.objects.get(balance_transfer_roi_junction_id=balance_transfer_roi_junction_id)
            try:
                serializer = AdminBalanceTransferROIJunctionSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminBalanceTransferROIJunctionModel.DoesNotExist:
            print(f"Record not found for balance_transfer_roi_junction_id: {balance_transfer_roi_junction_id}")
            return {"status": "error", "message": "Balance transfer ROI junction not found"}

    @staticmethod
    def create_balance_transfer_roi_junction(data, bank_product_id):
        try:
            with transaction.atomic():
                # ✅ Ensure Balance Transfer ROI exists for this bank product
                balance_transfer_roi = AdminBalanceTransferROIModel.objects.filter(
                    bank_product_id=bank_product_id
                ).first()

                if not balance_transfer_roi:
                    bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
                    roi_data = {"bank_product": str(bank_product.bank_product_id)}
                    roi_serializer = AdminBalanceTransferROISerializer(data=roi_data)

                    if roi_serializer.is_valid():
                        balance_transfer_roi = roi_serializer.save()
                    else:
                        return {"status": "error", "message": roi_serializer.errors}

                # ✅ Normalize input
                data = [data] if not isinstance(data, list) else data
                created_junctions = []

                for junction_data in data:
                    categories = junction_data.get("categories", [])
                    created_by = junction_data.get("created_by")

                    # ✅ If no categories, process once with None
                    categories = categories or [None]

                    for category in categories:
                        single_junction_data = {
                            "bank_product_category": (
                                category.get("bank_product_category_id") if category else None
                            ),
                            "loan_amount_range": (
                                category.get("loan_amount_range") if category else junction_data.get("loan_amount_range")
                            ),
                            "rate_of_interest": (
                                category.get("rate_of_interest") if category else junction_data.get("rate_of_interest")
                            ),
                            "processing_fee_type": (
                                category.get("processing_fee_type") if category else junction_data.get("processing_fee_type")
                            ),
                            "processing_fee_value": (
                                category.get("processing_fee_value") if category else junction_data.get("processing_fee_value")
                            ),
                            "minimum_emis_completed": (
                                category.get("minimum_emis_completed") if category else junction_data.get("minimum_emis_completed")
                            ),
                            "balance_transfer_roi": str(balance_transfer_roi.balance_transfer_roi_id),
                            "created_by": (
                                category.get("created_by") if category else created_by
                            ),
                        }

                        print("➡️ Junction data before creation:", single_junction_data)

                        serializer = AdminBalanceTransferROIJunctionSerializer(data=single_junction_data)
                        if serializer.is_valid():
                            serializer.save()
                            created_junctions.append(serializer.data)
                        else:
                            return {"status": "error", "message": serializer.errors}

                return {"status": "success", "data": created_junctions}

        except AdminBankProductsModel.DoesNotExist:
            return {"status": "error", "message": "Bank product not found"}
        except Exception as e:
            print(f"❌ Error creating balance transfer ROI junctions: {e}")
            logger.error(
                f"[ERROR] creating balance transfer ROI junctions: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True,
            )
            return {"status": "error", "message": str(e)}


    @staticmethod
    def update_balance_transfer_roi_junction(data):
        print(data,'data in update')
        try:
            categories = data.get("categories", [])
            if not categories:
                return {"status": "error", "message": "No categories provided for update"}

            updated_junctions = []

            with transaction.atomic():
                for category_data in categories:
                    junction_id = category_data.get("balance_transfer_roi_junction_id")
                    bank_product_category_id = category_data.get("bank_product_category_id")


                    try:
                        instance = AdminBalanceTransferROIJunctionModel.objects.get(
                            balance_transfer_roi_junction_id=junction_id
                        )
                        category_data['bank_product_category'] = category_data['bank_product_category_id']
                        serializer = AdminBalanceTransferROIJunctionSerializer(
                            instance, data=category_data, partial=True
                        )
                        if serializer.is_valid():
                            serializer.save()
                            updated_junctions.append(serializer.data)
                        else:
                            raise ValueError(serializer.errors)

                    except AdminBalanceTransferROIJunctionModel.DoesNotExist:
                        # Retrieve bank_product_id using bank_product_category_id
                        if not bank_product_category_id:
                            raise ValueError("bank_product_category_id missing for creating new junction")
                        
                        try:
                            bank_product_category = AdminBankProductCategoryModel.objects.filter(
                                bank_product_category_id=bank_product_category_id
                            ).first()
                            if not bank_product_category:
                                raise ValueError(f"Bank product category {bank_product_category_id} not found")
                            bank_product_id = bank_product_category.bank_product_id
                        except Exception as e:
                            raise ValueError(f"Error retrieving bank product: {str(e)}")

                        # Prepare data for creation
                        create_data = {
                            "categories": [category_data],
                            "created_by": category_data.get("updated_by")
                        }
                        
                        # Call create method
                        create_result = BalanceTransferROIService.create_balance_transfer_roi_junction(
                            create_data, bank_product_id
                        )
                        
                        if create_result["status"] == "success":
                            updated_junctions.extend(create_result["data"])
                        else:
                            raise ValueError(create_result["message"])

                return {"status": "success", "data": updated_junctions}

        except Exception as e:
            logger.error(
                f"[ERROR] updating balance transfer ROI junctions: {str(e)} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}


    @staticmethod
    def delete_balance_transfer_roi_junction(junction_ids):
        try:
            with transaction.atomic():
                # Convert single ID to list for uniform processing
                if isinstance(junction_ids, str):
                    junction_ids = [junction_ids]

                # Filter and delete junctions
                deleted_count, _ = AdminBalanceTransferROIJunctionModel.objects.filter(
                    balance_transfer_roi_junction_id__in=junction_ids
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "No balance transfer ROI junctions found for the provided IDs"}

                return {
                    "status": "success",
                    "message": f"Successfully deleted {deleted_count} balance transfer ROI junction(s)"
                }

        except Exception as e:
            print(f"❌ Error deleting balance transfer ROI junction: {e}")
            logger.error(f"[ERROR] deleting balance transfer roi junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}
        

#PAYOUT JUNCTION 
class AdminPayoutSlabsJunctionService:
    @staticmethod
    def get_all_payout_slabs_junctions(search=None, ordering=None, bank_product_id=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminPayoutSlabsJunctionModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(slab__bank_product__financial_institution__bank_name__icontains=search) |
                    Q(slab__bank_product__product__product_name__icontains=search) |
                    Q(min_amount__icontains=search) |
                    Q(max_amount__icontains=search) |
                    Q(payout_percentage__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)
            if bank_product_id:
                queryset = queryset.filter(slab__bank_product_id=bank_product_id)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching payout slabs junctions: {e}")
            logger.error(f"[ERROR] fetching payout slabs junctions junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminPayoutSlabsJunctionModel.objects.none()

    @staticmethod
    def get_payout_slab_junction_by_id(payout_slab_id):
        try:
            instance = AdminPayoutSlabsJunctionModel.objects.get(payout_slab_id=payout_slab_id)
            try:
                serializer = AdminPayoutSlabsJunctionSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminPayoutSlabsJunctionModel.DoesNotExist:
            return {"status": "error", "message": "Payout slab junction not found"}

    @staticmethod
    def create_payout_slab_junction(data, bank_product_id=None):
        print(data, 'data in payout slab junction creation')
        try:
            with transaction.atomic():
                # Validate bank_product_id
                if not bank_product_id:
                    return {"status": "error", "message": "bank_product_id is required in query parameters."}
                
                # try:
                #     uuid.UUID(bank_product_id)
                # except ValueError:
                #     return {"status": "error", "message": "bank_product_id must be a valid UUID"}

                # Check if slab exists for the bank_product_id
                slab_instance = AdminPayoutSlabsModel.objects.filter(bank_product_id=bank_product_id).first()
                if not slab_instance:
                    # Create new slab if none exists
                    try:
                        bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
                        slab_instance = AdminPayoutSlabsModel.objects.create(bank_product_id=bank_product_id)
                    except AdminBankProductsModel.DoesNotExist:
                        return {"status": "error", "message": "Bank product not found"}

                # Process list of junction records
                slabs = data.get('slabs', [])
                if not slabs:
                    return {"status": "error", "message": "No slabs provided in the request."}

                # Process list of junction records
                created_junctions = []
                for junction_data in slabs:
                    junction_data['slab'] = str(slab_instance.slab_id)
                    serializer = AdminPayoutSlabsJunctionSerializer(data=junction_data)
                    if serializer.is_valid():
                        junction = serializer.save()
                        created_junctions.append(AdminPayoutSlabsJunctionSerializer(junction).data)
                    else:
                        return {"status": "error", "message": serializer.errors}

                return {"status": "success", "data": created_junctions}
        except Exception as e:
            print(f"❌ Error creating payout slab junction: {e}")
            logger.error(f"[ERROR] creating payout slab junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_payout_slab_junction(payout_slab_id, data):
        try:
            with transaction.atomic():
                instance = AdminPayoutSlabsJunctionModel.objects.get(payout_slab_id=payout_slab_id)
                serializer = AdminPayoutSlabsJunctionSerializer(instance, data=data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    updated_instance = AdminPayoutSlabsJunctionModel.objects.get(payout_slab_id=payout_slab_id)
                    updated_serializer = AdminPayoutSlabsJunctionSerializer(updated_instance)
                    return {"status": "success", "data": updated_serializer.data}
                return {"status": "error", "message": serializer.errors}
        except AdminPayoutSlabsJunctionModel.DoesNotExist:
            return {"status": "error", "message": "Payout slab junction not found"}
        except Exception as e:
            logger.error(f"[ERROR] updating payout slab  junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_payout_slab_junction(payout_slab_id):
        try:
            instance = AdminPayoutSlabsJunctionModel.objects.get(payout_slab_id=payout_slab_id)
            instance.delete()
            return {"status": "success", "message": "Payout slab junction deleted successfully"}
        except AdminPayoutSlabsJunctionModel.DoesNotExist:
            return {"status": "error", "message": "Payout slab junction not found"}
#multiplier Jumction

class AdminMultiplierJunctionService:
    @staticmethod
    def get_all_multiplier_junctions(search=None, ordering=None, bank_product_id=None, from_date=None, end_date=None, days=None, salary_range=None, multiplier_values=None):
        try:
            queryset = AdminMultiplierJunctionModel.objects.select_related('multiplier', 'bank_product_category').all()

            # Date filtering logic
            if from_date:
                try:
                    from_date = parse_date(from_date).date()
                except ValueError:
                    from_date = None
            if end_date:
                try:
                    end_date = parse_date(end_date).date()
                    end_date = datetime.combine(end_date, datetime.max.time())
                except ValueError:
                    end_date = None

            if days and "-" in days:
                try:
                    days_int = int(days)
                    from_date = timezone.now().date() - timedelta(days=abs(days_int))
                    end_date = timezone.now().date()
                except ValueError:
                    pass
            elif days and days.isdigit():
                try:
                    from_date = timezone.now().date()
                    end_date = from_date + timedelta(days=int(days))
                except ValueError:
                    pass
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            # Salary range filtering logic
            if salary_range and "-" in salary_range:
                try:
                    min_salary, max_salary = map(int, salary_range.split("-"))
                    queryset = queryset.filter(salary_range_min=min_salary, salary_range_max=max_salary)
                except ValueError:
                    pass  # Invalid format, skip filtering

            # Multiplier values filtering logic
            if multiplier_values:
                try:
                    multiplier_values = Decimal(multiplier_values)
                    queryset = queryset.filter(multiplier_values=multiplier_values)
                except (ValueError, InvalidOperation):
                    pass  # Invalid format, skip filtering

            # Search by category name, bank name, or product name
            if search:
                queryset = queryset.filter(
                    Q(bank_product_category__category__category_name__icontains=search) |
                    Q(multiplier__bank_product__financial_institution__bank_name__icontains=search) |
                    Q(multiplier__bank_product__product__product_name__icontains=search) |
                    Q(salary_range_min__icontains=search) |
                    Q(salary_range_max__icontains=search) |
                    Q(multiplier_values__icontains=search) |
                    Q(salary_range__icontains=search)
                )

            # Filter by bank product
            if bank_product_id:
                
                queryset = queryset.filter(multiplier__bank_product__bank_product_id=bank_product_id)
                

            # Ordering
            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('salary_range_min')

            return queryset
        except Exception as e:
            logger.error(f"[ERROR] fetching mutltipier junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminMultiplierJunctionModel.objects.none()

    @staticmethod
    def get_multiplier_junction_by_id(multiplier_junction_id):
        try:
            instance = AdminMultiplierJunctionModel.objects.get(multiplier_junction_id=multiplier_junction_id)
            try:
                serializer = AdminMultiplierJunctionSearilizer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminMultiplierJunctionModel.DoesNotExist:
            return {"status": "error", "message": "Multiplier junction not found"}

    @staticmethod
    def create_multiplier_junctions(data, bank_product_id):
        print(data,'data in multiplier creation ')
        try:
            with transaction.atomic():
                # ✅ Ensure multiplier exists for this bank_product
                multiplier = AdminMultiplierModel.objects.filter(
                    bank_product__bank_product_id=bank_product_id
                ).first()

                if not multiplier:
                    bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
                    multiplier_data = {"bank_product": bank_product_id}
                    multiplier_serializer = AdminMultiplierSerializer(data=multiplier_data)

                    if multiplier_serializer.is_valid():
                        multiplier = multiplier_serializer.save()
                    else:
                        return {"status": "error", "message": multiplier_serializer.errors}

                # ✅ Normalize input into list
                data = [data] if not isinstance(data, list) else data

                created_junctions = []

                for junction_data in data:
                    categories = junction_data.get("categories", [])
                    

                    # ✅ If no categories, process once with None
                    categories = categories or [None]
                    print(categories,'category of cration in multiplier')

                    

                    for category in categories:
                        if category.get('created_by'):
                            created_by = category.get('created_by')
                        else:
                           created_by = category.get('updated_by') 

                        print(created_by,'created_by in view')
                        single_junction_data = {
                            "multiplier": str(multiplier.multiplier_id),
                            "bank_product_category": (
                                category.get("bank_product_category_id") if category else None
                            ),
                            "salary_range_min": (
                                category.get("salary_range_min") if category else junction_data.get("salary_range_min")
                            ),
                            "salary_range_max": (
                                category.get("salary_range_max") if category else junction_data.get("salary_range_max")
                            ),
                            "multiplier_values": (
                                category.get("multiplier_values") if category else junction_data.get("multiplier_values")
                            ),
                            "created_by": created_by
                        }
                        print(single_junction_data,'single junciton data')
                        serializer = AdminMultiplierJunctionSearilizer(data=single_junction_data)
                        print(serializer.is_valid(),'serializer data after creation')
                        if serializer.is_valid():
                            serializer.save()
                            
                            created_junctions.append(serializer.data)
                        else:
                            return {"status": "error", "message": serializer.errors}

                return {"status": "success", "data": created_junctions}

        except AdminBankProductsModel.DoesNotExist:
            return {"status": "error", "message": "Bank product not found"}
        except Exception as e:
            logger.error(
                f"[ERROR] creating multiplier junctions: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}



    @staticmethod
    def update_multiplier_junction(data):
        try:
            categories = data.get("categories", [])
            if not categories:
                return {"status": "error", "message": "No categories provided for update"}

            updated_junctions = []

            with transaction.atomic():
                for category_data in categories:
                    junction_id = category_data.get("multiplier_junction_id")
                    bank_product_category_id = category_data.get("bank_product_category_id")

                    if junction_id:
                        try:
                            instance = AdminMultiplierJunctionModel.objects.get(
                                multiplier_junction_id=junction_id
                            )
                            category_data['bank_product_category'] = category_data['bank_product_category_id']
                            serializer = AdminMultiplierJunctionSearilizer(
                                instance, data=category_data, partial=True
                            )
                            if serializer.is_valid():
                                serializer.save()
                                updated_junctions.append(serializer.data)
                            else:
                                raise ValueError(serializer.errors)
                        except AdminMultiplierJunctionModel.DoesNotExist:
                            # If junction_id is provided but not found, proceed to create
                            pass
                    # If no junction_id or junction not found, create a new junction
                    if not junction_id or 'instance' not in locals():
                        if not bank_product_category_id:
                            raise ValueError("bank_product_category_id missing for creating new junction")
                        
                        try:
                            bank_product_category = AdminBankProductCategoryModel.objects.filter(
                                bank_product_category_id=bank_product_category_id
                            ).first()
                            if not bank_product_category:
                                raise ValueError(f"Bank product category {bank_product_category_id} not found")
                            bank_product_id = bank_product_category.bank_product_id
                        except Exception as e:
                            raise ValueError(f"Error retrieving bank product: {str(e)}")

                        # Prepare data for creation
                        create_data = {
                            "categories": [category_data],
                            "created_by": category_data.get("updated_by")
                        }
                        
                        # Call create method
                        create_result = AdminMultiplierJunctionService.create_multiplier_junctions(
                            create_data, bank_product_id
                        )
                        
                        # if create_result["status"] == "success":
                        #     updated_junctions.extend(create_result["data"])
                        # else:
                        #     raise ValueError(create_result["message"])

                return {"status": "success", "data": updated_junctions}

        except Exception as e:
            logger.error(
                f"[ERROR] updating multiplier junctions: {str(e)} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_multiplier_junction(multiplier_junction_ids):
        try:
            with transaction.atomic():
                if isinstance(multiplier_junction_ids, str):
                    multiplier_junction_ids = multiplier_junction_ids.split(",")

                deleted_count, _ = AdminMultiplierJunctionModel.objects.filter(
                    multiplier_junction_id__in=multiplier_junction_ids
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "No multiplier junctions found for the provided IDs"}

                return {
                    "status": "success",
                    "message": f"Successfully deleted {deleted_count} multiplier junction(s)"
                }
        except Exception as e:
            logger.error(f"[ERROR] deleting mutltipier junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}
        



#foir junction



class AdminFOIRJunctionService:
    @staticmethod
    def get_all_foir_junctions(search=None, ordering=None, bank_product_id=None, from_date=None, end_date=None, days=None, salary_range=None, foir_percentages=None):
        try:
            queryset = AdminFOIRJunctionModel.objects.select_related('foir', 'bank_product_category').all()

            # Date filtering logic
            if from_date:
                try:
                    from_date = parse_date(from_date).date()
                except ValueError:
                    from_date = None
            if end_date:
                try:
                    end_date = parse_date(end_date).date()
                    end_date = datetime.combine(end_date, datetime.max.time())
                except ValueError:
                    end_date = None

            if days and "-" in days:
                try:
                    days_int = int(days)
                    from_date = timezone.now().date() - timedelta(days=abs(days_int))
                    end_date = timezone.now().date()
                except ValueError:
                    pass
            elif days and days.isdigit():
                try:
                    from_date = timezone.now().date()
                    end_date = from_date + timedelta(days=int(days))
                except ValueError:
                    pass
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            # Salary range filtering logic
            if salary_range and "-" in salary_range:
                try:
                    min_salary, max_salary = map(int, salary_range.split("-"))
                    queryset = queryset.filter(salary_range_min=min_salary, salary_range_max=max_salary)
                except ValueError:
                    pass

            # FOIR percentages filtering logic
            if foir_percentages:
                try:
                    foir_percentages = Decimal(foir_percentages)
                    queryset = queryset.filter(foir_percentages=foir_percentages)
                except (ValueError, InvalidOperation):
                    pass

            if search:
                queryset = queryset.filter(
                    Q(bank_product_category__category__category_name__icontains=search) |
                    Q(foir__bank_product__financial_institution__bank_name__icontains=search) |
                    Q(foir__bank_product__product__product_name__icontains=search) |
                    Q(salary_range_min__icontains=search) |
                    Q(salary_range_max__icontains=search) |
                    Q(foir_percentages__icontains=search)
                )

            if bank_product_id:
                queryset = queryset.filter(foir__bank_product__bank_product_id=bank_product_id)

            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('salary_range_min')

            return queryset
        except Exception as e:
            print(f"❌ Error fetching FOIR junctions: {e}")
            logger.error(f"[ERROR] fetching foir junctions: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminFOIRJunctionModel.objects.none()

    @staticmethod
    def get_foir_junction_by_id(foir_junction_id):
        try:
            instance = AdminFOIRJunctionModel.objects.get(foir_junction_id=foir_junction_id)
            try:
                serializer = AdminFoirJunctionSerailizer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminFOIRJunctionModel.DoesNotExist:
            return {"status": "error", "message": "FOIR junction not found"}

    @staticmethod
    def create_foir_junction(data, bank_product_id):
        try:
            with transaction.atomic():
                # ✅ Ensure FOIR exists for this bank_product
                foir = AdminFOIRModel.objects.filter(bank_product_id=bank_product_id).first()
                if not foir:
                    foir = AdminFOIRModel.objects.create(bank_product_id=bank_product_id)
                    

                # ✅ Normalize input into list
                data = [data] if not isinstance(data, list) else data
                created_junctions = []

                for junction_data in data:
                    categories = junction_data.get("categories", [])
                    

                    # ✅ If no categories → process once with None
                    categories = categories or [None]

                    for category in categories:
                        single_junction_data = {
                            "foir": str(foir.foir_id),
                            "bank_product_category": (
                                category.get("bank_product_category_id") if category else None
                            ),
                            "salary_range_min": (
                                category.get("salary_range_min") if category else junction_data.get("salary_range_min")
                            ),
                            "salary_range_max": (
                                category.get("salary_range_max") if category else junction_data.get("salary_range_max")
                            ),
                            "foir_percentages": (
                                category.get("foir_percentages") if category else junction_data.get("foir_percentages")
                            ),
                            "created_by": category.get("created_by") if category else junction_data.get("created_by")
                        }

                        print("👉 FOIR junction data:", single_junction_data)

                        serializer = AdminFoirJunctionSerailizer(data=single_junction_data)
                        if serializer.is_valid():
                            serializer.save()
                            created_junctions.append(serializer.data)
                        else:
                            return {"status": "error", "message": serializer.errors}

                return {"status": "success", "data": created_junctions}

        except Exception as e:
            print(f"🔥 Unexpected FOIR error: {e}")
            logger.error(
                f"🔥 Unexpected error in create_foir_junction: {e} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True,
            )
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_foir_junction(data):
        try:
            categories = data.get("categories", [])
            if not categories:
                return {"status": "error", "message": "No categories provided for update"}

            updated_junctions = []

            with transaction.atomic():
                for category_data in categories:
                    junction_id = category_data.get("foir_junction_id")
                    bank_product_category_id = category_data.get("bank_product_category_id")

                    if junction_id:
                        try:
                            instance = AdminFOIRJunctionModel.objects.get(
                                foir_junction_id=junction_id
                            )
                            category_data['bank_product_category'] = category_data['bank_product_category_id']
                            serializer = AdminFoirJunctionSerailizer(
                                instance, data=category_data, partial=True
                            )
                            
                            if serializer.is_valid():
                                serializer.save()
                                updated_junctions.append(serializer.data)
                            else:
                                raise ValueError(serializer.errors)
                        except AdminFOIRJunctionModel.DoesNotExist:
                            # If junction_id is provided but not found, proceed to create
                            pass
                    # If no junction_id or junction not found, create a new junction
                    if not junction_id or 'instance' not in locals():
                        if not bank_product_category_id:
                            raise ValueError("bank_product_category_id missing for creating new junction")
                        
                        try:
                            bank_product_category = AdminBankProductCategoryModel.objects.filter(
                                bank_product_category_id=bank_product_category_id
                            ).first()
                            if not bank_product_category:
                                raise ValueError(f"Bank product category {bank_product_category_id} not found")
                            bank_product_id = bank_product_category.bank_product_id
                        except Exception as e:
                            raise ValueError(f"Error retrieving bank product: {str(e)}")

                        # Prepare data for creation
                        create_data = {
                            "categories": [category_data],
                            "created_by": category_data.get("updated_by")
                        }
                        
                        # Call create method
                        create_result = AdminFOIRJunctionService.create_foir_junction(
                            create_data, bank_product_id
                        )
                        
                        if create_result["status"] == "success":
                            updated_junctions.extend(create_result["data"])
                        else:
                            raise ValueError(create_result["message"])

                return {"status": "success", "data": updated_junctions}

        except Exception as e:
            print(f"❌ Error updating FOIR junctions: {e}")
            logger.error(
                f"[ERROR] updating foir junctions: {str(e)} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}
        


    @staticmethod
    def delete_foir_junction(foir_junction_ids):
        try:
            with transaction.atomic():
                if isinstance(foir_junction_ids, str):
                    foir_junction_ids = foir_junction_ids.split(",")

                deleted_count, _ = AdminFOIRJunctionModel.objects.filter(
                    foir_junction_id__in=foir_junction_ids
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "No FOIR junctions found for the provided IDs"}

                return {
                    "status": "success",
                    "message": f"Successfully deleted {deleted_count} FOIR junction(s)"
                }
        except Exception as e:
            print(f"❌ Error deleting FOIR junction: {e}")
            logger.error(f"[ERROR] deleting foir junction: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}
# salary range
class AdminSalaryRangeService:
    @staticmethod
    def get_all_salary_ranges(search=None, ordering=None, bank_product_id=None, from_date=None, end_date=None, days=None, salary_range=None):
        try:
            queryset = AdminSalaryRangeJunctionModel.objects.select_related('salary_range', 'bank_product_category').all()

            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            # Salary range filtering logic
            if salary_range:
                try:
                    min_salary, max_salary = map(str.strip, salary_range.split('-'))
                    min_salary = int(min_salary) if min_salary else None
                    max_salary = int(max_salary) if max_salary else None

                    if min_salary is not None:
                        queryset = queryset.filter(min_salary=min_salary)
                    if max_salary is not None:
                        queryset = queryset.filter(max_salary=max_salary)
                    else:
                        queryset = queryset.filter(max_salary__isnull=True)
                except ValueError:
                    return {"status": "error", "message": "Invalid salary range format. Use 'min-max' (e.g., '10000-50000')."}

            if search:
                queryset = queryset.filter(
                    Q(min_salary__icontains=search) |
                    Q(max_salary__icontains=search) |
                    Q(salary_range__bank_product__product__product_name__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('min_salary')  # Default ordering

            if bank_product_id:
                queryset = queryset.filter(salary_range__bank_product_id=bank_product_id)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching salary ranges: {e}")
            logger.error(f"[ERROR] fetching salary ranges: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return AdminSalaryRangeJunctionModel.objects.none()

    @staticmethod
    def get_salary_range_by_id(salary_range_junction_id):
        try:
            instance = AdminSalaryRangeJunctionModel.objects.get(salary_range_junction_id=salary_range_junction_id)
            try:
                serializer = AdminSalaryRangeJunctionSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminSalaryRangeJunctionModel.DoesNotExist as e:
            logger.error(f"[ERROR] salary range not found: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": "Salary range not found"}

    @staticmethod
    def create_salary_range_junction(data, bank_product_id=None):
        try:
            with transaction.atomic():
                # ✅ Ensure salary range exists
                salary_range = AdminSalaryRangeModel.objects.filter(
                    bank_product_id=bank_product_id
                ).first()

                if not salary_range:
                    bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
                    
                    salary_data = {"bank_product": bank_product.bank_product_id, "salary_range_id": str(uuid.uuid4())}
                    salary_serializer = AdminSalaryRangeSerializer(data=salary_data)

                    if salary_serializer.is_valid():
                        salary_range = salary_serializer.save()
                    else:
                        return {"status": "error", "message": salary_serializer.errors}

                # ✅ Normalize input into list
                data = [data] if not isinstance(data, dict) or 'categories' not in data else [data]
                print(data, "data before creation")

                created_junctions = []

                for junction_data in data:
                    categories = junction_data.get("categories", [])
                    created_by = junction_data.get("created_by")

                    # ✅ If no categories, process once with None
                    categories = categories or [None]

                    for category in categories:
                        single_junction_data = {
                            "bank_product_category": (
                                category.get("bank_product_category_id") if category else None
                            ),
                            "min_salary": (
                                category.get("min_salary") if category else None
                            ),
                            "max_salary": (
                                category.get("max_salary") if category else None
                            ),
                            "salary_range": str(salary_range.salary_range_id),
                            "created_by": (
                                category.get("created_by") if category else created_by
                            ),
                        }

                        print(single_junction_data, "junction data before creation")

                        serializer = AdminSalaryRangeJunctionSerializer(data=single_junction_data)
                        if serializer.is_valid():
                            serializer.save()
                            created_junctions.append(serializer.data)
                        else:
                            return {"status": "error", "message": serializer.errors}

                return {"status": "success", "data": created_junctions}

        except AdminBankProductsModel.DoesNotExist:
            return {"status": "error", "message": "Bank product not found"}
        except Exception as e:
            print(f"❌ Error creating salary range junctions: {e}")
            logger.error(
                f"[ERROR] creating salary range junctions: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}
    

    @staticmethod
    def update_salary_range_junction(data):
        print(data, "data in salary range junction bulk update service")
        try:
            categories = data.get("categories", [])
            if not categories:
                return {"status": "error", "message": "No categories provided for update"}

            updated_junctions = []

            with transaction.atomic():
                for category_data in categories:
                    junction_id = category_data.get("salary_range_junction_id")
                    bank_product_category_id = category_data.get("bank_product_category_id")

                    if junction_id:
                        try:
                            instance = AdminSalaryRangeJunctionModel.objects.get(
                                salary_range_junction_id=junction_id
                            )
                            category_data['bank_product_category'] = category_data['bank_product_category_id']
                            serializer = AdminSalaryRangeJunctionSerializer(
                                instance, data=category_data, partial=True
                            )
                            if serializer.is_valid():
                                serializer.save()
                                updated_junctions.append(serializer.data)
                                print("updated junction:", serializer.data)
                            else:
                                raise ValueError(serializer.errors)
                        except AdminSalaryRangeJunctionModel.DoesNotExist:
                            # If junction_id is provided but not found, proceed to create
                            pass
                    # If no junction_id or junction not found, create a new junction
                    if not junction_id or 'instance' not in locals():
                        if not bank_product_category_id:
                            raise ValueError("bank_product_category_id missing for creating new junction")
                        
                        try:
                            bank_product_category = AdminBankProductCategoryModel.objects.filter(
                                bank_product_category_id=bank_product_category_id
                            ).first()
                            if not bank_product_category:
                                raise ValueError(f"Bank product category {bank_product_category_id} not found")
                            bank_product_id = bank_product_category.bank_product_id
                        except Exception as e:
                            raise ValueError(f"Error retrieving bank product: {str(e)}")

                        # Prepare data for creation
                        create_data = {
                            "categories": [category_data],
                            "created_by": category_data.get("updated_by")
                        }
                        
                        # Call create method
                        create_result = AdminSalaryRangeService.create_salary_range_junction(
                            create_data, bank_product_id
                        )
                        
                        if create_result["status"] == "success":
                            updated_junctions.extend(create_result["data"])
                        else:
                            raise ValueError(create_result["message"])

                return {"status": "success", "data": updated_junctions}

        except Exception as e:
            print(f"❌ Error updating salary range junctions: {e}")
            logger.error(
                f"[ERROR] bulk updating salary range junctions: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}
    

    @staticmethod
    def delete_salary_range_junction(junction_ids):
        try:
            with transaction.atomic():
                # Convert single ID to list for uniform processing
                if isinstance(junction_ids, str):
                    junction_ids = [junction_ids]

                # Filter and delete junctions
                deleted_count, _ = AdminSalaryRangeJunctionModel.objects.filter(
                    salary_range_junction_id__in=junction_ids
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "No salary range junctions found for the provided IDs"}

                return {
                    "status": "success",
                    "message": f"Successfully deleted {deleted_count} salary range junction(s)"
                }

        except Exception as e:
            print(f"❌ Error deleting salary range junction: {e}")
            logger.error(f"[ERROR] deleting salary range junction: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": str(e)}
        

class AdminPersonalInfoService:
    @staticmethod
    def get_all_personal_infos():
        try:
            personal_infos = AdminPersonalInfo.objects.all()
            serializer = GetAdminPersonalInfoSerializer(personal_infos, many=True)
            return {"status": "success", "data": serializer.data}
        except Exception as e:
            print(f"[ERROR] Fetching personal infos: {e}")
            logger.error(f"[ERROR] fetching personal info: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": "Error fetching personal infos"}

    @staticmethod
    def get_personal_info(admin_id):
        try:
            personal_info = AdminPersonalInfo.objects.get(admin_id=admin_id)
            try:
                serializer = GetAdminPersonalInfoSerializer(personal_info)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except AdminPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Personal info not found"}
        except Exception as e:
            print(f"[ERROR] Fetching personal info: {e}")
            logger.error(f"[ERROR] fetching personal info: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": "Error fetching personal info"}

    @staticmethod
    def create_personal_info(data):
        try:
            serializer = AdminPersonalInfoSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetAdminPersonalInfoSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"[ERROR] Creating personal info: {e}")
            logger.error(f"[ERROR] creating personal info: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": "Error creating personal info"}

    @staticmethod
    def update_personal_info(admin_id, data, files):
        try:
            print("in try block")
            admin_info = AdminPersonalInfo.objects.get(admin_id=admin_id)

            
            if files:
                data = data.copy()
                if "profile_photo" in files:  # frontend key
                    data["profile_photo_url"] = files["profile_photo"]

            serializer = GetAdminPersonalInfoSerializer(admin_info, data=data, partial=True)

            if serializer.is_valid():
                print("in save method")
                serializer.save()
                return {"status": "success", "data": serializer.data}
            else:
                print("in else block of service")
                return {"status": "error", "errors": serializer.errors}
        except ObjectDoesNotExist:
            print("in else block of service in exception")
            return {"status": "error", "message": "Object not found"}
        except Exception as e:
            print("in else block of service in exception 2")
            return {"status": "error", "message": str(e)}
        
    @staticmethod
    def delete_personal_info(admin_id):
        try:
            personal_info = AdminPersonalInfo.objects.get(admin_id=admin_id)
            personal_info.delete()
            return {"status": "success", "message": "Personal info deleted successfully"}
        except AdminPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Personal info not found"}
        except Exception as e:
            print(f"[ERROR] Deleting personal info: {e}")
            logger.error(f"[ERROR] Deleting personal info:: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": "Error deleting personal info"}


            
            

class AllValuesRangeService:
    @staticmethod
    def get_salary_range_by_product(bank_product_id):
        print(f"Fetching salary ranges for bank product ID: {bank_product_id}")
        junctions = AdminSalaryRangeJunctionModel.objects.filter(salary_range__bank_product=bank_product_id)
        print(junctions, 'junctions')
        cibil_instances=AdminCIBILScoreRequirementJunctionModel.objects.filter(cibil_score_requirement__bank_product=bank_product_id)
        print(cibil_instances, 'cibil instances')
        if (not junctions or not cibil_instances):
            return {"status": "error", "message": "No salary ranges found"}
        total_list={}
        s_s=GetAdminSalaries(junctions,many=True)
        print(s_s.data, 'salaries serializer')

        total_list['salary_ranges']= s_s.data
        print(f"Returning salary ranges for bank product ID: {bank_product_id}", total_list)
        c_s=GetAdminCibilValuesSerilaizer(cibil_instances,many=True)
        print(c_s.data, 'cibil serializer')
        total_list['cibil_score_requirements']=c_s.data
        print(f"Returning salary ranges for bank product ID: total_list",total_list)

        return {
            "status": "success",
            "data": total_list,
            
        }
        
        
        
        
class CardService:
    @staticmethod
    def get_all_cards(search_query_param=None, ordering_param=None, from_date=None, end_date=None, days=None, bank_product_id=None):
        try:
            cards = Cards.objects.select_related('bank_product').all()

            from_date = timezone.datetime.fromisoformat(from_date).date() if from_date else None
            end_date = timezone.datetime.fromisoformat(end_date).date() if end_date else None
            if end_date:
                end_date = timezone.datetime.combine(end_date, timezone.datetime.max.time())

            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                cards = cards.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                cards = cards.filter(created_at__date__gte=from_date)
            elif end_date:
                cards = cards.filter(created_at__date__lte=end_date)

            if search_query_param:
                cards = cards.filter(
                    Q(card_name__icontains=search_query_param) |
                    Q(card_type__icontains=search_query_param) |
                    Q(bank_product__product__product_name__icontains=search_query_param) |
                    Q(bank_product__financial_institution__bank_name__icontains=search_query_param)
                )

            if ordering_param:
                cards = cards.order_by(ordering_param)
            else:
                cards = cards.order_by('-created_at')

            if bank_product_id:
                cards = cards.filter(bank_product__bank_product_id=bank_product_id)
           
            return cards
        except Exception as e:
            print(f"[ERROR] Fetching cards: {e}")
            logger.error(f"[ERROR] Fetching cards: {e}: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return Cards.objects.none()

    @staticmethod
    def get_card(card_id):
        try:
            card = Cards.objects.select_related('bank_product').get(card_id=card_id)
            try:
                serializer = GetCreditCardSerializer(card)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except Cards.DoesNotExist as e:
            logger.error(f"Card not found: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": "Card not found"}

    @staticmethod
    def Create_Creditcard(data):
        try:
          # Adjust import based on your serializer
            serializer = CreditCardSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"[ERROR] Creating card: {e}")
            logger.error(f"[ERROR] Creating card: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": "Error creating card"}

    @staticmethod
    def update_card(card_id, data):
        try:
            card = Cards.objects.get(card_id=card_id)
            # Adjust import based on your serializer
            serializer = CreditCardSerializer(card, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except Cards.DoesNotExist:
            return {"status": "error", "message": "Card not found"}
        except Exception as e:
            print(f"[ERROR] Updating card: {e}")
            logger.error(f"[ERROR] Updating card {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": "Error updating card"}

    @staticmethod
    def delete_card(card_id):
        try:
            card = Cards.objects.get(card_id=card_id)
            card.delete()
            return {"status": "success", "message": "Card deleted successfully"}
        except Cards.DoesNotExist as e:
            logger.error(f"[ERROR] card not found {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": "Card not found"}
        except Exception as e:
            print(f"[ERROR] Deleting card: {e}")
            logger.error(f"[ERROR] deleting card {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return {"status": "error", "message": "Error deleting card"}
        
class ReportingManagerDetailsService:

    @staticmethod
    def get_reporting_managers_by_role_id(role_id):
        """
        Returns a list of reporting managers based on role_id (Role model primary key)
        Only sends role_personal_id and full_name
        """
        try:
            role_instance = Role.objects.filter(role_id=role_id).first()
            if not role_instance:
                logger.error(f"Role not found for role_id: {role_id}")
                raise ValueError("Invalid role_id")

            role_name = role_instance.role
            logger.info(f"Fetching reporting managers for role: {role_name}")

            # Map role name → model & personal_id field
            role_to_model_map = {
                'bank_coordinator': (RegionalSalesManagerPersonalInfo, 'regional_sales_manager_id'),
                'credit_manager': (RegionalSalesManagerPersonalInfo, 'regional_sales_manager_id'),
                'executive': (RegionalSalesManagerPersonalInfo, 'regional_sales_manager_id'),
                'process_associate': (RegionalSalesManagerPersonalInfo, 'regional_sales_manager_id'),
                'loan_advisor': (RegionalSalesManagerPersonalInfo, 'regional_sales_manager_id'),
                'regional_sales_manager': (ZonalSalesManagerPersonalInfo, 'zonal_sales_manager_id'),
                'zonal_sales_manager': (NationalSalesManagerPersonalInfo, 'national_sales_manager_id'),
                'admin': (None, None),
                'national_sales_manager': (None, None),
            }

            model, personal_id_field = role_to_model_map.get(role_name, (None, None))
            if not model:
                logger.info(f"No reporting managers for role: {role_name}")
                return []

            managers = model.objects.all()
            data = []
            for manager in managers:
                data.append({
                    'role_personal_id': getattr(manager, personal_id_field),
                    'full_name': getattr(manager, 'full_name', '')
                })

            logger.info(f"Fetched {len(data)} reporting managers for role: {role_name}")
            return data

        except Exception as e:
            logger.error(f"Error fetching reporting managers for role_id {role_id}: {str(e)}")
            raise

class EmployeeDetailsService:
    """
    Service to fetch personal info per role directly.
    """

    @staticmethod
    def get_employee_data(user):
        role = getattr(user.role, "role", None)
        if not role:
            logger.warning("User %s has no role assigned.", user.email)
            return None

        try:
            personal_info = None

            # Direct queries per role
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
            }

            model = role_model_map.get(role)
            if not model:
                logger.warning("No personal info model found for role=%s", role)
                return None

            personal_info = model.objects.filter(custom_user_id=user.Customuser_id).first()
            if not personal_info:
                logger.warning(
                    "No personal_info record found for role=%s, user=%s",
                    role,
                    user.email
                )
                return None

            # Convert to JSON-serializable dict
            data = {}
            for field in personal_info._meta.fields:
                if field.name in ["id", "custom_user_id"]:
                    continue

                value = getattr(personal_info, field.name)

                # Safely handle FileField/ImageField
                if isinstance(field, (models.FileField, models.ImageField)):
                    value = value.url if value and value.name else None

                # Convert related objects to string
                elif hasattr(value, "__class__") and hasattr(value, "__str__"):
                    value = str(value)

                data[field.name] = value

            data["role"] = role
            data['date_joined'] = user.date_joined
            return data

        except Exception as e:
            logger.error(
                "Error fetching personal info for user=%s, role=%s: %s",
                user.email, role, str(e),
                exc_info=True
            )
            return None







class EmployeeWorkLocationService:
    """
    Service: detect which personal-info model contains the given personal_info_id,
    then return the personal_info row + related work_info rows as JSON-serializable dicts.
    """

    # role -> (PersonalInfoModel, WorkInfoModel, workinfo_fk_field_name)
    role_model_map = {
        "admin": (AdminPersonalInfo, AdminWorkInfo, "admin_id"),
        "bank_coordinator": (BankCoordinatorPersonalInfo, BankCoordinatorWorkInfo, "coordinator_id"),
        "credit_manager": (CreditManagerPersonalInfo, CreditManagerWorkInfo, "credit_manager_id"),
        "executive": (ExecutivePersonalInfo, ExecutiveWorkInfo, "executive_id"),
        "process_associate": (ProcessAssociatePersonalInfo, ProcessAssociateWorkInfo, "associate_id"),
        "loan_advisor": (LoanAdvisorPersonalInfo, LoanAdvisorWorkInfo, "loan_advisor_id"),
        "regional_sales_manager": (RegionalSalesManagerPersonalInfo, RegionalSalesManagerWorkInfo, "regional_sales_manager_id"),
        "zonal_sales_manager": (ZonalSalesManagerPersonalInfo, ZonalSalesManagerWorkInfo, "zonal_sales_manager_id"),
        "national_sales_manager": (NationalSalesManagerPersonalInfo, NationalSalesManagerWorkInfo, "national_sales_manager_id"),
    }

    @staticmethod
    def _jsonify_value(field, obj):
        """
        Read the value from obj safely:
         - if the field is a relation -> use field.attname (raw FK column)
         - else read value via field.name
         - convert UUID/date/datetime to string (ISO)
         - convert FileField to URL if possible, else string path or None
        """
        try:
            if field.is_relation:
                # raw DB column storing FK (e.g. admin_id -> admin_id value available at attname)
                raw = getattr(obj, field.attname, None)
                if isinstance(raw, uuid.UUID):
                    return str(raw)
                # dates/datetimes: check for isoformat
                if hasattr(raw, "isoformat"):
                    return raw.isoformat()
                return raw
            else:
                value = getattr(obj, field.name, None)

                # FileField/ImageField: if actual FieldFile, attempt .url if present and file exists
                if isinstance(field, (models.FileField, models.ImageField)):
                    # value can be FieldFile or string (path)
                    if hasattr(value, "url"):
                        # value is FieldFile object
                        try:
                            return value.url if value and getattr(value, "name", None) else None
                        except Exception:
                            return None
                    else:
                        # fallback: raw stored string path or None
                        return value or None

                # UUID, date, datetime -> ISO/string safe
                if isinstance(value, uuid.UUID):
                    return str(value)
                if hasattr(value, "isoformat"):  # covers datetime.date and datetime.datetime
                    return value.isoformat()

                return value

        except Exception as ex:
            logger.warning("Error converting field '%s' on %s: %s", field.name, obj, ex, exc_info=False)
            return None

    @classmethod
    def serialize_instance(cls, instance):
        """Serialize a Django model instance into a JSON-safe dict using attname for relations."""
        data = {}
        for field in instance._meta.fields:
            # skip Django auto-id field if present (you may adjust if your PK name differs)
            if field.auto_created and not field.concrete:
                continue
            data[field.name] = cls._jsonify_value(field, instance)
        return data

    @classmethod
    def get_personal_info_and_work_info(cls, personal_info_id):
        """
        Return dict: { role, personal_info: {...}, work_info: [{...}, ...] }
        or None if not found. Exceptions are logged and None returned.
        """
        print("Looking up personal_info_id=%s", personal_info_id)
        try:
            for role, (personal_model, work_model, fk_field) in cls.role_model_map.items():
                print("Checking role=%s against model=%s", role, getattr(personal_model, "__name__", personal_model))
                # query by PK
                personal_info = personal_model.objects.filter(pk=personal_info_id).first()
                if not personal_info:
                    continue

                logger.info("Found personal_info in role=%s id=%s", role, personal_info_id)

                # serialize personal_info safely
                personal_info_data = cls.serialize_instance(personal_info)

                # fetch related work infos using the fk field on work_model
                # since fk_field is a field name on work_model referencing personal_model instance
                work_filter = {fk_field: personal_info}
                work_qs = work_model.objects.filter(**work_filter)
                print("Found %d work_info rows for role=%s id=%s", work_qs.count(), role, personal_info_id)

                work_info_data = [cls.serialize_instance(w) for w in work_qs]

                return {
                    "role": role,
                    "personal_info": personal_info_data,
                    "work_info": work_info_data,
                }

            logger.warning("No personal_info record found for id=%s in any role table", personal_info_id)
            return None

        except Exception as exc:
            logger.error("Error fetching personal_info+work_info for id=%s: %s", personal_info_id, exc, exc_info=True)
            return None
        


    @classmethod
    def update_personal_and_work_info(cls, personal_info_id, data: dict):
        """
        Update personal_info + work_info based on request body.
        data should look like:
        {
            "personal_info": { ...fields... },
            "work_info": [
                { "id": <work_id>, ...fields... },
                { "id": <work_id>, ...fields... }
            ]
        }
        """
        try:
            for role, (personal_model, work_model, fk_field) in cls.role_model_map.items():
                personal_info = personal_model.objects.filter(pk=personal_info_id).first()
                if not personal_info:
                    continue

                # ✅ update personal_info
                personal_data = data.get("personal_info", {})
                for field, value in personal_data.items():
                    if hasattr(personal_info, field):
                        setattr(personal_info, field, value)
                personal_info.save()

                # ✅ update work_info
                work_data_list = data.get("work_info", [])
                for work_data in work_data_list:
                    work_id = work_data.pop("id", None)
                    if not work_id:
                        continue
                    work_obj = work_model.objects.filter(pk=work_id, **{fk_field: personal_info}).first()
                    if work_obj:
                        for field, value in work_data.items():
                            if hasattr(work_obj, field):
                                setattr(work_obj, field, value)
                        work_obj.save()

                logger.info("Updated personal_info + work_info for id=%s role=%s", personal_info_id, role)
                return True

            logger.warning("No matching personal_info found to update for id=%s", personal_info_id)
            return False

        except Exception as exc:
            logger.error("Error updating personal/work info id=%s: %s", personal_info_id, exc, exc_info=True)
            return False

    @classmethod
    def delete_personal_and_work_info(cls, personal_info_id):
        """
        Delete personal_info and cascade delete related work_info.
        """
        try:
            for role, (personal_model, _, _) in cls.role_model_map.items():
                personal_info = personal_model.objects.filter(pk=personal_info_id).first()
                if not personal_info:
                    continue

                personal_info.delete()
                logger.info("Deleted personal_info + work_info for id=%s role=%s", personal_info_id, role)
                return True

            logger.warning("No matching personal_info found to delete for id=%s", personal_info_id)
            return False

        except Exception as exc:
            logger.error("Error deleting personal/work info id=%s: %s", personal_info_id, exc, exc_info=True)
            return False



class EmployeeService:
    """
    Unified service:
    - List employees (with optional role + search filter + pagination, personal info only)
    - Fetch personal + work info
    - Update personal + work info
    - Delete personal + work info
    """

    # Role -> (PersonalInfoModel, WorkInfoModel, workinfo_fk_field_name)
    role_model_map = {
        "bank_coordinator": (BankCoordinatorPersonalInfo, BankCoordinatorWorkInfo, "coordinator_id"),
        "credit_manager": (CreditManagerPersonalInfo, CreditManagerWorkInfo, "credit_manager_id"),
        "executive": (ExecutivePersonalInfo, ExecutiveWorkInfo, "executive_id"),
        "process_associate": (ProcessAssociatePersonalInfo, ProcessAssociateWorkInfo, "associate_id"),
        "loan_advisor": (LoanAdvisorPersonalInfo, LoanAdvisorWorkInfo, "loan_advisor"),
        "regional_sales_manager": (RegionalSalesManagerPersonalInfo, RegionalSalesManagerWorkInfo, "regional_sales_manager_id"),
        "zonal_sales_manager": (ZonalSalesManagerPersonalInfo, ZonalSalesManagerWorkInfo, "zonal_sales_manager_id"),
        "national_sales_manager": (NationalSalesManagerPersonalInfo, NationalSalesManagerWorkInfo, "national_sales_manager_id"),
    }

    @staticmethod
    def paginate_list(data_list, page: int = 1, limit: int = 10):
        """
        Manual pagination for Python list.
        """
        total = len(data_list)
        total_pages = (total + limit - 1) // limit
        page = max(1, min(page, total_pages)) if total_pages > 0 else 1
        start = (page - 1) * limit
        end = start + limit
        return {
            "total": total,
            "page": page,
            "limit": limit,
            "totalPages": total_pages,
            "data": data_list[start:end],
        }

    @staticmethod
    def get_employee_data(user):
        """Fetch personal info only (kept from working old logic)."""
        role = getattr(user.role, "role", None)
        if not role:
            logger.warning("User %s has no role assigned.", getattr(user, "email", "N/A"))
            return None

        try:
            role_model_map = {r: m for r, (m, _, _) in EmployeeService.role_model_map.items()}
            model = role_model_map.get(role)
            if not model:
                logger.warning("No personal info model for role=%s", role)
                return None

            personal_info = model.objects.filter(custom_user_id=user.Customuser_id).first()
            if not personal_info:
                logger.warning("No personal_info found for role=%s, user=%s", role, getattr(user, "email", "N/A"))
                return None

            data = {}
            for field in personal_info._meta.fields:
                if field.name in ["custom_user_id"]:
                    continue
                value = getattr(personal_info, field.name)
                if isinstance(field, (models.FileField, models.ImageField)):
                    value = value.url if value and hasattr(value, 'url') and value.name else None
                elif hasattr(value, "__class__") and hasattr(value, "__str__"):
                    value = str(value)
                data[field.name] = value

            # Detect primary key field dynamically
            pk_field_name = personal_info._meta.pk.name
            data["personal_info_id"] = str(getattr(personal_info, pk_field_name))

            data["role"] = role
            data["date_joined"] = getattr(user, "date_joined", None)
            return data

        except Exception as e:
            logger.error(
                "Error fetching personal info for user=%s, role=%s: %s",
                getattr(user, "email", "N/A"),
                role,
                e,
                exc_info=True
            )
            return None

    @staticmethod
    def _jsonify_value(field, obj, include_string_representation=False):
        """Serialize model field safely, with option to include string representation for foreign keys."""
        try:
            if field.is_relation and include_string_representation:
                # For foreign keys, fetch the related object and return its string representation
                related_obj = getattr(obj, field.name, None)
                if related_obj:
                    if field.name == 'reporting_manager':
                        # Use full_name or email for Customuser
                        return getattr(related_obj, 'full_name', getattr(related_obj, 'email', str(related_obj)))
                    # Use name for other models, fall back to __str__
                    return getattr(related_obj, 'name', str(related_obj))
                return None
            if field.is_relation:
                raw = getattr(obj, field.attname, None)
                if isinstance(raw, uuid.UUID):
                    return str(raw)
                if hasattr(raw, "isoformat"):
                    return raw.isoformat()
                return raw
            value = getattr(obj, field.name, None)
            if isinstance(field, (models.FileField, models.ImageField)):
                # Safely handle FileField/ImageField
                return value.url if value and hasattr(value, 'url') and value.name else None
            if isinstance(value, uuid.UUID):
                return str(value)
            if hasattr(value, "isoformat"):
                return value.isoformat()
            return value
        except Exception as ex:
            logger.warning("Error converting field '%s' on %s: %s", field.name, obj, ex, exc_info=True)
            return None

    @classmethod
    def serialize_instance(cls, instance, string_fields=None):
        """Serialize model instance, converting specified foreign key fields to string representations."""
        data = {}
        string_fields = string_fields or []
        for field in instance._meta.fields:
            if field.auto_created and not field.concrete:
                continue
            # Use string representation for specified foreign key fields
            include_string = field.name in string_fields
            data[field.name] = cls._jsonify_value(field, instance, include_string_representation=include_string)
        return data

    @classmethod
    def list_employees(cls, role=None, search=None, page=1, limit=10):
        """
        List employees with optional role and search filters, and pagination.
        Returns paginated result with personal info only (no work info).
        """
        try:
            # Step 1: Fetch all users
            users = Customuser.objects.select_related("role").order_by("-date_joined")

            # Step 2: Process each user and apply filters
            employees = []
            for user in users:
                emp_data = cls.get_employee_data(user)
                if not emp_data:
                    continue

                # Role filter
                if role and emp_data.get("role") != role:
                    continue

                # Search filter: email, full_name, mobile, employee_id
                if search:
                    search_lower = search.lower()
                    if not any(
                        search_lower in str(emp_data.get(field, "")).lower()
                        for field in ["email", "full_name", "mobile", "employee_id"]
                    ):
                        continue

                employees.append(emp_data)

            print(len(employees), 'employees data in list service')
            # Step 3: Paginate the final list
            paginated_result = cls.paginate_list(employees, page=page, limit=limit)

            return paginated_result

        except Exception as exc:
            logger.error("Error listing employees: %s", exc, exc_info=True)
            return {
                "total": 0,
                "page": 1,
                "limit": limit,
                "totalPages": 0,
                "data": []
            }

    @classmethod
    def get_employee_by_id(cls, personal_info_id):
        """Fetch personal + work info by personal_info_id, with string representations for specific foreign keys."""
        print(personal_info_id, 'personal info id in get by id service')
        try:
            for role, (personal_model, work_model, fk_field) in cls.role_model_map.items():
                print("Checking role=%s against model=%s", role, getattr(personal_model, "__name__", personal_model))
                personal_info = personal_model.objects.filter(pk=personal_info_id).first()
                if personal_info:
                    # Check if reporting_manager exists in personal_model for string serialization
                    personal_string_fields = []
                    try:
                        reporting_field = personal_model._meta.get_field('reporting_manager')
                        if isinstance(reporting_field, models.ForeignKey):
                            personal_string_fields = ['reporting_manager']
                    except FieldDoesNotExist:
                        pass  # No reporting_manager in this personal model

                    # Serialize personal info with string representation for reporting_manager if applicable
                    personal_data = cls.serialize_instance(personal_info, string_fields=personal_string_fields)

                    # Define valid select_related fields for work_model (exclude reporting_manager)
                    valid_related_fields = []
                    possible_related_fields = ['loan_advisor', 'product', 'financial_institution', 'location']
                    
                    # Check which fields exist in the work_model
                    for field_name in possible_related_fields:
                        try:
                            field = work_model._meta.get_field(field_name)
                            if isinstance(field, models.ForeignKey):
                                valid_related_fields.append(field_name)
                        except FieldDoesNotExist:
                            continue

                    # Fetch work info with only valid select_related fields
                    work_qs = work_model.objects.filter(**{fk_field: personal_info})
                    if valid_related_fields:
                        work_qs = work_qs.select_related(*valid_related_fields)

                    work_data = []
                    # Specify fields to return as string representations for work info
                    string_fields = ['product', 'financial_institution', 'location']
                    for w in work_qs:
                        w_data = cls.serialize_instance(w, string_fields=string_fields)
                        work_data.append(w_data)

                    return {
                        "role": role,
                        "personal_info": personal_data,
                        "work_info": work_data
                    }
            return None
        except Exception as exc:
            logger.error("Error fetching employee by id=%s: %s", personal_info_id, exc, exc_info=True)
            return None

    @classmethod
    def update_employee(cls, personal_info_id, data):
        """Update personal + work info with FK resolution and create new work info if working_id is not provided."""
        print(f"[DEBUG] Starting update_employee for personal_info_id={personal_info_id}")
        try:
            errors = []
            personal_info_instance = None  # We'll store the correct instance once found

            for role, (personal_model, work_model, fk_field_name) in cls.role_model_map.items():
                print(f"[DEBUG] Processing role={role}, personal_model={personal_model.__name__}, work_model={work_model.__name__}, fk_field_name={fk_field_name}")

                # Fetch personal info
                personal_info = personal_model.objects.filter(pk=personal_info_id).first()
                if not personal_info:
                    print(f"[DEBUG] No personal_info found for id={personal_info_id} in role={role}")
                    continue
                personal_info_instance = personal_info
                print(f"[DEBUG] Found personal_info: pk={personal_info.pk}, type={type(personal_info).__name__}, full_name={getattr(personal_info, 'full_name', 'N/A')}")

                # Update personal info
                personal_data = data.get("personal_info", {})
                for field, value in personal_data.items():
                    if not hasattr(personal_info, field):
                        print(f"[DEBUG] Skipping unknown personal_info field: {field}")
                        continue
                    field_obj = personal_model._meta.get_field(field)
                    if isinstance(field_obj, models.ForeignKey):
                        rel_model = field_obj.remote_field.model
                        if value is None or value == "":
                            setattr(personal_info, field, None)
                        elif isinstance(value, rel_model):
                            setattr(personal_info, field, value)
                        else:
                            try:
                                rel_instance = rel_model.objects.get(pk=value)
                                setattr(personal_info, field, rel_instance)
                                print(f"[DEBUG] Assigned FK personal_info field {field} with instance {rel_instance}")
                            except rel_model.DoesNotExist:
                                error_msg = f"Invalid {field} ID: {value} does not exist"
                                errors.append(error_msg)
                                print(f"[ERROR] {error_msg}")
                    else:
                        setattr(personal_info, field, value)
                        print(f"[DEBUG] Updated personal_info field {field}={value}")

                personal_info.save()
                print(f"[DEBUG] Saved personal_info id={personal_info.pk}")

                # Update or create work info
                work_data_list = data.get("work_info", [])
                print(f"[DEBUG] Processing {len(work_data_list)} work_info entries")
                for work_data in work_data_list:
                    work_data = work_data.copy()  # Avoid mutating original
                    work_id = work_data.pop("id", None) or work_data.pop("working_id", None)

                    if work_id:
                        # Update existing work info
                        work_obj = work_model.objects.filter(pk=work_id, **{fk_field_name: personal_info}).first()
                        if not work_obj:
                            error_msg = f"Work info with id={work_id} not found or not linked to this employee"
                            errors.append(error_msg)
                            print(f"[ERROR] {error_msg}")
                            continue
                        print(f"[DEBUG] Found work_info id={work_obj.pk} for update")
                    else:
                        # Create new work_info
                        work_obj = work_model()
                        setattr(work_obj, fk_field_name, personal_info)
                        print(f"[DEBUG] Creating new work_obj and linked {fk_field_name} = {personal_info}")

                    for field, value in work_data.items():
                        if not hasattr(work_obj, field):
                            print(f"[DEBUG] Skipping unknown work_info field: {field}")
                            continue
                        field_obj = work_model._meta.get_field(field)
                        if isinstance(field_obj, models.ForeignKey):
                            rel_model = field_obj.remote_field.model
                            if value is None or value == "":
                                setattr(work_obj, field, None)
                            elif isinstance(value, rel_model):
                                setattr(work_obj, field, value)
                            else:
                                try:
                                    rel_instance = rel_model.objects.get(pk=value)
                                    setattr(work_obj, field, rel_instance)
                                    print(f"[DEBUG] Assigned FK work_info field {field} with instance {rel_instance}")
                                except rel_model.DoesNotExist:
                                    error_msg = f"Invalid {field} ID: {value} (in {rel_model.__name__})"
                                    errors.append(error_msg)
                                    print(f"[ERROR] {error_msg}")
                        else:
                            setattr(work_obj, field, value)
                            print(f"[DEBUG] Updated work_info field {field}={value}")

                    try:
                        work_obj.full_clean()  # Optional: validate before save
                        work_obj.save()
                        print(f"[DEBUG] Successfully saved work_info id={work_obj.pk}")
                    except Exception as e:
                        error_msg = f"Failed to save work info: {str(e)}"
                        errors.append(error_msg)
                        print(f"[ERROR] {error_msg}")
                break  # Important: only one role should match
            if not personal_info_instance:
                errors.append("No employee found with the given personal_info_id")
            if errors:
                print(f"[DEBUG] Finished with errors: {errors}")
                return {"success": False, "errors": errors}

            print(f"[DEBUG] Finished update_employee successfully for personal_info_id={personal_info_id}")
            return {"success": True}

        except Exception as exc:
            print(f"[ERROR] Exception in update_employee for id={personal_info_id}: {exc}")
            return {"success": False, "errors": [str(exc)]}










    @classmethod
    def delete_employee_info(cls, personal_info_id, working_ids=None):
        """
        Delete personal_info and cascade delete related work_info.
        If working_ids is provided, delete only those work_info records.
        """
        try:
            for role, (personal_model, work_model, fk_field_name) in cls.role_model_map.items():
                personal_info = personal_model.objects.filter(pk=personal_info_id).first()
                if not personal_info:
                    continue

                if working_ids:
                    # Delete only specified work_info records
                    work_qs = work_model.objects.filter(**{fk_field_name: personal_info}, working_id__in=working_ids)
                    deleted_count, _ = work_qs.delete()
                    logger.info(
                        "Deleted %d work_info records for personal_info id=%s role=%s", 
                        deleted_count, personal_info_id, role
                    )
                    return True if deleted_count > 0 else False
                else:
                    # Delete entire personal_info (will cascade delete related work_info)
                    personal_info.delete()
                    logger.info(
                        "Deleted personal_info + all related work_info for id=%s role=%s", 
                        personal_info_id, role
                    )
                    return True

            logger.warning("No matching personal_info found to delete for id=%s", personal_info_id)
            return False

        except Exception as exc:
            logger.error("Error deleting personal/work info id=%s: %s", personal_info_id, exc, exc_info=True)
            return False





class AdminCompanyJunctionService:
    @staticmethod
    def get_all_company_junctions(
        search=None,
        ordering=None,
        bank_product_id=None,
        financial_institution_id=None,
        category_id=None,
        from_date=None,
        end_date=None,
        days=None
    ):
        try:
            queryset = AdminCompanyProductJunctionModel.objects.select_related(
                'company_id', 'bank_product_id', 'bank_product_category_id'
            ).all()

            # Date filtering logic
            if from_date:
                try:
                    from_date = parse_date(from_date).date()
                except ValueError:
                    from_date = None
            if end_date:
                try:
                    end_date = parse_date(end_date).date()
                    end_date = datetime.combine(end_date, datetime.max.time())
                except ValueError:
                    end_date = None

            if days and "-" in days:
                try:
                    days_int = int(days)
                    from_date = timezone.now().date() - timedelta(days=abs(days_int))
                    end_date = timezone.now().date()
                except ValueError:
                    pass
            elif days and days.isdigit():
                try:
                    from_date = timezone.now().date()
                    end_date = from_date + timedelta(days=int(days))
                except ValueError:
                    pass
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(company_id__company_name__icontains=search) |
                    Q(bank_product_id__financial_institution__bank_name__icontains=search) |
                    Q(bank_product_id__product__product_name__icontains=search) |
                    Q(bank_product_category_id__category__category_name__icontains=search)
                )

            if bank_product_id:
                queryset = queryset.filter(bank_product_id=bank_product_id)

            if financial_institution_id:
                queryset = queryset.filter(bank_product_id__financial_institution__financial_institution_id=financial_institution_id)

            if category_id:
                queryset = queryset.filter(bank_product_category_id__category__category_id=category_id)

            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('-created_at')

            return queryset
        except Exception as e:
            logger.error(f"[ERROR] fetching company junctions: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return AdminCompanyProductJunctionModel.objects.none()
    
    @staticmethod
    def get_company_junction_by_id(company_junction_id):
        try:
            instance = AdminCompanyProductJunctionModel.objects.get(company_junction_id=company_junction_id)
            try:
                serializer = GetAdminCompanyJunctionSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": str(e)}
        except AdminCompanyProductJunctionModel.DoesNotExist:
            return {"status": "error", "message": "Company junction not found"}

    @staticmethod
    def create_company_junctions(data, company_id):
        try:
            with transaction.atomic():
                company = AdminCompanyModel.objects.filter(company_id=company_id).first()

                if not company:
                    return {"status": "error", "message": "Company not found"}

                data = [data] if not isinstance(data, list) else data

                created_junctions = []

                for junction_data in data:
                    categories = junction_data.get("categories", [])
                    categories = categories or [None]

                    for category in categories:
                        created_by = category.get("created_by") if category else junction_data.get("created_by")
                        created_by = created_by or (category.get("updated_by") if category else junction_data.get("updated_by"))

                        bank_product_category_id = category.get("bank_product_category_id") if category else junction_data.get("bank_product_category_id")
                        bank_product_id = category.get("bank_product_id") if category else junction_data.get("bank_product_id")

                        if not bank_product_category_id:
                            return {"status": "error", "message": "bank_product_category_id is required"}

                        if not bank_product_id:
                            bank_product_category = AdminBankProductCategoryModel.objects.filter(bank_product_category_id=bank_product_category_id).first()
                            if bank_product_category:
                                bank_product_id = bank_product_category.bank_product.bank_product_id  # Assuming field name
                            else:
                                return {"status": "error", "message": "Bank product category not found"}

                        if not bank_product_id:
                            return {"status": "error", "message": "bank_product_id is required or cannot be determined"}

                        single_junction_data = {
                            "company_id": company_id,
                            "bank_product_id": bank_product_id,
                            "bank_product_category_id": bank_product_category_id,
                            "created_by": created_by
                        }
                        serializer = AdminCompanyJunctionSerializer(data=single_junction_data)
                        if serializer.is_valid():
                            serializer.save()
                            created_junctions.append(serializer.data)
                        else:
                            return {"status": "error", "message": serializer.errors}

                return {"status": "success", "data": created_junctions}

        except Exception as e:
            logger.error(
                f"[ERROR] creating company junctions: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}
        


    @staticmethod
    def update_company_junction(company_junction_id, data):
        print(data,'data in company junction update')
        try:
            with transaction.atomic():
                # Check if the junction record exists
                try:
                    instance = AdminCompanyProductJunctionModel.objects.get(
                        company_junction_id=company_junction_id
                    )
                except AdminCompanyProductJunctionModel.DoesNotExist:
                    return {"status": "error", "message": "Company junction not found"}

                # Extract bank_product_category_id
                bank_product_category_id = data.get("bank_product_category_id")

                # Validate bank_product_category_id
                if not bank_product_category_id:
                    return {"status": "error", "message": "bank_product_category_id is required"}

                # Check if the provided bank_product_category_id is already mapped to this junction
                if str(instance.bank_product_category_id_id) == bank_product_category_id:
                    return {
                        "status": "error",
                        "message": "This bank product category is already mapped to this junction"
                    }

                # Update the existing record
                serializer = AdminCompanyJunctionSerializer(instance, data=data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    return {"status": "success", "data": serializer.data}
                else:
                    return {"status": "error", "message": serializer.errors}

        except Exception as e:
            logger.error(
                f"[ERROR] updating company junction {company_junction_id}: {str(e)} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}
    
    
    
    
    @staticmethod
    def delete_company_junction(company_junction_id):
        try:
            with transaction.atomic():
                deleted_count, _ = AdminCompanyProductJunctionModel.objects.filter(
                    company_junction_id=company_junction_id
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "Company junction not found for the provided ID"}

                return {
                    "status": "success",
                    "message": "Successfully deleted company junction"
                }
        except Exception as e:
            logger.error(f"[ERROR] deleting company junctions: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}
        


from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils.dateformat import DateFormat
import inspect, logging

logger = logging.getLogger(__name__)

class AdminDashboardService:
    @staticmethod
    def get_dashboard_counts(from_date=None, end_date=None):
        try:
            response_data = {
                'new_enquiry': 0,
               
                'in_progress': 0,
                'approved': 0,
                'reject': 0,
                'total_loan_amount': 0,
                'personal_loan_value': 0,
                'home_loan_value': 0,
                'mortgage_loan_value': 0,
                'education_loan_value': 0,
                'car_loan_value': 0,
                'business_loan_value': 0,
                'credit_card_value': 0,
                'application_trend': [],  # ✅ for chart
            }

            in_progress_statuses = [
                
                CustomerAppliedBanksModel.ApplicationStatus.DOCUMENTS_PENDING_FOR_LOGIN,
                CustomerAppliedBanksModel.ApplicationStatus.DOCUMENTS_PENDING_FROM_BANK,
                CustomerAppliedBanksModel.ApplicationStatus.VERIFICATION_IN_PROGRESS,
                CustomerAppliedBanksModel.ApplicationStatus.AGREEMENT,
                CustomerAppliedBanksModel.ApplicationStatus.FILE_LOGGED_IN_BANK,
            ]

            approved_statuses = [
                CustomerAppliedBanksModel.ApplicationStatus.APPROVED,
                CustomerAppliedBanksModel.ApplicationStatus.DISBURSED,
            ]

            # 👉 Apply date filters
            queryset = CustomerAppliedBanksModel.objects.all()
            qs_chart=queryset
            if from_date and end_date:
                queryset = queryset.filter(updated_at__date__range=[from_date, end_date])

            # Status counts
            status_data = queryset.values('application_status').annotate(status_count=Count('application_status'))
            total_amount = queryset.aggregate(total_amount=Sum('applied_amount'))
            response_data['total_loan_amount'] = total_amount.get('total_amount') or 0

            # Status aggregation
            for s in status_data:
                status, count = s['application_status'], s['status_count']
                if status == CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY:
                    response_data['new_enquiry'] = count
                elif status in in_progress_statuses:
                    response_data['in_progress'] += count
                elif status in approved_statuses:
                    response_data['approved'] += count
                elif status == CustomerAppliedBanksModel.ApplicationStatus.REJECT:
                    response_data['reject'] = count

            # Loan type aggregation
            for record in queryset.select_related('bank_product__product'):
                loan_type = getattr(record.bank_product.product, 'product_name', None)
                amount = record.applied_amount or 0
                if loan_type == 'Personal Loan':
                    response_data['personal_loan_value'] += amount
                elif loan_type == 'Home Loan':
                    response_data['home_loan_value'] += amount
                elif loan_type == 'Mortgage Loan':
                    response_data['mortgage_loan_value'] += amount
                elif loan_type == 'Education Loan':
                    response_data['education_loan_value'] += amount
                elif loan_type == 'Car Loan':
                    response_data['car_loan_value'] += amount
                elif loan_type == 'Business Loan':
                    response_data['business_loan_value'] += amount
                elif loan_type == 'Credit Card':
                    response_data['credit_card_value'] += amount

            # 📊 Monthly trend calculation
            monthly_data = (
                qs_chart
                .annotate(month=TruncMonth('created_at'))
                .values('month', 'application_status')
                .annotate(count=Count('application_status'))
                .order_by('month')
            )

            trend_dict = {}
            for item in monthly_data:
                month_label = DateFormat(item['month']).format('F')  # e.g., "JANUARY"
                if month_label not in trend_dict:
                    trend_dict[month_label] = {
                        'month': month_label,
                        'new_enquiry': 0,
                        'approved': 0,
                        'reject': 0,
                        'in_progress': 0,
                    }

                status = item['application_status']
                count = item['count']

                if status == CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY:
                    trend_dict[month_label]['new_enquiry'] = count
                elif status in approved_statuses:
                    trend_dict[month_label]['approved'] += count
                elif status == CustomerAppliedBanksModel.ApplicationStatus.REJECT:
                    trend_dict[month_label]['reject'] = count
                elif status in in_progress_statuses:
                    trend_dict[month_label]['in_progress'] += count

            response_data['application_trend'] = list(trend_dict.values())

            print("✅ Final Dashboard Data:", response_data)
            return response_data

        except Exception as e:
            logger.error(
                f"[ERROR] fetching dashboard counts: {str(e)} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}


        

class AdminSalaryRangeMasterService:
    @staticmethod
    def get_all_salary_ranges(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = AdminSalaryRangeMasterModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(min_salary_amount__icontains=search) |
                    Q(max_salary_amount__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('-created_at')

            return queryset
        except Exception as e:
            print(f"❌ Error fetching salary ranges: {e}")
            logger.error(f"❌ Error fetching salary ranges: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return AdminSalaryRangeMasterModel.objects.none()

    @staticmethod
    def get_salary_range_by_id(salary_range_id):
        try:
            instance = AdminSalaryRangeMasterModel.objects.get(salary_range_id=salary_range_id)
            try:
                serializer = GetAdminSalaryRangeMasterSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
                return {"status": "error", "message": str(e)}
        except AdminSalaryRangeMasterModel.DoesNotExist:
            return {"status": "error", "message": "Salary range not found"}

    @staticmethod
    def create_salary_range(data):
        serializer = AdminSalaryRangeMasterSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": GetAdminSalaryRangeMasterSerializer(serializer.instance).data}
        logger.error(f"Failed to create salary range: {serializer.errors} | Line: {inspect.currentframe().f_lineno}")
        return {"status": "error", "message": serializer.errors}

    @staticmethod
    def update_salary_range(salary_range_id, data):
        try:
            instance = AdminSalaryRangeMasterModel.objects.get(salary_range_id=salary_range_id)
            serializer = AdminSalaryRangeMasterSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetAdminSalaryRangeMasterSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except AdminSalaryRangeMasterModel.DoesNotExist:
            return {"status": "error", "message": "Salary range not found"}
        except Exception as e:
            logger.error(f"❌ Error updating salary range {salary_range_id}: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_salary_range(salary_range_id):
        try:
            instance = AdminSalaryRangeMasterModel.objects.get(salary_range_id=salary_range_id)
            instance.delete()
            return {"status": "success", "message": "Salary range deleted successfully"}
        except AdminSalaryRangeMasterModel.DoesNotExist:
            return {"status": "error", "message": "Salary range not found"}
        except Exception as e:
            logger.error(f"❌ Error deleting salary range {salary_range_id}: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}
        


class AdminSalaryIncomeNormsService:
    @staticmethod
    def get_all_salary_income_norms(search=None, ordering=None, from_date=None, end_date=None, days=None, bank_product_id=None, min_salary_norm=None, gst_required=None):
        try:
            queryset = AdminSalaryIncomeNormsModel.objects.select_related('bank_product__product', 'bank_product_category').all()

            if from_date:
                try:
                    from_date = parse_date(from_date).date()
                except ValueError:
                    from_date = None
            if end_date:
                try:
                    end_date = parse_date(end_date).date()
                    end_date = datetime.combine(end_date, datetime.max.time())
                except ValueError:
                    end_date = None

            if days and "-" in days:
                try:
                    days_int = int(days)
                    from_date = timezone.now().date() - timedelta(days=abs(days_int))
                    end_date = timezone.now().date()
                except ValueError:
                    pass
            elif days and days.isdigit():
                try:
                    from_date = timezone.now().date()
                    end_date = from_date + timedelta(days=int(days))
                except ValueError:
                    pass
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if search:
                queryset = queryset.filter(
                    Q(bank_product__financial_institution__bank_name__icontains=search) |
                    Q(bank_product__product__product_name__icontains=search) |
                    Q(bank_product_category__category__category_name__icontains=search) |
                    Q(min_salary_norm__icontains=search) |
                    Q(min_net_profit__icontains=search) |
                    Q(min_turn_over__icontains=search) |
                    Q(min_vintage_years__icontains=search)
                )

            if bank_product_id:
                queryset = queryset.filter(bank_product__bank_product_id=bank_product_id)

            # New filters
            if min_salary_norm:
                queryset = queryset.filter(min_salary_norm=min_salary_norm)  # Exact match; use min_salary_norm__gte=min_salary_norm for >= if needed


            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('-created_at')

            return queryset
        except Exception as e:
            logger.error(f"❌ Error fetching salary income norms: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return AdminSalaryIncomeNormsModel.objects.none()

    @staticmethod
    def get_salary_income_norms_by_id(salary_income_norms_id):
        try:
            instance = AdminSalaryIncomeNormsModel.objects.get(salary_income_norms_id=salary_income_norms_id)
            serializer = GetAdminSalaryIncomeNormsSerializer(instance)
            return {"status": "success", "data": serializer.data}
        except AdminSalaryIncomeNormsModel.DoesNotExist:
            return {"status": "error", "message": "Salary income norms not found"}
        except Exception as e:
            logger.error(f"❌ Error retrieving salary income norms: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_salary_income_norms(data, bank_product_id):
        try:
            with transaction.atomic():
                bank_product = AdminBankProductsModel.objects.get(bank_product_id=bank_product_id)
                categories = data.get('categories', [])
                if not categories:
                    return {"status": "error", "message": "At least one category is required."}

                created_norms = []
                errors = []
                for category in categories:
                    norm_data = {
                        'bank_product': bank_product_id,
                        'bank_product_category': category.get('bank_product_category_id'),
                        'min_salary_norm': category.get('min_salary_norm', data.get('min_salary_norm')),
                        'employment_type': category.get('employment_type', data.get('employment_type')),
                        'min_net_profit': category.get('min_net_profit', data.get('min_net_profit')),
                        'is_gst_required': category.get('is_gst_required', data.get('is_gst_required')),
                        'min_turn_over': category.get('min_turn_over', data.get('min_turn_over')),
                        'min_vintage_years': category.get('min_vintage_years', data.get('min_vintage_years')),
                        'created_by': category.get('created_by', data.get('created_by')),
                        'updated_by': category.get('updated_by', data.get('updated_by'))
                    }
                    serializer = AdminSalaryIncomeNormsSerializer(data=norm_data)
                    if serializer.is_valid():
                        serializer.save()
                        created_norms.append(serializer.data)
                    else:
                        errors.append({category.get('bank_product_category_id'): serializer.errors})

                if errors:
                    return {"status": "error", "message": errors}
                return {"status": "success", "data": created_norms}
        except AdminBankProductsModel.DoesNotExist:
            return {"status": "error", "message": "Bank product not found"}
        except Exception as e:
            logger.error(f"❌ Error creating salary income norms: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_salary_income_norms(data):
        try:
            with transaction.atomic():
                categories = data.get('categories', [])
                if not categories:
                    return {"status": "error", "message": "No categories provided for update"}

                updated_norms = []
                errors = []
                for category_data in categories:
                    salary_income_norms_id = category_data.get('salary_income_norms_id')
                    bank_product_category_id = category_data.get('bank_product_category_id')

                    if salary_income_norms_id:
                        try:
                            instance = AdminSalaryIncomeNormsModel.objects.get(salary_income_norms_id=salary_income_norms_id)
                            norm_data = {
                                'bank_product': instance.bank_product_id,
                                'bank_product_category': bank_product_category_id,
                                'min_salary_norm': category_data.get('min_salary_norm'),
                                'min_net_profit': category_data.get('min_net_profit'),
                                'is_gst_required': category_data.get('is_gst_required'),
                                'min_turn_over': category_data.get('min_turn_over'),
                                'min_vintage_years': category_data.get('min_vintage_years'),
                                'updated_by': category_data.get('updated_by')
                            }
                            serializer = AdminSalaryIncomeNormsSerializer(instance, data=norm_data, partial=True)
                            if serializer.is_valid():
                                serializer.save()
                                updated_norms.append(serializer.data)
                            else:
                                errors.append({salary_income_norms_id: serializer.errors})
                        except AdminSalaryIncomeNormsModel.DoesNotExist:
                            pass  # Proceed to create if not found
                    if not salary_income_norms_id or 'instance' not in locals():
                        if not bank_product_category_id:
                            errors.append({"bank_product_category_id": "Missing for creating new junction"})
                            continue
                        try:
                            bank_product_category = AdminBankProductCategoryModel.objects.get(bank_product_category_id=bank_product_category_id)
                            bank_product_id = bank_product_category.bank_product_id
                        except AdminBankProductCategoryModel.DoesNotExist:
                            errors.append({bank_product_category_id: "Bank product category not found"})
                            continue

                        create_data = {
                            'categories': [{
                                'bank_product_category_id': bank_product_category_id,
                                'min_salary_norm': category_data.get('min_salary_norm'),
                                'min_net_profit': category_data.get('min_net_profit'),
                                'is_gst_required': category_data.get('is_gst_required'),
                                'min_turn_over': category_data.get('min_turn_over'),
                                'min_vintage_years': category_data.get('min_vintage_years'),
                                'created_by': category_data.get('updated_by'),
                                'updated_by': category_data.get('updated_by')
                            }],
                            'created_by': category_data.get('updated_by'),
                            'updated_by': category_data.get('updated_by')
                        }
                        create_result = AdminSalaryIncomeNormsService.create_salary_income_norms(create_data, bank_product_id)
                        if create_result["status"] == "success":
                            updated_norms.extend(create_result["data"])
                        else:
                            errors.append({bank_product_category_id: create_result["message"]})

                if errors:
                    return {"status": "error", "message": errors}
                return {"status": "success", "data": updated_norms}
        except Exception as e:
            logger.error(f"❌ Error updating salary income norms: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_salary_income_norms(salary_income_norms_ids):
        try:
            with transaction.atomic():
                if isinstance(salary_income_norms_ids, str):
                    salary_income_norms_ids = salary_income_norms_ids.split(",")

                deleted_count, _ = AdminSalaryIncomeNormsModel.objects.filter(
                    salary_income_norms_id__in=salary_income_norms_ids
                ).delete()

                if deleted_count == 0:
                    return {"status": "error", "message": "No salary income norms found for the provided IDs"}

                return {
                    "status": "success",
                    "message": f"Successfully deleted {deleted_count} salary income norm(s)"
                }
        except Exception as e:
            logger.error(f"❌ Error deleting salary income norms: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}
        

class DistrictService:
    @staticmethod
    def get_all_districts_for_dropdown(search=None):
        try:
            queryset = District.objects.all()



            if search:
                queryset = queryset.filter(Q(district_name__icontains=search))



            return queryset
        except Exception as e:
            print(f"❌ Error fetching locations: {e}")
            return District.objects.none()
        
class RoleService:
    @staticmethod
    def get_all_roles(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = Role.objects.all()

            # Date filtering logic
            if from_date:
                try:
                    from_date = parse_date(from_date).date()
                except ValueError:
                    from_date = None
            if end_date:
                try:
                    end_date = parse_date(end_date).date()
                    end_date = datetime.combine(end_date, datetime.max.time())
                except ValueError:
                    end_date = None

            if days and "-" in days:
                try:
                    days_int = int(days)
                    from_date = timezone.now().date() - timedelta(days=abs(days_int))
                    end_date = timezone.now().date()
                except ValueError:
                    pass
            elif days and days.isdigit():
                try:
                    from_date = timezone.now().date()
                    end_date = from_date + timedelta(days=int(days))
                except ValueError:
                    pass
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            # Search filter
            if search:
                queryset = queryset.filter(
                    Q(role__icontains=search)
                )

            # Ordering
            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('role')  # Default ordering

            return queryset
        except Exception as e:
            print(f"❌ Error fetching roles: {e}")
            return Role.objects.none()

    @staticmethod
    def get_role_by_id(role_id):
        try:
            instance = Role.objects.get(role_id=role_id)
            try:
                serializer = RoleSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except Role.DoesNotExist:
            return {"status": "error", "message": "Role not found"}

    @staticmethod
    def create_role(data):
        try:
            # normalize role name before passing to serializer
            if "role" in data and isinstance(data["role"], str):
                data["role"] = data["role"].strip().lower().replace(" ", "_")

            serializer = RoleSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}

        except Exception as e:
            print(f"❌ Error creating role: {e}")
            return {"status": "error", "message": str(e)}


    @staticmethod
    def update_role(role_id, data):
        try:
            instance = Role.objects.get(role_id=role_id)
            serializer = RoleSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except Role.DoesNotExist:
            return {"status": "error", "message": "Role not found"}
        except Exception as e:
            print(f"❌ Error updating role: {e}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_role(role_id):
        try:
            instance = Role.objects.get(role_id=role_id)
            instance.delete()
            return {"status": "success", "message": "Role deleted successfully"}
        except Role.DoesNotExist:
            return {"status": "error", "message": "Role not found"}
        except Exception as e:
            print(f"❌ Error deleting role: {e}")
            return {"status": "error", "message": str(e)}
        
class ActivityLogService:
    @staticmethod
    def get_all_logs(search=None, ordering=None, from_date=None, end_date=None, days=None,level=None):
        try:
            queryset = ActivityLog.objects.all()

            # Date filtering
            if from_date:
                try:
                    from_date = parse_date(from_date)
                except ValueError:
                    from_date = None
            if end_date:
                try:
                    end_date = parse_date(end_date)
                    end_date = datetime.combine(end_date, datetime.max.time())
                except ValueError:
                    end_date = None
            if days and days.isdigit():
                try:
                    days_int = int(days)
                    from_datetime = timezone.now() - timedelta(days=abs(days_int))
                    queryset = queryset.filter(timestamp__gte=from_datetime)
                except ValueError:
                    pass
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            if from_date and end_date:
                queryset = queryset.filter(timestamp__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(timestamp__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(timestamp__date__lte=end_date)

            if level:
                queryset = queryset.filter(level__icontains = level)

            # Search filter
            if search:
                queryset = queryset.filter(
                    Q(message__icontains=search) |
                    Q(app_name__icontains=search) |
                    Q(source__icontains=search) |
                    Q(level__icontains=search)
                )

            # Ordering
            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('-timestamp')

            return queryset

        except Exception as e:
            print(f"❌ Error fetching logs: {e}")
            return ActivityLog.objects.none()
        
class EmailCheckService:
    @staticmethod
    def check_email_exists(email):
        """
        Check if the provided email exists in the Customuser model and return its role.
        """
        try:
            user = Customuser.objects.filter(email=email).first()
            if user:
                return {
                    "exists": True,
                    "role": user.role
                }
            return {
                "exists": False,
                "role": None
            }
        except Exception as e:
            logger.error(f"Error checking email {email} in Customuser: {str(e)}", exc_info=True)
            return {
                "exists": False,
                "role": None,
                "error": str(e)
            }
            
class GetProductsRoleService:
    @staticmethod
    def get_products_by_role(role=None, personal_id=None):
        data = []
        if not role or not personal_id:
            return {"status": "error", "message": "Role and personal_id are required"}

        try:
            # 1️⃣ Get role object
            role_obj = Role.objects.get(role_id=role)
         
            if not role_obj:
                return {"status": "error", "message": "Role not found"}

            # 2️⃣ Map role to personal info model and work info model
            role_work_model_map = {
                'admin': AdminWorkInfo,
                'process_associate': ProcessAssociateWorkInfo,
                'credit_manager': CreditManagerWorkInfo,
                'loan_advisor': LoanAdvisorWorkInfo,
                'zonal_sales_manager': ZonalSalesManagerWorkInfo,
                'executive': ExecutiveWorkInfo,
                'bank_coordinator': BankCoordinatorWorkInfo,
                'national_sales_manager': NationalSalesManagerWorkInfo,
                'regional_sales_manager': RegionalSalesManagerWorkInfo,
            }

            role_personal_model_map = {
                'admin': AdminPersonalInfo,
                'process_associate': ProcessAssociatePersonalInfo,
                'credit_manager': CreditManagerPersonalInfo,
                'loan_advisor': LoanAdvisorPersonalInfo,
                'zonal_sales_manager': ZonalSalesManagerPersonalInfo,
                'executive': ExecutivePersonalInfo,
                'bank_coordinator': BankCoordinatorPersonalInfo,
                'national_sales_manager': NationalSalesManagerPersonalInfo,
                'regional_sales_manager': RegionalSalesManagerPersonalInfo,
            }
            print(role_obj,'role_obj')
            work_model = role_work_model_map.get(str(role_obj))
        
            personal_model = role_personal_model_map.get(str(role_obj))

            if not work_model or not personal_model:
                return {"status": "error", "message": "Invalid role mapping"}

            # 3️⃣ Get the personal instance
            personal_instance = personal_model.objects.get(pk=personal_id)

            # 4️⃣ Find the correct FK in work_model pointing to personal_model
            fk_fields = [
                f.name for f in work_model._meta.fields
                if isinstance(f, models.ForeignKey) and f.related_model == personal_model
            ]
            if not fk_fields:
                return {"status": "error", "message": "No FK found from work model to personal model"}
            # pick the first FK that represents the associate
            fk_field_name = fk_fields[0]

            # 5️⃣ Filter work info using dynamic FK
            work_entries = work_model.objects.filter(
                **{fk_field_name: personal_instance},
                status='active'
            ).select_related('product')  # optional, if you need product info

            # 6️⃣ Serialize or return raw queryset
            for w in work_entries:
                if w.product and w.product.product_id and w.product.product_name:
                    if not any(d['product_id'] == w.product.product_id for d in data):
                        data.append({
                            "product_id": w.product.product_id,
                            "product": w.product.product_name,
                           
                        })
            return {"status": "success", "data": data}

        except Exception as e:
            return {"status": "error", "message": str(e)}


class CibilEnquiryLogService:

    @staticmethod
    def get_all_logs(customer_id=None, phone_number=None, client_public_ip=None, otp_verification_status=None, from_date=None, end_date=None, days=None, ordering=None):
        try:
            queryset = CibilEnquiryLogModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(enquiry_start_time__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(enquiry_start_time__gte=from_date)
            elif end_date:
                queryset = queryset.filter(enquiry_start_time__lte=end_date)

            if customer_id:
                queryset = queryset.filter(customer_id=customer_id)

            if phone_number:
                queryset = queryset.filter(phone_number__icontains=phone_number)

            if client_public_ip:
                queryset = queryset.filter(client_public_ip__icontains=client_public_ip)

            if otp_verification_status:
                queryset = queryset.filter(otp_verification_status=otp_verification_status)

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching logs: {e}")
            logger.error(f"❌ Error fetching logs: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return CibilEnquiryLogModel.objects.none()

class CibilWithdrawalRequestLogService:
    """
    Service class for creating log entries for CIBIL withdrawal requests.
    """
    @staticmethod
    def create_withdrawal_log(withdrawal_request, action, details, performed_by=None, performed_by_role=None):
        """
        Creates a log entry for a withdrawal request using a serializer.
        Args:
            withdrawal_request: CibilWithdrawalRequest instance
            action: Action performed (e.g., 'requested', 'error')
            details: Additional details about the action
            performed_by: AdminPersonalInfo instance or None
            performed_by_role: Role instance or None
        """
        print(f"Creating log: withdrawal_request={withdrawal_request}, action={action}, details={details}, performed_by={performed_by}, performed_by_role={performed_by_role}")
        try:
            serializer = CibilWithdrawalLogSerializer(data={
                'withdrawal_request': str(withdrawal_request.withdrawal_request_id) if withdrawal_request else None,
                'action': action,
                'details': details,
                'performed_by': str(performed_by.admin_id) if performed_by else None,
                'performed_by_role': str(performed_by_role.role_id) if performed_by_role else None
            })
            if serializer.is_valid():
                serializer.save()
            else:
                print(f"Log creation failed: {serializer.errors}")
        except Exception as e:
            print(f"Failed to create log for action {action}: {str(e)}")


class CibilEmailUtility:
    """
    Utility class to handle all email notifications for CIBIL withdrawal lifecycle.
    """

    EMAIL_TEMPLATES = {
        "received": {
            "template": "cibil_withdrawal_request_received_email.html",
            "subject": "CIBIL Withdrawal Request Received - InstaEMI"
        },
        "accepted": {
            "template": "cibil_withdrawal_request_accepted_email.html",
            "subject": "CIBIL Withdrawal Request Accepted - InstaEMI"
        },
        "rejected": {
            "template": "cibil_withdrawal_request_rejected_email.html",
            "subject": "CIBIL Withdrawal Request Rejected - InstaEMI"
        }
    }

    @staticmethod
    def send_email(email_type, customer, withdrawal_request,performed_by=None, performed_by_role=None):
        """
        Sends an email based on the given email_type (received, accepted, rejected).
        Automatically logs email success/failure.
        """
        try:
            if email_type not in CibilEmailUtility.EMAIL_TEMPLATES:
                raise ValueError(f"Invalid email_type '{email_type}'")

            config = CibilEmailUtility.EMAIL_TEMPLATES[email_type]
            template = config["template"]
            subject = config["subject"]

            # 🧩 Build context based on email type
            context = {
                "customer_name": customer.customer_name,
                "withdrawal_request_id": str(withdrawal_request.withdrawal_request_id),
                "reason": withdrawal_request.reason,
                "status": withdrawal_request.status.capitalize(),
                "requested_at": withdrawal_request.requested_at.strftime("%Y-%m-%d %H:%M:%S"),
                "processed_at": withdrawal_request.processed_at.strftime("%Y-%m-%d %H:%M:%S") if withdrawal_request.processed_at else None,
                "rejection_reason": withdrawal_request.rejection_reason if email_type == "rejected" else None
            }

            html_message = render_to_string(template, context)

            send_mail(
                subject=subject,
                message="Please check your email for full details.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[customer.email],
                html_message=html_message,
                fail_silently=False
            )

            # ✅ Log email success
            CibilWithdrawalRequestLogService.create_withdrawal_log(
                withdrawal_request=withdrawal_request,
                action=f"{email_type}_email_sent",
                details=f"'{email_type}' email sent successfully to {customer.email}",
                performed_by=performed_by,
                performed_by_role=performed_by_role
            )

        except TemplateDoesNotExist as template_error:
            CibilWithdrawalRequestLogService.create_withdrawal_log(
                withdrawal_request=withdrawal_request,
                action="error",
                details=f"Missing email template for '{email_type}': {str(template_error)}",
                performed_by=performed_by,
                performed_by_role=performed_by_role
            )
        except Exception as e:
            CibilWithdrawalRequestLogService.create_withdrawal_log(
                withdrawal_request=withdrawal_request,
                action="error",
                details=f"Error sending '{email_type}' email: {str(e)}",
                performed_by=performed_by,
                performed_by_role=performed_by_role
            )


class CibilDataPurgeUtility:
    """
    Permanently deletes all CIBIL related data for a given customer.
    Returns a dict of deleted counts per table for observability.
    """

    @staticmethod
    @transaction.atomic
    def purge_customer_cibil_data(customer, *, withdrawal_request=None, performed_by=None, performed_by_role=None) -> Dict[str, int]:
        summary = {
            "payment_histories": 0,
            "loan_details": 0,
            "tradelines": 0,
            "personal_details": 0,
            "address_details": 0,
            "employment_details": 0,
            "credit_score_factors": 0,
            "identifier_details": 0,
            "contact_details": 0,
            "credit_statement_details": 0,
            "asset_details": 0,
            "assets": 0,
        }

        # 1) Top-level assets for this customer
        cibil_assets_qs = CustomerCibilAssets.objects.filter(customer=customer)

        if not cibil_assets_qs.exists():
            # Log & return early
            CibilWithdrawalRequestLogService.create_withdrawal_log(
                withdrawal_request=withdrawal_request,
                action='data_deleted',
                details=f"No CIBIL assets found for customer {getattr(customer,'customer_id', None)}. Nothing to delete.",
                performed_by=performed_by,
                performed_by_role=performed_by_role
            )
            return summary

        # 2) Asset details IDs (fan-out root for dependent tables)
        detail_ids = CustomerCibilAssetDetails.objects.filter(
            customer_cibil_assets__in=cibil_assets_qs
        ).values_list('pk', flat=True)

        # 3) Delete bottom-up to avoid FK constraints (even though CASCADE exists)
        deleted, _ = PaymentHistory.objects.filter(loan_detail__tradeline__cibil_asset_detail_id__in=detail_ids).delete()
        summary["payment_histories"] += deleted

        deleted, _ = LoanDetails.objects.filter(tradeline__cibil_asset_detail_id__in=detail_ids).delete()
        summary["loan_details"] += deleted

        deleted, _ = Tradeline.objects.filter(cibil_asset_detail_id__in=detail_ids).delete()
        summary["tradelines"] += deleted

        deleted, _ = BorrowerPersonalDetails.objects.filter(cibil_asset_detail_id__in=detail_ids).delete()
        summary["personal_details"] += deleted

        deleted, _ = BorrowerAddressDetails.objects.filter(cibil_asset_detail_id__in=detail_ids).delete()
        summary["address_details"] += deleted

        deleted, _ = BorrowerEmploymentDetails.objects.filter(cibil_asset_detail_id__in=detail_ids).delete()
        summary["employment_details"] += deleted

        deleted, _ = CreditScoreFactor.objects.filter(cibil_asset_detail_id__in=detail_ids).delete()
        summary["credit_score_factors"] += deleted

        deleted, _ = IdentifierDetails.objects.filter(cibil_asset_detail_id__in=detail_ids).delete()
        summary["identifier_details"] += deleted

        deleted, _ = BorrowerContactDetails.objects.filter(cibil_asset_detail_id__in=detail_ids).delete()
        summary["contact_details"] += deleted

        deleted, _ = CreditStatementDetails.objects.filter(cibil_asset_detail_id__in=detail_ids).delete()
        summary["credit_statement_details"] += deleted

        # 4) Delete asset details and then assets
        deleted, _ = CustomerCibilAssetDetails.objects.filter(pk__in=detail_ids).delete()
        summary["asset_details"] += deleted

        deleted, _ = cibil_assets_qs.delete()
        summary["assets"] += deleted

        # 5) Log success
        CibilWithdrawalRequestLogService.create_withdrawal_log(
            withdrawal_request=withdrawal_request,
            action='data_deleted',
            details=(
                f"Deleted CIBIL data for customer {getattr(customer,'customer_id', None)}. "
                f"Summary: {summary}"
            ),
            performed_by=performed_by,
            performed_by_role=performed_by_role
        )

        return summary




class CibilWithdrawService:
    """
    Service class to handle CIBIL withdrawal request logic.
    """
    @staticmethod
    @transaction.atomic
    def create_withdrawal_request(customer_id, reason):
        """
        Creates a withdrawal request, logs actions, and sends 'received' confirmation email.
        - If the customer already has a pending request, returns an error explaining that.
        """
        performed_by_role = None
        try:
            # pre-fetch a "customer" role for log usage (may be None)
            performed_by_role = Role.objects.filter(role='customer').first()

            if not customer_id:
                return {
                    "data": {"status": "error", "message": "customer_id is required"},
                    "status": status.HTTP_400_BAD_REQUEST
                }

            customer = Customer.objects.filter(customer_id=customer_id).first()
            if not customer:
                CibilWithdrawalRequestLogService.create_withdrawal_log(
                    withdrawal_request=None,
                    action="error",
                    details=f"No customer found for ID {customer_id}",
                    performed_by=None,
                    performed_by_role=performed_by_role
                )
                return {
                    "data": {"status": "error", "message": "Customer not found"},
                    "status": status.HTTP_404_NOT_FOUND
                }

            # ===== new: check for existing pending request =====
            existing_pending = CibilWithdrawalRequest.objects.filter(customer=customer, status='pending').first()
            if existing_pending:
                # Log the duplicate attempt
                CibilWithdrawalRequestLogService.create_withdrawal_log(
                    withdrawal_request=existing_pending,
                    action="error",
                    details=f"Customer {customer.customer_id} attempted to create another withdrawal request while one is pending: {existing_pending.withdrawal_request_id}",
                    performed_by=None,
                    performed_by_role=performed_by_role
                )

                return {
                    "data": {
                        "status": "error",
                        "message": "You already have a pending withdrawal request.",
                        "withdrawal_request_id": str(existing_pending.withdrawal_request_id),
                        "requested_at": existing_pending.requested_at.strftime("%Y-%m-%d %H:%M:%S")
                    },
                    "status": status.HTTP_400_BAD_REQUEST
                }
            # ===================================================

            # Create withdrawal request
            withdrawal_request = CibilWithdrawalRequest.objects.create(
                customer=customer,
                reason=reason,
                status="pending"
            )

            # Log creation
            CibilWithdrawalRequestLogService.create_withdrawal_log(
                withdrawal_request=withdrawal_request,
                action="requested",
                details=f"Withdrawal request created by {customer.customer_name}.",
                performed_by=None,
                performed_by_role=performed_by_role
            )

            # Send confirmation email (log failures inside utility)
            try:
                CibilEmailUtility.send_email("received", customer, withdrawal_request)
                # log that email send attempt succeeded is handled inside utility, but you can optionally log here
            except Exception as email_error:
                # Utility already logs; still record in service log for redundancy
                CibilWithdrawalRequestLogService.create_withdrawal_log(
                    withdrawal_request=withdrawal_request,
                    action="error",
                    details=f"Failed to send confirmation email: {str(email_error)}",
                    performed_by=None,
                    performed_by_role=performed_by_role
                )

            return {
                "data": {
                    "status": "success",
                    "message": "Your request has been received and an email has been sent to your registered email.",
                    "withdrawal_request_id": str(withdrawal_request.withdrawal_request_id)
                },
                "status": status.HTTP_201_CREATED
            }

        except Exception as e:
            # Ensure we log errors with a role if available
            CibilWithdrawalRequestLogService.create_withdrawal_log(
                withdrawal_request=None,
                action="error",
                details=f"Error creating withdrawal request for customer {customer_id}: {str(e)}",
                performed_by=None,
                performed_by_role=performed_by_role
            )
            return {
                "data": {"status": "error", "message": str(e)},
                "status": status.HTTP_500_INTERNAL_SERVER_ERROR
            }
    
    @staticmethod
    def send_confirmation_email(customer, withdrawal_request):
        """
        Sends a confirmation email using an HTML template.
        Raises: TemplateDoesNotExist if the template is missing, or other email-related exceptions.
        """
        try:
            context = {
                'customer_name': customer.customer_name,
                'withdrawal_request_id': str(withdrawal_request.withdrawal_request_id),
                'reason': withdrawal_request.reason,
                'status': withdrawal_request.status.capitalize(),
                'requested_at': withdrawal_request.requested_at.strftime('%Y-%m-%d %H:%M:%S')
            }
            html_message = render_to_string('cibil_withdrawl_request_received_email.html', context)
            send_mail(
                subject="CIBIL Withdrawal Request Received - InstaEMI",
                message="Your CIBIL withdrawal request has been received. Please check your email for details.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[customer.email],
                html_message=html_message,
                fail_silently=False
            )
        except TemplateDoesNotExist as template_error:
            CibilWithdrawalRequestLogService.create_withdrawal_log(
                withdrawal_request=withdrawal_request,
                action='error',
                details=f"Email template not found: {str(template_error)}",
                performed_by=None,
                performed_by_role=None
            )
            raise
        except Exception as email_error:
            CibilWithdrawalRequestLogService.create_withdrawal_log(
                withdrawal_request=withdrawal_request,
                action='error',
                details=f"Email sending failed: {str(email_error)}",
                performed_by=None,
                performed_by_role=None
            )
            raise

    
    
    @staticmethod
    def get_all_requests(search=None, ordering=None, status=None):
        """
        Retrieves all CIBIL withdrawal requests with optional search, ordering, and status filtering.
        Returns: queryset of CibilWithdrawalRequest objects
        """
        try:
            queryset = CibilWithdrawalRequest.objects.select_related('customer').all()

            if status:
                queryset = queryset.filter(status=status)

            if search:
                queryset = queryset.filter(
                    Q(customer__customer_name__icontains=search) |
                    Q(customer__email__icontains=search) |
                    Q(reason__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset

        except Exception as e:
            return CibilWithdrawalRequest.objects.none()



    @staticmethod
    @transaction.atomic
    def update_request_status(withdrawal_request_id, request_status, rejection_reason=None, performed_by=None, performed_by_role=None):
        """
        Updates a CIBIL withdrawal request status (accepted, rejected, admin_viewed).
        Sets mark_for_delete to True on acceptance and sends appropriate email.
        """
        try:
            valid_statuses = ["accepted", "rejected", "admin_viewed"]
            if request_status not in valid_statuses:
                return {
                    "data": {"status": "error", "message": f"Invalid status. Must be one of {valid_statuses}."},
                    "status": status.HTTP_400_BAD_REQUEST
                }

            withdrawal_request = CibilWithdrawalRequest.objects.select_related("customer").filter(
                withdrawal_request_id=withdrawal_request_id
            ).first()

            if not withdrawal_request:
                return {
                    "data": {"status": "error", "message": "Withdrawal request not found."},
                    "status": status.HTTP_404_NOT_FOUND
                }

            admin = AdminPersonalInfo.objects.filter(admin_id=performed_by).first()
            role = Role.objects.filter(role_id=performed_by_role).first()

            # Just log the view action; do not change status
            if request_status == "admin_viewed":
                CibilWithdrawalRequestLogService.create_withdrawal_log(
                    withdrawal_request=withdrawal_request,
                    action="admin_viewed",
                    details=f"Admin viewed request {withdrawal_request_id}.",
                    performed_by=admin,
                    performed_by_role=role
                )
                return {
                    "data": {"status": "success", "message": "Request marked as viewed."},
                    "status": status.HTTP_200_OK
                }

            # Only allow accept/reject from pending
            if withdrawal_request.status != "pending":
                return {
                    "data": {"status": "error", "message": f"Request already {withdrawal_request.status}."},
                    "status": status.HTTP_400_BAD_REQUEST
                }

            # Update request record
            withdrawal_request.status = request_status
            withdrawal_request.processed_at = timezone.now()
            withdrawal_request.rejection_reason = rejection_reason if request_status == "rejected" else None
            withdrawal_request.mark_for_delete = (request_status == "accepted")  # Set mark_for_delete to True if status is "accepted"
            withdrawal_request.save()

            # Log status change
            CibilWithdrawalRequestLogService.create_withdrawal_log(
                withdrawal_request=withdrawal_request,
                action=request_status,
                details=f"Request {withdrawal_request_id} updated to {request_status}. Mark for delete: {withdrawal_request.mark_for_delete}.",
                performed_by=admin,
                performed_by_role=role
            )

            # Send email
            if request_status == "accepted":
                CibilEmailUtility.send_email("accepted", withdrawal_request.customer, withdrawal_request)
            elif request_status == "rejected":
                CibilEmailUtility.send_email("rejected", withdrawal_request.customer, withdrawal_request)

            return {
                "data": {
                    "status": "success",
                    "message": f"Request {withdrawal_request_id} updated to {request_status}.",
                    "withdrawal_request_id": str(withdrawal_request.withdrawal_request_id)
                },
                "status": status.HTTP_200_OK
            }

        except Exception as e:
            CibilWithdrawalRequestLogService.create_withdrawal_log(
                withdrawal_request=None,
                action="error",
                details=f"Error updating withdrawal request: {str(e)}",
                performed_by=None,
                performed_by_role=None
            )
            return {"data": {"status": "error", "message": str(e)}, "status": status.HTTP_500_INTERNAL_SERVER_ERROR}


class PostalInfoService:
    @staticmethod
    def get_postal_hierarchy_by_pincode(pincode: str):
        """
        Fetch state, circle, region, division, and district info by pincode.
        """
        try:
            post_office = (
                PostOffice.objects.select_related(
                    "district__state",
                    "division__region__circle"
                )
                .filter(pincode=pincode)
                .first()
            )

            if not post_office:
                return None

            # Extract all required details
            district = post_office.district.district_name
            state = post_office.district.state
            division = post_office.division.division_name
            region = post_office.division.region.region_name
            circle = post_office.division.region.circle.circle_name

            # Optional: if you have a StateCircleJunctionModel mapping
            # you can validate the circle-state relation
            junction = (
                StateCircleJunctionModel.objects.filter(
                    state=state, circle=post_office.division.region.circle
                ).first()
            )

            return {
                "pincode": pincode,
                "state_code": state.code,
                "state": state.state_name,
                "circle": circle,
                "region": region,
                "division": division,
                "district": district,
            }

        except Exception as e:
            print(f"Error fetching full postal info for {pincode}: {e}")
            return None
        


    @staticmethod
    def get_pincodes_by_district_ids(district_ids_param):
        """
        Accepts a comma-separated string of district UUIDs.
        Converts to list inside the service.
        Example input: "uuid1,uuid2,uuid3"
        """
        district_ids_param
        print('district ids params',district_ids_param)
        try:
            # Convert comma-separated string → cleaned list
            raw_ids = [d.strip() for d in district_ids_param.split(",") if d.strip()]

            # Optional: validate UUIDs
            district_ids = []
            invalid_ids = []
            for d in raw_ids:
                try:
                    uuid.UUID(str(d))
                    district_ids.append(d)
                except ValueError:
                    invalid_ids.append(d)

            # Query valid districts
            districts = District.objects.filter(district_id__in=district_ids)

            result = {}

            found_ids = set(districts.values_list("district_id", flat=True))
            missing = [d for d in district_ids if d not in found_ids]

            # Fetch pincodes for each valid district
            for district in districts:
                pincodes = (
                    PostOffice.objects.filter(district=district)
                    .values_list("pincode", flat=True)
                    .distinct()
                )

                result[district.district_name] = list(pincodes)

            # Add missing valid UUIDs
            if missing:
                result["not_found"] = missing

            # Add invalid UUIDs separately
            if invalid_ids:
                result["invalid_ids"] = invalid_ids

            return result

        except Exception as e:
            print(f"Error fetching pincodes for district IDs {district_ids_param}: {e}")
            return {}

