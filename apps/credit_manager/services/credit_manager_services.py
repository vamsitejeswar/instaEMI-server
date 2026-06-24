from apps.credit_manager.models.credit_manager_models import (
    CreditManagerPersonalInfo
)
from apps.credit_manager.serializers.credit_manager_serializers import (
    GetCreditManagerPersonalInfoSerializer,CreditManagerPersonalInfoSerializer
)
from django.core.exceptions import ObjectDoesNotExist
import logging,inspect
logger = logging.getLogger(__name__)
class CreditManagerPersonalInfoService:
    @staticmethod
    def get_all_personal_infos():
        try:
            personal_infos = CreditManagerPersonalInfo.objects.select_related('custom_user_id').prefetch_related('creditmanagerworkinfo_set').all()
            serializer = GetCreditManagerPersonalInfoSerializer(personal_infos, many=True)
            return {"status": "success", "data": serializer.data}
        except Exception as e:
            print(f"[ERROR] Fetching credit manager personal infos: {e}")
            logger.error(f"[ERROR] Fetching credit manager personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error fetching credit manager personal infos"}

    @staticmethod
    def get_personal_info(credit_manager_id):
        try:
            personal_info = CreditManagerPersonalInfo.objects.select_related('custom_user_id').prefetch_related('creditmanagerworkinfo_set').get(credit_manager_id=credit_manager_id)
            serializer = GetCreditManagerPersonalInfoSerializer(personal_info)
            return {"status": "success", "data": serializer.data}
        except CreditManagerPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Credit manager personal info not found"}
        except Exception as e:
            print(f"[ERROR] Fetching credit manager personal info: {e}")
            logger.error(f"[ERROR] Fetching credit manager personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error fetching credit manager personal info"}

    @staticmethod
    def create_personal_info(data):
        try:
            serializer = CreditManagerPersonalInfoSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetCreditManagerPersonalInfoSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"[ERROR] Creating credit manager personal info: {e}")
            logger.error(f"[ERROR] Creating credit manager personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error creating credit manager personal info"}

    @staticmethod
    def update_personal_info(credit_manager_id, data, files):
        try:
            personal_info = CreditManagerPersonalInfo.objects.get(credit_manager_id=credit_manager_id)
            if files:
                data = data.copy()
                if "profile_photo" in files:
                    data["profile_photo"] = files["profile_photo"]
            serializer = CreditManagerPersonalInfoSerializer(personal_info, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetCreditManagerPersonalInfoSerializer(serializer.instance).data}
            else:
                return {"status": "error", "errors": serializer.errors}
        except ObjectDoesNotExist:
            return {"status": "error", "message": "Credit manager personal info not found"}
        except Exception as e:
            print(f"[ERROR] Updating credit manager personal info: {e}")
            logger.error(f"[ERROR] Updating credit manager personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_personal_info(credit_manager_id):
        try:
            personal_info = CreditManagerPersonalInfo.objects.get(credit_manager_id=credit_manager_id)
            personal_info.delete()
            return {"status": "success", "message": "Credit manager personal info deleted successfully"}
        except CreditManagerPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Credit manager personal info not found"}
        except Exception as e:
            print(f"[ERROR] Deleting credit manager personal info: {e}")
            logger.error(f"[ERROR] Deleting credit manager personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error deleting credit manager personal info"}