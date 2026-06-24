# apps/document_processing/validators.py

import re
import logging
from datetime import datetime
from typing import Dict, Any, List, Tuple
from django.db import transaction
from apps.document_processing.models.document_processing_models import (
    DocumentFieldMasterModel,
    DocumentFieldValueModel
)
from apps.customer.models.customer_models import DocumentDataExtractionProcess

logger = logging.getLogger('document_validation')


class FieldValidator:
    """Validates extracted field values against master rules"""
    
    @staticmethod
    def validate_regex(value: str, pattern: str) -> Tuple[bool, float]:
        """Validate value against regex pattern"""
        try:
            if not pattern:
                return True, 1.0
            
            match = re.match(pattern, str(value))
            return bool(match), 1.0 if match else 0.0
        except Exception as e:
            logger.error(f"[REGEX VALIDATION ERROR] {e}")
            return False, 0.0
    
    @staticmethod
    def validate_length(value: str, min_len: int = None, max_len: int = None) -> Tuple[bool, float]:
        """Validate string length"""
        try:
            length = len(str(value))
            
            if min_len and length < min_len:
                return False, 0.0
            
            if max_len and length > max_len:
                return False, 0.0
            
            return True, 1.0
        except Exception as e:
            logger.error(f"[LENGTH VALIDATION ERROR] {e}")
            return False, 0.0
    
    @staticmethod
    def validate_number(value: Any, min_val: float = None, max_val: float = None) -> Tuple[bool, float]:
        """Validate numeric value"""
        try:
            num_value = float(str(value).replace(',', ''))
            
            if min_val is not None and num_value < min_val:
                return False, 0.0
            
            if max_val is not None and num_value > max_val:
                return False, 0.0
            
            return True, 1.0
        except (ValueError, TypeError) as e:
            logger.error(f"[NUMBER VALIDATION ERROR] {e}")
            return False, 0.0
    
    @staticmethod
    def validate_date(value: str, date_format: str = "%d/%m/%Y", alternate_formats: List[str] = None) -> Tuple[bool, float]:
        """Validate date format"""
        try:
            # Try primary format
            try:
                datetime.strptime(str(value), date_format)
                return True, 1.0
            except ValueError:
                pass
            
            # Try alternate formats
            if alternate_formats:
                for fmt in alternate_formats:
                    try:
                        datetime.strptime(str(value), fmt)
                        return True, 0.9  # Slightly lower score for alternate format
                    except ValueError:
                        continue
            
            return False, 0.0
        except Exception as e:
            logger.error(f"[DATE VALIDATION ERROR] {e}")
            return False, 0.0
    
    @staticmethod
    def validate_field(value: Any, master_field: DocumentFieldMasterModel) -> Tuple[bool, float]:
        """
        Validate a field value against master field rules
        Returns: (is_valid, validator_score)
        """
        try:
            schema = master_field.validation_schema
            data_type = master_field.data_type
            
            # Start with base score
            total_score = 1.0
            validations_passed = 0
            total_validations = 0
            
            # String validations
            if data_type == 'string':
                # Regex validation
                if 'regex' in schema:
                    total_validations += 1
                    is_valid, score = FieldValidator.validate_regex(value, schema['regex'])
                    if is_valid:
                        validations_passed += 1
                    total_score *= score
                
                # Length validation
                if 'min_length' in schema or 'max_length' in schema:
                    total_validations += 1
                    is_valid, score = FieldValidator.validate_length(
                        value,
                        schema.get('min_length'),
                        schema.get('max_length')
                    )
                    if is_valid:
                        validations_passed += 1
                    total_score *= score
            
            # Number validations
            elif data_type == 'number':
                total_validations += 1
                is_valid, score = FieldValidator.validate_number(
                    value,
                    schema.get('min_value'),
                    schema.get('max_value')
                )
                if is_valid:
                    validations_passed += 1
                total_score *= score
            
            # Date validations
            elif data_type == 'date':
                total_validations += 1
                is_valid, score = FieldValidator.validate_date(
                    value,
                    schema.get('date_format', '%d/%m/%Y'),
                    schema.get('alternate_formats', [])
                )
                if is_valid:
                    validations_passed += 1
                total_score *= score
            
            # Boolean validation
            elif data_type == 'bool':
                total_validations += 1
                if str(value).lower() in ['true', 'false', '1', '0', 'yes', 'no']:
                    validations_passed += 1
                    total_score = 1.0
                else:
                    total_score = 0.0
            
            # Check confidence threshold
            confidence_threshold = schema.get('confidence_threshold', 0.75)
            is_valid = total_score >= confidence_threshold
            
            logger.info(
                f"[VALIDATION] Field '{master_field.name}': "
                f"score={total_score:.2f}, threshold={confidence_threshold}, "
                f"passed={validations_passed}/{total_validations}"
            )
            
            return is_valid, total_score
            
        except Exception as e:
            logger.error(f"[FIELD VALIDATION ERROR] {e}", exc_info=True)
            return False, 0.0


