from django.db import models
from django.contrib.postgres.fields import ArrayField
from apps.customer.models.customer_models import Customer
import uuid

class CibilEnquiryLogModel(models.Model):
    cibil_enquiry_log_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        db_column='cibil_enquiry_log_id',
        help_text="Unique identifier for each CIBIL enquiry log."
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='customer_id',
        related_name='cibil_enquiry_logs',
        help_text="Reference to the customer who initiated the CIBIL enquiry."
    )

    phone_number = models.CharField(
        max_length=15,
        null=True,
        blank=True,
        help_text="Customer's phone number used for the enquiry."
    )

    # 👇 Client Key
    client_key = models.CharField(
        max_length=36,
        null=True,
        blank=True,
        db_column='client_key',
        help_text="Unique client key used to initiate the enquiry."
    )

    # 👇 Flag to indicate if it's the first enquiry for this customer
    is_first_enquiry = models.BooleanField(
        default=False,
        db_column='is_first_enquiry',
        help_text="True if this is the customer's first CIBIL enquiry."
    )

    # 👇 Actual public IP address of client
    client_public_ip = models.GenericIPAddressField(
        null=True,
        blank=True,
        db_column='client_public_ip',
        help_text="Public IP address of the client (from X-Forwarded-For)."
    )

    # 👇 All proxy/load balancer IPs (ArrayField since you're using PostgreSQL)
    proxy_ips = ArrayField(
        models.GenericIPAddressField(),
        null=True,
        blank=True,
        db_column='proxy_ips',
        help_text="List of proxy or load balancer IPs through which the request passed."
    )

    enquiry_start_time = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when the CIBIL enquiry started."
    )

    fulfill_offer_status = models.CharField(max_length=50, null=True, blank=True)

    fulfill_offer_response = models.JSONField(null=True, blank=True)

    enquiry_end_time = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when the CIBIL enquiry ended."
    )

    otp_verification_status = models.CharField(
        max_length=20,
        choices=[
            ('success', 'Success'),
            ('failure', 'Failure'),
            ('pending', 'Pending')
        ],
        default='pending',
        help_text="Status of the OTP verification process."
    )

    otp_verification_time = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when OTP verification was completed."
    )

    otp_failure_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of failed OTP verification attempts."
    )

    otp_failure_response = models.JSONField(
        null=True,
        blank=True,
        help_text="Response details when OTP verification failed."
    )

    assets_retrieved = models.BooleanField(
        default=False,
        help_text="Indicates whether customer assets were successfully retrieved."
    )

    assets_response_retrieval_time = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when assets were retrieved."
    )

    assets_failure_reason = models.TextField(
        null=True,
        blank=True,
        help_text="Reason for failure if asset retrieval was unsuccessful."
    )

    process_completed = models.BooleanField(default=False)

    process_completion_reason = models.TextField(null=True, blank=True)

    purpose = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        help_text="Purpose of the request, e.g., 'application' or 'credit_score'."
    )

    class Meta:
        db_table = 'cibil_enquiry_logs'

    def __str__(self):
        return f"CIBIL Enquiry Log {self.cibil_enquiry_log_id} for Customer {self.customer}"





