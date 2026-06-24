from django.db import models

import uuid
from apps.authentication.models.user_model import Customuser
from apps.admins.models.admin_models import (
    District,
    AdminProductMasterModel,
    AdminPersonalInfo,
)
from django.utils.text import get_valid_filename
from django.utils.timezone import now
import os
# from django.utils.timezone import now
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

from apps.regional_sales_manager.models.regional_sales_manager_models import RegionalSalesManagerPersonalInfo


class CustomerscibilcheckModel(models.Model):
    name = models.CharField(max_length=100)
    number = models.CharField(max_length=15, null=True, blank=True)
    email = models.EmailField(unique=True)
    age = models.IntegerField(null=True, blank=True)
    pan_number = models.CharField(max_length=15, null=True, blank=True, unique=True)
    address = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    file_path = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return self.name

def profile_photo_upload_path(instance, filename):
    folder = 'user_profiles'
    date_folder = now().strftime('%Y-%m-%d')
    safe_filename = get_valid_filename(filename)
    return os.path.join(folder, date_folder, safe_filename)

class ProcessAssociatePersonalInfo(models.Model):
    associate_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)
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
       RegionalSalesManagerPersonalInfo,
       on_delete=models.SET_NULL,
        blank=True,
        null=True
    )
    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='process_associate_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='process_associate_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'process_associate_personal_info'

    def __str__(self):
        return self.full_name

    # def save_uploaded_photo(self, file_obj):
    #     filename = get_valid_filename(file_obj.name)
    #     path = profile_photo_upload_path(self, filename)
    #     saved_path = default_storage.save(path, ContentFile(file_obj.read()))
    #     self.profile_photo_url = saved_path
    #     self.save()
    

    
class ProcessAssociateWorkInfo(models.Model):
    working_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)

    associate_id = models.ForeignKey(
        'process_associate.ProcessAssociatePersonalInfo',
        on_delete=models.CASCADE,
        db_column='associate_id'
    )

    date_of_joining = models.DateField(blank=True, null=True)

    status = models.CharField(
        max_length=10,
        choices=[('active', 'active'), ('inactive', 'inactive')]
    )


    product = models.ForeignKey(
        AdminProductMasterModel,
        on_delete=models.SET_NULL,
        null=True,
        db_column='product_id'
    )

    financial_institution = models.ForeignKey(
        'admins.AdminFinancialInstitutionModel',
        on_delete=models.SET_NULL,
        null=True,
        db_column='financial_institution_id'
    )

    location = models.ForeignKey(
        District,
        on_delete=models.SET_NULL,
        null=True,
        db_column='location_id',
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'process_associate_work_info'

    def __str__(self):
        return str(self.working_id)
    