class DocumentValidationService:
    """Service to validate extracted document data"""
    
    @staticmethod
    def extract_field_from_structured_data(structured_data: Dict, field_key: str) -> Any:
        """
        Extract field value from structured data
        Handles nested structures and various naming conventions
        """
        if not structured_data:
            return None
        
        # Direct key match
        if field_key in structured_data:
            return structured_data[field_key]
        
        # Try with spaces replaced by underscores
        normalized_key = field_key.replace(' ', '_').lower()
        
        for key, value in structured_data.items():
            if key.replace(' ', '_').lower() == normalized_key:
                return value
        
        # Try fuzzy matching (for payslip fields)
        field_mappings = {
            'first_name': ['first_name', 'firstname', 'first name', 'employee_first_name'],
            'last_name': ['last_name', 'lastname', 'last name', 'employee_last_name'],
            'pan_number': ['pan_number', 'pan', 'pan_no', 'pancard'],
            'gross_salary': ['gross_salary', 'gross', 'gross_pay', 'total_earnings'],
            'net_salary': ['net_salary', 'net_pay', 'net_paid', 'take_home'],
            'company_name': ['company_name', 'company', 'employer', 'organization'],
            'designation': ['designation', 'position', 'role', 'job_title'],
            'salary_month': ['salary_month', 'month', 'pay_period', 'period'],
        }
        
        # Check mappings
        for standard_key, aliases in field_mappings.items():
            if field_key.lower() in aliases or normalized_key in aliases:
                for alias in aliases:
                    if alias in structured_data:
                        return structured_data[alias]
        
        return None
    
    @staticmethod
    def create_field_values(extraction_process: DocumentDataExtractionProcess, structured_data: Dict) -> int:
        """
        Create DocumentFieldValue records from structured data
        Returns: number of fields created
        """
        try:
            doc_type = extraction_process.doc_type
            
            if not doc_type:
                logger.error(
                    f"[VALIDATION] No doc_type for extraction process "
                    f"{extraction_process.extracted_data_id}"
                )
                return 0
            
            # Get all master fields for this doc_type
            master_fields = DocumentFieldMasterModel.objects.filter(
                doc_type=doc_type
            ).order_by('order_weight')
            
            if not master_fields.exists():
                logger.warning(
                    f"[VALIDATION] No master fields found for doc_type '{doc_type}'"
                )
                return 0
            
            logger.info(
                f"[VALIDATION] Found {master_fields.count()} master fields "
                f"for doc_type '{doc_type}'"
            )
            
            created_count = 0
            
            with transaction.atomic():
                for master_field in master_fields:
                    # Extract value from structured data
                    extracted_value = DocumentValidationService.extract_field_from_structured_data(
                        structured_data,
                        master_field.name
                    )
                    
                    # Skip if no value found and field is not mandatory
                    if extracted_value is None:
                        if master_field.is_mandatory:
                            logger.warning(
                                f"[VALIDATION] Mandatory field '{master_field.name}' "
                                f"not found in structured data"
                            )
                            # Create with empty value for mandatory fields
                            extracted_value = ""
                        else:
                            logger.debug(
                                f"[VALIDATION] Optional field '{master_field.name}' "
                                f"not found, skipping"
                            )
                            continue
                    
                    # Validate the field
                    is_valid, validator_score = FieldValidator.validate_field(
                        extracted_value,
                        master_field
                    )
                    
                    # Create or update field value
                    field_value, created = DocumentFieldValueModel.objects.update_or_create(
                        extraction_process=extraction_process,
                        master_field=master_field,
                        defaults={
                            'extracted_value': str(extracted_value),
                            'final_value': str(extracted_value),
                            'confidence': 0.9,  # Default OCR confidence
                            'validator_score': validator_score,
                            'is_override': False,
                        }
                    )
                    
                    if created:
                        created_count += 1
                        logger.info(
                            f"[VALIDATION] Created field value for '{master_field.name}': "
                            f"value='{extracted_value}', score={validator_score:.2f}, "
                            f"valid={is_valid}"
                        )
                    else:
                        logger.info(
                            f"[VALIDATION] Updated field value for '{master_field.name}'"
                        )
            
            logger.info(
                f"[VALIDATION] Created/updated {created_count} field values "
                f"for extraction process {extraction_process.extracted_data_id}"
            )
            
            return created_count
            
        except Exception as e:
            logger.error(
                f"[VALIDATION ERROR] Failed to create field values: {e}",
                exc_info=True
            )
            return 0
    
    @staticmethod
    def get_validation_summary(extraction_process: DocumentDataExtractionProcess) -> Dict:
        """Get validation summary for an extraction process"""
        try:
            field_values = DocumentFieldValueModel.objects.filter(
                extraction_process=extraction_process
            ).select_related('master_field')
            
            total_fields = field_values.count()
            valid_fields = sum(1 for fv in field_values if fv.validator_score >= 
                             fv.master_field.validation_schema.get('confidence_threshold', 0.75))
            invalid_fields = total_fields - valid_fields
            
            mandatory_fields = field_values.filter(master_field__is_mandatory=True)
            mandatory_valid = sum(1 for fv in mandatory_fields if fv.validator_score >= 
                                fv.master_field.validation_schema.get('confidence_threshold', 0.75))
            
            return {
                'total_fields': total_fields,
                'valid_fields': valid_fields,
                'invalid_fields': invalid_fields,
                'mandatory_fields': mandatory_fields.count(),
                'mandatory_valid': mandatory_valid,
                'validation_percentage': (valid_fields / total_fields * 100) if total_fields > 0 else 0,
                'is_complete': mandatory_valid == mandatory_fields.count(),
            }
            
        except Exception as e:
            logger.error(f"[VALIDATION SUMMARY ERROR] {e}", exc_info=True)
            return {}