class CustomerCibilAssetDetails(models.Model):
    cibil_asset_detail_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='cibil_asset_detail_id'
    )
    customer_cibil_assets = models.ForeignKey(
        'customer.CustomerCibilAssets',
        on_delete=models.CASCADE,
        db_column='customer_cibil_assets_id',
        related_name='cibil_asset_details'
    )
    response_status = models.CharField(max_length=50, blank=True, null=True)
    response_key = models.CharField(max_length=100, blank=True, null=True)
    asset_status = models.CharField(max_length=50, blank=True, null=True)
    safety_check_failure = models.BooleanField(default=False)
    expiration_date = models.DateTimeField(blank=True, null=True)
    creation_date = models.DateTimeField(blank=True, null=True)
    reference_key = models.CharField(max_length=50, blank=True, null=True)
    current_version = models.CharField(max_length=10, blank=True, null=True)
    credit_score = models.IntegerField(blank=True, null=True)
    score_name = models.CharField(max_length=50, blank=True, null=True)
    population_rank = models.CharField(max_length=10, blank=True, null=True)
    credit_score_model_symbol = models.CharField(max_length=50, blank=True, null=True)
    credit_score_model_description = models.CharField(max_length=100, blank=True, null=True)
    no_score_reason_symbol = models.CharField(max_length=50, blank=True, null=True)
    no_score_reason_description = models.CharField(max_length=100, blank=True, null=True)
    credit_score_source_reference = models.CharField(max_length=100, blank=True, null=True)
    credit_score_inquiry_date = models.DateTimeField(blank=True, null=True)
    credit_score_locale = models.CharField(max_length=10, blank=True, null=True)
    credit_score_bureau_symbol = models.CharField(max_length=50, blank=True, null=True)
    safety_check_passed = models.BooleanField(default=True)
    frozen = models.CharField(max_length=50, blank=True, null=True)
    deceased_indicator = models.BooleanField(default=False)
    fraud_indicator = models.BooleanField(default=False)
    asset_id = models.CharField(max_length=50, blank=True, null=True)
    asset_type = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_details'
        unique_together = (('customer_cibil_assets', 'reference_key'),)

    def __str__(self):
        return f"CIBIL Asset Details for {self.customer_cibil_assets} - {self.cibil_asset_detail_id}"

class BorrowerPersonalDetails(models.Model):
    personal_detail_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='personal_detail_id'
    )
    cibil_asset_detail = models.ForeignKey(
        'CustomerCibilAssetDetails',
        on_delete=models.CASCADE,
        related_name='personal_details'
    )
    borrower_key = models.CharField(max_length=50, blank=True, null=True)
    birth_date = models.DateField(blank=True, null=True)
    birth_month = models.CharField(max_length=2, blank=True, null=True)
    birth_year = models.CharField(max_length=4, blank=True, null=True)
    birth_day = models.CharField(max_length=2, blank=True, null=True)
    birth_partition_set = models.CharField(max_length=10, blank=True, null=True)
    birth_source_reference = models.CharField(max_length=100, blank=True, null=True)
    birth_inquiry_date = models.DateTimeField(blank=True, null=True)
    birth_locale = models.CharField(max_length=10, blank=True, null=True)
    birth_bureau_symbol = models.CharField(max_length=50, blank=True, null=True)
    birth_bureau_description = models.CharField(max_length=100, blank=True, null=True)
    borrower_age = models.CharField(max_length=10, blank=True, null=True)
    gender = models.CharField(max_length=10, blank=True, null=True)
    borrower_name = models.CharField(max_length=100, blank=True, null=True)
    name_partition_set = models.CharField(max_length=10, blank=True, null=True)
    name_type_symbol = models.CharField(max_length=50, blank=True, null=True)
    name_type_description = models.CharField(max_length=100, blank=True, null=True)
    dispute_remarks_code = models.CharField(max_length=50, blank=True, null=True)
    dispute_remarks_date = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_personal_details'
        unique_together = (('cibil_asset_detail', 'borrower_key'),)

    def __str__(self):
        return f"Personal Details for {self.cibil_asset_detail} - {self.personal_detail_id}"

