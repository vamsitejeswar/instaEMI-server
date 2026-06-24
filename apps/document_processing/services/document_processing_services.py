
import requests
from datetime import datetime
from dateutil.parser import parse
from fuzzywuzzy import fuzz
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
import logging
import re
from apps.document_processing.serializers.document_processing_serializers import DocumentFieldValueSerializer
from apps.customer.models.customer_models import DocumentDataExtractionProcess
from apps.document_processing.models.document_processing_models import DocumentFieldValueModel
from django.utils.dateparse import parse_date
from datetime import datetime,timedelta
from django.utils import timezone
from django.db.models import Q
import inspect,logging
logger = logging.getLogger('__name__')

class DocumentDataExtractionProcessService:
    @staticmethod
    def get_all_extraction_processes(
        search=None,
        ordering=None,
        status=None,
        start_date=None,
        end_date=None,
        customer_id=None,
        document_id=None,
        doc_type=None,
        days=None
    ):
        try:
            queryset = DocumentDataExtractionProcess.objects.all()

            # Date filtering logic
            from_date = parse_date(start_date) if start_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__lte=end_date)

            # Status filter
            if status:
                queryset = queryset.filter(processing_status=status)

            # Customer ID filter
            if customer_id:
                queryset = queryset.filter(application_document__customer__customer_id=customer_id)

            # Document ID filter
            if document_id:
                queryset = queryset.filter(application_document__document__customer_document_id=document_id)

            # Document type filter
            if doc_type:
                queryset = queryset.filter(doc_type__iexact=doc_type)

            # Search filter
            if search:
                queryset = queryset.filter(
                    Q(extracted_data_id__icontains=search) |
                    Q(processing_task_id__icontains=search) |
                    Q(doc_type__icontains=search)
                )

            # Ordering
            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            logger.error(f"❌ Error fetching extraction processes: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return DocumentDataExtractionProcess.objects.none()

class DocumentFieldValueService:
    @staticmethod
    def get_all_field_values(
        search=None,
        ordering=None,
        start_date=None,
        end_date=None,
        customer_id=None,
        doc_type=None,
        application_doc_id=None,
        extraction_process_id=None,
        days=None
    ):
        try:
            queryset = DocumentFieldValueModel.objects.all()

            # Date filtering logic
            from_date = parse_date(start_date) if start_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__lte=end_date)

            # Customer ID filter
            if customer_id:
                queryset = queryset.filter(
                    extraction_process__application_document__customer__customer_id=customer_id
                )

            # Document type filter
            if doc_type:
                queryset = queryset.filter(extraction_process__doc_type__iexact=doc_type)

            # Application document ID filter
            if application_doc_id:
                queryset = queryset.filter(
                    extraction_process__application_document__application_doc_id=application_doc_id
                )

            # Extraction process ID filter
            if extraction_process_id:
                queryset = queryset.filter(extraction_process__extracted_data_id=extraction_process_id)

            # Search filter
            if search:
                queryset = queryset.filter(
                    Q(document_field_value_id__icontains=search) |
                    Q(extracted_value__icontains=search) |
                    Q(final_value__icontains=search) |
                    Q(override_comment__icontains=search)
                )

            # Ordering
            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            logger.error(f"❌ Error fetching field values: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return DocumentFieldValueModel.objects.none()

    @staticmethod
    def create_field_value(data):
        try:
            serializer = DocumentFieldValueSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            logger.error(f"❌ Error creating field value: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}


def normalize_name(name: str) -> str:
    """
    Normalize a name by sorting words to handle forename/surname order differences.
    e.g., "SURYA TEJ KANDURI" and "KANDURI SURYA TEJ" become "kanduri surya tej".
    """
    if not name:
        return ""
    # Split by whitespace, remove empty strings, sort, and join
    words = [word.lower() for word in name.strip().split() if word]
    return " ".join(sorted(words))

def normalize_bank_name(bank_name: str) -> str:
    """
    Normalize bank names by removing common suffixes and extra words.
    e.g., "HDFC Bank", "HDFC BANK LTD", "HDFC Bank Limited" → "hdfc"
    """
    if not bank_name:
        return ""
    # Convert to lowercase and remove common suffixes
    bank_name = bank_name.lower().strip()
    # Remove common bank-related suffixes and words
    suffixes = r'\b(ltd|limited|bank|co|corporation|plc|inc)\b'
    bank_name = re.sub(suffixes, '', bank_name, flags=re.IGNORECASE)
    # Remove extra whitespace and return core name
    return " ".join(word for word in bank_name.split() if word)

def compare_document_fields(customer_id: str) -> dict:
    """
    Compare common fields between payslips and bank statement for a given customer ID.
    """
    COMMON_FIELDS = {
        'name': ['name'],
        'amount': ['net pay', 'salary credit month 1', 'salary credit month 2', 'salary credit month 3'],
        'account_number': ['bank account number'],
        'bank_name': ['bank name'],
        'company_name': ['company name'],
    }

    print(f"🚀 STARTING COMPARISON FOR customer_id={customer_id}")

    try:
        # Fetch data from API
        api_url = f"http://192.168.1.66:8001/api/v1/field-values/?customer_id={customer_id}"
        print(f"Fetching: {api_url}")
        response = requests.get(api_url)
        response.raise_for_status()
        data = response.json()

        payslip_data = [item for item in data if item['master_field']['doc_type'] == 'payslip']
        bank_data = [item for item in data if item['master_field']['doc_type'] == 'three_months_bank_statement']

        print(f"✅ Data Loaded: Payslips={len(payslip_data)}, Bank Statement={len(bank_data)}")

        if not payslip_data or not bank_data:
            return {"status": "error", "message": "No data found", "payslip_count": len(payslip_data), "bank_statement_color": len(bank_data)}

        # Step 1: Group payslip fields by salary month
        payslip_by_month = {}
        salary_month_entries = {}

        for item in payslip_data:
            field_name = item['master_field']['name']
            final_value = item['final_value']
            created_at = item['created_at'][:10]  # YYYY-MM-DD

            if field_name == 'salary month':
                try:
                    month_key = parse(final_value, fuzzy=True, default=datetime(2024, 1, 1)).strftime('%Y-%m')
                    salary_month_entries[created_at] = month_key
                    if month_key not in payslip_by_month:
                        payslip_by_month[month_key] = {}
                except Exception as e:
                    print(f"⚠️ Failed to parse salary month '{final_value}': {e}")
                    continue
            else:
                # Find which month this field belongs to by matching created_at
                month_key = None
                for date, mkey in salary_month_entries.items():
                    if abs((datetime.strptime(created_at, '%Y-%m-%d') - 
                            datetime.strptime(date, '%Y-%m-%d')).days) <= 1:
                        month_key = mkey
                        break
                if month_key and final_value:
                    payslip_by_month.setdefault(month_key, {})[field_name] = final_value

        # Step 2: Build bank statement lookup
        bank_values = {}
        for item in bank_data:
            name = item['master_field']['name']
            value = item['final_value']
            if value:
                bank_values[name] = value

        # Step 3: Map salary credits to payslip months based on net pay
        salary_credit_mapping = {}
        credit_fields = ['salary credit month 1', 'salary credit month 2', 'salary credit month 3']
        
        for credit_field in credit_fields:
            if credit_field not in bank_values:
                continue
            credit_amount = float(bank_values[credit_field])
            for month, fields in payslip_by_month.items():
                if 'net pay' in fields:
                    payslip_amount = float(fields['net pay'])
                    if abs(credit_amount - payslip_amount) < 0.01:
                        salary_credit_mapping[credit_field] = month
                        print(f"📅 Mapped {credit_field} ({credit_amount}) → {month}")
                        break

        # Step 4: Compare fields
        results = {
            'matching_fields': [],
            'mismatches': [],
            'missing_values': [],
            'month_wise_results': {},
            'status': 'success'
        }

        def is_fuzzy_match(a: str, b: str, threshold: int = 90) -> bool:
            """
            Perform fuzzy matching on two strings.
            """
            return fuzz.ratio(str(a).lower(), str(b).lower()) >= threshold

        for month, fields in payslip_by_month.items():
            month_result = {'matching': [], 'mismatch': [], 'missing': []}

            # Compare each common field
            for canonical, aliases in COMMON_FIELDS.items():
                payslip_field = None
                bank_field = None
                payslip_val = None
                bank_val = None

                # Find payslip value
                for alias in aliases:
                    if alias in fields:
                        payslip_field = alias
                        payslip_val = fields[alias]
                        break

                # Find bank value
                if canonical == 'amount':
                    for credit_field, mapped_month in salary_credit_mapping.items():
                        if mapped_month == month:
                            bank_field = credit_field
                            bank_val = bank_values.get(credit_field)
                            break
                else:
                    for alias in aliases:
                        if alias in bank_values:
                            bank_field = alias
                            bank_val = bank_values[alias]
                            break

                if payslip_val is not None and bank_val is not None:
                    is_match = False
                    comparison_method = "exact"

                    if canonical == 'amount':
                        try:
                            is_match = abs(float(payslip_val) - float(bank_val)) < 0.01
                            comparison_method = f"numeric (diff: {abs(float(payslip_val) - float(bank_val))})"
                        except ValueError:
                            is_match = str(payslip_val).strip().lower() == str(bank_val).strip().lower()
                    elif canonical == 'name':
                        # Normalize names by sorting words
                        norm_payslip = normalize_name(payslip_val)
                        norm_bank = normalize_name(bank_val)
                        is_match = norm_payslip == norm_bank or is_fuzzy_match(payslip_val, bank_val)
                        comparison_method = "normalized name + fuzzy"
                    elif canonical == 'bank_name':
                        # Normalize bank names by removing suffixes
                        norm_payslip = normalize_bank_name(payslip_val)
                        norm_bank = normalize_bank_name(bank_val)
                        is_match = norm_payslip == norm_bank or is_fuzzy_match(payslip_val, bank_val, threshold=90)
                        comparison_method = "normalized bank name + fuzzy"
                    elif canonical == 'company_name':
                        is_match = is_fuzzy_match(payslip_val, bank_val)
                        comparison_method = "fuzzy"
                    else:
                        is_match = str(payslip_val).strip().lower() == str(bank_val).strip().lower()
                        comparison_method = "exact"

                    entry = {
                        'month': month,
                        'field': canonical,
                        'payslip_field': payslip_field,
                        'bank_field': bank_field,
                        'payslip_value': payslip_val,
                        'bank_value': bank_val,
                        'match': is_match,
                        'comparison_method': comparison_method
                    }
                    if is_match:
                        month_result['matching'].append(entry)
                        results['matching_fields'].append(entry)
                        print(f"✅ Match: {canonical} ({payslip_val} = {bank_val}) in {month}")
                    else:
                        month_result['mismatch'].append(entry)
                        results['mismatches'].append(entry)
                        print(f"❌ Mismatch: {canonical} ({payslip_val} ≠ {bank_val}) in {month}")
                elif payslip_val is not None:
                    month_result['missing'].append({
                        'month': month,
                        'field': canonical,
                        'type': 'bank',
                        'value': payslip_val
                    })
                    results['missing_values'].append({
                        'month': month,
                        'field': canonical,
                        'type': 'bank',
                        'value': payslip_val
                    })
                    print(f"⚠️ Missing bank value for {canonical} in {month}")
                elif bank_val is not None:
                    month_result['missing'].append({
                        'month': month,
                        'field': canonical,
                        'type': 'payslip',
                        'value': bank_val
                    })
                    results['missing_values'].append({
                        'month': month,
                        'field': canonical,
                        'type': 'payslip',
                        'value': bank_val
                    })
                    print(f"⚠️ Missing payslip value for {canonical} in {month}")

            results['month_wise_results'][month] = month_result

        print(f"🎉 COMPARISON COMPLETED: Matches={len(results['matching_fields'])}, Mismatches={len(results['mismatches'])}, Missing={len(results['missing_values'])}")
        return results

    except requests.exceptions.RequestException as e:
        logger.error(f"API error: {str(e)}")
        return {"status": "error", "message": f"Failed to fetch data from API: {str(e)}"}
    except Exception as e:
        logger.error(f"Comparison error: {str(e)}")
        return {"status": "error", "message": f"Comparison failed: {str(e)}"}