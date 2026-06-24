from django.db import models
from apps.authentication.models.user_model import *

from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.utils.text import get_valid_filename
import os,re
from django.core.exceptions import ValidationError
from django.utils.timezone import now
from apps.admins.models.admin_models import (
    District,Cards
)
from datetime import date


class CustomerApplicationsModel(models.Model):
    GENDER_CHOICES = [
        ("male", "male"),
        ("female", "female"),
        ("other", "other"),
    ]

    RESIDENCY_CHOICES = [
        ("owned_by_self/spouse", "owned_by_self/spouse"),
        ("owned_by_parents/siblings", "owned_by_parents/siblings"),
        ("rented_with_family/stay_alone", "rented_with_family/stay_alone"),
        ("paying_guest/hotel", "paying_guest/hotel"),
        ("company_provided", "company_provided"),
        ("other", "other"),
    ]

    EMPLOYMENT_TYPE_CHOICES = [
        ("salaried", "salaried"),
        ("self_employed_business", "self_employed_business"),
        ("self_employed_professional", "self_employed_professional"),
    ]

    PROPERTY_TYPE_CHOICES = [
        ("apartment", "apartment"),
        ("independent_house", "independent_house"),
        ("plot", "plot"),
        ("commercial_building", "commercial_building"),
        ("others", "others"),
    ]

    BUSINESS_TYPE_CHOICES = [
        ("proprietorship", "proprietorship"),
        ("partnership", "partnership"),
        ("private_limited", "private_limited"),
        ("public_limited", "public_limited"),
        # ("llp", "llp"),
        ("society", "society"),
        ("educational_institute", "educational_institute"),
        ("other", "other"),
    ]

    BUSINESS_LOAN_TYPE_CHOICES = [
        ("working_capital_loan", "working_capital_loan"),
        ("term_loan", "term_loan"),
        ("meme_loan", "meme_loan"),
        ("machinery_loan", "machinery_loan"),
        ("infrastructure_development_loan", "infrastructure_development_loan"),
        ("start_up_loan", "start_up_loan"),
    ]

    application_id = models.CharField(
        max_length=36, primary_key=True, default=uuid.uuid4, editable=False
    )

    product_id = models.ForeignKey(
        "admins.AdminProductMasterModel",
        on_delete=models.DO_NOTHING,
        related_name="user_applications",
        db_column="product_id",
    )

    # Common mandatory fields
    
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15)
    email = models.EmailField()
    residence_city = models.CharField(max_length=50)
    dob = models.DateField()
    pan = models.CharField(max_length=15)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)

    # Other fields (nullable)
    age = models.CharField(max_length=50, null=True, blank=True)
    loan_amount = models.IntegerField(null=True, blank=True)
    monthly_net_income = models.CharField(max_length=15, null=True, blank=True)
    current_company = models.CharField(max_length=50, null=True, blank=True)
    other_current_company = models.CharField(max_length=50, null=True, blank=True)
    experience = models.IntegerField(null=True, blank=True,default=0)
    existing_emi = models.CharField(max_length=10, null=True, blank=True)
    monthly_emi_amount = models.IntegerField(null=True, blank=True)
    street_address = models.CharField(max_length=200, null=True, blank=True)
    postal_code = models.CharField(max_length=6, null=True, blank=True)
    region = models.CharField(max_length=2, null=True, blank=True)
    legal_copy_status = models.BooleanField(default=True)
    user_consent = models.BooleanField(default=True)
    loan_purpose = models.CharField(max_length=255, null=True, blank=True)
    residency_type = models.CharField(
        max_length=50, choices=RESIDENCY_CHOICES, null=True, blank=True
    )
    is_active = models.BooleanField(default=True)
    business_company_name = models.CharField(max_length=250, null=True, blank=True)
    business_company_pan_number = models.CharField(max_length=15, null=True, blank=True)
    business_type = models.CharField(
        max_length=100, choices=BUSINESS_TYPE_CHOICES, null=True, blank=True
    )
    customer_id = models.ForeignKey(
        "customer.Customer",
        on_delete=models.CASCADE,
        db_column="customer_id",
        related_name="customer_applications",
        null=True,
        blank=True
    )
    applied_banks_count = models.IntegerField(default=0)
    employment_type = models.CharField(
        max_length=50, choices=EMPLOYMENT_TYPE_CHOICES, null=True, blank=True
    )
    property_type = models.CharField(
        max_length=50, choices=PROPERTY_TYPE_CHOICES, null=True, blank=True
    )
    property_location = models.ForeignKey(
        District,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applications_property_location",
    )
    property_value = models.IntegerField(null=True, blank=True)
    company_latest_year_turn_over = models.IntegerField(null=True, blank=True)
    company_latest_year_profit = models.IntegerField(null=True, blank=True)
    date_of_incorporation = models.DateField(null=True, blank=True)
    annual_net_income = models.IntegerField(null=True, blank=True)

    # New fields for business loans
    secured = models.BooleanField(null=True, blank=True, default=False)
    unsecured = models.BooleanField(null=True, blank=True, default=False)
    business_loan_type = models.CharField(
        max_length=50,
        choices=BUSINESS_LOAN_TYPE_CHOICES,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.CharField(max_length=36,null=True,blank=True)
    role_id = models.ForeignKey(Role,on_delete=models.DO_NOTHING,null=True,blank=True)
    class Meta:
        db_table = "customer_applications"

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.application_id})"

    def save(self, *args, **kwargs):
        if self.dob:
            today = date.today()
            age = (
                today.year
                - self.dob.year
                - ((today.month, today.day) < (self.dob.month, self.dob.day))
            )
            self.age = str(age)
        super().save(*args, **kwargs)





