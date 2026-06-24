from django.db import models

from django.core.files.storage import default_storage
from django.contrib.postgres.fields import ArrayField
from django.utils.timezone import now
from django.utils.text import get_valid_filename
import uuid
import os
from datetime import datetime


class ActivityLog(models.Model):
    activity_log_id=models.CharField(primary_key=True,max_length=40,editable=False,default=uuid.uuid4)
    timestamp = models.DateTimeField(auto_now_add=True)   # When the log entry was created
    created_at = models.DateTimeField(auto_now=True)      # Last time the record was modified
    level = models.CharField(max_length=20)               # DEBUG, INFO, WARNING, ERROR, CRITICAL
    message = models.TextField()                          # Log message content
    app_name = models.CharField(max_length=100, null=True, blank=True)  # Which app/module generated the log
    source = models.CharField(max_length=255, null=True, blank=True)    # File/function/source

    class Meta:
        db_table = "loggers_activitylog"

    def __str__(self):
        return f"{self.timestamp} [{self.level}] {self.message}"


class District(models.Model):
    district_id = models.CharField(primary_key=True, default=uuid.uuid4, editable=False,max_length=36)
    district_name = models.CharField(max_length=100)
    state = models.ForeignKey('State', on_delete=models.CASCADE, related_name="districts", db_column='state_id')

    class Meta:
        db_table = 'districts_master'
        unique_together = ('district_name', 'state')

    def __str__(self):
        return f"{self.district_name}"


class ContactUsModel(models.Model):
    STATUS_CHOICES = [
        ('pending', 'pending'),
        ('in_progress', 'in_progress'),
        ('completed', 'completed'),
    ]
    contact_id = models.CharField(primary_key=True, default=uuid.uuid4, max_length=36, editable=False)
    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=15, blank=True, null=True)
    message = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=30,default='pending',choices=STATUS_CHOICES)
    
    # extra fields
    created_at = models.DateTimeField(auto_now_add=True)   # automatically set when created
    updated_at = models.DateTimeField(auto_now=True)       # auto update when record is saved
    class Meta:
        db_table = 'Customer_Contact_Us'

    def __str__(self):
        return f"{self.name} - {self.email}"


def profile_photo_upload_path(instance, filename):
    folder = 'user_profiles'
    date_folder = datetime.now().strftime('%Y-%m-%d')
    safe_filename = get_valid_filename(filename)
    return os.path.join(folder, date_folder, safe_filename)

