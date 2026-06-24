# from ast import mod
# from django.db import models
# import uuid
# from django.utils import timezone
# from datetime import date, datetime
# import os
# from apps.admins.models.admin_models import (
#     Cards
# )

# from apps.authentication.models.user_model import Role
    
    
# class LocationModel(models.Model):
#     location_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
#     location_name = models.CharField(max_length=100, unique=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     class Meta:
#         db_table = 'user_locations'

#     def __str__(self):
#         return self.location_name
    





# def document_upload_path(instance, filename):
#     """Generate path: YYYY-MM-DD/filename.ext (relative to MEDIA_ROOT)"""
#     today = timezone.now().strftime("%Y-%m-%d")  # Format: 2025-05-09
    
#     return os.path.join(today, filename)


















# class ApplicationCibilAssets(models.Model):
#     application_id = models.ForeignKey(
#         CustomerApplicationsModel,
#         on_delete=models.CASCADE,
#         related_name="cibil_assets",
#         to_field="application_id",
#         db_column="application_id",
#     )
#     client_key = models.CharField(
#         max_length=36, primary_key=True, default=uuid.uuid4, editable=False
#     )
#     customer_id = models.ForeignKey(
#         "customer.Customer",
#         on_delete=models.CASCADE,
#         related_name="cibil_assets",
#         db_column="customer_id",
#         null=True,
#         blank=True,
#     )
#     data = models.JSONField()  # Stores full CIBIL asset data
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     class Meta:
#         db_table = (
#             "application_cibil_assets"  # ⬅️ Best to keep lowercase with underscores
#         )

#     def __str__(self):
#         return f"CIBIL Assets for Application {self.application_id}"




# class CustomerAppliedLoansMasterModel(models.Model):
#     loans_id = models.CharField(
#         primary_key=True, max_length=36, default=uuid.uuid4, editable=False
#     )

#     customer_id = models.ForeignKey(
#         "customer.Customer",
#         on_delete=models.CASCADE,
#         db_column="customer_id",
#         related_name="applied_loans",
#     )

#     application = models.ForeignKey(
#         "CustomerApplicationsModel",
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         db_column="application_id",
#         related_name="loan_masters",
#     )

#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     class Meta:
#         db_table = "customer_applied_loans_master"

#     def __str__(self):
#         return f"{self.loans_id} - {self.customer_id.customer_name}"


      
# class CustomerAppliedLoansDetailModel(models.Model):
#     loan_id = models.CharField(
#         primary_key=True, max_length=36, default=uuid.uuid4, editable=False
#     )

#     loans_id = models.ForeignKey(
#         "CustomerAppliedLoansMasterModel",
#         on_delete=models.CASCADE,
#         db_column="loans_id",
#         related_name="loan_details",
#     )

#     bank_product = models.ForeignKey(
#         "admins.AdminBankProductsModel",
#         on_delete=models.DO_NOTHING,
#         db_column="bank_product_id",
#         related_name="loan_details",
#     )

#     bank_name = models.CharField(max_length=100)
#     applied_amount = models.DecimalField(max_digits=12, decimal_places=2)
#     roi = models.CharField(max_length=10)
#     tenure = models.CharField(max_length=20)
#     emi = models.CharField(max_length=20)
#     processing_fee = models.CharField(max_length=20)

#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     class Meta:
#         db_table = "customer_applied_loans_detail"

#     def __str__(self):
#         return f"Loan {self.loan_id} for {self.loans_id.customer_id.customer_name}"



    



    





    