def customer_profile_photo_upload_path(instance, filename):
    
    folder = "customer_profiles"
    date_folder = now().strftime("%Y-%m-%d")
    safe_name = get_valid_filename(filename)
    return os.path.join(folder, date_folder, safe_name)


class Customer(models.Model):
    GENDER_CHOICES = [
        ('male', 'male'),
        ('female', 'female'),
        ('others', 'others'),
    ]

    MARITAL_STATUS_CHOICES = [
        ("single", "single"),
        ("married", "married"),
    ]

    EMPLOYMENT_TYPE_CHOICES = [
        ("salaried", "salaried"),
        ("self_employed_business", "self_employed_business"),
        ("self_employed_professional", "self_employed_professional"),
    ]

    customer_id = models.CharField(
        primary_key=True, max_length=36, default=uuid.uuid4, editable=False
    )
    custom_user_id = models.ForeignKey(
        Customuser, on_delete=models.CASCADE, db_column="custom_user_id"
    )
    customer_name = models.CharField(max_length=300)
    dob = models.DateField(blank=True, null=True)
    age = models.CharField(max_length=50, null=True, blank=True)
    pan = models.CharField(max_length=15, unique=True, blank=True, null=True)
    aadhar = models.CharField(max_length=15, unique=True, blank=True, null=True)
    companyname = models.CharField(max_length=200, blank=True, null=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    current_address = models.TextField(blank=True, null=True)
    permanent_address = models.TextField(blank=True, null=True)
    residency_city = models.CharField(max_length=200, null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    profile_photo_url = models.FileField(
        max_length=500,
        blank=True,
        null=True,
        upload_to="customer_profile_photo_upload_path",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # street_address = models.CharField(max_length=200, null=True)
    postal_code = models.CharField(max_length=6, null=True)
    region = models.CharField(max_length=10, null=True)
    legal_copy_status = models.BooleanField(default=True)
    user_consent = models.BooleanField(default=True)
    qualification = models.CharField(max_length=100, null=True, blank=True)
    designation = models.CharField(max_length=100, null=True, blank=True)

    # ✅ Modified marital status → choices
    marital_status = models.CharField(
        max_length=20, choices=MARITAL_STATUS_CHOICES, null=True, blank=True
    )

    # ✅ New field for employment type
    employment_type = models.CharField(
        max_length=50, choices=EMPLOYMENT_TYPE_CHOICES, null=True, blank=True
    )

    # ✅ NEW: Store creator’s personal ID (like admin_id, manager_id, etc.)
    created_by = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        db_column="created_by",
        help_text="Stores the personal ID of the user who created this customer."
    )

    # ✅ NEW: Role of the creator (FK to Role model)
    created_by_role  = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="customers_created_by_role",
        db_column="created_by_role_id",
        help_text="Role of the user who created this customer."
    )

    number_of_years_at_city = models.IntegerField(null=True, blank=True)
    alternative_mobile_number = models.CharField(max_length=15, null=True, blank=True)

    experience = models.PositiveIntegerField(default=0,null=True,blank=True)

    class Meta:
        db_table = "customer"
        
    def __str__(self):
        return f"{self.customer_name} - {self.customer_id}"
    





def document_upload_path(instance, filename):
    container_folder = 'customer_documents'
    current_date = now().strftime('%Y-%m-%d')
    safe_filename = get_valid_filename(filename)
    return os.path.join(container_folder, current_date, safe_filename)

class CustomerDocument(models.Model):
    class DocumentChoices(models.TextChoices):
        PANCARD = 'pancard', 'pancard'
        AADHARCARDFRONT = 'aadhar_card_front', 'aadhar_card_front'
        AADHARCARDBACK = 'aadhar_card_back', 'aadhar_card_back'
        THREEMONTHSBANKSTATEMENT = 'three_months_bank_statement', 'three_months_bank_statement'
        COMPANYIDCARD = 'company_id_card', 'company_id_card'
        CERTIFICATE_INCORPORATION = 'certificate_incorporation', 'certificate_incorporation'
        GST_CERTIFICATE = 'gst_certificate', 'gst_certificate'
        BALANCE_SHEET = 'balance_sheet', 'balance_sheet'
        P_L_STATEMENT = 'pl_statement', 'pl_statement'

    customer_document_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey('Customer', on_delete=models.CASCADE, db_column='customer_id', related_name='documents')
    customer_document_url = models.FileField(upload_to=document_upload_path, max_length=500)
    customer_document_type = models.CharField(max_length=100)
    customer_document_extention_type = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'customer_document'

    def clean(self):
        
        # Static document choices
        static_choices = [choice[0] for choice in self.DocumentChoices.choices]
        # Dynamic payslip validation
        month_names = ['january', 'february', 'march', 'april', 'may', 'june', 
                       'july', 'august', 'september', 'october', 'november', 'december']
        valid_payslip_pattern = r'^(january|february|march|april|may|june|july|august|september|october|november|december)_payslip$'
        
        if self.customer_document_type not in static_choices and not re.match(valid_payslip_pattern, self.customer_document_type):
            raise ValidationError(f"Invalid document type: {self.customer_document_type}. Must be one of {static_choices} or a valid month payslip (e.g., 'january_payslip').")

    # def save_uploaded_file(self, file_obj):
    #     filename = get_valid_filename(file_obj.name)
    #     path = document_upload_path(self, filename)
    #     saved_path = default_storage.save(path, ContentFile(file_obj.read()))
    #     self.customer_document_url = saved_path
    #     self.save()
    
    def save_uploaded_file(self, file_obj):
        """Save uploaded file to storage"""
        import logging
        logger = logging.getLogger('customer')
        try:
            # ✅ Use existing extension from the model
            ext = self.customer_document_extention_type
            
            if not ext:
                # Fallback: extract from file
                ext = os.path.splitext(file_obj.name)[1].lstrip(".").lower()
                self.customer_document_extention_type = ext
            
            filename = f"{self.customer_document_id}.{ext}"
            
            # Save to storage
            file_path = default_storage.save(
                f"customer_documents/{filename}",
                file_obj
            )
            
            # Update URL field only
            self.customer_document_url = file_path
            
            # ✅ Save with update_fields to prevent triggering full save
            self.save(update_fields=['customer_document_url'])
            
            logger.info(
                f"Saved file to: {file_path} with extension: {ext}"
            )
            
        except Exception as e:
            logger.error(f"Error saving file: {e}", exc_info=True)
            raise




class ApplicationDocuments(models.Model):
    class StatusChoices(models.TextChoices):
        PENDING = 'pending', 'pending'
        APPROVED = 'approved', 'approved'
        REJECTED = 'rejected', 'rejected'
        REUPLOADED = 'reuploaded', 'reuploaded'
        REUPLOAD = 'reupload', 'reupload'

    application_doc_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(CustomerApplicationsModel, on_delete=models.CASCADE, db_column="application_id", related_name="application_documents")
    customer = models.ForeignKey('Customer', on_delete=models.CASCADE, db_column='customer_id')
    document = models.ForeignKey('CustomerDocument', on_delete=models.CASCADE, db_column='customer_document_id', related_name='application_document')
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.PENDING)
    all_documents_uploaded = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'application_documents_junction'
        unique_together = ['application', 'document']
    
    def __str__(self):
        return f"AppDoc {self.application_doc_id} - {self.document.customer_document_type}"
    