class BorrowerAddressDetails(models.Model):
    address_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='address_id'
    )
    cibil_asset_detail = models.ForeignKey(
        'CustomerCibilAssetDetails',
        on_delete=models.CASCADE,
        related_name='address_details'
    )
    dwelling_symbol = models.CharField(max_length=10, blank=True, null=True)
    dwelling_description = models.CharField(max_length=100, blank=True, null=True)
    dwelling_rank = models.CharField(max_length=10, blank=True, null=True)
    ownership_symbol = models.CharField(max_length=10, blank=True, null=True)
    ownership_description = models.CharField(max_length=100, blank=True, null=True)
    address_order = models.CharField(max_length=10, blank=True, null=True)
    date_reported = models.DateTimeField(blank=True, null=True)
    partition_set = models.CharField(max_length=10, blank=True, null=True)
    address_serial_number = models.CharField(max_length=50, blank=True, null=True)
    address_type = models.CharField(max_length=50, blank=True, null=True)
    street_address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    postal_code = models.CharField(max_length=20, blank=True, null=True)
    region = models.CharField(max_length=50, blank=True, null=True)
    origin_symbol = models.CharField(max_length=100, blank=True, null=True)
    origin_description = models.CharField(max_length=100, blank=True, null=True)
    enrich_mode = models.CharField(max_length=10, blank=True, null=True)
    source_reference = models.CharField(max_length=100, blank=True, null=True)
    source_inquiry_date = models.DateTimeField(blank=True, null=True)
    source_locale = models.CharField(max_length=10, blank=True, null=True)
    source_bureau_symbol = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_address_details'
        unique_together = (('cibil_asset_detail', 'address_serial_number'),)

    def __str__(self):
        return f"Address Details for {self.cibil_asset_detail} - {self.address_id}"

class BorrowerEmploymentDetails(models.Model):
    employment_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='employment_id'
    )
    cibil_asset_detail = models.ForeignKey(
        'CustomerCibilAssetDetails',
        on_delete=models.CASCADE,
        related_name='employment_details'
    )
    income = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    serial_number = models.CharField(max_length=50, blank=True, null=True)
    income_freq_symbol = models.CharField(max_length=10, blank=True, null=True)
    income_freq_description = models.CharField(max_length=50, blank=True, null=True)
    net_gross_symbol = models.CharField(max_length=10, blank=True, null=True)
    net_gross_description = models.CharField(max_length=50, blank=True, null=True)
    date_reported = models.DateTimeField(blank=True, null=True)
    employer_name = models.CharField(max_length=100, blank=True, null=True)
    occupation_symbol = models.CharField(max_length=10, blank=True, null=True)
    occupation_description = models.CharField(max_length=50, blank=True, null=True)
    partition_set = models.CharField(max_length=10, blank=True, null=True)
    employer_address_type = models.CharField(max_length=50, blank=True, null=True)
    employer_street_address = models.TextField(blank=True, null=True)
    employer_city = models.CharField(max_length=100, blank=True, null=True)
    employer_postal_code = models.CharField(max_length=20, blank=True, null=True)
    employer_region = models.CharField(max_length=50, blank=True, null=True)
    employer_account = models.CharField(max_length=10, blank=True, null=True)
    source_reference = models.CharField(max_length=100, blank=True, null=True)
    source_inquiry_date = models.DateTimeField(blank=True, null=True)
    source_locale = models.CharField(max_length=10, blank=True, null=True)
    source_bureau_symbol = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_employment_details'
        unique_together = (('cibil_asset_detail', 'serial_number'),)

    def __str__(self):
        return f"Employment Details for {self.cibil_asset_detail} - {self.employment_id}"

class Tradeline(models.Model):
    tradeline_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='tradeline_id'
    )
    cibil_asset_detail = models.ForeignKey(
        'CustomerCibilAssetDetails',
        on_delete=models.CASCADE,
        related_name='tradelines'
    )
    creditor_name = models.CharField(max_length=100, blank=True, null=True)
    branch = models.CharField(max_length=100, blank=True, null=True)
    account_number = models.CharField(max_length=50, blank=True, null=True)
    account_type_symbol = models.CharField(max_length=10, blank=True, null=True)
    account_type_description = models.CharField(max_length=100, blank=True, null=True)
    current_balance = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    high_balance = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    date_opened = models.DateTimeField(blank=True, null=True)
    date_reported = models.DateTimeField(blank=True, null=True)
    date_account_status = models.DateTimeField(blank=True, null=True)
    accounts_sold_to = models.CharField(max_length=100, blank=True, null=True)
    bureau = models.CharField(max_length=50, blank=True, null=True)
    subscriber_code = models.CharField(max_length=50, blank=True, null=True)
    account_designator_symbol = models.CharField(max_length=10, blank=True, null=True)
    account_designator_description = models.CharField(max_length=100, blank=True, null=True)
    account_condition_symbol = models.CharField(max_length=50, blank=True, null=True)
    account_condition_description = models.CharField(max_length=100, blank=True, null=True)
    source_reference = models.CharField(max_length=100, blank=True, null=True)
    source_inquiry_date = models.DateTimeField(blank=True, null=True)
    source_locale = models.CharField(max_length=10, blank=True, null=True)
    source_bureau_symbol = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_tradelines'
        unique_together = (('cibil_asset_detail', 'account_number'),)

    def __str__(self):
        return f"Tradeline for {self.cibil_asset_detail} - {self.tradeline_id}"