class AdminPersonalInfo(models.Model):
    admin_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)
    custom_user_id = models.ForeignKey('authentication.Customuser', on_delete=models.CASCADE, db_column='custom_user_id')
    full_name = models.CharField(max_length=150)
    mobile = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    dob = models.DateField(blank=True, null=True)
    employee_id = models.CharField(max_length=50, blank=True, null=True)
    current_address = models.TextField(blank=True, null=True)
    permanent_address = models.TextField(blank=True, null=True)
    profile_photo_url = models.FileField(upload_to=profile_photo_upload_path, max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'admin_personal_info'

    def __str__(self):
        return self.full_name
    



def financial_institution_logo_upload_path(instance, filename):
    folder = 'financial_institutions_logos'
    date_folder = datetime.now().strftime('%Y-%m-%d')
    # safe_filename = get_valid_filename(filename)
    return os.path.join(folder, date_folder, filename)


class AdminFinancialInstitutionModel(models.Model):
    class StatusChoices(models.TextChoices):
        ACTIVE = 'active', 'active'
        INACTIVE = 'inactive', 'inactive'

    financial_institution_id = models.CharField(
        max_length=36, primary_key=True, default=uuid.uuid4, editable=False
    )  # pk
    bank_name = models.CharField(max_length=255)
    short_name = models.CharField(max_length=100)
    dsa_code = models.CharField(max_length=50, unique=True)
    website = models.URLField(blank=True, null=True)
    locations = ArrayField(models.CharField(max_length=100), blank=True)
    pincodes = ArrayField(models.CharField(max_length=10), blank=True)

    # ✅ New field for logo
    logo = models.FileField(
        upload_to=financial_institution_logo_upload_path,
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=10, choices=StatusChoices.choices, default=StatusChoices.ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(
        "AdminPersonalInfo",
        on_delete=models.CASCADE,
        related_name='financial_institution_created_by',
        db_column='created_by',
        null=True,
        blank=True,
    )
    updated_by = models.ForeignKey(
        "AdminPersonalInfo",
        on_delete=models.CASCADE,
        related_name='financial_institution_updated_by',
        db_column='updated_by',
        null=True,
        blank=True,
    )

    class Meta:
        db_table = 'admin_financial_institution'

    def __str__(self):
        return f"{self.bank_name}"
    


    
class AdminProductMasterModel(models.Model):
    class ProductTypes(models.TextChoices):
          PERSONAL_LOAN = 'personal_loan', 'personal_loan'
          CREDIT_CARD = 'credit_card', 'credit_card'
          BUSINESS_LOAN = 'business_loan', 'business_loan'
          HOME_LOAN = 'home_loan', 'home_loan'
          Mortgage_LOAN = 'mortgage_loan', 'mortgage_loan'
          CAR_LOAN = 'car_loan', 'car_loan'
    
    product_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    product_name = models.CharField(max_length=100, unique=True)
    product_type = models.CharField(max_length=50, choices=ProductTypes.choices, null=True, blank=True)
    has_category = models.BooleanField(default=True, null=True, blank=True)  # Control category linking
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='product_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='product_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_product_master'

    def __str__(self):
        return self.product_name
    

class AdminBankProductsModel(models.Model):
  
    bank_product_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(AdminProductMasterModel, on_delete=models.CASCADE, related_name='products', db_column= "product_id")
    financial_institution = models.ForeignKey(AdminFinancialInstitutionModel, on_delete=models.CASCADE, related_name='products', db_column= "financial_institution_id")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='bank_product_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='bank_product_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_bank_products'
        unique_together = ('product', 'financial_institution')
        ordering = ['financial_institution__bank_name']

    def __str__(self):
        return self.product.product_name


class AdminCategoryMasterModel(models.Model):
    
    category_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    category_name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='category_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='category_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_category_master'

    def __str__(self):
        return self.category_name
    

class AdminBankProductCategoryModel(models.Model):
    
    bank_product_category_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE)
    category = models.ForeignKey(AdminCategoryMasterModel, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='bank_product_category_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='bank_product_category_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_bank_product_category'

    def __str__(self):
        return f"{self.category.category_name} ({self.bank_product.financial_institution.short_name} - {self.bank_product.product.product_name})"


class AdminPayoutSlabsModel(models.Model):
    
    slab_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='admin_payout_slabs',default='BasicProduct')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='payout_slab_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='payout_slab_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_payout_slabs'
        # ordering = ['min_amount']  # Orders slabs by minimum amount

    def __str__(self):
        return f"{self.bank_product.financial_institution.bank_name} - {self.bank_product.product.product_name}"









class AdminSalaryRangeMasterModel(models.Model):
    # Primary key for the model, generated using UUID
    salary_range_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
  
    
    # Minimum loan amount (required)
    min_salary_amount = models.PositiveIntegerField()

    # Maximum loan amount (optional)
    max_salary_amount = models.PositiveIntegerField(null=True, blank=True)

    # Timestamps for creation and updates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='salary_range_master_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='salary_range_master_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        # Database table name
        db_table = 'admin_salary_range_master'
        


    def __str__(self):

        return f"{self.min_salary_amount} - {self.max_salary_amount or 'No Limit'}"


class AdminPayoutSlabsJunctionModel(models.Model):
    
    payout_slab_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    slab = models.ForeignKey( AdminPayoutSlabsModel, on_delete=models.CASCADE, related_name='admin_payout_slabs_junction', db_column='slab_id')
    min_amount = models.DecimalField(max_digits=12, decimal_places=2)
    max_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    payout_percentage = models.DecimalField(max_digits=5, decimal_places=2, help_text="e.g. 1.50 for 1.50%")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='payout_slab_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='payout_slab_junction_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_payout_slabs_junction'
        





class AdminCompanyModel(models.Model):
    class CompanyTypeChoices(models.TextChoices):
        PRIVATE_LTD = 'Private Ltd', 'Private Ltd'
        PUBLIC_LTD = 'Public Ltd', 'Public Ltd'
        PARTNERSHIP = 'Partnership', 'Partnership'
        PROPRIETORSHIP = 'Proprietorship', 'Proprietorship'
        LLP = 'LLP', 'LLP'
    
    company_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    company_name = models.CharField(max_length=255)
    cin = models.CharField(max_length=50)
    company_type = models.CharField(max_length=20, choices=CompanyTypeChoices.choices)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey('AdminPersonalInfo', on_delete=models.CASCADE, related_name='company_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey('AdminPersonalInfo', on_delete=models.CASCADE, related_name='company_updated_by', db_column='updated_by', null=True, blank=True)

    search_count = models.PositiveIntegerField(default=0)
    class Meta:
        db_table = 'admin_company'
        indexes = [
            models.Index(fields=['company_name'], name='company_name_idx'),
        ]

    def __str__(self):
        return f"{self.company_name} ({self.company_type})"    

class AdminCompanyProductJunctionModel(models.Model):
    company_junction_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    company_id = models.ForeignKey('AdminCompanyModel', on_delete=models.CASCADE, related_name='junction_companies')
    bank_product_id = models.ForeignKey('AdminBankProductsModel', on_delete=models.CASCADE, related_name='junction_products')
    bank_product_category_id = models.ForeignKey('AdminBankProductCategoryModel', on_delete=models.CASCADE, related_name='junction_categories')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='company_product_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='company_product_junction_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_company_product_junction'
        unique_together = ('company_id', 'bank_product_id', 'bank_product_category_id')

    def __str__(self):
        return f"Company {self.company_id} - Product {self.bank_product_id} - Category {self.bank_product_category_id}" 
    




class AdminAgeRequirementModel(models.Model):
    
    age_requirement_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='admin_age_requirement', db_column='bank_product_id',default='BasicProduct')
    min_age = models.PositiveIntegerField()
    max_age = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='age_requirement_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='age_requirement_updated_by', db_column='updated_by', null=True, blank=True)
    # -- Add constraint to ensure max_age is greater than min_age
    
    class Meta:
        db_table = 'admin_age_requirement'

    def __str__(self):
        return f"{self.bank_product.financial_institution.bank_name} - {self.bank_product.product.product_name} (Age {self.min_age}-{self.max_age})"





class AdminSalaryRangeModel(models.Model):
    salary_range_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='admin_salary_range', db_column='bank_product_id',default='BasicProduct')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='salary_range_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='salary_range_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_salary_range'

    def __str__(self):
        return f"{self.bank_product.financial_institution.bank_name} - {self.bank_product.product.product_name}"


