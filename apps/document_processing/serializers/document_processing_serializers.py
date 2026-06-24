from rest_framework import serializers
from apps.customer.models.customer_models import (
    DocumentDataExtractionProcess, 
    ApplicationDocuments,
    DocumentDataExtractionLogModel,
)
from apps.document_processing.models.document_processing_models import (
    DocumentFieldMasterModel,
    DocumentFieldValueModel
)

class DocumentDataExtractionLogSerializer(serializers.ModelSerializer):
    modified_by_role_name = serializers.CharField(
        source='modified_by_role.role_name', 
        read_only=True
    )
    
    class Meta:
        model = DocumentDataExtractionLogModel
        fields = [
            'log_id',
            'extraction_process',
            'old_raw_extracted_data',
            'old_processing_status',
            'old_structured_data',
            'change_reason',
            'modified_by',
            'modified_by_role',
            'modified_by_role_name',
            'created_at',
            'metadata'
        ]
        read_only_fields = fields


# Update existing serializer to include logs
class DocumentDataExtractionProcessSerializer(serializers.ModelSerializer):
    extraction_logs = DocumentDataExtractionLogSerializer(many=True, read_only=True)
    
    class Meta:
        model = DocumentDataExtractionProcess
        fields = '__all__'

class DocumentDataExtractionProcessSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentDataExtractionProcess
        fields = [
            'extracted_data_id',
            'application_document',
            'raw_extracted_data',
            'processed',
            'tests_data',
            'processing_status',
            'processing_task_id',
            'processing_started_at',
            'processing_completed_at',
            'processing_error',
            'retry_count',
            'structured_data',
            'doc_type',
            'created_at',
            'updated_at'
        ]


class DocumentFieldValueSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentFieldValueModel
        fields = [
            'document_field_value_id',
            'extraction_process',
            'master_field',
            'extracted_value',
            'final_value',
            'confidence',
            'validator_score',
            'is_override',
            'override_by',
            'override_comment',
            'created_at',
            'updated_at'
        ]

# # New serializer for READ operations with extraction status
# class ApplicationDocumentsDetailSerializer(serializers.ModelSerializer):
#     """Use this for GET/LIST operations to include extraction status"""
#     document_type = serializers.CharField(
#         source='document.customer_document_type', 
#         read_only=True
#     )
#     document_url = serializers.SerializerMethodField()
#     document_extension = serializers.CharField(
#         source='document.customer_document_extention_type',
#         read_only=True
#     )
#     extraction_status = serializers.SerializerMethodField()

#     class Meta:
#         model = ApplicationDocuments
#         fields = [
#             'application_doc_id',
#             'application',
#             'customer',
#             'document',
#             'status',
#             'all_documents_uploaded',
#             'document_type',
#             'document_url',
#             'document_extension',
#             'extraction_status',
#             'created_at',
#             'updated_at'
#         ]
#         read_only_fields = ['created_at', 'updated_at']

#     def get_document_url(self, obj):
#         """Safely get document URL"""
#         try:
#             if obj.document and obj.document.customer_document_url:
#                 return obj.document.customer_document_url.url
#         except Exception:
#             pass
#         return None

#     def get_extraction_status(self, obj):
#         """Get latest extraction process status"""
#         try:
#             latest_extraction = obj.extraction_processes.order_by('-created_at').first()
#             if latest_extraction:
#                 return {
#                     'extracted_data_id': str(latest_extraction.extracted_data_id),
#                     'status': latest_extraction.processing_status,
#                     'processed': latest_extraction.processed,
#                     'task_id': latest_extraction.processing_task_id,
#                     'started_at': latest_extraction.processing_started_at,
#                     'completed_at': latest_extraction.processing_completed_at,
#                     'error': latest_extraction.processing_error,
#                     'retry_count': latest_extraction.retry_count
#                 }
#         except Exception as e:
#             return {'error': str(e)}
#         return None


# class DocumentDataExtractionProcessSerializer(serializers.ModelSerializer):
#     document_type = serializers.CharField(
#         source='application_document.document.customer_document_type',
#         read_only=True
#     )
#     application_id = serializers.CharField(
#         source='application_document.application.application_id',
#         read_only=True
#     )
    
#     class Meta:
#         model = DocumentDataExtractionProcess
#         fields = [
#             'extracted_data_id',
#             'application_document',
#             'application_id',
#             'document_type',
#             'raw_extracted_data',
#             'processed',
#             'processing_status',
#             'processing_task_id',
#             'processing_started_at',
#             'processing_completed_at',
#             'processing_error',
#             'retry_count',
#             'structured_data',
#             'created_at',
#             'updated_at'
#         ]
#         read_only_fields = [
#             'extracted_data_id',
#             'processing_started_at',
#             'processing_completed_at',
#             'created_at',
#             'updated_at'
#         ]



class DocumentFieldMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentFieldMasterModel
        fields = ['name','doc_type']


class DocumentFieldValueSerializer(serializers.ModelSerializer):
    master_field = DocumentFieldMasterSerializer(read_only=True)
    is_valid = serializers.SerializerMethodField()
    
    class Meta:
        model = DocumentFieldValueModel
        fields = [
            'document_field_value_id',
            'extraction_process',
            'master_field',
            'extracted_value',
            'final_value',
            'confidence',
            'validator_score',
            'is_override',
            'override_by',
            'override_comment',
            'is_valid',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['document_field_value_id', 'created_at', 'updated_at']
    
    def get_is_valid(self, obj):
        schema = obj.master_field.validation_schema
        threshold = schema.get('confidence_threshold', 0.75)
        return (obj.validator_score >= threshold) or obj.is_override


class ValidationSummarySerializer(serializers.Serializer):
    total_fields = serializers.IntegerField()
    valid_fields = serializers.IntegerField()
    invalid_fields = serializers.IntegerField()
    mandatory_fields = serializers.IntegerField()
    mandatory_valid = serializers.IntegerField()
    validation_percentage = serializers.FloatField()
    is_complete = serializers.BooleanField()


class ExtractionProcessDetailSerializer(serializers.ModelSerializer):
    # field_values = DocumentFieldValueSerializer(many=True, read_only=True)
    # validation_summary = serializers.SerializerMethodField()
    
    class Meta:
        model = DocumentDataExtractionProcess
        fields = '__all__'
    
    # def get_validation_summary(self, obj):
    #     from apps.document_processing.validators import DocumentValidationService
    #     summary = DocumentValidationService.get_validation_summary(obj)
    #     return ValidationSummarySerializer(summary).data