class DocumentDataExtractionProcess(models.Model):
    class ProcessingStatusChoices(models.TextChoices):
        PENDING = 'pending', 'Pending'
        OCR_PROCESSING = 'ocr_processing', 'ocr_processing'  # OCR stage
        OCR_COMPLETED = 'ocr_completed', 'ocr_completed'  # After OCR, before AI
        AI_PROCESSING = 'ai_processing', 'ai_processing'  # AI stage
        COMPLETED = 'completed', 'completed'  # After AI stores structured_data
        FAILED = 'failed', 'failed'

    extracted_data_id = models.CharField(
        max_length=36,
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        db_column="extracted_data_id"
    )
    application_document = models.ForeignKey(
        "ApplicationDocuments",
        on_delete=models.CASCADE,
        db_column="application_doc_id",
        related_name="extraction_processes"
    )
    raw_extracted_data = models.JSONField(null=True, blank=True)
    processed = models.BooleanField(default=False)
    tests_data = models.JSONField(null=True, blank=True)
    processing_status = models.CharField(
        max_length=20,
        choices=ProcessingStatusChoices.choices,
        default=ProcessingStatusChoices.PENDING,
    )
    processing_task_id = models.CharField(max_length=100, null=True, blank=True)
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_completed_at = models.DateTimeField(null=True, blank=True)
    processing_error = models.TextField(null=True, blank=True)
    retry_count = models.IntegerField(default=0)
    structured_data = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # # new field
    doc_type = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        db_table = "document_data_extraction_process"
        indexes = [
            models.Index(fields=['processing_status']),
            models.Index(fields=['processing_started_at']),
            models.Index(fields=['application_document']),
        ]

    def __str__(self):
        return f"ExtractionProcess {self.extracted_data_id} for Document {self.document.application_doc_id}"


