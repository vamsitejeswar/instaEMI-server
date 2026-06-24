from apps.zonal_sales_manager.models.zonal_sales_manager_models import ZonalSalesManagerPersonalInfo
from apps.zonal_sales_manager.serializers.zonal_sales_serializer import (
    GetZonalSalesManagerPersonalInfoSerializer,
    ZonalSalesManagerPersonalInfoSerializer
)
import logging,inspect
logger = logging.getLogger(__name__)
from django.forms.models import model_to_dict
from apps.regional_sales_manager.models.regional_sales_manager_models import RegionalSalesManagerPersonalInfo
from apps.regional_sales_manager.services.regional_sales_manager_services import (
    RegionalSalesManagerReportingEmployeesService
)


class ZonalSalesManagerPersonalInfoService:
    @staticmethod
    def get_personal_info(zonal_sales_manager_id):
        try:
            instance = ZonalSalesManagerPersonalInfo.objects.get(
                zonal_sales_manager_id=zonal_sales_manager_id
            )
            try:
                serializer = GetZonalSalesManagerPersonalInfoSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                data= serializer.data
                serializer.is_valid(data)(raise_exception=True)
                return {"status": "error", "message": serializer.errors}
        except ZonalSalesManagerPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Zonal sales manager not found"}
        except Exception as e:
            logger.error(f"Error getting zonal sales manager info: {str(e)}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_personal_info(zonal_sales_manager_id, data, files=None):
        try:
            instance = ZonalSalesManagerPersonalInfo.objects.get(
                zonal_sales_manager_id=zonal_sales_manager_id
            )
            
            if files and 'profile_photo_url' in files:
                instance.save_uploaded_photo(files['profile_photo_url'])
                
            serializer = ZonalSalesManagerPersonalInfoSerializer(
                instance, data=data, partial=True
            )
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except ZonalSalesManagerPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Zonal sales manager not found"}
        except Exception as e:
            logger.error(f"Error updating zonal sales manager info: {str(e)}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_personal_info(zonal_sales_manager_id):
        try:
            instance = ZonalSalesManagerPersonalInfo.objects.get(
                zonal_sales_manager_id=zonal_sales_manager_id
            )
            instance.delete()
            return {"status": "success", "message": "Zonal sales manager deleted successfully"}
        except ZonalSalesManagerPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Zonal sales manager not found"}
        except Exception as e:
            logger.error(f"Error deleting zonal sales manager: {str(e)}")
            return {"status": "error", "message": str(e)}
        

class ZonalSalesManagerReportingEmployeesService:

    @staticmethod
    def get_all_reporting_employees(zonal_manager_id):
        """
        Returns all employees under the zonal manager, grouped by regional manager and their roles.
        """
        # Step 1: Get all regional managers under this zonal manager
        regional_managers = RegionalSalesManagerPersonalInfo.objects.filter(
            reporting_manager_id=zonal_manager_id
        )

        all_data = []

        # Step 2: For each regional manager, get their team using the previous service
        for regional_manager in regional_managers:
            rm_data = model_to_dict(regional_manager)

            # Safely add image/file fields
            for field in regional_manager._meta.get_fields():
                if field.get_internal_type() in ['FileField', 'ImageField']:
                    value = getattr(regional_manager, field.name)
                    rm_data[field.name] = value.url if value else None

            # Step 3: Fetch team grouped by roles using existing regional manager service
            team_data = RegionalSalesManagerReportingEmployeesService.get_all_reporting_employees_grouped(
                regional_manager_id=regional_manager.regional_sales_manager_id
            )

            all_data.append({
                "regional_manager": rm_data,
                "team": team_data
            })

        return all_data