class AdminSalaryRangeJunctionModel(models.Model):
    salary_range_junction_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    salary_range = models.ForeignKey(AdminSalaryRangeModel, on_delete=models.CASCADE, related_name='salary_range_junctions', db_column='salary_range_id')
    bank_product_category = models.ForeignKey(AdminBankProductCategoryModel, on_delete=models.CASCADE, related_name='admin_salary_range', null=True, blank=True, db_column='bank_product_category_id')
    min_salary = models.PositiveIntegerField()
    max_salary = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='salary_range_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='salary_range_junction_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_salary_range_junction'
        ordering = ['min_salary']

    def __str__(self):
        max_display = f" - {self.max_salary}" if self.max_salary else "+"
        category_display = f" ({self.bank_product_category})" if self.bank_product_category else ""
        return f"₹{self.min_salary}{max_display}{category_display}"



class AdminExperienceModel(models.Model):
    experience_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='admin_experience', db_column='bank_product_id',default='BasicProduct')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='experience_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='experience_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_experience'

    def __str__(self):
        return f"{self.bank_product.financial_institution.bank_name} - {self.bank_product.product.product_name}"


class AdminExperienceJunctionModel(models.Model):
    experience_junction_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    experience = models.ForeignKey(AdminExperienceModel, on_delete=models.CASCADE, related_name='experience_junctions', db_column='experience_id')
    bank_product_category = models.ForeignKey(AdminBankProductCategoryModel, on_delete=models.CASCADE, related_name='admin_experience', null=True, blank=True, db_column='bank_product_category_id')
    min_experience_months = models.PositiveIntegerField()
    max_experience_months = models.PositiveIntegerField(null=True, blank=True)  # Added max_experience_months field
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='experience_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='experience_junction_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_experience_junction'
        ordering = ['min_experience_months']  # Order by min_experience_months

    def __str__(self):
        max_display = f" - {self.max_experience_months}" if self.max_experience_months else "+"
        category_display = f" ({self.bank_product_category})" if self.bank_product_category else ""
        return f"{self.min_experience_months} months{max_display}{category_display}"
    