class DocumentStatusHistory(models.Model):
    document_history_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    application_document = models.ForeignKey(ApplicationDocuments, on_delete=models.CASCADE, db_column='application_doc_id')
    previous_status = models.CharField(max_length=20, choices=ApplicationDocuments.StatusChoices.choices)
    new_status = models.CharField(max_length=20, choices=ApplicationDocuments.StatusChoices.choices)
    modified_by = models.CharField(max_length=36, null=True, db_column='modified_by')
    role = models.ForeignKey(Role,max_length=36,on_delete=models.CASCADE, db_column='role_id',null=True,blank=True)
    modification_reason = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'document_status_history'


class CustomerDocumentLog(models.Model):
    log_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    application_document = models.ForeignKey(
        'ApplicationDocuments',
        on_delete=models.PROTECT,
        db_column='application_doc_id',
        related_name='logs'
    )
    role = models.ForeignKey(Role,db_column='role_id', on_delete=models.PROTECT, related_name='role_customer_document_log')
    modified_by = models.CharField(max_length=36, db_column='modified_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_document_log'

    def __str__(self):
        return f"Log {self.log_id} for Application Document {self.application_document.application_doc_id} by {self.modified_by}"


class DocumentDataExtractionLogModel(models.Model):
    """
    Tracks historical extraction data whenever a document is updated/re-processed
    """
    
    data_extraction_log_id = models.CharField(
        max_length=36, 
        primary_key=True, 
        default=uuid.uuid4, 
        editable=False
    )
    
    # Link to the main extraction process
    extraction_process = models.ForeignKey(
        'DocumentDataExtractionProcess',
        on_delete=models.CASCADE,
        db_column='extracted_data_id',
        related_name='extraction_logs'
    )
    
    # Snapshot of old data before update
    old_raw_extracted_data = models.JSONField(null=True, blank=True)
    old_processing_status = models.CharField(max_length=20, null=True, blank=True)
    old_structured_data = models.JSONField(null=True, blank=True)
    
    # Metadata about the change
    change_reason = models.CharField(
        max_length=100,
        choices=[
            ('document_updated', 'document_updated'),
            ('manual_reprocess', 'manual_reprocess'),
            ('retry_failed', 'retry_failed'),
            ('initial_creation', 'initial_creation'),
        ],
        default='document_updated'
    )
    
    # Who made the change
    modified_by = models.CharField(
        max_length=36, 
        null=True, 
        blank=True,
    )
    
    # Role of the modifier
    modified_by_role = models.ForeignKey(
        'authentication.Role',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='role_id',
        related_name='extraction_logs'
    )
    
    # Document reference for quick lookup
    application_document = models.ForeignKey(
        'ApplicationDocuments',
        on_delete=models.CASCADE,
        db_column='application_doc_id',
        related_name='extraction_history'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Additional metadata
    metadata = models.JSONField(
        null=True, 
        blank=True,
        help_text="Additional context like IP, user agent, etc."
    )
    
    class Meta:
        db_table = 'document_data_extraction_log'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['extraction_process', '-created_at']),
            models.Index(fields=['application_document', '-created_at']),
            models.Index(fields=['modified_by']),
            models.Index(fields=['change_reason']),
        ]
    
    def __str__(self):
        return f"ExtractionLog {self.log_id} for {self.extraction_process_id} at {self.created_at}"


