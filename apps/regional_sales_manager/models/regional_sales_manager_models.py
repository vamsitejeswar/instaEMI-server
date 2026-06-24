from apps.admins.models.admin_models import (
    AdminProductMasterModel,
    District,
    AdminPersonalInfo
)
import uuid,os
from apps.authentication.models.user_model import Customuser
from django.db import models
from django.utils.timezone import now

from apps.zonal_sales_manager.models.zonal_sales_manager_models import ZonalSalesManagerPersonalInfo


def profile_photo_upload_path(instance, filename):
    folder = 'user_profiles'
    date_folder = now().strftime('%Y-%m-%d')
    

    return os.path.join(folder, date_folder, filename)
class RegionalSalesManagerPersonalInfo(models.Model):
    regional_sales_manager_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)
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
        ZonalSalesManagerPersonalInfo,
        on_delete=models.SET_NULL,
        blank=True,
        null=True
    )


    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='regional_sales_manager_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='regional_sales_manager_updated_by', db_column='updated_by', null=True, blank=True)
    reporting_manager = models.ForeignKey(
        ZonalSalesManagerPersonalInfo,
        on_delete=models.SET_NULL,
        blank=True,
        null=True
    )

    class Meta:
        db_table = 'regional_sales_manager_personal_info'

    def __str__(self):
        return self.full_name
    

class RegionalSalesManagerWorkInfo(models.Model):
    working_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)

    regional_sales_manager = models.ForeignKey(
        'regional_sales_manager.RegionalSalesManagerPersonalInfo',
        on_delete=models.CASCADE,
        db_column='regional_sales_manager_id'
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
        db_column='location_id'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'regional_sales_manager_work_info'

    def __str__(self):
        return str(self.working_id)