class AdminCIBILScoreRequirementModel(models.Model):
    cibil_score_requirement_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='admin_cibil_score_requirement', db_column='bank_product_id',default='BasicProduct')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='cibil_score_requirement_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='cibil_score_requirement_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_cibil_score_requirement'

    def __str__(self):
        return f"{self.bank_product.financial_institution.bank_name} - {self.bank_product.product.product_name}"


class AdminCIBILScoreRequirementJunctionModel(models.Model):
    cibil_score_requirement_junction_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    cibil_score_requirement = models.ForeignKey(AdminCIBILScoreRequirementModel, on_delete=models.CASCADE, related_name='cibil_score_requirement_junctions', db_column='cibil_score_requirement_id')
    bank_product_category = models.ForeignKey(AdminBankProductCategoryModel, on_delete=models.CASCADE, related_name='admin_cibil_score_requirement', null=True, blank=True, db_column='bank_product_category_id')
    age_requirement = models.CharField(max_length=255, null=True, blank=True)
    min_cibil_score = models.IntegerField(null=True, blank=True)
    max_cibil_score = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='cibil_score_requirement_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='cibil_score_requirement_junction_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_cibil_score_requirement_junction'
        ordering = ['min_cibil_score']

    def __str__(self):
        cibil_range = f"{self.min_cibil_score}"
        if self.max_cibil_score is not None:
            cibil_range += f" - {self.max_cibil_score}"
        else:
            cibil_range += "+"

        age_info = f", Age: {self.age_requirement}" if self.age_requirement else ""
        category_info = f" ({self.bank_product_category})" if self.bank_product_category else ""

        return f"CIBIL: {cibil_range}{age_info}{category_info}"
    
    



class TenureModel(models.Model):
    tenure_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='admin_tenure', db_column='bank_product_id',default='BasicProduct')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='tenure_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='tenure_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_tenure'

    def __str__(self):
        return f"{self.bank_product.financial_institution.bank_name} - {self.bank_product.product.product_name}"


class TenureJunctionModel(models.Model):
    tenure_junction_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    tenure = models.ForeignKey(TenureModel, on_delete=models.CASCADE, related_name='admin_tenure_junction', db_column='tenure_id')
    bank_product_category = models.ForeignKey(AdminBankProductCategoryModel, on_delete=models.CASCADE, related_name='admin_tenure_junction', null=True, blank=True, db_column='bank_product_category_id')
    min_salaries = models.IntegerField(null=True, blank=True)
    min_tenures = models.IntegerField(null=True, blank=True)
    max_tenures = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='tenure_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='tenure_junction_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_tenure_junction'
        ordering = ['min_tenures']

    def __str__(self):
        return f"Tenure: {self.tenure} - {self.min_tenures} months"




class AdminMultiplierModel(models.Model):
    multiplier_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='admin_multiplier', db_column='bank_product_id',default='BasicProduct')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='multiplier_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='multiplier_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_multiplier'

    def __str__(self):
        return f"{self.bank_product.financial_institution.bank_name} - {self.bank_product.product.product_name}"

class AdminMultiplierJunctionModel(models.Model):
    multiplier_junction_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    salary_range_min = models.IntegerField(null=True, blank=True)
    salary_range_max = models.IntegerField(null=True, blank=True)
    multiplier_values = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    bank_product_category = models.ForeignKey(AdminBankProductCategoryModel,on_delete=models.CASCADE,null=True,blank=True,db_column='bank_product_category_id',related_name='admin_multiplier_junction')
    multiplier = models.ForeignKey(AdminMultiplierModel,on_delete=models.CASCADE,db_column='multiplier_id',related_name='admin_multiplier_junction')
    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='multiplier_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='multiplier_junction_updated_by', db_column='updated_by', null=True, blank=True)
    # salary_range_junction = models.ForeignKey(AdminSalaryRangeJunctionModel,on_delete=models.DO_NOTHING,null=True,blank=True,db_column='salary_range_junction_id',related_name='admin_multiplier_junction')
    salary_range = models.CharField(max_length=50, null=True, blank=True)
    class Meta:
        db_table = 'admin_multiplier_junction'
        ordering = ['salary_range_min']

    def __str__(self):
        return f"Salary: {self.salary_range_min}"





class AdminFOIRModel(models.Model):
    foir_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='admin_foir', db_column='bank_product_id',default='BasicProduct')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='foir_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='foir_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_foir'

    def __str__(self):
        return f"{self.bank_product.financial_institution.bank_name} - FOIR Settings"