class PayslipExtractedData(models.Model):
    payslip_data_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        db_column="payslip_data_id"
    )
    extraction_process = models.ForeignKey(
        DocumentDataExtractionProcess,
        on_delete=models.CASCADE,
        db_column="extracted_data_id",
        related_name="payslip_extracted_data"
    )
    employee_id = models.CharField(max_length=50, null=True, blank=True)
    name = models.CharField(max_length=150, null=True, blank=True)
    designation = models.CharField(max_length=100, null=True, blank=True)
    department = models.CharField(max_length=100, null=True, blank=True)
    gender = models.CharField(max_length=20, null=True, blank=True)
    company_name = models.CharField(max_length=200, null=True, blank=True)
    company_address = models.TextField(null=True, blank=True)
    pay_period = models.CharField(max_length=100, null=True, blank=True)
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    hra = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    allowances = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    deductions = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    gross_salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    net_salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    bank_name = models.CharField(max_length=100, null=True, blank=True)
    bank_account_number = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payslip_extracted_data"

    def __str__(self):
        return f"{self.name or 'Unknown'} - {self.pay_period or 'Unknown Period'}"


class PayslipValidationResult(models.Model):
    validation_result_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        db_column="validation_result_id"
    )
    payslip_extracted_data = models.ForeignKey(
        PayslipExtractedData,
        on_delete=models.CASCADE,
        db_column="payslip_data_id",
        related_name="validation_results"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        null=True,
        blank=True
    )
    comments = models.TextField(null=True, blank=True)
    validated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payslip_validation_result"

    def __str__(self):
        return f"Validation {self.status or 'Pending'} for Payslip {self.payslip_extracted_data.payslip_data_id}"
    
    

class CustomerClientKeyJunctionModel(models.Model):
    STATUS_CHOICES = [
        ("active", "active"),
        ("inactive", "inactive")
    ]

    SOURCE_CHOICES = [
        ("application", "application"),
        ("credit_score", "credit_score"),
    ]
    customer_client_key_junciton_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(
        "Customer",  
        on_delete=models.CASCADE,
        related_name="client_keys",
        db_column='customer_id'
    )
    client_key = models.CharField(max_length=36,unique=True)
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    created_at = models.DateTimeField(auto_now_add=True)
    

    class Meta:
        db_table = "customer_client_key_junction"
        

#     def __str__(self):
#         return f"{self.customer} - {self.client_key} ({self.status})"