class LoanDetails(models.Model):
    loan_detail_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='loan_detail_id'
    )
    tradeline = models.ForeignKey(
        'Tradeline',
        on_delete=models.CASCADE,
        related_name='loan_details'
    )
    loan_type_symbol = models.CharField(max_length=50, blank=True, null=True)
    loan_type_description = models.CharField(max_length=100, blank=True, null=True)
    credit_type_symbol = models.CharField(max_length=50, blank=True, null=True)
    credit_type_description = models.CharField(max_length=100, blank=True, null=True)
    interest_rate = models.CharField(max_length=10, blank=True, null=True)
    emi_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    credit_limit = models.CharField(max_length=50, blank=True, null=True)
    cash_limit = models.CharField(max_length=50, blank=True, null=True)
    term_months = models.CharField(max_length=10, blank=True, null=True)
    amount_past_due = models.CharField(max_length=50, blank=True, null=True)
    actual_payment_amount = models.CharField(max_length=50, blank=True, null=True)
    collateral_type_symbol = models.CharField(max_length=50, blank=True, null=True)
    collateral_type_description = models.CharField(max_length=100, blank=True, null=True)
    collateral = models.CharField(max_length=50, blank=True, null=True)
    term_type_symbol = models.CharField(max_length=50, blank=True, null=True)
    term_type_description = models.CharField(max_length=100, blank=True, null=True)
    payment_frequency_symbol = models.CharField(max_length=10, blank=True, null=True)
    payment_frequency_description = models.CharField(max_length=100, blank=True, null=True)
    serial_number = models.CharField(max_length=50, blank=True, null=True)
    date_last_payment = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_loan_details'
        unique_together = (('tradeline', 'serial_number'),)

    def __str__(self):
        return f"Loan Details for {self.tradeline} - {self.loan_detail_id}"

class PaymentHistory(models.Model):
    payment_history_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='payment_history_id'
    )
    loan_detail = models.ForeignKey(
        'LoanDetails',
        on_delete=models.CASCADE,
        related_name='payment_histories'
    )
    pay_status_history_start_date = models.DateTimeField(blank=True, null=True)
    pay_status_history_end_date = models.DateTimeField(blank=True, null=True)
    monthly_pay_status_date = models.DateTimeField(blank=True, null=True)
    monthly_pay_status = models.CharField(max_length=50, blank=True, null=True)
    monthly_pay_status_description = models.CharField(max_length=100, blank=True, null=True)
    worst_pay_status_symbol = models.CharField(max_length=50, blank=True, null=True)
    worst_pay_status_description = models.CharField(max_length=100, blank=True, null=True)
    payment_status = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_payment_histories'
        unique_together = (('loan_detail', 'monthly_pay_status_date'),)

    def __str__(self):
        return f"Payment History for {self.loan_detail} - {self.payment_history_id}"

class CreditScoreFactor(models.Model):
    factor_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='factor_id'
    )
    cibil_asset_detail = models.ForeignKey(
        'CustomerCibilAssetDetails',
        on_delete=models.CASCADE,
        related_name='credit_score_factors'
    )
    bureau_code = models.CharField(max_length=10, blank=True, null=True)
    factor_symbol = models.CharField(max_length=10, blank=True, null=True)
    factor_description = models.CharField(max_length=100, blank=True, null=True)
    factor_rank = models.CharField(max_length=10, blank=True, null=True)
    factor_abbreviation = models.CharField(max_length=50, blank=True, null=True)
    factor_explain = models.TextField(blank=True, null=True)
    factor_text = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_credit_score_factors'
        unique_together = (('cibil_asset_detail', 'bureau_code'),)

    def __str__(self):
        return f"Credit Score Factor for {self.cibil_asset_detail} - {self.factor_id}"