class AdminFOIRJunctionModel(models.Model):
    foir_junction_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    foir = models.ForeignKey(AdminFOIRModel, on_delete=models.CASCADE, related_name='foir_junctions', db_column='foir_id')
    bank_product_category = models.ForeignKey(AdminBankProductCategoryModel, on_delete=models.CASCADE, related_name='admin_foir', null=True, blank=True, db_column='bank_product_category_id')
    salary_range_min = models.IntegerField()
    salary_range_max = models.IntegerField(null=True, blank=True)
    foir_percentages = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='foir_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='foir_junction_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_foir_junction'
        ordering = ['salary_range_min']

    def __str__(self):

        return f"Salary: {self.salary_range_min}"
     

class AdminLoanAmountRangeMasterModel(models.Model):
    # Primary key for the model, generated using UUID
    loan_amount_range_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
  
    
    # Minimum loan amount (required)
    min_loan_amount = models.PositiveIntegerField()

    # Maximum loan amount (optional)
    max_loan_amount = models.PositiveIntegerField(null=True, blank=True)

    # Timestamps for creation and updates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='loan_amount_range_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='loan_amount_range_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        # Database table name
        db_table = 'admin_loan_amount_range_master'
        
        # Ordering by minimum loan amount (ascending)
        ordering = ['min_loan_amount']

    def __str__(self):
        # String representation of the model showing the loan range
        return f"{self.min_loan_amount} - {self.max_loan_amount or 'No Limit'}"
    
    
class AdminRateOfInterestModel(models.Model):
    rate_of_interest_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='admin_rate_of_interest', db_column='bank_product_id',default='BasicProduct')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='rate_of_interest_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='rate_of_interest_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_rate_of_interest'

    def __str__(self):
        return f"{self.bank_product.financial_institution.bank_name} - Interest Rate Settings"


class AdminRateOfInterestJunctionModel(models.Model):
    rate_of_interest_junction_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    rate_of_interest_id = models.ForeignKey(AdminRateOfInterestModel, on_delete=models.CASCADE, related_name='rate_of_interest_junctions', db_column='rate_of_interest_id')
    bank_product_category = models.ForeignKey(AdminBankProductCategoryModel, on_delete=models.CASCADE, related_name='admin_rate_of_interest', null=True, blank=True, db_column='bank_product_category_id')
    salary_range = models.CharField(max_length=255, null=True, blank=True)
    loan_amount_range = models.CharField(max_length=255, null=True, blank=True)
    cibil_score = models.CharField(max_length=255, null=True, blank=True)
    rate_of_interest = models.DecimalField(max_digits=5, decimal_places=2)
    processing_fee = models.DecimalField(max_digits=8, decimal_places=2)
    processing_fee_type = models.CharField(
        max_length=20,
        choices=[('amount', 'amount'), ('percentage', 'percentage')],
        default='Amount'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='rate_of_interest_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='rate_of_interest_junction_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_rate_of_interest_junction'
        ordering = ['rate_of_interest']

    def __str__(self):
        return f"salary range{self.salary_range} loan Amount{self.loan_amount_range} cibil score{self.cibil_score} rate of interst{self.rate_of_interest} processing fee{self.processing_fee}"



class AdminAmountBasedROIModel(models.Model):
    amount_based_roi_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='amount_based_rois', db_column='bank_product_id')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='amount_based_roi_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='amount_based_roi_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_amount_based_roi'

    def __str__(self):
        return f"{self.bank_product}"
    
class AdminAmountBasedROIJunctionModel(models.Model):
    amount_based_roi_junction_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    amount_based_roi_id = models.ForeignKey(AdminAmountBasedROIModel, on_delete=models.CASCADE, related_name='admin_amount_based_roi_junction', null=True, blank=True, db_column='amount_based_roi_id')
    bank_product_category = models.ForeignKey(AdminBankProductCategoryModel, on_delete=models.CASCADE, related_name='admin_amount_based_roi_junction', null=True, blank=True, db_column='bank_product_category_id')
    loan_amount_range = models.CharField(max_length=255, null=True, blank=True)  
    cibil_range = models.CharField(max_length=255, null=True, blank=True)        
    rate_of_interest = models.DecimalField(max_digits=5, decimal_places=2)      
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='amount_based_roi_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='amount_based_roi_junction_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_amount_based_roi_junction'

    def __str__(self):
        return f"{self.loan_amount_range} | {self.cibil_range} | {self.rate_of_interest}%"
    
