# from datetime import datetime, timedelta
# from django.db import models
# from venv import logger
# from django.db import transaction


# from apps.common_apis.serializers.common_serializers import (
#     LocationSerializer,
    

    

# )





# from apps.common_apis.models.common_models import LocationModel

# from django.utils import timezone
# from django.db.models import Q,F
# from django.utils.dateparse import parse_date

# import logging,inspect

# logger = logging.getLogger(__name__)

# class LocationService:
#     @staticmethod
#     def get_all_locations(search=None, ordering=None, from_date=None, end_date=None, days=None):
#         try:
#             queryset = LocationModel.objects.all()

#             # Date filtering logic
#             from_date = parse_date(from_date) if from_date else None
#             end_date = parse_date(end_date) if end_date else None
#             if end_date:
#                 end_date = datetime.combine(end_date, datetime.max.time())

#             if days and "-" in days:
#                 days_int = int(days)
#                 from_date = timezone.now().date() - timedelta(days=abs(days_int))
#                 end_date = timezone.now().date()
#             elif days and days.isdigit():
#                 from_date = timezone.now().date()
#                 end_date = from_date + timedelta(days=int(days))
#             elif days == "all":
#                 from_date = None
#                 end_date = None
#             elif days == "previous":
#                 from_date = None
#                 end_date = timezone.now().date() - timedelta(days=1)

#             if from_date and end_date:
#                 queryset = queryset.filter(created_at__range=[from_date, end_date])
#             elif from_date:
#                 queryset = queryset.filter(created_at__gte=from_date)
#             elif end_date:
#                 queryset = queryset.filter(created_at__lte=end_date)

#             if search:
#                 queryset = queryset.filter(Q(location_name__icontains=search))

#             if ordering:
#                 queryset = queryset.order_by(ordering)
#             else:
#                 queryset = queryset.order_by('location_name')  # Default ordering

#             return queryset
#         except Exception as e:
#             print(f"❌ Error fetching locations: {e}")
#             return LocationModel.objects.none()

#     @staticmethod
#     def get_location_by_id(location_id):
#         try:
#             location = LocationModel.objects.get(location_id=location_id)
#             try:
#                 serializer = LocationSerializer(location)
#                 return {"status": "success", "data": serializer.data}
#             except Exception as e:
#                 logger.error(
#                     f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
#                     exc_info=True
#                 )
#                 return {"status": "error", "message": serializer.errors}
#         except LocationModel.DoesNotExist:
#             return {"status": "error", "message": "Location not found"}
#         except Exception as e:
#             print(f"❌ Error fetching location: {e}")
#             return {"status": "error", "message": str(e)}

#     @staticmethod
#     def create_location(data):
#         try:
#             with transaction.atomic():
#                 serializer = LocationSerializer(data=data)
#                 if serializer.is_valid():
#                     serializer.save()
#                     return {"status": "success", "data": serializer.data}
#                 return {"status": "error", "message": serializer.errors}
#         except Exception as e:
#             print(f"❌ Error creating location: {e}")
#             return {"status": "error", "message": str(e)}

#     @staticmethod
#     def update_location(location_id, data):
#         try:
#             with transaction.atomic():
#                 location = LocationModel.objects.get(location_id=location_id)
#                 serializer = LocationSerializer(location, data=data, partial=True)
#                 if serializer.is_valid():
#                     serializer.save()
#                     updated_location = LocationModel.objects.get(location_id=location_id)
#                     updated_serializer = LocationSerializer(updated_location)
#                     return {"status": "success", "data": updated_serializer.data}
#                 return {"status": "error", "message": serializer.errors}
#         except LocationModel.DoesNotExist:
#             return {"status": "error", "message": "Location not found"}
#         except Exception as e:
#             print(f"❌ Error updating location: {e}")
#             return {"status": "error", "message": str(e)}

#     @staticmethod
#     def delete_location(location_id):
#         try:
#             location = LocationModel.objects.get(location_id=location_id)
#             location.delete()
#             return {"status": "success", "message": "Location deleted successfully"}
#         except LocationModel.DoesNotExist:
#             return {"status": "error", "message": "Location not found"}
#         except Exception as e:
#             print(f"❌ Error deleting location: {e}")
#             return {"status": "error", "message": str(e)}
        




    


# # class ProfilePhotoService:
    
# #     role_model_map = {
# #         'bank coordinator': 'bank_coordinator.BankCoordinatorPersonalInfo',
# #         'process associate': 'process_associate.ProcessAssociatePersonalInfo',
# #         'sales manager': 'sales_manager.SalesManagerPersonalInfo',
# #         'admin': 'admins.AdminPersonalInfo',
# #     }

# #     @staticmethod
# #     def _get_model_class(role: str):
# #         model_path = ProfilePhotoService.role_model_map[role]
# #         app_label, model_name = model_path.split('.')
# #         return apps.get_model(app_label, model_name)

# #     @staticmethod
# #     def _get_profile(user):
# #         role = str(getattr(user, 'role', '')).lower()
# #         if role not in ProfilePhotoService.role_model_map:
# #             return None, {"status": "error", "message": "Forbidden for this role"}

# #         ModelClass = ProfilePhotoService._get_model_class(role)
# #         profile = ModelClass.objects.filter(custom_user_id=user).first()
# #         if not profile:
# #             return None, {"status": "error", "message": "Profile not found"}
# #         return profile, None

# #     @staticmethod
# #     def _generate_upload_path(filename):
# #         folder = 'user_profiles'
# #         date_folder = datetime.now().strftime('%Y-%m-%d')
# #         safe_filename = get_valid_filename(filename)
# #         return os.path.join(folder, date_folder, safe_filename)

# #     @staticmethod
# #     def get_photo(user):
# #         profile, error = ProfilePhotoService._get_profile(user)
# #         if error:
# #             return error
# #         return {
# #             "status": "success",
# #             "photo_url": profile.profile_photo_url
# #         }

# #     @staticmethod
# #     def upload_photo(user, file_obj):
# #         print(f"Received file_obj: {file_obj}, name: {file_obj.name if file_obj else None}")
# #         profile, error = ProfilePhotoService._get_profile(user)
# #         if error:
# #             return error

# #         try:
# #             # Save file using default storage (Azure/S3/local)
# #             upload_path = ProfilePhotoService._generate_upload_path(file_obj.name)
# #             saved_path = default_storage.save(upload_path, ContentFile(file_obj.read()))
# #             file_url = default_storage.url(saved_path)

# #             # Update profile photo field
# #             profile.profile_photo_url = file_url
# #             profile.save()

# #             return {
# #                 "status": "success",
# #                 "message": "Profile photo uploaded successfully.",
# #                 "photo_url": file_url
# #             }
# #         except Exception as e:
# #             return {"status": "error", "message": f"Failed to save photo: {e}"}

# #     @staticmethod
# #     def remove_photo(user):
# #         profile, error = ProfilePhotoService._get_profile(user)
# #         if error:
# #             return error

# #         try:
# #             # Optionally delete from storage if exists
# #             if profile.profile_photo_url:
# #                 try:
# #                     path = profile.profile_photo_url.replace(default_storage.base_url, '')
# #                     default_storage.delete(path)
# #                 except Exception:
# #                     pass  # Ignore delete errors to avoid blocking DB update

# #             profile.profile_photo_url = None
# #             profile.save()

# #             return {
# #                 "status": "success",
# #                 "message": "Profile photo removed successfully."
# #             }
# #         except Exception as e:
# #             return {"status": "error", "message": f"Failed to remove photo: {e}"}



        

   



    



        

