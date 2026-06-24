from django.db import models
import os
from django.utils.timezone import now
from django.utils.text import get_valid_filename
from django.core.files.storage import default_storage
import uuid
from apps.authentication.models.user_model import Customuser
from apps.admins.models.admin_models import (
    AdminProductMasterModel,
    District,
    AdminPersonalInfo
)
from django.core.files.base import ContentFile

def profile_photo_upload_path(instance, filename):
    folder = 'user_profiles'
    date_folder = now().strftime('%Y-%m-%d')
    safe_filename = get_valid_filename(filename)
    return os.path.join(folder, date_folder, safe_filename)

class NationalSalesManagerPersonalInfo(models.Model):
    national_sales_manager_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)
    custom_user_id = models.ForeignKey(Customuser, on_delete=models.CASCADE, db_column='custom_user_id')

    full_name = models.CharField(max_length=150)
    mobile = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    dob = models.DateField(blank=True, null=True)
    employee_id = models.CharField(max_length=50, blank=True, null=True)
    current_address = models.TextField(blank=True, null=True)
    permanent_address = models.TextField(blank=True, null=True)
    profile_photo_url = models.FileField(upload_to=profile_photo_upload_path, blank=True, null=True, max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='national_sales_manager_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='national_sales_manager_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'national_sales_manager_personal_info'

    def __str__(self):
        return self.full_name

    def save_uploaded_photo(self, file_obj):
        filename = get_valid_filename(file_obj.name)
        path = profile_photo_upload_path(self, filename)
        saved_path = default_storage.save(path, ContentFile(file_obj.read()))
        self.profile_photo_url = default_storage.url(saved_path)
        self.save()

class NationalSalesManagerWorkInfo(models.Model):
    working_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)

    national_sales_manager = models.ForeignKey(
        'NationalSalesManagerPersonalInfo',
        on_delete=models.CASCADE,
        db_column='national_sales_manager_id'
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
        db_column='financial_institution_id',
        related_name='financial_institution_national_sales_manager_work_info'
    )

    location = models.ForeignKey(
        District,
        on_delete=models.SET_NULL,
        null=True,
        db_column='location_id'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'national_sales_manager_work_info'

    def __str__(self):
        return str(self.working_id)

 

 
class ZonalSalesManagerWorkInfo(models.Model):
    working_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)

    zonal_sales_manager = models.ForeignKey(
        'zonal_sales_manager.ZonalSalesManagerPersonalInfo',
        on_delete=models.CASCADE,
        db_column='zonal_sales_manager_id'
    )

    date_of_joining = models.DateField(blank=True, null=True)

    status = models.CharField(
        max_length=10,
        choices=[('active', 'active'), ('inactive', 'inactive')]
    )


    product = models.ForeignKey(
        'admins.AdminProductMasterModel',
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
        db_column='location_id'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'zonal_sales_manager_work_info'

    def __str__(self):
        return str(self.working_id)
    