class AdminBalanceTransferROIModel(models.Model):
    balance_transfer_roi_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product = models.ForeignKey(AdminBankProductsModel, on_delete=models.CASCADE, related_name='admin_balance_transfer_roi', db_column='bank_product_id')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='balance_transfer_roi_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='balance_transfer_roi_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_balance_transfer_roi'  

class AdminBalanceTransferROIJunctionModel(models.Model):
    balance_transfer_roi_junction_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    bank_product_category = models.ForeignKey(AdminBankProductCategoryModel, on_delete=models.CASCADE, related_name='admin_balance_transfer_roi_junction', null=True, blank=True, db_column='bank_product_category_id')   
    balance_transfer_roi = models.ForeignKey(AdminBalanceTransferROIModel, on_delete=models.CASCADE, related_name='admin_balance_transfer_roi_junction', null=True, blank=True, db_column='balance_transfer_roi_id')
    rate_of_interest = models.DecimalField(max_digits=5, decimal_places=2)
    processing_fee_type = models.CharField(
        max_length=20,
        choices=[('amount', 'amount'), ('percentage', 'percentage')],
        default='Amount'
    )
    minimum_emis_completed = models.PositiveIntegerField(null=True,blank=True)
    processing_fee_value = models.DecimalField(max_digits=8, decimal_places=2) 
    loan_amount_range = models.CharField(max_length=255, null=True, blank=True)  
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='balance_transfer_roi_junction_created_by', db_column='created_by', null=True, blank=True)
    updated_by = models.ForeignKey(AdminPersonalInfo, on_delete=models.CASCADE, related_name='balance_transfer_roi_junction_updated_by', db_column='updated_by', null=True, blank=True)

    class Meta:
        db_table = 'admin_balance_transfer_roi_junction'  


def card_image_upload_path(instance, filename):
    folder = "credit_card_images"
    date_folder = datetime.now().strftime("%Y-%m-%d")
    # safe_filename = get_valid_filename(filename)
    return os.path.join(folder, date_folder, filename)


