from apps.regional_sales_manager.models.regional_sales_manager_models import (
    RegionalSalesManagerPersonalInfo,RegionalSalesManagerWorkInfo
)
from apps.regional_sales_manager.serializers.regional_Sales_manager_serializers import (
    GetRegionalSalesManagerPersonalInfoSerializer,
    RegionalSalesManagerPersonalInfoSerializer
)
from django.forms.models import model_to_dict
from apps.process_associate.models.process_associate_models import ProcessAssociatePersonalInfo
from apps.bank_coordinator.models.bank_coordinator_models import BankCoordinatorPersonalInfo
from apps.credit_manager.models.credit_manager_models import CreditManagerPersonalInfo
from apps.loan_advisor.models.loan_advisor_models import LoanAdvisorPersonalInfo
from apps.executive.models.executive_models import ExecutivePersonalInfo
from django.core.exceptions import ObjectDoesNotExist
import logging,inspect
logger = logging.getLogger(__name__)

class RegionalSalesManagerPersonalInfoService:
    @staticmethod
    def get_all_personal_infos():
        try:
            personal_infos = RegionalSalesManagerPersonalInfo.objects.select_related('custom_user_id').prefetch_related('regionalsalesmanagerworkinfo_set').all()
            serializer = GetRegionalSalesManagerPersonalInfoSerializer(personal_infos, many=True)
            return {"status": "success", "data": serializer.data}
        except Exception as e:
            print(f"[ERROR] Fetching regional sales manager personal infos: {e}")
            logger.error(f"[ERROR] Fetching regional sales manager personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error fetching regional sales manager personal infos"}

    @staticmethod
    def get_personal_info(regional_sales_manager_id):
        try:
            personal_info = RegionalSalesManagerPersonalInfo.objects.select_related('custom_user_id').prefetch_related('regionalsalesmanagerworkinfo_set').get(regional_sales_manager_id=regional_sales_manager_id)
            try:
                print("reporting manager:", personal_info.reporting_manager)
                serializer = GetRegionalSalesManagerPersonalInfoSerializer(personal_info)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": str(e)}
        except RegionalSalesManagerPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Regional sales manager personal info not found"}
        except Exception as e:
            print(f"[ERROR] Fetching regional sales manager personal info: {e}")
            logger.error(f"[ERROR] Fetching regional sales manager personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error fetching regional sales manager personal info"}

    @staticmethod
    def create_personal_info(data):
        try:
            serializer = RegionalSalesManagerPersonalInfoSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetRegionalSalesManagerPersonalInfoSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"[ERROR] Creating regional sales manager personal info: {e}")
            logger.error(f"[ERROR] Creating regional sales manager personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error creating regional sales manager personal info"}

    @staticmethod
    def update_personal_info(regional_sales_manager_id, data, files):
        try:
            personal_info = RegionalSalesManagerPersonalInfo.objects.get(regional_sales_manager_id=regional_sales_manager_id)
            if files:
                data = data.copy()
                if "profile_photo" in files:
                    data["profile_photo"] = files["profile_photo"]
            serializer = RegionalSalesManagerPersonalInfoSerializer(personal_info, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetRegionalSalesManagerPersonalInfoSerializer(serializer.instance).data}
            else:
                return {"status": "error", "errors": serializer.errors}
        except ObjectDoesNotExist:
            return {"status": "error", "message": "Regional sales manager personal info not found"}
        except Exception as e:
            print(f"[ERROR] Updating regional sales manager personal info: {e}")
            logger.error(f"[ERROR] Updating regional sales manager personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_personal_info(regional_sales_manager_id):
        try:
            personal_info = RegionalSalesManagerPersonalInfo.objects.get(regional_sales_manager_id=regional_sales_manager_id)
            personal_info.delete()
            return {"status": "success", "message": "Regional sales manager personal info deleted successfully"}
        except RegionalSalesManagerPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Regional sales manager personal info not found"}
        except Exception as e:
            print(f"[ERROR] Deleting regional sales manager personal info: {e}")
            logger.error(f"[ERROR] Deleting regional sales manager personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error deleting regional sales manager personal info"}





class RegionalSalesManagerReportingEmployeesService:

    @staticmethod
    def get_all_reporting_employees_grouped(regional_manager_id):
        """
        Returns a dictionary grouped by role, each containing a list of employees
        """
        roles = {
            'bank_coordinators': BankCoordinatorPersonalInfo.objects.filter(
                reporting_manager_id=regional_manager_id
            ).prefetch_related('bankcoordinatorworkinfo_set'),

            'credit_manager': CreditManagerPersonalInfo.objects.filter(
                reporting_manager_id=regional_manager_id
            ),

            'loan_advisor': LoanAdvisorPersonalInfo.objects.filter(
                reporting_manager_id=regional_manager_id
            ),

            'executive': ExecutivePersonalInfo.objects.filter(
                reporting_manager_id=regional_manager_id
            ),

            'process_associate': ProcessAssociatePersonalInfo.objects.filter(
                reporting_manager_id=regional_manager_id
            ),
        }

        grouped_data = {}

        for role_name, queryset in roles.items():
            role_data = []

            for obj in queryset:
                data = model_to_dict(obj)

                # Handle File/Image fields safely
                for field in obj._meta.get_fields():
                    if field.get_internal_type() in ['FileField', 'ImageField']:
                        value = getattr(obj, field.name)
                        data[field.name] = value.url if value else None

                # Add work info for coordinators
                # if role_name == 'bank_coordinators':
                #     data['work_info'] = [
                #         model_to_dict(work)
                #         for work in obj.bankcoordinatorworkinfo_set.all()
                #     ]

                role_data.append(data)

            grouped_data[role_name] = role_data

        return grouped_data