class CustomerCibilCheckHistory(models.Model):
    customer_cibil_check_history_id = models.CharField(
        max_length=36,
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        db_column='customer_cibil_check_history_id'  
    )

    customer_id = models.ForeignKey(
        'Customer',
        on_delete=models.SET_NULL,  
        null=True,
        blank=True,
        db_column='customer_id'
    )
    mobile_number = models.CharField(max_length=15)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(max_length=254, blank=True, null=True)
    dob = models.DateField(null=True, blank=True)
    gender = models.CharField(
        max_length=10,
        choices=[('male', 'Male'), ('female', 'Female'), ('other', 'Other')],
        null=True,
        blank=True
    )
    marital_status = models.CharField(
        max_length=10,
        choices=[('single', 'Single'), ('married', 'Married'), ('divorced', 'Divorced'), ('widowed', 'Widowed')],
        null=True,
        blank=True
    )
    street_address = models.TextField( blank=True, null=True)
    city = models.CharField(max_length=100,blank=True, null=True)
    pincode = models.CharField(max_length=10,blank=True, null=True)
    region_code = models.CharField(max_length=20, null=True, blank=True)
    pan = models.CharField(max_length=15,blank=True, null=True)
    legal_copy_status = models.BooleanField(default=False)
    consent_for_data_sharing = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    enquiry_withdraw_status = models.BooleanField(default=False)

    class Meta:
        db_table = 'customer_cibil_check_history'

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.customer_cibil_check_history_id}"



class CustomerCibilAssets(models.Model):
    customer_cibil_assets_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        db_column='customer_cibil_assets_id'
    )
    customer = models.ForeignKey(
        'Customer',  # Assuming Customer model exists
        on_delete=models.CASCADE,
        db_column='customer_id',
        null=True,
        blank=True,
        related_name='customer_cibil_assets'
    )
    mobile_number = models.CharField(max_length=15)
    # cibil_report_data_json = models.JSONField(null=True, blank=True)  # Changed to TextField for encrypted data
    cibil_report_data = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets'

    def __str__(self):
        return f"CIBIL Assets for {self.customer} - {self.customer_cibil_assets_id}"
    

class DocumentProcessingTracking(models.Model):
    """
    Central tracking model for all document processing jobs —
    including Customer uploads and Loan Advisor uploads.
    """

    class StatusChoices(models.TextChoices):
        QUEUED = "queued", "Queued"
        PROCESSING = "processing", "Processing"
        PARTIAL_COMPLETE = "partial_complete", "Partial Complete"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    # 🔹 Identifiers
    tracking_id = models.CharField(
        max_length=36, primary_key=True, default=uuid.uuid4, editable=False
    )
    job_id = models.CharField(max_length=36, unique=True)
    document_id = models.CharField(max_length=36,default='abcdefghijklmnopqrstuvwxyz-123456789')
    document_type = models.CharField(max_length=100,default='payslip')
    document_extension = models.CharField(max_length=10, blank=True, null=True)

    # 🔹 Linking information
    customer_id = models.CharField(max_length=36, blank=True, null=True)
    application_id = models.CharField(max_length=36, blank=True, null=True)

    # 🔹 Uploader / advisor metadata
    uploaded_by = models.CharField(max_length=36, blank=True, null=True)
    role_id = models.CharField(max_length=36, blank=True, null=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)

    # 🔹 Job meta
    callback_url = models.URLField(max_length=500, blank=True, null=True)
    callback_type = models.CharField(max_length=100, blank=True, null=True)
    estimated_time_seconds = models.IntegerField(blank=True, null=True)
    priority = models.IntegerField(default=2, help_text="1=payslip, 2=bank_statement, 3=cibil_report")

    # 🔹 Processing info
    status = models.CharField(
        max_length=30,
        choices=StatusChoices.choices,
        default=StatusChoices.QUEUED,
    )

    pending_tasks = models.JSONField(
        blank=True, null=True, help_text="Stores pending tasks from callback estimated_completion_time"
    )
    
    error_message = models.TextField(blank=True, null=True)
    retry_count = models.IntegerField(default=0)
    is_latest = models.BooleanField(default=True)

    # 🔹 Callback timestamps
    ocr_completed_at = models.DateTimeField(blank=True, null=True)
    transaction_json_received_at = models.DateTimeField(blank=True, null=True)
    structured_data_received_at = models.DateTimeField(blank=True, null=True)
    cibil_json_received_at = models.DateTimeField(blank=True, null=True)
    final_callback_received_at = models.DateTimeField(blank=True, null=True)

    # 🔹 System timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "document_processing_tracking"
        indexes = [
            models.Index(fields=["document_id"]),
            models.Index(fields=["application_id"]),
            models.Index(fields=["customer_id"]),
            models.Index(fields=["status"]),
            models.Index(fields=["callback_type"]),
        ]

    def __str__(self):
        return f"Tracking(job={self.job_id}, status={self.status}, type={self.callback_type})"
    