class Cards(models.Model):
    CARD_TYPES = [
        ("entertainment", "entertainment"),
        ("travel", "travel"),
        ("cashback", "cashback"),
        ("rewards", "rewards"),
        ("money_back", "money_back"),
        ("student_credit_cards", "student_credit_cards"),
    ]

    EMPLOYMENT_TYPE_CHOICES = [
        ("salaried", "salaried"),
        ("self_employed", "self_employed"),
        ("self_professional", "self_professional"),
        ("all", "all"),
    ]

    card_id = models.CharField(
        max_length=36, primary_key=True, default=uuid.uuid4, editable=False
    )

    bank_product = models.ForeignKey(
        "AdminBankProductsModel",
        on_delete=models.DO_NOTHING,
        related_name="cards",
        db_column="bank_product_id",
    )

    card_name = models.CharField(max_length=100)
    card_type = models.CharField(max_length=50, choices=CARD_TYPES)
    joining_fee = models.PositiveIntegerField()
    annual_fee = models.PositiveIntegerField()
    min_age = models.PositiveIntegerField()

    employment_type = ArrayField(
        models.CharField(max_length=50, choices=EMPLOYMENT_TYPE_CHOICES),
        blank=True,
        default=list,
        help_text="Array of employment types",
    )

    min_salary = models.PositiveIntegerField()
    min_annual_income = models.PositiveIntegerField()
    credit_score = models.CharField(max_length=20)

    features_benefits = models.TextField(
        help_text="HTML or bullet points for features"
    )
    fees_charges = models.TextField(help_text="HTML or bullet points for charges")

    # ✅ New field for card image
    card_image = models.FileField(
        upload_to=card_image_upload_path, blank=True, null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(
        "AdminPersonalInfo",
        on_delete=models.CASCADE,
        related_name="card_created_by",
        db_column="created_by",
        null=True,
        blank=True,
    )
    updated_by = models.ForeignKey(
        "AdminPersonalInfo",
        on_delete=models.CASCADE,
        related_name="card_updated_by",
        db_column="updated_by",
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "cards"
        ordering = ["card_name"]

    def __str__(self):
        return f"{self.card_name} - {self.bank_product_id}"


class AdminWorkInfo(models.Model):
    working_id = models.CharField(primary_key=True, max_length=36, default=uuid.uuid4, editable=False)

    admin_id = models.ForeignKey(
        'admins.AdminPersonalInfo',
        on_delete=models.CASCADE,
        db_column='admin_id'
    )

    date_of_joining = models.DateField(blank=True, null=True)

    status = models.CharField(
        max_length=10,
        choices=[('active', 'active'), ('inactive', 'inactive')]
    )


    product = models.ForeignKey(
        AdminProductMasterModel,
        on_delete=models.CASCADE,
        null=True,
        db_column='product_id'
    )

    financial_institution = models.ForeignKey(
        'admins.AdminFinancialInstitutionModel',
        on_delete=models.CASCADE,
        null=True,
        db_column='financial_institution_id'
    )

    location = models.ForeignKey(
        District,
        on_delete=models.CASCADE,
        null=True,
        db_column='location_id',
        related_name='admin_work_info_location'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'admin_work_info'

    def __str__(self):
        return str(self.working_id)
    

class AdminSalaryIncomeNormsModel(models.Model):
    class GstRequiredChoices(models.TextChoices):
        YES = 'yes', 'yes'
        NO = 'no', 'no'

    class EmployementChoices(models.TextChoices):
        SALARIED = 'salaried','salaried'
        SELF_EMPLOYEE = 'self_employee','self_employee'
        

    salary_income_norms_id = models.CharField(
        max_length=36, 
        primary_key=True, 
        default=uuid.uuid4, 
        editable=False
    )
    employment_type = models.CharField(
        max_length=15,
        null=True,
        blank=True,
        choices=EmployementChoices.choices, 
    )
    min_salary_norm = models.PositiveIntegerField(null=True, blank=True)
    min_net_profit = models.PositiveIntegerField(null=True, blank=True)
    is_gst_required = models.CharField(
        max_length=3, 
        choices=GstRequiredChoices.choices, 
        null=True, 
        blank=True
    )
    min_turn_over = models.PositiveIntegerField(null=True, blank=True)
    min_vintage_years = models.PositiveIntegerField(null=True, blank=True)
    bank_product = models.ForeignKey(
        'AdminBankProductsModel', 
        on_delete=models.CASCADE, 
        related_name='salary_income_norms'
    )
    bank_product_category = models.ForeignKey(
        'AdminBankProductCategoryModel', 
        on_delete=models.CASCADE, 
        related_name='salary_income_norms',
        null=True, 
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        'AdminPersonalInfo', 
        on_delete=models.CASCADE, 
        related_name='salary_income_norms_created_by', 
        db_column='created_by', 
        null=True, 
        blank=True
    )
    updated_by = models.ForeignKey(
        'AdminPersonalInfo', 
        on_delete=models.CASCADE, 
        related_name='salary_income_norms_updated_by', 
        db_column='updated_by', 
        null=True, 
        blank=True
    )

    class Meta:
        db_table = 'admin_salary_income_norms'

    def __str__(self):
        return f"{self.bank_product.product.product_name} - {self.bank_product_category.category.category_name}"
    

class CibilWithdrawalRequest(models.Model):
    withdrawal_request_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        db_column='withdrawal_request_id',
        help_text="Unique identifier for the withdrawal request."
    )
    customer = models.ForeignKey(
        'customer.Customer',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='customer_id',
        related_name='cibil_withdrawal_requests',
        help_text="Reference to the customer requesting withdrawal."
    )
    reason = models.TextField(
        blank=False,
        help_text="Reason provided by the customer for withdrawal."
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'pending'),
            ('accepted', 'accepted'),
            ('rejected', 'rejected')
        ],
        default='pending',
        help_text="Status of the withdrawal request."
    )
    requested_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when the request was made."
    )
    processed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when the request was processed."
    )
    rejection_reason = models.TextField(
        null=True,
        blank=True,
        help_text="Reason for rejection if applicable."
    )

    mark_for_delete = models.BooleanField(
        default=False,
        help_text="Flag to mark the request for deletion by a scheduled job."
    )

    class Meta:
        db_table = 'cibil_withdrawal_requests'

    def __str__(self):
        return f"Withdrawal Request {self.withdrawal_request_id} for Customer {self.customer}"

