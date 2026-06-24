from apps.executive.models.executive_models import (
    ExecutivePersonalInfo,
    ExecutiveEnteries
)
from apps.executive.serializers.executive_serializers import GetExecutivePersonalInfoSerializer,ExecutivePersonalInfoSerializer,ExecutiveEnteriesSerializer
from django.core.exceptions import ObjectDoesNotExist
import logging,inspect

from datetime import datetime,timedelta
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.db.models import Q
from django.core.exceptions import ValidationError


logger = logging.getLogger(__name__)
class ExecutivePersonalInfoService:
    @staticmethod
    def get_all_personal_infos():
        try:
            personal_infos = ExecutivePersonalInfo.objects.all()
            serializer = GetExecutivePersonalInfoSerializer(personal_infos, many=True)
            return {"status": "success", "data": serializer.data}
        except Exception as e:
            print(f"[ERROR] Fetching executive personal infos: {e}")
            logger.error(f"[ERROR] Fetching executive personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error fetching executive personal infos"}

    @staticmethod
    def get_personal_info(executive_id):
        try:
            personal_info = ExecutivePersonalInfo.objects.get(executive_id=executive_id)
            try:
                serializer = GetExecutivePersonalInfoSerializer(personal_info)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except ExecutivePersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Executive personal info not found"}
        except Exception as e:
            print(f"[ERROR] Fetching executive personal info: {e}")
            logger.error(f"[ERROR] Fetching executive personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error fetching executive personal info"}

    @staticmethod
    def create_personal_info(data):
        try:
            serializer = ExecutivePersonalInfoSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetExecutivePersonalInfoSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"[ERROR] Creating executive personal info: {e}")
            logger.error(f"[ERROR] Creating executive personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error creating executive personal info"}

    @staticmethod
    def update_personal_info(executive_id, data, files):
        try:
            executive_info = ExecutivePersonalInfo.objects.get(executive_id=executive_id)
            if files:
                data = data.copy()
                if "profile_photo" in files:  # Frontend key
                    data["profile_photo_url"] = files["profile_photo"]

            serializer = ExecutivePersonalInfoSerializer(executive_info, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetExecutivePersonalInfoSerializer(serializer.instance).data}
            else:
                return {"status": "error", "errors": serializer.errors}
        except ObjectDoesNotExist:
            return {"status": "error", "message": "Executive personal info not found"}
        except Exception as e:
            print(f"[ERROR] Updating executive personal info: {e}")
            logger.error(f"[ERROR] Updating executive personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_personal_info(executive_id):
        try:
            personal_info = ExecutivePersonalInfo.objects.get(executive_id=executive_id)
            personal_info.delete()
            return {"status": "success", "message": "Executive personal info deleted successfully"}
        except ExecutivePersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Executive personal info not found"}
        except Exception as e:
            print(f"[ERROR] Deleting executive personal info: {e}")
            logger.error(f"[ERROR] Deleting executive personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error deleting executive personal info"}
        

class ExecutiveEnteriesService:
    @staticmethod
    def get_all_entries(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = ExecutiveEnteries.objects.all()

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
                    Q(first_name__icontains=search) |
                    Q(last_name__icontains=search) |
                    Q(email__icontains=search) |
                    Q(mobile_number__icontains=search) |
                    Q(role__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset

        except Exception as e:
            print(f"❌ Error fetching executive entries: {e}")
            return ExecutiveEnteries.objects.none()

    @staticmethod
    def get_entry_by_id(executive_application_id):
        try:
            instance = ExecutiveEnteries.objects.get(executive_application_id=executive_application_id)
            try:
                serializer = ExecutiveEnteriesSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except ExecutiveEnteries.DoesNotExist:
            return {"status": "error", "message": "Executive entry not found"}

    @staticmethod
    def create_entry(data):
        try:
            # DRF handles request.FILES automatically because of parser_classes
            serializer = ExecutiveEnteriesSerializer(data=data)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return {"status": "success", "data": serializer.data}
        
        except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}

        except ValidationError as e:
            print("Validation Error >>>", e.detail)
            return {"status": "error", "message": e.detail}

        except Exception as e:
            print("Unhandled Error >>>", str(e))
            return {"status": "error", "message": str(e)}




    @staticmethod
    def update_entry(executive_application_id, data):
        try:
            instance = ExecutiveEnteries.objects.get(executive_application_id=executive_application_id)
            serializer = ExecutiveEnteriesSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except ExecutiveEnteries.DoesNotExist:
            return {"status": "error", "message": "Executive entry not found"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_entry(executive_application_id):
        try:
            instance = ExecutiveEnteries.objects.get(executive_application_id=executive_application_id)
            instance.delete()
            return {"status": "success", "message": "Executive entry deleted successfully"}
        except ExecutiveEnteries.DoesNotExist:
            return {"status": "error", "message": "Executive entry not found"}

