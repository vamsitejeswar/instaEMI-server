from django.db import models
import uuid
from apps.customer.models.customer_models import CustomerDocument
# from apps.common_apis.models.common_models import CustomerApplicationsModel
from apps.authentication.models.user_model import Role


class DocumentFieldMasterModel(models.Model):
    """
    Catalogue of fields that **must** be extracted from a given
    CustomerDocument.customer_document_type.
    One row per field – works for pancard, october_payslip, aadhaar_card_front ...
    """

    document_field_master_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)

    doc_type = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Matches CustomerDocument.customer_document_type exactly"
    )
    name = models.CharField(max_length=120)  # human label
    data_type = models.CharField(
        max_length=20,
        choices=[
            ("string", "string"),
            ("number", "number"),
            ("date", "date"),
            ("bool", "bool"),
        ],
        default="string",
    )
    is_mandatory = models.BooleanField(default=True)
    order_weight = models.PositiveSmallIntegerField(
        default=0, help_text="Display / validate order inside same doc_type"
    )

    # ---------------  validation descriptor  ---------------
    validation_schema = models.JSONField(
        default=dict,
        help_text="""
        {
          "regex": "[A-Z]{5}[0-9]{4}[A-Z]",
          "python_validator": "apps.document_processing.validators.pan_valid",
          "min_length": 10,
          "max_length": 10,
          "min_value": 1000,          // for numbers
          "max_value": 999999999,
          "date_format": "%d/%m/%Y",  // for dates
          "confidence_threshold": 0.75
        }
        """,
    )

    class Meta:
        db_table = "document_field_master"
        ordering = ("doc_type", "order_weight")

    def __str__(self):
        return f"{self.doc_type}"
    
    
class DocumentFieldValueModel(models.Model):
    """
    Stores **one extracted value** for **one field** of **one extraction process**.
    Keeps full audit trail (confidence, validator score, human override).
    """

    document_field_value_id = models.CharField(max_length=36, primary_key=True, default=uuid.uuid4, editable=False)

    extraction_process = models.ForeignKey(
        "customer.DocumentDataExtractionProcess",
        on_delete=models.CASCADE,
        related_name="field_values",
        db_column="extraction_process_id",
    )
    master_field = models.ForeignKey(
        DocumentFieldMasterModel,
        on_delete=models.CASCADE,
        related_name="field_values",
        db_column="master_field_id",
    )

    # ---------------  extracted / final value  ---------------
    extracted_value = models.TextField()
    final_value = models.TextField(
        blank=True,
        help_text="After normalisation / override (what business will consume)",
    )

    # ---------------  scoring & audit  ---------------
    confidence = models.FloatField(
        help_text="OCR / parser confidence", default=0.9
    )
    validator_score = models.FloatField(
        help_text="0-1 score after regex / python validator", default=0
    )
    is_override = models.BooleanField(default=False)
    override_by = models.ForeignKey(
        Role,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    override_comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "document_field_value"
        unique_together = ("extraction_process", "master_field")
        indexes = [
            models.Index(fields=["extraction_process", "master_field"]),
            models.Index(fields=["master_field", "is_override"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.final_value} ({self.extraction_process_id})"
    

    