def advisor_document_upload_path(instance, filename):
    """
    Generate a file path for advisor-uploaded documents.
    """
    container_folder = 'customer_documents'
    current_date = now().strftime('%Y-%m-%d')
    safe_filename = get_valid_filename(filename)
    return os.path.join(container_folder, current_date, safe_filename)  


class CustomerDocumentsThroughLoanAdvisor(models.Model):
    class DocumentChoices(models.TextChoices):
        THREEMONTHSBANKSTATEMENT = (
            'three_months_bank_statement',
            'three_months_bank_statement'
        )
        CIBILREPORT = (
            'cibil_report',
            'cibil_report'
        )

    class StatusChoices(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSING = 'processing', 'Processing'
        COMPLETED = 'completed', 'Completed'
        FAILED = 'failed', 'Failed'

    document_id = models.CharField(
        max_length=36,
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for the document"
    )

    uploaded_by = models.CharField(
        max_length=36,
        help_text="Identifier of the user who uploaded the document"
    )

    role_id = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="loan_advisor_uploaded_documents",
    )

    phone_number = models.CharField(
        max_length=15,
        null=True,
        blank=True,
        help_text="Phone number of the customer provided at upload time"
    )

    customer_id = models.ForeignKey(
        "customer.Customer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="loan_advisor_documents",
        db_column="customer_id",
        help_text="Linked customer after customer creation success"
    )

    document_url = models.FileField(
        upload_to=advisor_document_upload_path,
        max_length=500,
        help_text="File path of uploaded document"
    )

    document_type = models.CharField(
        max_length=100,
        choices=DocumentChoices.choices,
        default=DocumentChoices.THREEMONTHSBANKSTATEMENT,
        help_text="Type of uploaded document"
    )

    document_extension = models.CharField(
        max_length=20,
        help_text="File extension (pdf, jpg, etc.)"
    )


    company_name = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Company name associated with bank statement for salary transactions"
    )


    is_doc_valid = models.BooleanField(
        default=False,
        help_text="Indicates whether the uploaded document is verified and valid"
    )

    customer_document = models.ForeignKey(
        'CustomerDocument', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='advisor_uploads'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'customer_documents_through_loan_advisor'

    def __str__(self):
        return f"Document {self.document_id} ({self.phone_number or 'unknown'})"

    def clean(self):
        """
        Validate that only 'three_months_bank_statement' document type is allowed.
        """
        if self.document_type != self.DocumentChoices.THREEMONTHSBANKSTATEMENT or self.document_type != self.document_choices.CIBILREPORT:
            raise ValidationError(
                f"Invalid document type: {self.document_type}. Only 'three_months_bank_statement' is allowed."
            )

    def save_uploaded_file(self, file_obj):
        """
        Save uploaded file to storage and update document_url.
        """
        import logging
        logger = logging.getLogger('advisor_document')
        try:
            ext = self.document_extension
            if not ext:
                ext = os.path.splitext(file_obj.name)[1].lstrip(".").lower()
                self.document_extension = ext

            filename = f"{self.document_id}.{ext}"
            file_path = default_storage.save(
                f"customer_documents/{filename}",
                ContentFile(file_obj.read())
            )
            self.document_url = file_path
            self.save(update_fields=['document_url', 'document_extension'])
            logger.info(
                f"Saved advisor document file to: {file_path} with extension: {ext}"
            )
        except Exception as e:
            logger.error(f"Error saving advisor document file: {e}", exc_info=True)
            raise





class ApplicationStatusHistoryModel(models.Model):
    history_id = models.CharField(
        primary_key=True,
        max_length=36,
        default=uuid.uuid4,
        editable=False
    )

    application_id = models.ForeignKey(
        CustomerApplicationsModel,
        on_delete=models.CASCADE,
        db_column='application_id',
        related_name='status_histories'
    )


    applied_loan = models.ForeignKey(
        'CustomerAppliedBanksModel',
        on_delete=models.CASCADE,
        db_column='applied_loan_id',
        related_name='status_histories',
        null=True,  # in case old records don’t have it
        blank=True
    )



    modified_by = models.CharField(
        max_length=36,
        null=True,
        db_column='modified_by'
    )

    previous_status = models.CharField(max_length=50)
    new_status = models.CharField(max_length=50)
    comments = models.TextField(null=True, blank=True)

    changed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'application_status_history'
        ordering = ['-changed_at']

    def __str__(self):
        return f"{self.application_id} | {self.previous_status} ➜ {self.new_status}"
    
class CustomerAppliedBanksModel(models.Model):
    class ApplicationStatus(models.TextChoices):
        NEW_ENQUIRY = "new_enquiry", "new_enquiry"
        DOCUMENTS_PENDING_FOR_LOGIN = "documents_pending_for_login", "documents_pending_for_login"
        FILE_LOGGED_IN_BANK = "file_logged_in_bank", "file_logged_in_bank"
        DOCUMENTS_PENDING_FROM_BANK = "documents_pending_from_bank", "documents_pending_from_bank"
        VERIFICATION_IN_PROGRESS = "verification_in_progress", "verification_in_progress"
        APPROVED = "approved", "approved"
        AGREEMENT = "agreement", "agreement"
        DISBURSED = "disbursed", "disbursed"
        REJECT = "reject", "reject"
        RINGING_NOT_RESPONDING = "ringing_not_responding", "ringing_not_responding"
        CALL_BACK = "call_back", "call_back"
        READY_FOR_LOGIN = "ready_for_login", "ready_for_login"
        NOT_INTERESTED = "not_interested", "not_interested"
        FUTURE_CUSTOMER = "future_customer", "future_customer"
        APPOINTMENT = "appointment", "appointment"

    applied_loan_id = models.CharField(
        primary_key=True, max_length=36, default=uuid.uuid4, editable=False
    )

    customer = models.ForeignKey(
        "customer.Customer",
        on_delete=models.CASCADE,
        db_column="customer_id",
        related_name="applied_banks",
        null=True,
    )

    application = models.ForeignKey(
        CustomerApplicationsModel,
        on_delete=models.CASCADE,
        db_column="application_id",
        related_name="applied_banks",
    )

    bank_product = models.ForeignKey(
        "admins.AdminBankProductsModel",
        on_delete=models.DO_NOTHING,
        db_column="bank_product_id",
        related_name="bank_applications",
    )

    bank_name = models.CharField(max_length=100)
    applied_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    roi = models.CharField(max_length=10, null=True, blank=True)
    tenure = models.CharField(max_length=20, null=True, blank=True)
    emi = models.CharField(max_length=20, null=True, blank=True)
    processing_fee = models.CharField(max_length=20, null=True, blank=True)

    application_status = models.CharField(
        max_length=50,
        choices=ApplicationStatus.choices,
        default=ApplicationStatus.NEW_ENQUIRY,
        null=True,
        blank=True,
    )

    applied_card = models.ForeignKey(
        Cards,
        on_delete=models.DO_NOTHING,
        db_column="applied_card_id",
        related_name="card_applications",
        null=True,
        blank=True,
    )

    call_back_datetime = models.DateTimeField(null=True, blank=True)
    # comments = models.TextField(null=True, blank=True)
    reason = models.TextField(null=True, blank=True)

    application_ref_id = models.CharField(max_length=500, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.CharField(max_length=36, null=True, blank=True)

    class Meta:
        db_table = "customer_applied_banks"

    def __str__(self):
        return f"{self.bank_name} - {self.applied_amount if self.applied_amount else self.applied_card}"
    


