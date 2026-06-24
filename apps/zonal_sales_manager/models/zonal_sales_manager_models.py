from apps.admins.models.admin_models import (
    
    
    AdminPersonalInfo
)
import uuid
import os
from django.utils.timezone import now
from django.utils.text import get_valid_filename
from django.core.files.storage import default_storage
from apps.authentication.models.user_model import Customuser
# from apps.common_apis.models.common_models import LocationModel
from django.db import models
from django.core.files.base import ContentFile

# from apps.national_sales_manager.models.national_sales_manager_models import NationalSalesManagerPersonalInfo

def profile_photo_upload_path(instance, filename):
    folder = 'user_profiles'
    date_folder = now().strftime('%Y-%m-%d')
    safe_filename = get_valid_filename(filename)
    return os.path.join(folder, date_folder, safe_filename)

class ZonalSalesManagerPersonalInfo(models.Model):
    zonal_sales_manager_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)
    custom_user_id = models.ForeignKey(Customuser, on_delete=models.CASCADE, db_column='custom_user_id')

    full_name = models.CharField(max_length=150)
    mobile = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    dob = models.DateField(blank=True, null=True)
    employee_id = models.CharField(max_length=50, blank=True, null=True)
    current_address = models.TextField(blank=True, null=True)
    permanent_address = models.TextField(blank=True, null=True)
    profile_photo_url = models.FileField(upload_to=profile_photo_upload_path, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reporting_manager = models.ForeignKey(
        'national_sales_manager.NationalSalesManagerPersonalInfo',
        on_delete=models.SET_NULL,
        blank=True,
        null=True
    )
    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='zonal_sales_manager_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='zonal_sales_manager_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'zonal_sales_manager_personal_info'

    def __str__(self):
        return self.full_name
    
    # def save_uploaded_photo(self, file_obj):
    #     filename = get_valid_filename(file_obj.name)
    #     path = profile_photo_upload_path(self, filename)
    #     saved_path = default_storage.save(path, ContentFile(file_obj.read()))
    #     self.profile_photo_url = default_storage.url(saved_path)
    #     self.save()

   