
from django.db import models
import uuid
from apps.authentication.models.user_model import Customuser
import os
from django.utils.timezone import now

from apps.admins.models.admin_models import (
    AdminPersonalInfo,
    District
)
from apps.regional_sales_manager.models.regional_sales_manager_models import RegionalSalesManagerPersonalInfo
from datetime import datetime


def profile_photo_upload_path(instance, filename):
    folder = 'user_profiles'
    date_folder = now().strftime('%Y-%m-%d')
    

    return os.path.join(folder, date_folder, filename)

class ExecutivePersonalInfo(models.Model):
    executive_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)
    custom_user_id = models.ForeignKey(Customuser, on_delete=models.CASCADE, db_column='custom_user_id')
    
    full_name = models.CharField(max_length=150)
    mobile = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    dob = models.DateField(blank=True, null=True)
    employee_id = models.CharField(max_length=50, blank=True, null=True)
    current_address = models.TextField(blank=True, null=True)
    permanent_address = models.TextField(blank=True, null=True)
    profile_photo_url = models.FileField(upload_to=profile_photo_upload_path,max_length=500,null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reporting_manager = models.ForeignKey(
        RegionalSalesManagerPersonalInfo,
        on_delete=models.SET_NULL,
        blank=True,
        null=True
    )
    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='executive_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='executive_updated_by', db_column='updated_by', null=True, blank=True)
    class Meta:
        db_table = 'executive_personal_info'

    def __str__(self):
        return self.full_name
    


    

class ExecutiveWorkInfo(models.Model):
    working_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)

    executive = models.ForeignKey(
        'executive.ExecutivePersonalInfo',
        on_delete=models.CASCADE,
        db_column='executive_id'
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
        db_table = 'executive_work_info'

    def __str__(self):
        return str(self.working_id)
    

def exective_entry_documents_path(instance, filename):
    folder = 'executive_entry_documents'
    date_folder = datetime.now().strftime('%Y-%m-%d')  # ✅ Now works
    return os.path.join(folder, date_folder, filename)
    
    return os.path.join(folder, date_folder, filename)


class ExecutiveEnteries(models.Model):
    executive_application_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    role = models.CharField(max_length=50)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    mobile_number = models.CharField(max_length=10)
    email = models.EmailField(unique=True)
    date_of_birth = models.DateField()
    address = models.TextField()
    city = models.CharField(max_length=100)
    pan_number = models.CharField(max_length=10, unique=True)
    aadhar_number = models.CharField(max_length=12, unique=True)

    upload_pan = models.FileField(upload_to=exective_entry_documents_path, null=True, blank=True, max_length=500)
    upload_aadhar = models.FileField(upload_to=exective_entry_documents_path, null=True, blank=True,max_length=500)
    upload_resume = models.FileField(upload_to=exective_entry_documents_path, null=True, blank=True,max_length=500)

    user_consent = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'executive_enteries'

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.role}"