class IdentifierDetails(models.Model):
    identifier_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='identifier_id'
    )
    cibil_asset_detail = models.ForeignKey(
        'CustomerCibilAssetDetails',
        on_delete=models.CASCADE,
        related_name='identifier_details'
    )
    identifier_name = models.CharField(max_length=50, blank=True, null=True)
    identifier_id_value = models.CharField(max_length=50, blank=True, null=True)
    serial_number = models.CharField(max_length=50, blank=True, null=True)
    enrich_mode = models.CharField(max_length=10, blank=True, null=True)
    source_reference = models.CharField(max_length=100, blank=True, null=True)
    source_inquiry_date = models.DateTimeField(blank=True, null=True)
    source_locale = models.CharField(max_length=10, blank=True, null=True)
    source_borrower_key = models.CharField(max_length=50, blank=True, null=True)
    source_bureau_symbol = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_identifier_details'
        unique_together = (('cibil_asset_detail', 'serial_number'),)

    def __str__(self):
        return f"Identifier Details for {self.cibil_asset_detail} - {self.identifier_id}"

class BorrowerContactDetails(models.Model):
    contact_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='contact_id'
    )
    cibil_asset_detail = models.ForeignKey(
        'CustomerCibilAssetDetails',
        on_delete=models.CASCADE,
        related_name='contact_details'
    )
    email_serial_number = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone_partition_set = models.CharField(max_length=10, blank=True, null=True)
    phone_serial_number = models.CharField(max_length=50, blank=True, null=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    phone_enrich_mode = models.CharField(max_length=10, blank=True, null=True)
    phone_type_symbol = models.CharField(max_length=10, blank=True, null=True)
    phone_type_description = models.CharField(max_length=100, blank=True, null=True)
    phone_source_reference = models.CharField(max_length=100, blank=True, null=True)
    phone_source_inquiry_date = models.DateTimeField(blank=True, null=True)
    phone_source_locale = models.CharField(max_length=10, blank=True, null=True)
    phone_source_bureau_symbol = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_contact_details'
        unique_together = (('cibil_asset_detail', 'phone_serial_number'),)

    def __str__(self):
        return f"Contact Details for {self.cibil_asset_detail} - {self.contact_id}"

class CreditStatementDetails(models.Model):
    statement_id = models.CharField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        max_length=36,
        db_column='statement_id'
    )
    cibil_asset_detail = models.ForeignKey(
        'CustomerCibilAssetDetails',
        on_delete=models.CASCADE,
        related_name='credit_statement_details'
    )
    statement_type_symbol = models.CharField(max_length=50, blank=True, null=True)
    statement_type_description = models.CharField(max_length=100, blank=True, null=True)
    statement = models.TextField(blank=True, null=True)
    statement_date_updated = models.DateTimeField(blank=True, null=True)
    statement_source_reference = models.CharField(max_length=100, blank=True, null=True)
    statement_source_inquiry_date = models.DateTimeField(blank=True, null=True)
    statement_source_locale = models.CharField(max_length=10, blank=True, null=True)
    statement_source_bureau_symbol = models.CharField(max_length=50, blank=True, null=True)
    message_code_symbol = models.CharField(max_length=50, blank=True, null=True)
    message_code_description = models.CharField(max_length=100, blank=True, null=True)
    message_text = models.TextField(blank=True, null=True)
    message_type_symbol = models.CharField(max_length=50, blank=True, null=True)
    message_type_description = models.CharField(max_length=100, blank=True, null=True)
    source_inquiry_date = models.DateTimeField(blank=True, null=True)
    source_bureau_symbol = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'customer_cibil_assets_credit_statement_details'
        unique_together = (('cibil_asset_detail', 'statement_type_symbol'),)

    def __str__(self):
        return f"Credit Statement Details for {self.cibil_asset_detail} - {self.statement_id}"
    





    