class CibilWithdrawalLog(models.Model):
    ACTION_CHOICES = [
        # Core customer actions
        ('requested', 'requested'),
        ('request_email_sent', 'request_email_sent'),

        # Admin interactions
        ('admin_viewed', 'admin_viewed'),
        ('accepted', 'accepted'),
        ('rejected', 'rejected'),

        # Lifecycle extensions
        ('accepted_email_sent', 'accepted_email_sent'),
        ('rejected_email_sent', 'rejected_email_sent'),

        # Data cleanup
        ('data_deleted', 'data_deleted'),

        

        # System errors or exceptional cases
        ('error', 'error'),
    ]
    withdrawal_log_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        db_column='withdrawal_log_id',
        help_text="Unique identifier for the withdrawal log entry."
    )
    withdrawal_request = models.ForeignKey(
        CibilWithdrawalRequest,
        on_delete=models.CASCADE,
        related_name='logs',
        db_column='withdrawal_request_id',
        help_text="Reference to the withdrawal request."
    )
    action = models.CharField(
        max_length=50,
        choices=ACTION_CHOICES,
        help_text="Action performed in the process."
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when the log entry was created."
    )
    details = models.TextField(
        null=True,
        blank=True,
        help_text="Additional details about the action."
    )
    performed_by = models.ForeignKey(
        AdminPersonalInfo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='admin_id',
        related_name='withdrawal_actions',
        help_text="Admin who performed the action."
    )
    performed_by_role = models.ForeignKey(
        'authentication.Role',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='role_id',
        related_name='withdrawal_actions',
        help_text="Role of the admin who performed the action."
    )

    class Meta:
        db_table = 'cibil_withdrawal_logs'
        ordering = ['created_at']

    def __str__(self):
        return f"Log {self.withdrawal_log_id} for Request {self.withdrawal_request} - {self.action}"
    



class State(models.Model):
    state_id = models.CharField(primary_key=True, default=uuid.uuid4, editable=False,max_length=36)
    code = models.CharField(max_length=2, unique=True)  # e.g., "01" for Jammu & Kashmir, "28" for Andhra Pradesh
    state_name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = 'states_master'

    def __str__(self):
        return f"{self.code} - {self.state_name}"



class Circle(models.Model):
    circle_id = models.CharField(primary_key=True, default=uuid.uuid4, editable=False,max_length=36)
    circle_name = models.CharField(max_length=100, unique=True)
    # state = models.ForeignKey('State', on_delete=models.CASCADE, related_name="circles", db_column='state_id')

    class Meta:
        db_table = 'circles_master'

    def __str__(self):
        return self.name

class StateCircleJunctionModel(models.Model):
    state_circle_id = models.CharField(primary_key=True, default=uuid.uuid4, editable=False, max_length=36)
    state = models.ForeignKey('State', on_delete=models.CASCADE, db_column='state_id')
    circle = models.ForeignKey('Circle', on_delete=models.CASCADE, db_column='circle_id')

    class Meta:
        db_table = 'state_circle_junction'
        unique_together = ('state', 'circle')

    def __str__(self):
        return f"{self.state.state_name} - {self.circle.name}"


class Region(models.Model):
    region_id = models.CharField(primary_key=True, default=uuid.uuid4, editable=False,max_length=36)
    region_name = models.CharField(max_length=100)
    circle = models.ForeignKey('Circle', on_delete=models.CASCADE, related_name="regions", db_column='circle_id')

    class Meta:
        db_table = 'regions_master'
        unique_together = ('region_name', 'circle')

    def __str__(self):
        return f"{self.name}, {self.circle.name}"



class Division(models.Model):
    division_id = models.CharField(primary_key=True, default=uuid.uuid4, editable=False,max_length=36)
    division_name = models.CharField(max_length=100)
    region = models.ForeignKey('Region', on_delete=models.CASCADE, related_name="divisions", db_column='region_id')

    class Meta:
        db_table = 'divisions_master'
        unique_together = ('division_name', 'region')

    def __str__(self):
        return f"{self.name}, {self.region.name}"

class PostOffice(models.Model):
    post_office_id = models.CharField(primary_key=True, default=uuid.uuid4, editable=False,max_length=36)
    post_office_name = models.CharField(max_length=100)
    pincode = models.CharField(max_length=6, db_index=True)
    office_type = models.CharField(max_length=10)
    delivery_status = models.CharField(max_length=20)
    district = models.ForeignKey('District', on_delete=models.CASCADE, related_name="post_offices", db_column='district_id')
    division = models.ForeignKey('Division', on_delete=models.CASCADE, related_name="post_offices", db_column='division_id')
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    class Meta:
        db_table = 'post_offices_master'
        unique_together = ('post_office_name', 'pincode', 'district', 'division')

    def __str__(self):
        return f"{self.name}, {self.pincode}, {self.district.name}"

    




    