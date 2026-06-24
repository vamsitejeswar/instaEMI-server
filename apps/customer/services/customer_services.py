import inspect,requests

from django.core.exceptions import ObjectDoesNotExist

from django.core.exceptions import ValidationError


from apps.customer.serializers.customer_serializer import (
    CustomerDocumentSerializer,
    CustomerAppliedBanksSerializer,
    CustomerProfileSerializer,
    GetCustomerProfileSerializer,
    ApplicationDocumentsSerializer,
    CustomerApplicationsSerializer,
    CustomerApplicationsSerializerUpdate,
    GetCustomerAppliedBanksForApplicationsListSerializer,
    
    ContactUsSerializer,
    GetApplicationDocumentsSerializer    ,
    

)
from django.core.cache import cache

from rest_framework import serializers
from apps.authentication.serializers.authentication_serializer import CustomerCreateByRoleSerializer
from apps.customer.models.customer_models import (
     
    CustomerDocument,Customer,
    ApplicationDocuments,CustomerDocumentLog,
    CustomerCibilAssets,
    CustomerClientKeyJunctionModel,    
    DocumentProcessingTracking,
    CustomerDocumentsThroughLoanAdvisor,
    CustomerApplicationsModel,
    ApplicationStatusHistoryModel,
    CustomerAppliedBanksModel,



)


from django.db import transaction

from django.core.files.storage import default_storage
from django.db.models import Q
from dateutil.parser import parse


from apps.authentication.models.user_model import Role



from apps.admins.models.admin_models import  (
    AdminProductMasterModel,AdminCompanyModel,AdminCompanyProductJunctionModel,
    AdminAgeRequirementModel,AdminExperienceJunctionModel,TenureJunctionModel,
    AdminRateOfInterestJunctionModel,
    AdminFinancialInstitutionModel,
    AdminBankProductsModel,
    AdminRateOfInterestModel,
    Cards,
    ContactUsModel,
    AdminFOIRModel,
    AdminBankProductCategoryModel,
    AdminSalaryIncomeNormsModel,
    CibilWithdrawalRequest
)
from apps.admins.serializers.admin_serializers import GetDistrictSerializer
from apps.process_associate.models.process_associate_models import ProcessAssociatePersonalInfo,ProcessAssociateWorkInfo
from apps.loan_advisor.models.loan_advisor_models import LoanAdvisorPersonalInfo,LoanAdvisorWorkInfo
from apps.bank_coordinator.models.bank_coordinator_models import BankCoordinatorPersonalInfo,BankCoordinatorWorkInfo
from apps.national_sales_manager.models.national_sales_manager_models import NationalSalesManagerPersonalInfo,NationalSalesManagerWorkInfo

from django.utils.dateparse import parse_date
from datetime import date, datetime
import logging,os,math,uuid
from datetime import timedelta,date
from django.utils import timezone
from django.utils.timezone import now
from typing import Dict,Optional
from apps.customer.utils import UserUtilityService


from apps.customer.utils import (
    get_past_three_months_payslips,
    UnifiedDocumentProcessingUtility
)
from apps.customer.services.bankstatement_salaried_algorithm import analyze_bank_statement_json
# from apps.document_processing.utils import queue_document_processing

from apps.cibil_integration.serializers.cibil_integration_serializers import (
    GetCustomerCibilAssetsForProfileSerializer,
)
from apps.cibil_integration.services.cibil_integration_services import (
    CibilIntegrationService,CustomerCibilAssetsService
)
from apps.customer.services.cibil_score_analytics_algorithm import CIBILRiskAnalyzer
from fuzzywuzzy import fuzz

logger = logging.getLogger(__name__)


class CustomerDocumentService:

    @staticmethod
    def get_all_documents(search=None, ordering=None,customer_id=None):
        try:
            queryset = CustomerDocument.objects.all()
            if search:
                queryset = queryset.filter(customer_document_type__icontains=search)
            if ordering:
                queryset = queryset.order_by(ordering)
            if customer_id:
                queryset = queryset.filter(customer__customer_id=customer_id)
            return queryset
        except Exception as e:
            logger.error(f"Error fetching customer documents: {e}")
            return CustomerDocument.objects.none()

    @staticmethod
    def get_document_by_id(document_id):
        try:
            instance = CustomerDocument.objects.get(customer_document_id=document_id)
            try:
                serializer = CustomerDocumentSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except CustomerDocument.DoesNotExist:
            return {"status": "error", "message": "Customer document not found"}
        

# -------------------------------------------------------------------- newly modified created/update methods for documents -----------------------------
    
    @staticmethod
    def create_documents(application_id, files, already_processed=False):
        """
        Creates customer and application documents.
        If already_processed=True, only links and skips OCR processing.
        """
        try:
            created_documents = []
            created_application_documents = []

            with transaction.atomic():
                # Fetch application
                logger.info(f"Fetching application with ID: {application_id}")
                try:
                    application = CustomerApplicationsModel.objects.get(application_id=application_id)
                except CustomerApplicationsModel.DoesNotExist:
                    logger.error(f"Invalid application_id: {application_id}")
                    return {"status": "error", "message": "Invalid application_id"}

                if not application.customer_id:
                    logger.error(f"Application {application_id} has no linked customer")
                    return {"status": "error", "message": "Application has no linked customer"}

                customer = application.customer_id
                # Get company_name from application
                company_name = application.current_company or application.other_current_company

                valid_static_types = list(dict(CustomerDocument.DocumentChoices.choices).keys())
                dynamic_payslip_keys = get_past_three_months_payslips()

                # Process uploaded files
                for doc_type in files:
                    if doc_type not in valid_static_types and doc_type not in dynamic_payslip_keys:
                        logger.warning(f"Skipping invalid document type: {doc_type}")
                        continue

                    if hasattr(files, "getlist"):
                        file_list = files.getlist(doc_type)
                    else:
                        file_list = files.get(doc_type, [])

                    if not file_list:
                        continue

                    for file_obj in file_list:
                        if not hasattr(file_obj, 'name') or not file_obj.name:
                            logger.error(f"File object has no name for type {doc_type}")
                            continue

                        filename = file_obj.name
                        ext = os.path.splitext(filename)[1].lstrip(".").lower()

                        if not ext:
                            logger.error(f"File '{filename}' has no extension for type {doc_type}")
                            continue

                        valid_extensions = ['jpg', 'jpeg', 'png', 'pdf']
                        if ext not in valid_extensions:
                            logger.error(f"Invalid extension '{ext}' for {filename}")
                            continue

                        logger.info(f"Processing file: {filename}, type: {doc_type}, ext: {ext}")

                        # ✅ STEP 1: Create CustomerDocument
                        document_data = {
                            "customer_document_id": str(uuid.uuid4()),
                            "customer": customer.customer_id,
                            "customer_document_type": doc_type,
                            "customer_document_extention_type": ext,
                        }

                        serializer = CustomerDocumentSerializer(data=document_data)
                        if not serializer.is_valid():
                            logger.error(f"Document serialization error for {filename}: {serializer.errors}")
                            continue

                        document = serializer.save()
                        logger.info(f"Created CustomerDocument {document.customer_document_id}")

                        # ✅ STEP 2: Create ApplicationDocument
                        app_doc_data = {
                            "application_doc_id": str(uuid.uuid4()),
                            "application": application.application_id,
                            "customer": customer.customer_id,
                            "document": document.customer_document_id,
                            "status": ApplicationDocuments.StatusChoices.PENDING,
                            "all_documents_uploaded": False,
                        }

                        app_doc_serializer = ApplicationDocumentsSerializer(data=app_doc_data)
                        if not app_doc_serializer.is_valid():
                            logger.error(f"ApplicationDocument serialization error: {app_doc_serializer.errors}")
                            continue

                        app_doc_serializer.save()
                        logger.info(f"Linked document {document.customer_document_id} to application {application.application_id}")

                        # ✅ STEP 3: Save file
                        document.save_uploaded_file(file_obj)

                        created_documents.append(document)
                        created_application_documents.append(app_doc_serializer.data)

                if not created_documents:
                    return {
                        "status": "error",
                        "message": "No valid documents were uploaded. Check file extensions."
                    }

                # ✅ STEP 4: Skip or run processing
                if already_processed:
                    logger.info("Skipping OCR processing (already_processed=True)")
                    return {
                        "status": "success",
                        "message": (
                            f"Documents linked successfully to customer and application. "
                            f"Skipped OCR since already processed externally."
                        ),
                        "data": created_application_documents
                    }

                # ✅ STEP 5: Normal OCR flow
                required_docs = [
                    CustomerDocument.DocumentChoices.PANCARD,
                    CustomerDocument.DocumentChoices.AADHARCARDFRONT,
                    CustomerDocument.DocumentChoices.AADHARCARDBACK,
                ]
                required_docs.extend(dynamic_payslip_keys)

                uploaded_types = {doc.customer_document_type for doc in created_documents}
                all_required_uploaded = all(doc_type in uploaded_types for doc_type in required_docs)

                if all_required_uploaded:
                    ApplicationDocuments.objects.filter(application=application).update(all_documents_uploaded=True)

                # ✅ Unified Utility Integration
                # Pass company_name for bank statements
                for doc in created_documents:
                    doc_company_name = company_name if doc.customer_document_type.lower() == 'bank_statement' else None
                    UnifiedDocumentProcessingUtility.process_documents(
                        documents=[doc],
                        customer_id=customer.customer_id,
                        application_id=application.application_id,
                        is_advisor=False,
                        company_name=doc_company_name,
                    )

                return {
                    "status": "success",
                    "message": (
                        f"Successfully uploaded {len(created_documents)} documents. "
                        f"Document processing started."
                    ),
                    "data": created_application_documents
                }

        except Exception as e:
            logger.error(f"Error creating documents: {str(e)}", exc_info=True)
            return {"status": "error", "message": str(e)}

    
    
    # ---------------------------------------------------------------------- #
    @staticmethod
    def update_document(document_id, file_obj, status_data=None, user_id=None, role_id=None):
        """
        Update existing document and trigger re-processing if needed.
        Creates CustomerDocumentLog for audit trail.
        """
        try:
            with transaction.atomic():
                # Fetch document with lock
                try:
                    document = CustomerDocument.objects.select_for_update().get(
                        customer_document_id=document_id
                    )
                except CustomerDocument.DoesNotExist:
                    logger.error(f"Document {document_id} not found")
                    return {"status": "error", "message": "Document not found"}

                # Fetch application to get company_name
                app_doc = ApplicationDocuments.objects.filter(document=document).first()
                company_name = None
                if app_doc and document.customer_document_type.lower() == 'bank_statement':
                    application = app_doc.application
                    company_name = application.current_company or application.other_current_company

                # Validate file extension if file is provided
                if file_obj:
                    filename = file_obj.name
                    ext = os.path.splitext(filename)[1].lstrip(".").lower()
                    valid_extensions = ['jpg', 'jpeg', 'png', 'pdf']

                    if ext not in valid_extensions:
                        return {
                            "status": "error",
                            "message": f"Invalid file extension. Allowed: {', '.join(valid_extensions)}"
                        }

                    # Delete old file
                    if document.customer_document_url:
                        old_path = document.customer_document_url.name
                        if default_storage.exists(old_path):
                            try:
                                default_storage.delete(old_path)
                                logger.info(f"Deleted old file: {old_path}")
                            except Exception as e:
                                logger.warning(f"Failed to delete old file: {e}")

                    # Update document fields
                    document.customer_document_extention_type = ext
                    document.save_uploaded_file(file_obj)
                else:
                    document.save()

                # Update ApplicationDocuments status if provided
                if status_data:
                    try:
                        app_doc = ApplicationDocuments.objects.get(document=document)
                        app_doc._modified_by_temp = user_id or 'system'
                        app_doc._modification_reason_temp = ""
                        app_doc._role_id_temp = role_id

                        serializer = ApplicationDocumentsSerializer(
                            app_doc,
                            data={'status': status_data},
                            partial=True
                        )

                        if serializer.is_valid():
                            serializer.save()
                            logger.info(f"Updated status for ApplicationDocuments: {status_data}")
                        else:
                            logger.error(f"Serializer validation failed: {serializer.errors}")
                            return {"status": "error", "message": f"Validation failed: {serializer.errors}"}

                    except ApplicationDocuments.DoesNotExist:
                        logger.warning(f"ApplicationDocuments not found for document {document_id}")
                        return {"status": "error", "message": "Application document not found"}

                # Create CustomerDocumentLog for audit if status_data is provided
                if status_data:
                    try:
                        if not app_doc:
                            app_doc = ApplicationDocuments.objects.get(document=document)

                        role_instance = None
                        if role_id:
                            from apps.customer.models.customer_models import Role
                            try:
                                role_instance = Role.objects.get(role_id=role_id)
                            except Role.DoesNotExist:
                                logger.warning(f"Role {role_id} not found")

                        doc_log = CustomerDocumentLog.objects.create(
                            log_id=uuid.uuid4(),
                            application_document=app_doc,
                            role=role_instance,
                            modified_by=user_id or 'system'
                        )

                        document._customer_document_log_id = doc_log.log_id
                        logger.info(f"Created CustomerDocumentLog: {doc_log.log_id}")

                    except ApplicationDocuments.DoesNotExist:
                        logger.warning(
                            f"ApplicationDocuments not found for document {document_id}"
                        )

                # ✅ Unified Utility Integration
                UnifiedDocumentProcessingUtility.process_documents(
                    documents=[document],
                    customer_id=document.customer.customer_id,
                    application_id=app_doc.application.application_id if app_doc else None,
                    is_advisor=False,
                    company_name=company_name,
                )

                serializer = CustomerDocumentSerializer(document)
                return {
                    "status": "success",
                    "message": "Document updated and queued for re-processing",
                    "data": serializer.data
                }

        except Exception as e:
            logger.error(f"Error updating document: {str(e)}", exc_info=True)
            return {"status": "error", "message": str(e)}

 ## ------------------------------------------this is old working code changing create and update methods of customer documents to call uniqueutility class to process the documents ----------------
    
    
    
    
    
    # @staticmethod
    # def create_documents(application_id, files, already_processed=False):
    #     """
    #     Creates customer and application documents.
    #     If already_processed=True, only links and skips OCR processing.
    #     """
    #     try:
    #         created_documents = []
    #         created_application_documents = []

    #         with transaction.atomic():
    #             # Fetch application
    #             logger.info(f"Fetching application with ID: {application_id}")
    #             try:
    #                 application = CustomerApplicationsModel.objects.get(application_id=application_id)
    #             except CustomerApplicationsModel.DoesNotExist:
    #                 logger.error(f"Invalid application_id: {application_id}")
    #                 return {"status": "error", "message": "Invalid application_id"}

    #             if not application.customer_id:
    #                 logger.error(f"Application {application_id} has no linked customer")
    #                 return {"status": "error", "message": "Application has no linked customer"}

    #             customer = application.customer_id

    #             valid_static_types = list(dict(CustomerDocument.DocumentChoices.choices).keys())
    #             dynamic_payslip_keys = get_past_three_months_payslips()

    #             # Process uploaded files
    #             for doc_type in files:
    #                 if doc_type not in valid_static_types and doc_type not in dynamic_payslip_keys:
    #                     logger.warning(f"Skipping invalid document type: {doc_type}")
    #                     continue

    #                 if hasattr(files, "getlist"):
    #                     file_list = files.getlist(doc_type)
    #                 else:
    #                     file_list = files.get(doc_type, [])

                        
    #                 if not file_list:
    #                     continue

    #                 for file_obj in file_list:
    #                     if not hasattr(file_obj, 'name') or not file_obj.name:
    #                         logger.error(f"File object has no name for type {doc_type}")
    #                         continue

    #                     filename = file_obj.name
    #                     ext = os.path.splitext(filename)[1].lstrip(".").lower()

    #                     if not ext:
    #                         logger.error(f"File '{filename}' has no extension for type {doc_type}")
    #                         continue

    #                     valid_extensions = ['jpg', 'jpeg', 'png', 'pdf']
    #                     if ext not in valid_extensions:
    #                         logger.error(f"Invalid extension '{ext}' for {filename}")
    #                         continue

    #                     logger.info(f"Processing file: {filename}, type: {doc_type}, ext: {ext}")

    #                     # ✅ STEP 1: Create CustomerDocument
    #                     document_data = {
    #                         "customer_document_id": str(uuid.uuid4()),
    #                         "customer": customer.customer_id,
    #                         "customer_document_type": doc_type,
    #                         "customer_document_extention_type": ext,
    #                     }

    #                     serializer = CustomerDocumentSerializer(data=document_data)
    #                     if not serializer.is_valid():
    #                         logger.error(f"Document serialization error for {filename}: {serializer.errors}")
    #                         continue

    #                     document = serializer.save()
    #                     logger.info(f"Created CustomerDocument {document.customer_document_id}")

    #                     # ✅ STEP 2: Create ApplicationDocument
    #                     app_doc_data = {
    #                         "application_doc_id": str(uuid.uuid4()),
    #                         "application": application.application_id,
    #                         "customer": customer.customer_id,
    #                         "document": document.customer_document_id,
    #                         "status": ApplicationDocuments.StatusChoices.PENDING,
    #                         "all_documents_uploaded": False
    #                     }

    #                     app_doc_serializer = ApplicationDocumentsSerializer(data=app_doc_data)
    #                     if not app_doc_serializer.is_valid():
    #                         logger.error(f"ApplicationDocument serialization error: {app_doc_serializer.errors}")
    #                         continue

    #                     app_doc_serializer.save()
    #                     logger.info(f"Linked document {document.customer_document_id} to application {application.application_id}")

    #                     # ✅ STEP 3: Save file
    #                     document.save_uploaded_file(file_obj)

    #                     created_documents.append(document)
    #                     created_application_documents.append(app_doc_serializer.data)

    #             if not created_documents:
    #                 return {
    #                     "status": "error",
    #                     "message": "No valid documents were uploaded. Check file extensions."
    #                 }

    #             # ✅ STEP 4: Skip or run processing
    #             if already_processed:
    #                 logger.info("Skipping OCR processing (already_processed=True)")
    #                 return {
    #                     "status": "success",
    #                     "message": (
    #                         f"Documents linked successfully to customer and application. "
    #                         f"Skipped OCR since already processed externally."
    #                     ),
    #                     "data": created_application_documents
    #                 }

    #             # ✅ STEP 5: Normal OCR flow
    #             required_docs = [
    #                 CustomerDocument.DocumentChoices.PANCARD,
    #                 CustomerDocument.DocumentChoices.AADHARCARDFRONT,
    #                 CustomerDocument.DocumentChoices.AADHARCARDBACK,
    #             ]
    #             required_docs.extend(dynamic_payslip_keys)

    #             uploaded_types = {doc.customer_document_type for doc in created_documents}
    #             all_required_uploaded = all(doc_type in uploaded_types for doc_type in required_docs)

    #             if all_required_uploaded:
    #                 ApplicationDocuments.objects.filter(application=application).update(all_documents_uploaded=True)

    #             DocumentProcessingUtility.process_documents(created_documents)

    #             return {
    #                 "status": "success",
    #                 "message": (
    #                     f"Successfully uploaded {len(created_documents)} documents. "
    #                     f"OCR processing started."
    #                 ),
    #                 "data": created_application_documents
    #             }

    #     except Exception as e:
    #         logger.error(f"Error creating documents: {str(e)}", exc_info=True)
    #         return {"status": "error", "message": str(e)}
    
    # @staticmethod
    # def update_document(document_id, file_obj, status_data=None, user_id=None, role_id=None):
    #     """
    #     Update existing document and trigger re-processing if needed.
    #     Creates CustomerDocumentLog for audit trail.
    #     """
    #     try:
    #         with transaction.atomic():
    #             # Fetch document with lock
    #             try:
    #                 document = CustomerDocument.objects.select_for_update().get(
    #                     customer_document_id=document_id
    #                 )
    #             except CustomerDocument.DoesNotExist:
    #                 logger.error(f"Document {document_id} not found")
    #                 return {"status": "error", "message": "Document not found"}

    #             # Validate file extension if file is provided
    #             if file_obj:
    #                 filename = file_obj.name
    #                 ext = os.path.splitext(filename)[1].lstrip(".").lower()
    #                 valid_extensions = ['jpg', 'jpeg', 'png', 'pdf']
                    
    #                 if ext not in valid_extensions:
    #                     return {
    #                         "status": "error",
    #                         "message": f"Invalid file extension. Allowed: {', '.join(valid_extensions)}"
    #                     }
                    
    #                 # Delete old file
    #                 if document.customer_document_url:
    #                     old_path = document.customer_document_url.name
    #                     if default_storage.exists(old_path):
    #                         try:
    #                             default_storage.delete(old_path)
    #                             logger.info(f"Deleted old file: {old_path}")
    #                         except Exception as e:
    #                             logger.warning(f"Failed to delete old file: {e}")
                    
    #                 # Update document fields
    #                 document.customer_document_extention_type = ext
    #                 document.save_uploaded_file(file_obj)
    #             else:
    #                 # Save document to trigger any necessary updates
    #                 document.save()
                
    #             # Update ApplicationDocuments status if provided
    #             app_doc = None
    #             if status_data:
    #                 try:
    #                     app_doc = ApplicationDocuments.objects.get(document=document)
    #                     app_doc._modified_by_temp = user_id or 'system'
    #                     app_doc._modification_reason_temp = ""
    #                     app_doc._role_id_temp = role_id
                        
    #                     serializer = ApplicationDocumentsSerializer(
    #                         app_doc, 
    #                         data={'status': status_data}, 
    #                         partial=True
    #                     )
                        
    #                     if serializer.is_valid():
    #                         serializer.save()
    #                         logger.info(f"Updated status for ApplicationDocuments: {status_data}")
    #                     else:
    #                         logger.error(f"Serializer validation failed: {serializer.errors}")
    #                         return {"status": "error", "message": f"Validation failed: {serializer.errors}"}
                        
    #                 except ApplicationDocuments.DoesNotExist:
    #                     logger.warning(f"ApplicationDocuments not found for document {document_id}")
    #                     return {"status": "error", "message": "Application document not found"}
                    
    #             # Create CustomerDocumentLog for audit if status_data is provided
    #             if status_data:
    #                 try:
    #                     if not app_doc:
    #                         app_doc = ApplicationDocuments.objects.get(document=document)
                        
    #                     role_instance = None
    #                     if role_id:
    #                         from apps.customer.models.customer_models import Role
    #                         try:
    #                             role_instance = Role.objects.get(role_id=role_id)
    #                         except Role.DoesNotExist:
    #                             logger.warning(f"Role {role_id} not found")
                        
    #                     doc_log = CustomerDocumentLog.objects.create(
    #                         log_id=uuid.uuid4(),
    #                         application_document=app_doc,
    #                         role=role_instance,
    #                         modified_by=user_id or 'system'
    #                     )
                        
    #                     document._customer_document_log_id = doc_log.log_id
    #                     logger.info(f"Created CustomerDocumentLog: {doc_log.log_id}")
                        
    #                 except ApplicationDocuments.DoesNotExist:
    #                     logger.warning(
    #                         f"ApplicationDocuments not found for document {document_id}"
    #                     )

    #             # Trigger document processing
    #             DocumentProcessingUtility.process_documents([document])

    #             # Return updated document
    #             serializer = CustomerDocumentSerializer(document)
    #             return {
    #                 "status": "success",
    #                 "message": "Document updated and queued for re-processing",
    #                 "data": serializer.data
    #             }
                    
    #     except Exception as e:
    #         logger.error(f"Error updating document: {str(e)}", exc_info=True)
    #         return {"status": "error", "message": str(e)}
    
    # # -------------------------------------------------------------------------------------------------------------------------------
    
    # @staticmethod
    # def update_document(document_id, file_obj, status_data=None, user_id=None, role_id=None):
    #     """
    #     Update existing document - triggers re-extraction via signal.
    #     Creates CustomerDocumentLog for audit trail.
    #     """
    #     try:
    #         with transaction.atomic():
    #             # Fetch document
    #             try:
    #                 document = CustomerDocument.objects.select_for_update().get(
    #                     customer_document_id=document_id
    #                 )
    #             except CustomerDocument.DoesNotExist:
    #                 logger.error(f"Document {document_id} not found")
    #                 return {"status": "error", "message": "Document not found"}
                
    #         # Validate file extension if file is provided
    #         if file_obj:
    #             filename = file_obj.name
    #             ext = os.path.splitext(filename)[1].lstrip(".").lower()
    #             valid_extensions = ['jpg', 'jpeg', 'png', 'pdf']
                
    #             if ext not in valid_extensions:
    #                 return {
    #                     "status": "error",
    #                     "message": f"Invalid file extension. Allowed: {', '.join(valid_extensions)}"
    #                 }
                
    #             # Delete old file
    #             if document.customer_document_url:
    #                 old_path = document.customer_document_url.name
    #                 if default_storage.exists(old_path):
    #                     try:
    #                         default_storage.delete(old_path)
    #                         logger.info(f"Deleted old file: {old_path}")
    #                     except Exception as e:
    #                         logger.warning(f"Failed to delete old file: {e}")
                
    #             # Update document
    #             document.customer_document_extention_type = ext
    #             document.save_uploaded_file(file_obj)
                
    #         # Update ApplicationDocuments status if provided
    #         app_doc = None
    #         if status_data:
    #             try:
    #                 app_doc = ApplicationDocuments.objects.get(document=document)
    #                 # Attach temporary attributes for signal
    #                 app_doc._modified_by_temp = user_id or 'system'
    #                 app_doc._modification_reason_temp = ""  # Add modification_reason if needed
    #                 app_doc._role_id_temp = role_id
                    
    #                 serializer = ApplicationDocumentsSerializer(
    #                     app_doc, 
    #                     data={'status': status_data}, 
    #                     partial=True
    #                 )
                    
    #                 # Validate the serializer
    #                 if serializer.is_valid():
    #                     serializer.save()
    #                     logger.info(f"Updated status for ApplicationDocuments: {status_data}")
    #                 else:
    #                     logger.error(f"Serializer validation failed: {serializer.errors}")
    #                     return {"status": "error", "message": f"Validation failed: {serializer.errors}"}
                    
    #             except ApplicationDocuments.DoesNotExist:
    #                 logger.warning(f"ApplicationDocuments not found for document {document_id}")
    #                 return {"status": "error", "message": "Application document not found"}
                
    #             # Create CustomerDocumentLog for audit
    #             try:
    #                 if not app_doc:
    #                     app_doc = ApplicationDocuments.objects.get(document=document)
                    
    #                 # Get role instance if role_id provided
    #                 role_instance = None
    #                 if role_id:
    #                     from apps.customer.models.customer_models import Role
    #                     try:
    #                         role_instance = Role.objects.get(role_id=role_id)
    #                     except Role.DoesNotExist:
    #                         logger.warning(f"Role {role_id} not found")
                    
    #                 # Create log entry
    #                 doc_log = CustomerDocumentLog.objects.create(
    #                     log_id=uuid.uuid4(),
    #                     application_document=app_doc,
    #                     role=role_instance,
    #                     modified_by=user_id or 'system'
    #                 )
                    
    #                 # ✅ Attach log reference to document for signal
    #                 document._customer_document_log_id = doc_log.log_id
                    
    #                 logger.info(f"Created CustomerDocumentLog: {doc_log.log_id}")
                    
    #             except ApplicationDocuments.DoesNotExist:
    #                 logger.warning(
    #                     f"ApplicationDocuments not found for document {document_id}"
    #                 )
                
    #             # Save document - triggers signal
    #             document.save()
                
    #             logger.info(f"Document {document_id} updated successfully")
                
    #             # Return updated document
    #             serializer = CustomerDocumentSerializer(document)
    #             return {
    #                 "status": "success",
    #                 "message": "Document updated and queued for re-processing",
    #                 "data": serializer.data
    #             }
                
    #     except Exception as e:
    #         logger.error(f"Error updating document: {str(e)}", exc_info=True)
    #         return {"status": "error", "message": str(e)}


    @staticmethod
    def delete_document(document_id):
        try:
            instance = CustomerDocument.objects.get(customer_document_id=document_id)
            if instance.customer_document_url:
                file_path = default_storage.path(instance.customer_document_url.name)
                if default_storage.exists(file_path):
                    default_storage.delete(file_path)
            instance.delete()
            return {"status": "success", "message": "Customer document deleted successfully"}
        except CustomerDocument.DoesNotExist:
            return {"status": "error", "message": "Customer document not found"}
        

class ApplicationDocumentsService:
    @staticmethod
    def update_application_document_status(document_id, status_data, modified_by=None,role_id = None):
        """
        Updates the status of an ApplicationDocument and triggers the signal to store history.

        """
        print('role id in document status update service',role_id)
        try:
            with transaction.atomic():
                application_document = ApplicationDocuments.objects.get(
                    document__customer_document_id=document_id
                )

                # Attach temporary attributes for signal
                application_document._modified_by_temp = modified_by
                print('application document role instance before assigned ',role_id)
                application_document._role_id_temp = role_id
                print('application document role instance assigned ',application_document._role_id_temp)
                application_document._modification_reason_temp = status_data.get("modification_reason", "")

                serializer = ApplicationDocumentsSerializer(application_document, data=status_data, partial=True)
                
                if not serializer.is_valid():
                    logger.error(f"Application document status update serialization error: {serializer.errors}")
                    return {"status": "error", "message": serializer.errors}
                
                serializer.save()

                updated_instance = ApplicationDocuments.objects.get(document__customer_document_id=document_id)
                
                try:
                    updated_serializer = ApplicationDocumentsSerializer(updated_instance)
                    return {"status": "success", "data": updated_serializer.data}
                except Exception as e:
                    logger.error(
                        f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                        exc_info=True
                    )
                    return {"status": "error", "message": serializer.errors}

        except ApplicationDocuments.DoesNotExist:
            return {"status": "error", "message": "Application document not found"}
        except Exception as e:
            logger.error(f"Error updating application document status: {str(e)}")
            return {"status": "error", "message": str(e)}


NOT_TO_BE_LISTED_CATEGORY_ID = "1271645d-28ee-4888-8592-0cb826a87398"       # Not TO Listed category id 

class CompareLoanService:
    @staticmethod
    def round_to_nearest_ten_thousand(amount):
        """
        Round the amount to the nearest ten thousand (10,000).
        If decimal part < 0.5, round down; if >= 0.5, round up.
        Returns float.
        """
        try:
            amount_in_ten_thousands = float(amount) / 10000.0
            decimal_part = amount_in_ten_thousands - math.floor(amount_in_ten_thousands)
            rounded = (math.floor(amount_in_ten_thousands) if decimal_part < 0.5 else math.ceil(amount_in_ten_thousands)) * 10000.0
            return rounded
        except Exception as e:
            logger.error(f"round_to_nearest_ten_thousand error: {e}")
            return float(amount)

    @staticmethod
    def calculate_emi(principal, annual_rate_percent, tenure_months):
        print(principal,'principal in emi calculation')
        print(annual_rate_percent,'annual_rate_percent in emi calculation')
        print(tenure_months,'tenure_months in emi calculation')
        """
        EMI = P * r * (1+r)^N / ((1+r)^N - 1)
        r = monthly_rate (decimal), N = months
        Returns EMI as float (0 if cannot compute)
        """
        try:
            if not all([principal, annual_rate_percent, tenure_months]):
                return 0.0
            P = float(principal)
            annual_r = float(annual_rate_percent)
            N = int(tenure_months)
            r = annual_r / (12 * 100.0)
            if r == 0:
                return P / N if N else 0.0
            term = math.pow(1 + r, N)
            emi = (P * r * term) / (term - 1)
            return emi
        except Exception as e:
            logger.error(f"calculate_emi error: {e}")
            return 0.0

    
    
    @staticmethod
    def calculate_principal(max_emi, annual_rate_percent, tenure_months):
        """
        P = EMI * ((1+r)^N - 1) / (r * (1+r)^N)
        r = monthly_rate (decimal), N = months
        Returns principal as float (0 if cannot compute)
        """
        try:
            if not all([max_emi, annual_rate_percent, tenure_months]):
                return 0.0
            EMI = float(max_emi)
            annual_r = float(annual_rate_percent)
            N = int(tenure_months)
            r = annual_r / (12 * 100.0)
            if r == 0:
                return EMI * N if N else 0.0
            term = math.pow(1 + r, N)
            P = EMI * (term - 1) / (r * term)
            return P
        except Exception as e:
            logger.error(f"calculate_principal error: {e}")
            return 0.0

    @staticmethod
    def _monthly_income_from_application(loan_application):
        try:
            employment_type = (loan_application.employment_type or "").lower() if loan_application.employment_type else ""
            print(f"DEBUG: _monthly_income_from_application - employment_type: {employment_type}")
            monthly_income = 0.0
            if not employment_type and (getattr(loan_application, "business_type", None) or getattr(loan_application, "business_loan_type", None)):
                employment_type = "self_employed_business"
                print(f"DEBUG: _monthly_income_from_application - inferred employment_type: {employment_type}")
            if employment_type == 'salaried' or employment_type == '':
                annual = getattr(loan_application, "annual_net_income", None) or getattr(loan_application, "annual_income", None)
                print(f"DEBUG: _monthly_income_from_application - annual_net_income: {annual}")
                if annual:
                    monthly_income = float(annual) / 12.0

                if not annual:
                    monthly = getattr(loan_application, "monthly_net_income")
                    print(f"DEBUG: _monthly_income_from_application - monthly_net_income: {monthly}")
                    monthly_income = float(monthly)
                    
            elif employment_type in ['self_employed_business', 'self_employed_professional', 'self_employed']:
                yearly_profit = (
                    getattr(loan_application, "company_latest_year_profit", None)
                    or getattr(loan_application, "yearly_profit", None)
                    or getattr(loan_application, "net_profit", None)
                )
                print(f"DEBUG: _monthly_income_from_application - company_latest_year_profit: {yearly_profit}")
                if yearly_profit:
                    monthly_income = float(yearly_profit) / 12.0
            else:
                monthly = getattr(loan_application, "monthly_net_income")
                print(f"DEBUG: _monthly_income_from_application - monthly_net_income: {monthly}")
                monthly_income = float(monthly) 
            print(f"DEBUG: _monthly_income_from_application - calculated monthly_income: {monthly_income}")
            return monthly_income
        except Exception as e:
            logger.error(f"_monthly_income_from_application error: {e}")
            print(f"DEBUG: _monthly_income_from_application - error: {e}, returning default 50000.0")
            return 50000.0

    @staticmethod
    def _fetch_foir_data(bank_product, bank_product_category_id, monthly_income):
        """
        Fetch FOIR data for a bank product and category using the actual category ID.
        Returns foir_pct (float or None), salary_range_min, salary_range_max.
        """
        foir_pct = None
        salary_min = None
        salary_max = None
        print(f"DEBUG: _fetch_foir_data - bank_product_id: {bank_product.bank_product_id}, bank_product_category_id: {bank_product_category_id}, monthly_income: {monthly_income}")
        try:
            foir_master = AdminFOIRModel.objects.filter(bank_product=bank_product).first()
            print(f"DEBUG: _fetch_foir_data - foir_master exists: {bool(foir_master)}")
            if foir_master:
                foir_junction_qs = foir_master.foir_junctions.filter(
                    salary_range_min__lte=monthly_income,
                ).filter(Q(salary_range_max__gte=monthly_income) | Q(salary_range_max__isnull=True))
                
                if bank_product_category_id:
                    foir_junction_qs = foir_junction_qs.filter(bank_product_category_id=bank_product_category_id)
                    print(f"DEBUG: _fetch_foir_data - foir_junction_qs count with category: {foir_junction_qs.count()}")
                else:
                    foir_junction_qs = foir_junction_qs.filter(bank_product_category_id__isnull=True)
                    print(f"DEBUG: _fetch_foir_data - foir_junction_qs count without category: {foir_junction_qs.count()}")
                
                foir_junction = foir_junction_qs.first()
                print(f"DEBUG: _fetch_foir_data - foir_junction exists: {bool(foir_junction)}")
                if foir_junction:
                    foir_pct = getattr(foir_junction, 'foir_percentages', None) or getattr(foir_junction, 'foir_percentage', None)
                    salary_min = foir_junction.salary_range_min
                    salary_max = foir_junction.salary_range_max
                    print(f"DEBUG: _fetch_foir_data - foir_pct: {foir_pct}, salary_min: {salary_min}, salary_max: {salary_max}")
        except Exception as e:
            logger.error(f"_fetch_foir_data error for bank_product_id {bank_product.bank_product_id}: {e}")
            print(f"DEBUG: _fetch_foir_data - error: {e}")
        print(f"DEBUG: _fetch_foir_data - returning foir_pct: {foir_pct}, salary_min: {salary_min}, salary_max: {salary_max}")
        return foir_pct, salary_min, salary_max
    

    @staticmethod
    def _fetch_salary_norms(bank_product, bank_product_category_id, employment_type=None):
        """
        Correct logic as per your actual DB saving rules:
        - Home/Mortgage: employment_type = 'salaried' or 'self_employee'
        - Business Loan: employment_type = NULL (not stored)
        """
        try:
            qs = AdminSalaryIncomeNormsModel.objects.filter(bank_product=bank_product)
            
            if bank_product_category_id:
                qs = qs.filter(bank_product_category_id=bank_product_category_id)
            else:
                qs = qs.filter(bank_product_category_id__isnull=True)

            # Only apply employment_type filter if it's NOT a Business Loan
            # (because Business Loan norms have employment_type = NULL)
            is_business_loan = False
            if hasattr(bank_product, 'product') and bank_product.product:
                product_name = bank_product.product.product_name.lower()
                is_business_loan = 'business' in product_name

            # If we suspect it's a Business Loan → do NOT filter by employment_type
            if is_business_loan:
                print("DEBUG: Business Loan detected → fetching norms WITHOUT employment_type filter")
                # Accept norms where employment_type is NULL or any value (most flexible)
                # Usually banks set it to NULL for Business Loans
                pass  # no extra filter

            elif employment_type:
                emp = str(employment_type).strip().lower()
                if emp == 'salaried':
                    qs = qs.filter(employment_type='salaried')
                elif emp in ['self_employee', 'self_employed_business', 'self_employed_professional', 'self_employed']:
                    qs = qs.filter(employment_type='self_employee')
                else:
                    # fallback: try both
                    qs = qs.filter(
                        Q(employment_type='salaried') | 
                        Q(employment_type='self_employee') |
                        Q(employment_type__isnull=True)
                    )
            else:
                # No employment_type provided → accept any (common for guest flow)
                pass

            norm = qs.first()
            
            print(f"DEBUG: _fetch_salary_norms → Found norm: {norm is not None}")
            if norm:
                print(f"       → employment_type in DB: {norm.employment_type}")
                print(f"       → min salary norm in DB: {norm.min_salary_norm}")
                print(f"       → min_net_profit: {norm.min_net_profit}, min_turn_over: {norm.min_turn_over}")

            return norm

        except Exception as e:
            logger.error(f"_fetch_salary_norms error: {e}")
            return None

    # @staticmethod
    # def _fetch_salary_norms(bank_product, bank_product_category_id, employment_type=None):
        """
        Fetch salary/income norms for a bank product and category using the actual category ID.
        Returns AdminSalaryIncomeNormsModel instance or None.
        """
        norms = None
        print(f"DEBUG: _fetch_salary_norms - bank_product_id: {bank_product.bank_product_id}, bank_product_category_id: {bank_product_category_id}, employment_type: {employment_type}")
        try:
            qs = AdminSalaryIncomeNormsModel.objects.filter(bank_product=bank_product)
            if bank_product_category_id:
                qs = qs.filter(bank_product_category_id=bank_product_category_id)
                print(f"DEBUG: _fetch_salary_norms - norms with category: {qs.count()}")
            else:
                qs = qs.filter(bank_product_category_id__isnull=True)
                print(f"DEBUG: _fetch_salary_norms - norms without category: {qs.count()}")
            
            if employment_type:
                # Normalize employment_type for database matching
                if employment_type.lower() == 'salaried':
                    qs = qs.filter(employment_type__iexact='salaried')
                elif 'self' in employment_type.lower():
                    # Try multiple variations for self-employed
                    qs = qs.filter(
                        Q(employment_type__iexact='self_employed') |
                        Q(employment_type__iexact='self_employed_business') |
                        Q(employment_type__iexact='self_employed_professional') |
                        Q(employment_type__iexact='self_employee')
                    )
                print(f"DEBUG: _fetch_salary_norms - norms with employment_type: {qs.count()}")
            
            norms = qs.first()
            print(f"DEBUG: _fetch_salary_norms - norms found: {norms is not None}, norms: {norms}")
            
            # Additional safety check - ensure norms object has required structure
            if norms is None:
                print(f"DEBUG: _fetch_salary_norms - No norms found for the criteria")
                return None
                
            # Verify the norms object has the expected fields
            if not hasattr(norms, 'min_salary_norm') and not hasattr(norms, 'min_net_profit'):
                print(f"DEBUG: _fetch_salary_norms - Norms object missing required fields")
                return None
                
        except Exception as e:
            logger.error(f"_fetch_salary_norms error for bank_product_id {bank_product.bank_product_id}: {e}")
            print(f"DEBUG: _fetch_salary_norms - error: {e}")
            norms = None
        
        print(f"DEBUG: _fetch_salary_norms - returning norms: {norms is not None}")
        return norms
    
    @staticmethod
    def _calculate_eligible_loan(monthly_income, foir_pct, roi_for_emi, tenure_months, principal, existing_emi_amount=0.0):
        print()
        """
        Calculate eligible loan amount and select loan amount based on FOIR and ROI.
        Subtract existing EMI amount if applicable.
        Returns tuple: (max_eligible_loan, rounded_eligible_loan, selected_loan_amount, foir_status, max_allowed_emi)
        """
        max_eligible_loan = None
        rounded_eligible_loan = None
        selected_loan_amount = principal
        foir_status = "Eligible"
        max_allowed_emi = 0.0
        print(f"DEBUG: _calculate_eligible_loan - monthly_income: {monthly_income}, foir_pct: {foir_pct}, roi_for_emi: {roi_for_emi}, tenure_months: {tenure_months}, principal: {principal}, existing_emi_amount: {existing_emi_amount}")
        
        if monthly_income and foir_pct and roi_for_emi:
            try:
                foir_pct_val = float(foir_pct)
                max_allowed_emi = (monthly_income * foir_pct_val) / 100.0 - existing_emi_amount
                max_allowed_emi = max(max_allowed_emi, 0.0)
                print(f"DEBUG: _calculate_eligible_loan - max_allowed_emi: {max_allowed_emi}")
                max_eligible_loan = CompareLoanService.calculate_principal(max_allowed_emi, roi_for_emi, tenure_months)
                rounded_eligible_loan = CompareLoanService.round_to_nearest_ten_thousand(max_eligible_loan)
                print(f"DEBUG: _calculate_eligible_loan - max_eligible_loan: {max_eligible_loan}, rounded_eligible_loan: {rounded_eligible_loan}")
                if principal and max_eligible_loan < float(principal):
                    selected_loan_amount = rounded_eligible_loan
                    foir_status = f"Max eligible loan: ₹{max_eligible_loan:,.2f} (rounded to ₹{rounded_eligible_loan:,.2f})"
                else:
                    selected_loan_amount = float(principal)
                    foir_status = "Eligible"
                print(f"DEBUG: _calculate_eligible_loan - selected_loan_amount: {selected_loan_amount}, foir_status: {foir_status}")
            except Exception as e:
                logger.error(f"_calculate_eligible_loan error: {e}")
                print(f"DEBUG: _calculate_eligible_loan - error: {e}")
                foir_status = "Error calculating eligibility"
                selected_loan_amount = float(principal)
        else:
            foir_status = "No FOIR or ROI data available"
            print(f"DEBUG: _calculate_eligible_loan - foir_status: {foir_status}")
        
        return max_eligible_loan, rounded_eligible_loan, selected_loan_amount, foir_status, max_allowed_emi

    @staticmethod
    def _create_basic_bank_data(bp, reason, category_name="General", category_type="general"):
        return {
            'name': bp.financial_institution.bank_name,
            'short_name': bp.financial_institution.short_name,
            'website': bp.financial_institution.website or '#',
            'logo': bp.financial_institution.logo.url if bp.financial_institution.logo else None,
            'eligible': False,
            'ineligibility_reason': reason,
            'category_name': category_name
            
        }

    @staticmethod
    def _create_basic_card_data(card, reason):
        return {
            'name': card.bank_product.financial_institution.bank_name,
            'short_name': card.bank_product.financial_institution.short_name,
            'website': card.bank_product.financial_institution.website or '#',
            'logo': card.bank_product.financial_institution.logo.url if card.bank_product.financial_institution.logo else None,
            'card_id': card.card_id,
            'card_name': card.card_name,
            'card_type': card.card_type,
            'joining_fee': f"₹{card.joining_fee:,.2f}" if card.joining_fee is not None else "N/A",
            'annual_fee': f"₹{card.annual_fee:,.2f}" if card.annual_fee is not None else "N/A",
            'min_age': card.min_age if card.min_age is not None else "N/A",
            'employment_type': card.employment_type if card.employment_type else ["N/A"],
            'min_salary': f"₹{card.min_salary:,.2f}" if card.min_salary is not None else "N/A",
            'min_annual_income': f"₹{card.min_annual_income:,.2f}" if card.min_annual_income is not None else "N/A",
            'credit_score': card.credit_score if card.credit_score else "N/A",
            'features_benefits': card.features_benefits if card.features_benefits else "N/A",
            'fees_charges': card.fees_charges if card.fees_charges else "N/A",
            'card_image': card.card_image.url if card.card_image else None,
            'eligible': False,
            'ineligibility_reason': reason
        }

    @staticmethod
    def _process_credit_card(loan_application, loan_product, response_data, age=None):
        """
        Process credit card applications.
        Returns dict with 'eligible' and 'ineligible' lists.
        """
        eligible = []
        ineligible = []
        print(f"DEBUG: _process_credit_card - application_id: {loan_application.application_id}, product_id: {loan_product.product_id}")
        try:
            employment_type = loan_application.employment_type.lower() if loan_application.employment_type else None
            print(f"DEBUG: _process_credit_card - employment_type: {employment_type}")
            if employment_type == 'salaried':
                income = getattr(loan_application, 'annual_net_income', None)
                income_label = 'annual net income'
            elif employment_type in ['self_employed_business', 'self_employed_professional']:
                income = getattr(loan_application, 'company_latest_year_profit', None)
                income_label = 'company latest year profit'
            else:
                response_data['no_banks_message'] = f"Invalid or missing employment type for credit card application ID: {loan_application.application_id}"
                print(f"DEBUG: _process_credit_card - no_banks_message: {response_data['no_banks_message']}")
                return {'eligible': eligible, 'ineligible': ineligible}
            
            print(f"DEBUG: _process_credit_card - income: {income}, income_label: {income_label}")
            if not income:
                response_data['no_banks_message'] = f"No {income_label} provided for credit card application ID: {loan_application.application_id}"
                print(f"DEBUG: _process_credit_card - no_banks_message: {response_data['no_banks_message']}")
                return {'eligible': eligible, 'ineligible': ineligible}
            
            credit_cards = Cards.objects.filter(
                bank_product__product_id=loan_product.product_id,
                min_annual_income__lte=income
            ).select_related('bank_product__financial_institution')
            print(f"DEBUG: _process_credit_card - credit_cards count: {credit_cards.count()}")
            
            if not credit_cards.exists():
                response_data['no_banks_message'] = f"No credit cards found for product ID {loan_product.product_id} with {income_label} ₹{income:,.2f}"
                print(f"DEBUG: _process_credit_card - no_banks_message: {response_data['no_banks_message']}")
                return {'eligible': eligible, 'ineligible': ineligible}
            
            for card in credit_cards:
                if card.min_age and age and age < card.min_age:
                    reason = f"Your age of {age} does not meet the minimum age requirement of {card.min_age}."
                    ineligible.append(CompareLoanService._create_basic_card_data(card, reason))
                    print(f"DEBUG: _process_credit_card - added ineligible card: {card.card_name}")
                    continue
                income_reason = f"We collected your {income_label} as ₹{income:,.2f} from the application, which meets the minimum requirement of ₹{card.min_annual_income:,.2f}." if card.min_annual_income is not None else ""
                age_reason = f"Your age of {age} meets the minimum age requirement of {card.min_age}." if card.min_age else ""
                eligibility_reason = ' '.join([r for r in [income_reason, age_reason] if r]) or "This card matches based on your application details."
                bank_data = {
                    'name': card.bank_product.financial_institution.bank_name,
                    'short_name': card.bank_product.financial_institution.short_name,
                    'website': card.bank_product.financial_institution.website or '#',
                    'logo': card.bank_product.financial_institution.logo.url if card.bank_product.financial_institution.logo else None,
                    'card_id': card.card_id,
                    'card_name': card.card_name,
                    'card_type': card.card_type,
                    'joining_fee': f"₹{card.joining_fee:,.2f}" if card.joining_fee is not None else "N/A",
                    'annual_fee': f"₹{card.annual_fee:,.2f}" if card.annual_fee is not None else "N/A",
                    'min_age': card.min_age if card.min_age is not None else "N/A",
                    'employment_type': card.employment_type if card.employment_type else ["N/A"],
                    'min_salary': f"₹{card.min_salary:,.2f}" if card.min_salary is not None else "N/A",
                    'min_annual_income': f"₹{card.min_annual_income:,.2f}" if card.min_annual_income is not None else "N/A",
                    'credit_score': card.credit_score if card.credit_score else "N/A",
                    'features_benefits': card.features_benefits if card.features_benefits else "N/A",
                    'fees_charges': card.fees_charges if card.fees_charges else "N/A",
                    'card_image': card.card_image.url if card.card_image else None,
                    'eligible': True,
                    'eligibility_reason': eligibility_reason
                }
                eligible.append(bank_data)
                print(f"DEBUG: _process_credit_card - added eligible card: {bank_data['card_name']}")
        except Exception as e:
            logger.error(f"_process_credit_card error for application {loan_application.application_id}: {e}")
            print(f"DEBUG: _process_credit_card - error: {e}")
            response_data['no_banks_message'] = f"Error processing credit card application: {str(e)}"
        print(f"DEBUG: _process_credit_card - returning eligible count: {len(eligible)}, ineligible count: {len(ineligible)}")
        return {'eligible': eligible, 'ineligible': ineligible}


    @staticmethod
    def _process_personal_loan(loan_application, loan_product, principal, monthly_income, response_data, company_id, 
                               existing_emi_amount=0.0, is_business_loan=False, annual_profit=0, age=None, experience=0, employment_type=''):
        """
        Process personal loan applications.
        Returns dict with 'eligible' and 'ineligible' lists.
        """
        eligible = []
        ineligible = []
        print(f"DEBUG: _process_personal_loan - application_id: {loan_application.application_id}, product_id: {loan_product.product_id}, principal: {principal}, monthly_income: {monthly_income}, company_id: {company_id}, existing_emi_amount: {existing_emi_amount}, employment_type: {employment_type}")
        try:
            if company_id:
                company_ids = AdminCompanyModel.objects.filter(
                    company_id=company_id
                ).values_list('company_id', flat=True)
                print(f"DEBUG: _process_personal_loan - company_ids: {list(company_ids)}")
                if company_ids:
                    # Get company-specific offers with category information
                    bank_product_categories = AdminCompanyProductJunctionModel.objects.filter(
                        bank_product_id__product__product_id=loan_product.product_id,
                        company_id__in=company_ids
                    ).select_related(
                        'bank_product_id__financial_institution',
                        'bank_product_category_id__category'
                    )
                else:
                    response_data['no_banks_message'] = (
                        f"No companies found matching ID '{company_id}'. Showing all available banks."
                    )
                    print(f"DEBUG: _process_personal_loan - no_banks_message: {response_data['no_banks_message']}")
                    # Fall back to general offers when company not found
                    bank_product_categories = AdminBankProductCategoryModel.objects.filter(
                        bank_product__product__product_id=loan_product.product_id
                    ).select_related(
                        'bank_product__financial_institution',
                        'category'
                    )
            else:
                # Get general offers (no company specified)
                bank_product_categories = AdminBankProductCategoryModel.objects.filter(
                    bank_product__product__product_id=loan_product.product_id
                ).select_related(
                    'bank_product__financial_institution',
                    'category'
                )

            print(f"DEBUG: _process_personal_loan - bank_product_categories count: {bank_product_categories.count()}")
            if not bank_product_categories.exists():
                response_data['no_banks_message'] = f"No banks offering loan product ID {loan_product.product_id} found"
                print(f"DEBUG: _process_personal_loan - no_banks_message: {response_data['no_banks_message']}")
                return {'eligible': eligible, 'ineligible': ineligible}

            for bpc in bank_product_categories:
                # Handle both company-specific and general offers
                if hasattr(bpc, 'bank_product_id'):  # Company-specific junction
                    bp = bpc.bank_product_id
                    bank_product_category_id = bpc.bank_product_category_id.bank_product_category_id
                    category = bpc.bank_product_category_id.category
                else:  # General bank product category
                    bp = bpc.bank_product
                    bank_product_category_id = bpc.bank_product_category_id
                    category = bpc.category
                
                # Get category name
                category_name = getattr(category, 'category_name', 'General') if category else 'General'
                
                print(f"DEBUG: _process_personal_loan - processing bank_product_id: {bp.bank_product_id}, category: {category_name}")

                roi_entries = AdminRateOfInterestJunctionModel.objects.filter(
                    bank_product_category_id=bank_product_category_id
                )
                print(f"DEBUG: _process_personal_loan - roi_entries count: {roi_entries.count()}")
                if not roi_entries.exists():
                    reason = "No rate of interest data available for this bank."
                    ineligible.append(CompareLoanService._create_basic_bank_data(bp, reason, category_name))
                    continue

                foir_pct, salary_min, salary_max = CompareLoanService._fetch_foir_data(bp, bank_product_category_id, monthly_income)
                print(f"DEBUG: _process_personal_loan - foir_pct: {foir_pct}")
                if foir_pct is None:
                    reason = "No FOIR data available for this bank."
                    ineligible.append(CompareLoanService._create_basic_bank_data(bp, reason, category_name))
                    continue

                norms = CompareLoanService._fetch_salary_norms(bp, bank_product_category_id, 'salaried')
                print(f"DEBUG: _process_personal_loan - norms: {norms}")
                norms_reason = ""
                if norms and hasattr(norms, 'min_salary_norm'):
                    min_req = norms.min_salary_norm
                    value = monthly_income
                    label = "monthly income"
                    req_label = "salary norm"
                    if min_req is not None and value < min_req:
                        reason = f"Your {label} of ₹{value:,.2f} does not meet the minimum {req_label} requirement of ₹{min_req:,.2f}."
                        ineligible.append(CompareLoanService._create_basic_bank_data(bp, reason, category_name))
                        continue
                    norms_reason = f"Your {label} of ₹{value:,.2f} meets the minimum {req_label} requirement of ₹{min_req:,.2f}." if min_req is not None else "There is no minimum {req_label} requirement for this bank."
                else:
                    print(f"DEBUG: _process_personal_loan - No valid salary norms found")

                # Age check
                age_requirement = AdminAgeRequirementModel.objects.filter(bank_product=bp).first()
                age_reason = "There is no age requirement for this bank."
                if age_requirement and age is not None:
                    if not (age_requirement.min_age <= age <= age_requirement.max_age):
                        reason = f"Your age of {age} does not fall within the required range of {age_requirement.min_age} to {age_requirement.max_age} years."
                        ineligible.append(CompareLoanService._create_basic_bank_data(bp, reason, category_name))
                        continue
                    age_reason = f"Your age of {age} falls within the required range of {age_requirement.min_age} to {age_requirement.max_age} years."

                # Experience check
                exp = AdminExperienceJunctionModel.objects.filter(experience__bank_product=bp).first()
                exp_reason = "There is no experience requirement for this bank."
                experience_months = experience
                if exp:
                    min_exp_months = exp.min_experience_months
                    max_exp_months = exp.max_experience_months if exp.max_experience_months else "no upper limit"
                    if exp.max_experience_months:
                        if not (exp.min_experience_months <= experience_months <= exp.max_experience_months):
                            reason = f"Your experience of {experience_months} months does not fall within the required range of {min_exp_months} to {max_exp_months} months."
                            ineligible.append(CompareLoanService._create_basic_bank_data(bp, reason, category_name))
                            continue
                        exp_reason = f"Your experience of {experience_months} months falls within the required range of {min_exp_months} to {max_exp_months} months."
                    else:
                        if experience_months < exp.min_experience_months:
                            reason = f"Your experience of {experience_months} months does not meet the minimum requirement of {min_exp_months} months."
                            ineligible.append(CompareLoanService._create_basic_bank_data(bp, reason, category_name))
                            continue
                        exp_reason = f"Your experience of {experience_months} months meets the minimum requirement of {min_exp_months} months."

                foir_reason = f"For your salary, our FOIR percentage is {foir_pct:.2f}% which applies to the salary range of ₹{salary_min:,.2f} to { 'above' if salary_max is None else f'₹{salary_max:,.2f}' }."

                added = False
                for roi_j in roi_entries:
                    roi_for_emi = getattr(roi_j, 'rate_of_interest', None) or getattr(roi_j, 'roi', None)
                    if roi_for_emi is None:
                        roi_master = getattr(roi_j, 'rate_of_interest_id', None)
                        roi_for_emi = getattr(roi_master, 'rate_of_interest', None) if roi_master else None
                    print(f"DEBUG: _process_personal_loan - roi_for_emi: {roi_for_emi}")
                    if roi_for_emi is None:
                        continue

                    tenure_months = 60
                    try:
                        tenure_data = TenureJunctionModel.objects.filter(tenure__bank_product=bp).first()
                        if tenure_data and getattr(tenure_data, 'max_tenures', None):
                            tenure_months = tenure_data.max_tenures
                        print(f"DEBUG: _process_personal_loan - tenure_months: {tenure_months}")
                    except Exception:
                        tenure_months = 60

                    max_loan_range = None
                    min_loan_range = None
                    lar = getattr(roi_j, 'loan_amount_range', None)
                    print(f"DEBUG: _process_personal_loan - loan_amount_range: {lar}")
                    if lar and '-' in str(lar):
                        try:
                            def clean_amount(val):
                                return float(str(val).replace('₹', '').replace(',', '').strip())
                            min_loan_str, max_loan_str = str(lar).split('-')
                            min_loan_range = clean_amount(min_loan_str)
                            max_loan_range = clean_amount(max_loan_str)
                            print(f"DEBUG: _process_personal_loan - min_loan_range: {min_loan_range}, max_loan_range: {max_loan_range}")
                        except Exception as e:
                            logger.error(f"Error parsing loan_amount_range for ROI entry {getattr(roi_j,'rate_of_interest_junction_id','unknown')}: {e}")
                            print(f"DEBUG: _process_personal_loan - error parsing loan_amount_range: {e}")

                    max_eligible_loan, rounded_eligible_loan, selected_loan_amount, foir_status, max_allowed_emi = CompareLoanService._calculate_eligible_loan(
                        monthly_income, foir_pct, roi_for_emi, tenure_months, principal, existing_emi_amount
                    )
                    print(f"DEBUG: _process_personal_loan - max_eligible_loan: {max_eligible_loan}, rounded_eligible_loan: {rounded_eligible_loan}, selected_loan_amount: {selected_loan_amount}, foir_status: {foir_status}")
                    if foir_status == "No FOIR or ROI data available":
                        continue

                    if min_loan_range is not None and max_loan_range is not None:
                        if not (min_loan_range <= float(selected_loan_amount) <= max_loan_range):
                            continue

                    bank_data_list = CompareLoanService.process_bank_product(
                        bp, selected_loan_amount, [roi_j], monthly_income, foir_status, max_eligible_loan, foir_pct, 
                        norms_reason=norms_reason, age_reason=age_reason, exp_reason=exp_reason, foir_reason=foir_reason, 
                        max_allowed_emi=max_allowed_emi, existing_emi_amount=existing_emi_amount,
                        category_name=category_name
                    )
                    if bank_data_list:
                        for bank_data in bank_data_list:
                            bank_data['eligible'] = True
                        eligible.extend(bank_data_list)
                        added = True

                if not added:
                    reason = "No matching ROI or loan amount range for your eligibility."
                    ineligible.append(CompareLoanService._create_basic_bank_data(bp, reason, category_name))

        except Exception as e:
            logger.error(f"_process_personal_loan error for product_id {loan_product.product_id}: {e}")
            print(f"DEBUG: _process_personal_loan - error: {e}")
            response_data['no_banks_message'] = f"Error processing personal loan: {str(e)}"
        
        print(f"DEBUG: _process_personal_loan - returning eligible count: {len(eligible)}, ineligible count: {len(ineligible)}")
        return {'eligible': eligible, 'ineligible': ineligible}


    @staticmethod
    def _process_home_loan(loan_product, principal, monthly_income, response_data, existing_emi_amount=0.0,
                           annual_profit=0, age=None, experience=0, employment_type=''):
        return CompareLoanService._process_property_based_loan(
            loan_product, principal, monthly_income, response_data, existing_emi_amount,
            annual_profit, age, experience, employment_type,
            loan_type_name="Home Loan",
            apply_experience_check=(employment_type.lower() == 'salaried')
        )

    @staticmethod
    def _process_mortgage_loan(loan_product, principal, monthly_income, response_data, existing_emi_amount=0.0,
                               annual_profit=0, age=None, experience=0, employment_type=''):
        return CompareLoanService._process_property_based_loan(
            loan_product, principal, monthly_income, response_data, existing_emi_amount,
            annual_profit, age, experience, employment_type,
            loan_type_name="Mortgage Loan",
            apply_experience_check=(employment_type.lower() == 'salaried')
        )

    @staticmethod
    def _process_business_loan(loan_product, principal, monthly_income, response_data, existing_emi_amount=0.0,
                              annual_profit=0, age=None, experience=0, employment_type=''):
        return CompareLoanService._process_property_based_loan(
            loan_product, principal, monthly_income, response_data, existing_emi_amount,
            annual_profit, age, experience, employment_type,
            loan_type_name="Business Loan",
            apply_experience_check=False  # Never check experience for business loan
        )

    
    
    @staticmethod
    def _process_property_based_loan(loan_product, principal, monthly_income, response_data, existing_emi_amount,
                                    annual_profit, age, experience, employment_type, loan_type_name="Property Loan",
                                    apply_experience_check=True):
        """Unified logic for Home Loan, Mortgage/LAP, Business Loan"""
        eligible = []
        ineligible = []

        try:
            roi_mains = AdminRateOfInterestModel.objects.filter(
                bank_product__product__product_id=loan_product.product_id
            ).select_related('bank_product__financial_institution')

            if not roi_mains.exists():
                response_data['no_banks_message'] = f"No banks found for {loan_type_name}"
                return {'eligible': eligible, 'ineligible': ineligible}

            for roi_main in roi_mains:
                bp = roi_main.bank_product
                roi_junctions = AdminRateOfInterestJunctionModel.objects.filter(
                    rate_of_interest_id=roi_main.rate_of_interest_id
                )

                if not roi_junctions.exists():
                    ineligible.append(CompareLoanService._create_basic_bank_data(bp, "No interest rate data available for this bank product.", loan_type_name))
                    continue

                foir_pct, sal_min, sal_max = CompareLoanService._fetch_foir_data(bp, None, monthly_income)
                if foir_pct is None:
                    ineligible.append(CompareLoanService._create_basic_bank_data(bp, "No FOIR (Fixed Obligation to Income Ratio) data available for your income range.", loan_type_name))
                    continue

                # Income norms
                is_salaried = employment_type == 'salaried'
                norms = CompareLoanService._fetch_salary_norms(bp, None, 'salaried' if is_salaried else 'self_employee')
                
                if norms:
                    if is_salaried and hasattr(norms, 'min_salary_norm') and norms.min_salary_norm and monthly_income < norms.min_salary_norm:
                        ineligible.append(CompareLoanService._create_basic_bank_data(bp,
                            f"Your monthly income of ₹{monthly_income:,.0f} is below the minimum requirement of ₹{norms.min_salary_norm:,.0f} for this bank.", loan_type_name))
                        continue
                    elif not is_salaried and hasattr(norms, 'min_net_profit') and norms.min_net_profit and annual_profit < norms.min_net_profit:
                        ineligible.append(CompareLoanService._create_basic_bank_data(bp,
                            f"Your annual profit of ₹{annual_profit:,.0f} is below the minimum requirement of ₹{norms.min_net_profit:,.0f} for this bank.", loan_type_name))
                        continue
                    norms_reason = "Income requirement met."
                else:
                    norms_reason = "No specific income norms specified."

                # Age check
                age_req = AdminAgeRequirementModel.objects.filter(bank_product=bp).first()
                if age_req and age and age is not None and not (age_req.min_age <= age <= age_req.max_age):
                    ineligible.append(CompareLoanService._create_basic_bank_data(bp,
                        f"Your age of {age} years does not meet the required range of {age_req.min_age} to {age_req.max_age} years for this bank.", loan_type_name))
                    continue
                elif age_req:
                    age_reason = f"Age {age} meets requirement of {age_req.min_age}-{age_req.max_age} years."
                else:
                    age_reason = "No age requirement."

                # Experience check - CONDITIONAL
                exp_reason = "No experience required."
                if apply_experience_check:
                    exp_junc = AdminExperienceJunctionModel.objects.filter(experience__bank_product=bp).first()
                    if exp_junc:
                        min_exp = exp_junc.min_experience_months
                        max_exp = exp_junc.max_experience_months
                        if max_exp and not (min_exp <= experience <= max_exp):
                            ineligible.append(CompareLoanService._create_basic_bank_data(bp,
                                f"Your experience of {experience} months does not meet the required range of {min_exp} to {max_exp} months.", loan_type_name))
                            continue
                        if not max_exp and experience < min_exp:
                            ineligible.append(CompareLoanService._create_basic_bank_data(bp,
                                f"Your experience of {experience} months is below the minimum requirement of {min_exp} months.", loan_type_name))
                            continue
                        exp_reason = "Experience requirement met."

                foir_reason = f"FOIR {foir_pct:.1f}% applied for your income range."

                added = False
                loan_amount_range_failed = False
                specific_loan_range_issue = None
                foir_calculated_amount = None
                
                for roi_j in roi_junctions:
                    roi_val = getattr(roi_j, 'rate_of_interest', None) or getattr(roi_j, 'roi', None) or roi_main.rate_of_interest
                    if not roi_val:
                        continue

                    tenure_months = 180  # default for home/mortgage
                    tenure_j = TenureJunctionModel.objects.filter(tenure__bank_product=bp).first()
                    if tenure_j and tenure_j.max_tenures:
                        tenure_months = tenure_j.max_tenures

                    # Calculate eligible loan amount first
                    max_eligible, rounded_eligible, selected_amt, foir_status, max_emi = CompareLoanService._calculate_eligible_loan(
                        monthly_income, foir_pct, roi_val, tenure_months, principal, existing_emi_amount
                    )
                    
                    # Store the FOIR calculated amount for messaging
                    if foir_calculated_amount is None and max_eligible is not None:
                        foir_calculated_amount = rounded_eligible

                    # Loan amount range check - MODIFIED TO PROVIDE DETAILED MESSAGES
                    lar = getattr(roi_j, 'loan_amount_range', None)
                    print(f"{lar},'loan amount range for roi,{roi_j}")
                    
                    if lar and '-' in str(lar):
                        try:
                            parts = str(lar).replace('₹','').replace(',','').split('-')
                            min_range = float(parts[0])
                            max_range = float(parts[1])
                            
                            # Check if the selected amount (after FOIR calculation) falls within range
                            if not (min_range <= selected_amt <= max_range):
                                loan_amount_range_failed = True
                                
                                # Create detailed message based on the specific scenario
                                if selected_amt < min_range:
                                    if "Max eligible loan" in foir_status:
                                        specific_loan_range_issue = (
                                            f"Based on your income of ₹{monthly_income:,.0f}/month, we calculated your maximum eligible loan amount as ₹{selected_amt:,.0f}. "
                                            f"However, this bank's minimum loan amount for this offer is ₹{min_range:,.0f}. "
                                            f"Consider increasing your income or exploring other loan options with lower minimum requirements."
                                        )
                                    else:
                                        specific_loan_range_issue = (
                                            f"Your requested loan amount of ₹{principal:,.0f} is below this bank's minimum requirement of ₹{min_range:,.0f} for this offer."
                                        )
                                else:  # selected_amt > max_range
                                    if "Max eligible loan" in foir_status:
                                        specific_loan_range_issue = (
                                            f"Based on your income of ₹{monthly_income:,.0f}/month, we calculated your maximum eligible loan amount as ₹{selected_amt:,.0f}. "
                                            f"However, this bank's maximum loan amount for this offer is ₹{max_range:,.0f}. "
                                            f"Consider applying for a lower amount or exploring other banks with higher loan limits."
                                        )
                                    else:
                                        specific_loan_range_issue = (
                                            f"Your requested loan amount of ₹{principal:,.0f} exceeds this bank's maximum limit of ₹{max_range:,.0f} for this offer. "
                                            f"Consider reducing your loan amount or exploring other banks with higher loan limits."
                                        )
                                continue
                        except Exception as e:
                            print(f"Error parsing loan amount range: {e}")
                            continue

                    # If we passed all checks, process the bank product
                    bank_list = CompareLoanService.process_bank_product(
                        bp, selected_amt, [roi_j], monthly_income, foir_status, max_eligible, foir_pct,
                        norms_reason=norms_reason, age_reason=age_reason, exp_reason=exp_reason,
                        foir_reason=foir_reason, max_allowed_emi=max_emi, existing_emi_amount=existing_emi_amount,
                        category_name=loan_type_name
                    )
                    if bank_list:
                        for b in bank_list:
                            b['eligible'] = True
                        eligible.extend(bank_list)
                        added = True

                if not added:
                    # Provide specific reason for ineligibility
                    final_reason = ""  # Initialize the reason variable
                    
                    if loan_amount_range_failed and specific_loan_range_issue:
                        final_reason = specific_loan_range_issue
                    elif foir_pct and monthly_income and foir_calculated_amount and foir_calculated_amount < principal:
                        # FOIR reduced the loan amount scenario
                        final_reason = (
                            f"Based on your income of ₹{monthly_income:,.0f}/month and FOIR calculation, "
                            f"your maximum eligible loan amount is ₹{foir_calculated_amount:,.0f}. "
                            f"This is less than your requested amount of ₹{principal:,.0f}. "
                            f"Consider increasing your income, reducing existing EMIs, or applying for a lower loan amount."
                        )
                    else:
                        # Generic but helpful message
                        final_reason = (
                            f"No suitable loan offer found matching your profile. "
                            f"This could be due to loan amount requirements, interest rate criteria, "
                            f"or other eligibility factors specific to this bank."
                        )
                    
                    ineligible.append(CompareLoanService._create_basic_bank_data(bp, final_reason, loan_type_name))

        except Exception as e:
            logger.error(f"Error in {loan_type_name}: {e}")
            response_data['no_banks_message'] = f"Error processing {loan_type_name}: {str(e)}"

        return {'eligible': eligible, 'ineligible': ineligible}
    
    
    
    
    # @staticmethod
    # def _process_property_based_loan(loan_product, principal, monthly_income, response_data, existing_emi_amount,
    #                                 annual_profit, age, experience, employment_type, loan_type_name="Property Loan",
    #                                 apply_experience_check=True):
    #     """Unified logic for Home Loan, Mortgage/LAP, Business Loan"""
    #     eligible = []
    #     ineligible = []

    #     try:
    #         roi_mains = AdminRateOfInterestModel.objects.filter(
    #             bank_product__product__product_id=loan_product.product_id
    #         ).select_related('bank_product__financial_institution')

    #         if not roi_mains.exists():
    #             response_data['no_banks_message'] = f"No banks found for {loan_type_name}"
    #             return {'eligible': eligible, 'ineligible': ineligible}

    #         for roi_main in roi_mains:
    #             bp = roi_main.bank_product
    #             roi_junctions = AdminRateOfInterestJunctionModel.objects.filter(
    #                 rate_of_interest_id=roi_main.rate_of_interest_id
    #             )

    #             if not roi_junctions.exists():
    #                 ineligible.append(CompareLoanService._create_basic_bank_data(bp, "No ROI data", loan_type_name))
    #                 continue

    #             foir_pct, sal_min, sal_max = CompareLoanService._fetch_foir_data(bp, None, monthly_income)
    #             if foir_pct is None:
    #                 ineligible.append(CompareLoanService._create_basic_bank_data(bp, "No FOIR data", loan_type_name))
    #                 continue

    #             # Income norms
    #             is_salaried = employment_type == 'salaried'
    #             norms = CompareLoanService._fetch_salary_norms(bp, None, 'salaried' if is_salaried else 'self_employee')
    #             norms_reason = ""
    #             if norms:
    #                 if is_salaried and hasattr(norms, 'min_salary_norm') and norms.min_salary_norm and monthly_income < norms.min_salary_norm:
    #                     ineligible.append(CompareLoanService._create_basic_bank_data(bp,
    #                         f"Monthly income below minimum ₹{norms.min_salary_norm:,.0f}", loan_type_name))
    #                     continue
    #                 elif not is_salaried and hasattr(norms, 'min_net_profit') and norms.min_net_profit and annual_profit < norms.min_net_profit:
    #                     ineligible.append(CompareLoanService._create_basic_bank_data(bp,
    #                         f"Annual profit below minimum ₹{norms.min_net_profit:,.0f}", loan_type_name))
    #                     continue
    #                 norms_reason = "Income requirement met."

    #             # Age check
    #             age_req = AdminAgeRequirementModel.objects.filter(bank_product=bp).first()
    #             age_reason = "No age requirement."
    #             if age_req and age and age is not None and not (age_req.min_age <= age <= age_req.max_age):
    #                 ineligible.append(CompareLoanService._create_basic_bank_data(bp,
    #                     f"Age {age} not in range {age_req.min_age}-{age_req.max_age}", loan_type_name))
    #                 continue
    #             elif age_req:
    #                 age_reason = f"Age {age} meets requirement."

    #             # Experience check - CONDITIONAL
    #             exp_reason = "No experience required."
    #             if apply_experience_check:
    #                 exp_junc = AdminExperienceJunctionModel.objects.filter(experience__bank_product=bp).first()
    #                 if exp_junc:
    #                     min_exp = exp_junc.min_experience_months
    #                     max_exp = exp_junc.max_experience_months
    #                     if max_exp and not (min_exp <= experience <= max_exp):
    #                         ineligible.append(CompareLoanService._create_basic_bank_data(bp,
    #                             f"Experience must be {min_exp}–{max_exp} months", loan_type_name))
    #                         continue
    #                     if not max_exp and experience < min_exp:
    #                         ineligible.append(CompareLoanService._create_basic_bank_data(bp,
    #                             f"Minimum {min_exp} months experience required", loan_type_name))
    #                         continue
    #                     exp_reason = "Experience requirement met."

    #             foir_reason = f"FOIR {foir_pct:.1f}% applied."

    #             added = False
    #             for roi_j in roi_junctions:
    #                 roi_val = getattr(roi_j, 'rate_of_interest', None) or getattr(roi_j, 'roi', None) or roi_main.rate_of_interest
    #                 if not roi_val:
    #                     continue

    #                 tenure_months = 180  # default for home/mortgage
    #                 tenure_j = TenureJunctionModel.objects.filter(tenure__bank_product=bp).first()
    #                 if tenure_j and tenure_j.max_tenures:
    #                     tenure_months = tenure_j.max_tenures

    #                 # Loan amount range check
    #                 lar = getattr(roi_j, 'loan_amount_range', None)
    #                 print(f"{lar},'loan amount range for roi,{roi_j}")
    #                 if lar and '-' in str(lar):
    #                     try:
    #                         parts = str(lar).replace('₹','').replace(',','').split('-')
    #                         if not (float(parts[0]) <= principal <= float(parts[1])):
    #                             continue
    #                     except:
    #                         pass

    #                 max_eligible, rounded_eligible, selected_amt, foir_status, max_emi = CompareLoanService._calculate_eligible_loan(
    #                     monthly_income, foir_pct, roi_val, tenure_months, principal, existing_emi_amount
    #                 )

    #                 bank_list = CompareLoanService.process_bank_product(
    #                     bp, selected_amt, [roi_j], monthly_income, foir_status, max_eligible, foir_pct,
    #                     norms_reason=norms_reason, age_reason=age_reason, exp_reason=exp_reason,
    #                     foir_reason=foir_reason, max_allowed_emi=max_emi, existing_emi_amount=existing_emi_amount,
    #                     category_name=loan_type_name
    #                 )
    #                 if bank_list:
    #                     for b in bank_list:
    #                         b['eligible'] = True
    #                     eligible.extend(bank_list)
    #                     added = True

    #             if not added:
    #                 ineligible.append(CompareLoanService._create_basic_bank_data(bp, "No matching offer found", loan_type_name))

    #     except Exception as e:
    #         logger.error(f"Error in {loan_type_name}: {e}")
    #         response_data['no_banks_message'] = f"Error processing {loan_type_name}"

    #     return {'eligible': eligible, 'ineligible': ineligible}
    

    @staticmethod
    def get_comparison_data(customer_id, product_id=None, application_id=None):
        response_data = {
            'user': None, 'user_loan_amount': "N/A", 'all_offers': [], 'no_banks_message': None,
            'customer_id': None, 'application_id': None, 'product_id': None, 'product_name':None
        }

        try:
            customer = Customer.objects.get(customer_id=customer_id)
            response_data['customer_id'] = customer.customer_id

            query = CustomerApplicationsModel.objects.filter(customer_id=customer)
            if product_id:
                query = query.filter(Q(product_id=product_id) | Q(product_id__product_name=product_id))
            loan_application = query.order_by('-created_at').first()

            if application_id:
                loan_application = CustomerApplicationsModel.objects.get(application_id=application_id)

            if not loan_application:
                response_data['no_banks_message'] = "No application found"
                return response_data

            monthly_income = CompareLoanService._monthly_income_from_application(loan_application)
            principal = loan_application.loan_amount or 0
            response_data['user_loan_amount'] = f"₹{principal:,.0f}" if principal else "N/A"
            response_data['user'] = {
                'first_name': loan_application.first_name or '',
                'last_name': loan_application.last_name or '',
                'email': loan_application.email or '',
                'phone_number': loan_application.phone_number or '',
                'monthly_salary': f"₹{monthly_income:,.0f}"
            }
            response_data['application_id'] = loan_application.application_id
            
            # Product detection
            product_identifier = getattr(loan_application, 'product_id', None) or getattr(loan_application, 'product_name', None)
            loan_product = AdminProductMasterModel.objects.get(
                Q(product_id=product_identifier) | Q(product_name=product_identifier)
            )
            print(type(loan_product),'loan product object')
            print(f"DEBUG: Product name from DB: {loan_product.product_name}")  # ADD THIS
            response_data['product_name'] = loan_product.product_name
            response_data['product_id'] = loan_product.product_id
            print(f"DEBUG: response_data after setting product_name: {response_data['product_name']}")
            
            


            # Common variables
            existing_emi_amount = float(loan_application.monthly_emi_amount or 0) if loan_application.existing_emi == 'yes' else 0.0
            annual_profit = getattr(loan_application, 'company_latest_year_profit', 0) or 0 
            age = int(loan_application.age) if loan_application.age else None
            if not age and loan_application.dob:
                today = date.today()
                age = today.year - loan_application.dob.year - ((today.month, today.day) < (loan_application.dob.month, loan_application.dob.day))
            experience = int(loan_application.experience or 0)
            employment_type = (loan_application.employment_type or "").lower()
            if not employment_type and (loan_application.business_type or loan_application.business_loan_type):
                employment_type = "self_employed_business"

            product_name_lower = loan_product.product_name.lower()

            # Routing Logic
            if "credit card" in product_name_lower:
                result = CompareLoanService._process_credit_card(loan_application, loan_product, response_data, age=age)

            elif product_name_lower == "personal loan":
                company_id = loan_application.current_company.strip() if loan_application.current_company else None
                result = CompareLoanService._process_personal_loan(
                    loan_application, loan_product, principal, monthly_income, response_data, company_id,
                    existing_emi_amount, is_business_loan=False, annual_profit=annual_profit,
                    age=age, experience=experience, employment_type=employment_type
                )

            elif "home loan" == product_name_lower:
                result = CompareLoanService._process_home_loan(
                    loan_product, principal, monthly_income, response_data,
                    existing_emi_amount, annual_profit, age, experience, employment_type
                )

            elif 'mortgage loan' == product_name_lower:
                result = CompareLoanService._process_mortgage_loan(
                    loan_product, principal, monthly_income, response_data,
                    existing_emi_amount, annual_profit, age, experience, employment_type
                )

            elif "business loan" == product_name_lower :
                result = CompareLoanService._process_business_loan(
                    loan_product, principal, monthly_income, response_data,
                    existing_emi_amount, annual_profit, age, experience, employment_type
                )

            # else:
            #     # Fallback
            #     result = CompareLoanService._process_non_personal_loan(...)  # keep old if needed

            response_data['all_offers'] = result.get('eligible', []) + result.get('ineligible', [])
            if not response_data['all_offers']:
                response_data['no_banks_message'] = "No offers found matching your profile"

        except Exception as e:
            logger.error(f"get_comparison_data error: {e}")
            response_data['no_banks_message'] = str(e)

        return response_data



    @staticmethod
    def process_bank_product(bp, principal, roi_entries, monthly_income=0.0, foir_status="Eligible",
                            max_eligible_loan=None, foir_pct=None, norms_reason="", 
                            age_reason="", exp_reason="", foir_reason="", max_allowed_emi=0.0, 
                            existing_emi_amount=0.0, category_name="General"):
        """
        FULLY DEBUGGED VERSION — Shows exactly why a bank is added or skipped
        """
        banks = []
        print(f"\n{'='*80}")
        print(f"DEBUG: process_bank_product START → Bank: {bp.financial_institution.bank_name} | Product ID: {bp.bank_product_id}")
        print(f"       → Requested Amount: ₹{principal:,.0f} | FOIR Status: {foir_status}")
        print(f"       → Category: {category_name}")

        try:
            # 1. AGE REQUIREMENT
            age_requirement = AdminAgeRequirementModel.objects.filter(bank_product=bp).first()
            if age_requirement:
                age_range = f"{age_requirement.min_age} - {age_requirement.max_age}"
                print(f"       Age Rule: {age_range} years [OK]")
            else:
                age_range = "N/A"
                print(f"       Age Rule: Not set → Accepted        [OK]")

            # 2. EXPERIENCE REQUIREMENT (SAFE)
            experience = AdminExperienceJunctionModel.objects.filter(experience__bank_product=bp).first()
            if experience:
                if experience.max_experience_months:
                    experience_display = f"{experience.min_experience_months} - {experience.max_experience_months} months"
                else:
                    experience_display = f"{experience.min_experience_months} months+"
                print(f"       Experience Rule: {experience_display}        [OK]")
            else:
                experience_display = "N/A"
                print(f"       Experience Rule: Not set → Accepted        [OK]")

            # 3. TENURE (SAFE — WAS CRASHING HERE BEFORE)
            tenure_data = TenureJunctionModel.objects.filter(tenure__bank_product=bp).first()
            if tenure_data:
                if tenure_data.max_tenures and tenure_data.min_tenures:
                    tenure = f"{tenure_data.min_tenures} - {tenure_data.max_tenures} months"
                elif tenure_data.max_tenures:
                    tenure = f"Up to {tenure_data.max_tenures} months"
                elif tenure_data.min_tenures:
                    tenure = f"Min {tenure_data.min_tenures} months"
                else:
                    tenure = "Flexible"
                print(f"       Tenure Rule: {tenure}        [OK]")
            else:
                tenure = "N/A"
                print(f"       Tenure Rule: Not set → Accepted        [OK]")

            # 4. ROI ENTRIES LOOP
            print(f"       Found {len(roi_entries)} ROI entries to process...")
            print('type of roi entries is ',type(roi_entries))
            
            if roi_entries:
                for idx, roi in enumerate(roi_entries, 1):
                    print(f"\n       → Processing ROI Entry #{idx}...")
                    try:
                        # Loan Amount Range Check
                        lar = getattr(roi, 'loan_amount_range', None)
                        if lar and '-' in str(lar):
                            try:
                                clean = lambda x: float(str(x).replace('₹', '').replace(',', '').strip())
                                min_loan_str, max_loan_str = str(lar).split('-', 1)
                                min_loan = clean(min_loan_str)
                                max_loan = clean(max_loan_str)

                                if not (min_loan <= float(principal) <= max_loan):
                                    print(f"         REJECTED: Loan ₹{principal:,.0f} NOT in allowed range → SKIPPED")
                                    continue

                            except Exception as e:
                                print(f"         ERROR: Could not parse loan range '{lar}' → SKIPPING BANK | Error: {e}")
                                continue   
                        else:
                            print(f"         No loan amount range set → Accept all amounts        [OK]")

                        # ROI Value
                        roi_val = getattr(roi, 'rate_of_interest', None) or getattr(roi, 'roi', None)
                        if roi_val is None:
                            print(f"         REJECTED: ROI value is missing → SKIP ROI")
                            continue
                        roi_display = f"{roi_val}%"
                        print(f"         ROI: {roi_display}        [OK]")

                        # EMI Calculation
                        tenure_months = 60
                        if tenure_data and getattr(tenure_data, 'max_tenures', None):
                            tenure_months = tenure_data.max_tenures
                        try:
                            emi = CompareLoanService.calculate_emi(float(principal), float(roi_val), tenure_months)
                            emi_display = f"₹{emi:,.0f}"
                            print(f"         EMI Calculated: {emi_display} (Tenure: {tenure_months} months)        [OK]")
                        except Exception as e:
                            emi_display = "N/A"
                            print(f"         EMI Calculation FAILED: {e}")

                        # Processing Fee
                        pf = getattr(roi, 'processing_fee', None)
                        processing_fee_display = f"₹{float(pf):,.0f}" if pf else "N/A"

                        # Eligible Loan Amount Display
                        eligible_loan_amount_display = f"₹{max_eligible_loan:,.0f}" if max_eligible_loan else "N/A"

                        # Build narrative — 100% your original
                        narrative = f"We collected your monthly income as ₹{monthly_income:,.2f} from the application."
                        if existing_emi_amount > 0:
                            narrative += f" Since you have an existing EMI of ₹{existing_emi_amount:,.2f}, we subtracted it from the allowable EMI to get the max allowed EMI of ₹{max_allowed_emi:,.2f}, calculated as (monthly income * FOIR% / 100) - existing EMI."
                        else:
                            narrative += f" You have no existing EMI, so the max allowed EMI is ₹{max_allowed_emi:,.2f}, calculated as (monthly income * FOIR% / 100)."
                        narrative += f" {foir_reason}"
                        if max_eligible_loan is not None:
                            narrative += f" Using this max allowed EMI, interest rate, and tenure, we calculated the max eligible loan amount as ₹{max_eligible_loan:,.0f} using the reverse EMI formula."
                        if 'min_loan' in locals() and min_loan is not None:
                            narrative += f" Your loan amount falls within the bank's range of ₹{min_loan:,.0f} to ₹{max_loan:,.0f} for this ROI."
                        if foir_status != "Eligible":
                            narrative += f" However, {foir_status.lower()}."
                        if norms_reason:
                            narrative += f" {norms_reason}"
                        if age_reason:
                            narrative += f" {age_reason}"
                        if exp_reason:
                            narrative += f" {exp_reason}"

                        # FINAL: Add Bank
                        bank_data = {
                            'name': bp.financial_institution.bank_name,
                            'short_name': bp.financial_institution.short_name,
                            'website': bp.financial_institution.website or '#',
                            'logo': bp.financial_institution.logo.url if bp.financial_institution.logo else None,
                            'loan_amount_range': str(lar) if lar else "N/A",
                            'eligible_loan_amount': eligible_loan_amount_display,
                            'selected_loan_amount': f"₹{principal:,.0f}",
                            'roi': roi_display,
                            'foir_percentage': f"{float(foir_pct):.2f}%" if foir_pct else "N/A",
                            'emi': emi_display,
                            'processing_fee': processing_fee_display,
                            'tenure': tenure,
                            'age_range': age_range,
                            'salary_range': getattr(roi, 'salary_range', None) or "N/A",
                            'experience': experience_display,
                            'foir_status': foir_status,
                            'eligibility_reason': narrative,
                            'category_name': category_name,
                            'eligible': True
                        }
                        banks.append(bank_data)
                        print(f"       SUCCESS: {bp.financial_institution.bank_name} ADDED TO ELIGIBLE OFFERS")

                    except Exception as e:
                        print(f"       ERROR in ROI #{idx}: {e} → SKIPPED")
                        logger.error(f"ROI processing error: {e}")
                        continue
            else:
                print(f"       WARNING: No ROI entries found for this bank!")

        except Exception as e:
            print(f"       CRITICAL ERROR in process_bank_product: {e}")
            logger.error(f"process_bank_product failed: {e}")

        print(f"{'='*80}")
        print(f"FINAL RESULT → Returning {len(banks)} bank(s) for {bp.financial_institution.bank_name}")
        print(f"{'='*80}\n")
        return banks


    

class GuestMatchingOffersService:
    """
    Service for processing loan comparisons directly from frontend parameters
    without creating database records for guest users
    """
    
    @staticmethod
    def calculate_age_from_dob(dob):
        """
        Calculate age from date of birth
        """
        try:
            if isinstance(dob, str):
                # Parse string date (YYYY-MM-DD)
                dob_date = date.fromisoformat(dob)
            else:
                dob_date = dob
                
            today = date.today()
            age = today.year - dob_date.year - ((today.month, today.day) < (dob_date.month, dob_date.day))
            return age
        except Exception as e:
            logger.error(f"Error calculating age from DOB: {e}")
            return None

    @staticmethod
    def validate_product_requirements(loan_product, request_data):
        """
        Validate that all required fields for the specific product type are provided
        Only include fields needed for loan eligibility calculation
        """
        product_name = loan_product.product_name.lower()
        missing_fields = []
        
        # Set default employment_type if not provided
        # if not request_data.get('employment_type'):
        #     request_data['employment_type'] = 'salaried'
        #     print("DEBUG: employment_type not provided, defaulting to 'salaried'")
        
        # Calculate age from DOB if provided
        if request_data.get('dob') and not request_data.get('age'):
            calculated_age = GuestMatchingOffersService.calculate_age_from_dob(request_data.get('dob'))
            if calculated_age:
                request_data['age'] = calculated_age
                print(f"DEBUG: Calculated age from DOB: {calculated_age}")
        
        # # Set default age if not provided and no DOB
        # if not request_data.get('age') and not request_data.get('dob'):
        #     request_data['age'] = 30  # Default age
        #     print("DEBUG: age not provided, defaulting to 30 years")
        
        # Only fields needed for loan calculation - no personal identification fields
        product_requirements = {
            # Personal Loan - only need income and basic eligibility fields
            'personal loan': ['monthly_net_income'],
            
            # Home/Mortgage Loan - need property details and income
            'home loan': ['property_type', 'property_location', 'property_value'],
            'mortgage loan': ['property_type', 'property_location', 'property_value'],
            
            # Credit Cards - need income and basic eligibility
            'credit cards': ['annual_net_income'],
            
            # Business Loan - need business financials
            'business loan': ['company_latest_year_profit', 'company_latest_year_turn_over', 
                            'date_of_incorporation', 'business_loan_type', 'business_type']
        }
        
        # Find matching product type
        required_fields = []  # No mandatory fields except those specific to product
        
        # Check by product name patterns
        for product_pattern, fields in product_requirements.items():
            if product_pattern in product_name:
                required_fields = fields
                break
        
        # Additional employment-type specific field requirements
        employment_type = request_data.get('employment_type', 'salaried')
        
        # For salaried employment in home loans or credit cards
        if employment_type == 'salaried' and any(term in product_name for term in ['home', 'mortgage', 'credit']):
            if 'annual_net_income' not in required_fields and 'annual_net_income' in request_data:
                # If annual net income is provided, add it to validation
                required_fields.append('annual_net_income')
        
        # For self-employed in home/mortgage loans, business fields are needed
        elif employment_type in ['self_employed_business', 'self_employed_professional'] and any(term in product_name for term in ['home', 'mortgage']):
            business_fields = ['company_latest_year_profit', 'company_latest_year_turn_over', 
                             'date_of_incorporation', 'business_company_name', 'business_type']
            # Add business fields to required fields
            for field in business_fields:
                if field not in required_fields:
                    required_fields.append(field)
        
        # Check if all required fields are provided
        for field in required_fields:
            if field not in request_data or request_data.get(field) in [None, '']:
                missing_fields.append(field)
        
        # Additional business loan validations
        if 'business loan' in product_name:
            business_loan_type = request_data.get('business_loan_type')
            if not business_loan_type:
                missing_fields.append('business_loan_type')
        
        return {
            'is_valid': len(missing_fields) == 0,
            'missing_fields': missing_fields,
            'product_type': product_name
        }

    @staticmethod
    def create_guest_application(product_id, request_data):
        """
        Create a guest application object with only fields needed for loan calculation
        """
        class GuestApplication:
            def __init__(self, product_id, request_data):
                
                self.application_id = f"guest_{uuid.uuid4().hex[:30]}"
                self.product_id = product_id
                
                # Calculate age from DOB if provided
                self.dob = request_data.get('dob')
                self.age = request_data.get('age')
                
                if self.dob and not self.age:
                    self.age = GuestMatchingOffersService.calculate_age_from_dob(self.dob)
                

                self.employment_type = request_data.get('employment_type')
                self.current_company = request_data.get('company_name')
                self.other_current_company = request_data.get('other_current_company')
                self.experience = request_data.get('experience') 
                

                

                
                # Loan amount (optional - will be calculated if not provided)
                self.loan_amount = request_data.get('loan_amount')
                
                # Existing EMI (affects eligibility)
                self.existing_emi = 'yes' if request_data.get('existing_emi_amount', 0) > 0 else 'no'
                self.monthly_emi_amount = request_data.get('existing_emi_amount', 0)
                
                # Property details (for home loans, LAP)
                self.property_type = request_data.get('property_type')
                self.property_value = request_data.get('property_value')
                self.property_location = request_data.get('property_location')
                
                # Business details (for business loans)
                self.business_type = request_data.get('business_type')
                self.business_loan_type = request_data.get('business_loan_type')
                self.business_company_name = request_data.get('business_company_name')
                self.company_latest_year_turn_over = request_data.get('company_latest_year_turn_over')
                self.company_latest_year_profit = request_data.get('company_latest_year_profit')
                self.date_of_incorporation = request_data.get('date_of_incorporation')
                
                # Default values for compatibility with existing service
                self.first_name = "Guest"
                self.last_name = "User"
                self.email = "guest@example.com"
                self.phone_number = "0000000000"
                self.residence_city = "Unknown"
                self.pan = "ABCDE1234F"
                self.gender = "male"
                self.residency_type = request_data.get('residency_type')
                self.secured = request_data.get('secured', False)
                self.unsecured = request_data.get('unsecured', False)
                self.monthly_net_income = request_data.get('monthly_net_income',None)
                self.annual_net_income = request_data.get('annual_net_income',None)
                self.business_company_pan_number = request_data.get('business_company_pan_number')
                self.legal_copy_status = True
                self.user_consent = True
                
        return GuestApplication(product_id, request_data)

    @staticmethod
    def get_guest_matching_offers(product_id, request_data):
        """
        Main service method to get matching offers for guest users
        """
        response_data = {
            'user': None,
            'user_loan_amount': "N/A",
            'all_offers': [],
            'no_banks_message': None,
            'customer_id': None,
            'application_id': None,
            'product_id': None,
            'processing_errors': [],
            'debug_info': {},
            'calculated_loan_amount': 'N/A'
        }
        
        print(f"DEBUG: get_guest_matching_offers - product_id: {product_id}")
        
        try:
            # Validate product exists
            try:
                loan_product = AdminProductMasterModel.objects.get(product_id=product_id)
                print(f"DEBUG: get_guest_matching_offers - loan_product found: {loan_product.product_id}")
            except AdminProductMasterModel.DoesNotExist:
                response_data['no_banks_message'] = f"Loan product with ID {product_id} not found"
                return response_data

            # Validate product requirements (only fields needed for calculation)
            validation_result = GuestMatchingOffersService.validate_product_requirements(loan_product, request_data)
            if not validation_result['is_valid']:
                response_data['no_banks_message'] = f"Missing required fields: {', '.join(validation_result['missing_fields'])}"
                return response_data

            # Create guest application
            guest_application = GuestMatchingOffersService.create_guest_application(product_id, request_data)

            print(guest_application.__dict__,'guest application after creation')
            
            # Set user info for response (only relevant fields)
            response_data['user'] = {
                'employment_type': guest_application.employment_type,
                'monthly_salary': f"₹{float(guest_application.monthly_net_income):,.2f}" if guest_application.monthly_net_income else "N/A",
                'annual_salary': f"₹{float(guest_application.annual_net_income):,.2f}" if guest_application.annual_net_income else "N/A",
                'company': guest_application.current_company or guest_application.other_current_company or 'Not specified',
                'experience': f"{guest_application.experience} months" if guest_application.experience else "N/A",
                'age': guest_application.age
            }
            
            response_data['product_id'] = product_id
            response_data['application_id'] = guest_application.application_id
            response_data['user_loan_amount'] = f"₹{guest_application.loan_amount:,.2f}" if guest_application.loan_amount else "N/A"

            # Get matching offers using existing service
            offers_data = GuestMatchingOffersService._get_matching_offers(
                guest_application, loan_product
            )
            
            # Merge the results
            response_data.update(offers_data)
                
        except Exception as e:
            logger.error(f"get_guest_matching_offers error: {e}")
            response_data['no_banks_message'] = f"Error processing request: {str(e)}"
            response_data['processing_errors'].append(str(e))
        
        return response_data

    @staticmethod
    def _get_matching_offers(guest_application, loan_product):
        """
        Updated to use new loan-specific processors (Home, Mortgage, Business)
        while keeping backward compatibility and not removing any old logic
        """
        response_data = {
            'all_offers': [],
            'no_banks_message': None,
            'calculated_loan_amount': 'N/A'
        }

        try:
            monthly_income = CompareLoanService._monthly_income_from_application(guest_application)
            print(f"DEBUG: Guest _get_matching_offers - monthly_income: {monthly_income}")
            employment_type = None
            principal = guest_application.loan_amount
            existing_emi_amount = float(guest_application.monthly_emi_amount or 0)
            annual_profit = float(guest_application.company_latest_year_profit or 0)
            age = guest_application.age
            experience = int(guest_application.experience or 0)
            
            if employment_type is None and loan_product.product_name.lower() == 'business loan':
                employment_type = ''

            else:
                employment_type = guest_application.employment_type.lower()

            employment_type = employment_type
            company_id = guest_application.current_company

            product_name_lower = loan_product.product_name.lower()
            temp_response = {'no_banks_message': None}

            print(f"DEBUG: Processing product: {loan_product.product_name} | Type: {employment_type}")

            # NEW: Smart routing — use specific processors when available
            if "credit card" in product_name_lower or "credit cards" in product_name_lower:
                result = CompareLoanService._process_credit_card(
                    guest_application, loan_product, temp_response, age=age
                )

            elif product_name_lower == "personal loan":
                result = CompareLoanService._process_personal_loan(
                    loan_application=guest_application,
                    loan_product=loan_product,
                    principal=principal,
                    monthly_income=monthly_income,
                    response_data=temp_response,
                    company_id=company_id,
                    existing_emi_amount=existing_emi_amount,
                    is_business_loan=False,
                    annual_profit=annual_profit,
                    age=age,
                    experience=experience,
                    employment_type=employment_type
                )

            # NEW: Use specific loan processors instead of generic non-personal
            elif "home loan" in product_name_lower:
                result = CompareLoanService._process_home_loan(
                    loan_product=loan_product,
                    principal=principal,
                    monthly_income=monthly_income,
                    response_data=temp_response,
                    existing_emi_amount=existing_emi_amount,
                    annual_profit=annual_profit,
                    age=age,
                    experience=experience,
                    employment_type=employment_type
                )

            elif "mortgage loan" in product_name_lower:
                result = CompareLoanService._process_mortgage_loan(
                    loan_product=loan_product,
                    principal=principal,
                    monthly_income=monthly_income,
                    response_data=temp_response,
                    existing_emi_amount=existing_emi_amount,
                    annual_profit=annual_profit,
                    age=age,
                    experience=experience,
                    employment_type=employment_type
                )

            elif "business loan" in product_name_lower :
                result = CompareLoanService._process_business_loan(
                    loan_product=loan_product,
                    principal=principal,
                    monthly_income=monthly_income,
                    response_data=temp_response,
                    existing_emi_amount=existing_emi_amount,
                    annual_profit=annual_profit,
                    age=age,
                    experience=experience,
                    employment_type=employment_type
                )

            else:
                # FALLBACK: Keep your original logic — totally safe, nothing removed
                print("DEBUG: Falling back to _process_non_personal_loan (legacy path)")
                result = CompareLoanService._process_non_personal_loan(
                    loan_product, principal, monthly_income, temp_response,
                    existing_emi_amount, 
                    is_business_loan=bool(guest_application.business_loan_type),
                    annual_profit=annual_profit,
                    age=age,
                    experience=experience,
                    employment_type=employment_type
                )

            # Merge results — unchanged
            all_offers = result.get('eligible', []) + result.get('ineligible', [])
            response_data['all_offers'] = all_offers
            response_data['no_banks_message'] = temp_response.get('no_banks_message')

            if all_offers and 'selected_loan_amount' in all_offers[0]:
                response_data['calculated_loan_amount'] = all_offers[0]['selected_loan_amount']

            if not all_offers and not response_data['no_banks_message']:
                response_data['no_banks_message'] = f"No banks offering {loan_product.product_name} found for the provided criteria"
            elif not result.get('eligible', []) and not response_data['all_offers'] and not response_data['no_banks_message']:
                response_data['no_banks_message'] = "No eligible offers found, but here are the available offers with reasons."

        except Exception as e:
            logger.error(f"_get_matching_offers error: {e}", exc_info=True)
            response_data['no_banks_message'] = "Error processing your request. Please try again."

        return response_data

   


class CustomerAppliedBanksService:
    @staticmethod
    def get_all_applied_banks(customer_id, search=None, ordering=None, application_id=None):
        """Get basic applied banks queryset (keep original logic)."""
        try:
            queryset = CustomerAppliedBanksModel.objects.filter(customer_id=customer_id).select_related(
                'bank_product', 'application', 'application__product_id'
            )
            
            print(len(queryset), 'queryset length before filtering with application id')

            if application_id:
                queryset = queryset.filter(application_id=application_id)
                print(len(queryset), 'queryset length after filtering with application id')
            
            if search:
                queryset = queryset.filter(Q(bank_name__icontains=search))

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching applied banks: {e}")
            return CustomerAppliedBanksModel.objects.none()
        

    @staticmethod
    def get_single_application_applied_banks_details(customer_id, application_id):
        """Get complete details for a specific application with shared documents across all banks."""
        try:
            # Step 1: Get the application with all necessary related data
            application = CustomerApplicationsModel.objects.select_related(
                'product_id', 'customer_id'
            ).prefetch_related(
                'application_documents__document'  # Get all application documents
            ).get(customer_id=customer_id, application_id=application_id)
            
            # Step 2: Get all applied banks for this application
            applied_banks_qs = CustomerAppliedBanksModel.objects.filter(
                customer_id=customer_id,
                application_id=application_id
            ).select_related(
                'bank_product',
                'applied_card'
            ).order_by('created_at')  # Or any preferred ordering
            
            applied_banks_list = list(applied_banks_qs)
            
            if not applied_banks_list:
                return {
                    'status': 'error',
                    'message': 'No applied banks found for this application',
                    'application_id': application_id,
                    'data': [],
                    'application': None,
                    'application_documents': [],
                    'document_requirements': {}
                }
            
            # Step 3: Get product_id for document requirements
            product_id = getattr(application, 'product_id_id', 
                            getattr(application.product_id, 'product_id', None))
            
            # Step 4: Calculate document requirements once (shared across all banks)
            document_requirements = {}
            if product_id:
                document_requirements = CustomerAppliedBanksService.check_document_requirements(
                    customer_id, application_id, product_id
                )
            
            # Step 5: Serialize application documents once (shared across all banks)
            application_documents_data = []
            for app_doc in application.application_documents.all():
                doc_data = GetApplicationDocumentsSerializer(app_doc).data
                application_documents_data.append(doc_data)
            
            # Step 6: Serialize application basic info
            application_serializer = CustomerApplicationsSerializer(application)  # You'll need this serializer
            application_data = application_serializer.data
            
            # Step 7: Prepare applied banks data (without documents/requirements)
            applied_banks_data = []
            for applied_bank in applied_banks_list:
                bank_data = CustomerAppliedBanksSerializer(applied_bank).data
                applied_banks_data.append(bank_data)
            
            # Step 8: Build final response structure
            response = {
                'status': 'success',
                'total_applied_banks': len(applied_banks_data),
                'application_id': application_id,
                'product_id': product_id,

                'has_pending_documents': document_requirements.get('required', False),
                'document_requirements': document_requirements,  # Shared across all banks
                'application_documents': application_documents_data,  # Shared across all banks
                
                
                
                # 'missing_documents': document_requirements.get('required_documents', []),
                
                'applied_banks': applied_banks_data
                
            }
            
            return response
            
        except CustomerApplicationsModel.DoesNotExist:
            return {
                'status': 'error',
                'message': 'Application not found',
                'application_id': application_id,
                'data': [],
                'application': None,
                'application_documents': [],
                'document_requirements': {}
            }
        except Exception as e:
            print(f"❌ Error in get_single_application_applied_banks_details: {e}")
            logger.error(f"Error fetching single application details: {e}", exc_info=True)
            return {
                'status': 'error',
                'message': 'Failed to fetch application details',
                'application_id': application_id,
                'data': [],
                'application': None,
                'application_documents': [],
                'document_requirements': {}
            }
    

    @staticmethod
    def generate_loan_id():
        today_str = now().strftime("%Y%m%d")
        prefix = "INS" + today_str
        today_count = CustomerAppliedBanksModel.objects.filter(
            created_at__date=now().date()
        ).count() + 1
        return f"{prefix}{today_count:02d}"
    

    
    
        
    @staticmethod
    def check_document_requirements(customer_id, application_id, product_id):
        print('inside document filtering logic')
        try:
            # Get product details
            product = AdminProductMasterModel.objects.get(product_id=product_id)
            product_type = product.product_name.lower()
            print(f"Product type: {product_type}")
            logger.info(f"Checking document requirements for product: {product_type}, application_id: {application_id}")

            # Get customer employment type from application
            application = CustomerApplicationsModel.objects.get(
                application_id=application_id, 
                customer_id=customer_id
            )
            employment_type = application.employment_type.lower() if application.employment_type else None
            print(f"Employment type: {employment_type}")
            logger.info(f"Employment type: {employment_type}")

            # Get existing documents
            existing_docs = CustomerDocument.objects.filter(customer_id=customer_id)
            existing_doc_types = existing_docs.values_list('customer_document_type', flat=True)
            print(f"Existing document types: {list(existing_doc_types)}")
            logger.info(f"Existing document types: {list(existing_doc_types)}")

            requirements = {
                'required': False,
                'required_documents': [],
                'message': 'No additional documents required'
            }

            # MANDATORY DOCUMENTS FOR ALL LOAN TYPES
            mandatory_docs = [
                CustomerDocument.DocumentChoices.PANCARD,
                CustomerDocument.DocumentChoices.AADHARCARDFRONT,
                CustomerDocument.DocumentChoices.AADHARCARDBACK,
                CustomerDocument.DocumentChoices.THREEMONTHSBANKSTATEMENT,
                CustomerDocument.DocumentChoices.COMPANYIDCARD
            ]
            missing_mandatory = [doc for doc in mandatory_docs if doc not in existing_doc_types]
            print(f"Missing mandatory documents: {missing_mandatory}")
            logger.info(f"Missing mandatory documents: {missing_mandatory}")

            # PERSONAL LOAN
            if product_type == 'personal loan':
                required_docs = missing_mandatory.copy()
                # Dynamic payslips
                required_payslip_keys = get_past_three_months_payslips()
                print(f"Required payslip keys: {required_payslip_keys}")
                logger.info(f"Required payslip keys: {required_payslip_keys}")
                missing_payslips = []
                for key in required_payslip_keys:
                    payslips = existing_docs.filter(customer_document_type=key)
                    if not payslips.exists() or not payslips.filter(created_at__gte=timezone.now() - timedelta(days=90)).exists():
                        missing_payslips.append(key)
                if missing_payslips:
                    required_docs.extend(missing_payslips)
                    print(f"Missing payslips: {missing_payslips}")
                    logger.info(f"Missing payslips: {missing_payslips}")
                if required_docs:
                    requirements['required'] = True
                    requirements['required_documents'] = required_docs
                    requirements['message'] = 'Mandatory documents required for personal loan'

            # HOME LOAN or CREDIT CARDS
            elif product_type in ['home loan', 'credit cards']:
                required_docs = missing_mandatory.copy()
                
                # Income docs based on employment type
                if employment_type == 'salaried':
                    # Dynamic payslips
                    required_payslip_keys = get_past_three_months_payslips()
                    print(f"Required payslip keys: {required_payslip_keys}")
                    logger.info(f"Required payslip keys: {required_payslip_keys}")
                    missing_payslips = []
                    for key in required_payslip_keys:
                        payslips = existing_docs.filter(customer_document_type=key)
                        if not payslips.exists() or not payslips.filter(created_at__gte=timezone.now() - timedelta(days=90)).exists():
                            missing_payslips.append(key)
                    if missing_payslips:
                        required_docs.extend(missing_payslips)
                        print(f"Missing payslips: {missing_payslips}")
                        logger.info(f"Missing payslips: {missing_payslips}")
                
                elif employment_type in ['self_employed_business', 'self_employed_professional']:
                    # For self-employed: business docs
                    business_docs_for_home = [
                        CustomerDocument.DocumentChoices.BALANCE_SHEET,
                        CustomerDocument.DocumentChoices.P_L_STATEMENT,
                        CustomerDocument.DocumentChoices.CERTIFICATE_INCORPORATION
                    ]
                    
                    # Check if GST already exists, don't ask again
                    if CustomerDocument.DocumentChoices.GST_CERTIFICATE not in existing_doc_types:
                        business_docs_for_home.append(CustomerDocument.DocumentChoices.GST_CERTIFICATE)
                    
                    missing_business = [doc for doc in business_docs_for_home if doc not in existing_doc_types]
                    required_docs.extend(missing_business)
                    print(f"Missing business documents: {missing_business}")
                    logger.info(f"Missing business documents: {missing_business}")
                
                if required_docs:
                    requirements['required'] = True
                    requirements['required_documents'] = required_docs
                    requirements['message'] = 'Additional documents required for home loan'

            # BUSINESS LOAN
            elif product_type == 'business loan':
                required_docs = missing_mandatory.copy()
                print('inside business loan filtering')
                logger.info('Inside business loan filtering')
                # Business specific documents
                business_docs = [
                    CustomerDocument.DocumentChoices.CERTIFICATE_INCORPORATION,
                    CustomerDocument.DocumentChoices.GST_CERTIFICATE,
                    CustomerDocument.DocumentChoices.BALANCE_SHEET,
                    CustomerDocument.DocumentChoices.P_L_STATEMENT
                ]
                
                # Don't ask for documents that already exist
                missing_business = [doc for doc in business_docs if doc not in existing_doc_types]
                required_docs.extend(missing_business)
                print(f"Missing business documents: {missing_business}")
                logger.info(f"Missing business documents: {missing_business}")
                
                if required_docs:
                    requirements['required'] = True
                    requirements['required_documents'] = required_docs
                    requirements['message'] = 'Business documents required'

            print(f"Returning requirements: {requirements}")
            logger.info(f"Returning requirements: {requirements}")
            return requirements

        except AdminProductMasterModel.DoesNotExist:
            print(f"Error: Product not found for product_id: {product_id}")
            logger.error(f"Product not found for product_id: {product_id}")
            return {
                'required': False,
                'required_documents': [],
                'message': 'Product not found'
            }
        except CustomerApplicationsModel.DoesNotExist:
            print(f"Error: Application not found for application_id: {application_id}")
            logger.error(f"Application not found for application_id: {application_id}")
            return {
                'required': False,
                'required_documents': [],
                'message': 'Application not found'
            }
        except Exception as e:
            print(f"Error: Exception occurred: {str(e)}")
            logger.error(f"Exception occurred in check_document_requirements: {str(e)}", exc_info=True)
            return {
                'required': False,
                'required_documents': [],
                'message': f'Error checking requirements: {str(e)}'
            }

    @staticmethod
    def create_applied_bank(customer_id, data):
        print(f"DEBUG: Entering create_applied_bank with customer_id: {customer_id}, data: {data}")
        try:
            # Extract fields
            application_id = data.get('application_id')
            bank_name = data.get('bank_name')
            created_by = data.get('created_by')
            print(f"DEBUG: Extracted application_id: {application_id}, bank_name: {bank_name}, created_by: {created_by}")

            # Validate customer
            try:
                customer = Customer.objects.get(customer_id=customer_id)
                print(f"DEBUG: Customer found: {customer.customer_id}")
            except Customer.DoesNotExist:
                print(f"DEBUG: Customer with customer_id {customer_id} not found")
                return {"status": "error", "message": "Customer not found."}

            # Validate application
            try:
                application = CustomerApplicationsModel.objects.get(application_id=application_id)
                print(f"DEBUG: Application found: {application.application_id}")
            except CustomerApplicationsModel.DoesNotExist:
                print(f"DEBUG: Application with application_id {application_id} not found")
                return {"status": "error", "message": "Loan application not found."}

            # Determine if credit card flow
            is_credit_card = bool(data.get("card_id")) or (
                hasattr(application, 'product_id') and
                hasattr(application.product_id, 'product_type') and
                application.product_id.product_type.lower() == "credit_card"
            )
            print(f"DEBUG: Is credit card application: {is_credit_card}, card_id: {data.get('card_id')}, product_type: {getattr(application.product_id, 'product_type', 'N/A')}")

            # Fetch financial institution
            try:
                financial_institution = AdminFinancialInstitutionModel.objects.get(bank_name=bank_name)
                print(f"DEBUG: Financial institution found: {financial_institution.bank_name}")
            except AdminFinancialInstitutionModel.DoesNotExist:
                print(f"DEBUG: Bank {bank_name} not found")
                return {"status": "error", "message": f"Bank {bank_name} not found."}

            # Fetch bank_product_id using bank_name and product_id from application
            product_id = getattr(application, 'product_id_id', None)
            print(f"DEBUG: Product ID from application: {product_id}")
            if not product_id:
                print(f"DEBUG: No product_id found in application {application_id}")
                return {"status": "error", "message": "Product information not found in application."}

            try:
                bank_product = AdminBankProductsModel.objects.get(
                    product_id=product_id,
                    financial_institution=financial_institution
                )
                print(f"DEBUG: Bank product found: {bank_product.bank_product_id}")
            except AdminBankProductsModel.DoesNotExist:
                print(f"DEBUG: Bank product not found for product_id {product_id} and bank {bank_name}")
                return {"status": "error", "message": f"Bank product not found for {bank_name} and product ID {product_id}."}

            if is_credit_card:
                # Required fields for credit card
                card_id = data.get("card_id")
                card_name = data.get("card_name")
                joining_fee = data.get("joining_fee")
                annual_fee = data.get("annual_fee")
                print(f"DEBUG: Credit card fields - card_id: {card_id}, card_name: {card_name}, joining_fee: {joining_fee}, annual_fee: {annual_fee}")

                # Validate required fields for credit card creation
                required_fields = ["application_id", "bank_name", "card_id", "customer_id", "created_by"]
                missing = [field for field in required_fields if not locals().get(field)]
                if missing:
                    print(f"DEBUG: Missing required credit card fields: {missing}")
                    return {"status": "error", "message": f"Missing required information for credit card: {', '.join(missing)}."}

                # Get bank card product
                try:
                    card_product = Cards.objects.get(card_id=card_id)
                    print(f"DEBUG: Card product found: {card_product.card_id}")
                except Cards.DoesNotExist:
                    print(f"DEBUG: Credit card with card_id {card_id} not found")
                    return {"status": "error", "message": "Credit card product not found."}

                serializer_data = {
                    "customer": customer.customer_id,
                    "application": application_id,
                    "bank_name": bank_name,
                    "bank_product_id": bank_product.bank_product_id,
                    "applied_card": card_id,
                    "card_name": card_name,
                    "application_ref_id": CustomerAppliedBanksService.generate_loan_id(),
                    "joining_fee": float(joining_fee.replace("₹", "").replace(",", "")) if joining_fee and isinstance(joining_fee, str) else joining_fee,
                    "annual_fee": float(annual_fee.replace("₹", "").replace(",", "")) if annual_fee and isinstance(annual_fee, str) else annual_fee,
                    "created_by": created_by
                }
                print(f"DEBUG: Credit card serializer_data: {serializer_data}")

            else:
                # Loan flow
                applied_amount = data.get('applied_amount')
                roi = data.get('roi')
                tenure = data.get('tenure')
                emi = data.get('emi')
                processing_fee = data.get('processing_fee')
                print(f"DEBUG: Loan fields - applied_amount: {applied_amount}, roi: {roi}, tenure: {tenure}, emi: {emi}, processing_fee: {processing_fee}")

                # Validate required fields for loan creation
                required_fields = ["application_id", "bank_name", "applied_amount", "roi", "tenure", "emi", "processing_fee", "customer_id", "created_by"]
                missing = [field for field in required_fields if not locals().get(field)]
                if missing:
                    print(f"DEBUG: Missing required loan fields: {missing}")
                    return {"status": "error", "message": f"Missing required information for loan: {', '.join(missing)}."}

                serializer_data = {
                    "customer": customer.customer_id,
                    "application": application_id,
                    "bank_name": bank_name,
                    "bank_product_id": bank_product.bank_product_id,
                    "applied_amount": float(str(applied_amount).replace('₹', '').replace(',', '')) if applied_amount and isinstance(applied_amount, str) else applied_amount,
                    "roi": roi,
                    "tenure": tenure,
                    "emi": float(emi.replace("₹", "").replace(",", "")) if emi and isinstance(emi, str) else emi,
                    "processing_fee": float(processing_fee.replace("₹", "").replace(",", "")) if processing_fee and isinstance(processing_fee, str) else processing_fee,
                    "application_ref_id": CustomerAppliedBanksService.generate_loan_id(),
                    "created_by": created_by
                }
                print(f"DEBUG: Loan serializer_data: {serializer_data}")

            with transaction.atomic():
                print(f"DEBUG: Validating serializer with data: {serializer_data}")
                serializer = CustomerAppliedBanksSerializer(data=serializer_data)
                if serializer.is_valid():
                    print(f"DEBUG: Serializer is valid, saving instance")
                    instance = serializer.save()
                    print(f"DEBUG: Instance saved: {instance.applied_loan_id}")

                    # Increment applied banks count
                    application.applied_banks_count = (application.applied_banks_count or 0) + 1
                    application.save(update_fields=["applied_banks_count"])
                    print(f"DEBUG: Updated applied_banks_count: {application.applied_banks_count}")

                    # Check document requirements
                    print('DEBUG: Calling check_document_requirements')
                    document_requirements = CustomerAppliedBanksService.check_document_requirements(
                        customer_id, application_id, product_id
                    )
                    print(f"DEBUG: Document requirements: {document_requirements}")

                    response_data = CustomerAppliedBanksSerializer(instance).data
                    response_data['document_requirements'] = document_requirements
                    print(f"DEBUG: Response data: {response_data}")
                    return {"status": "success", "data": response_data}

                print(f"DEBUG: Serializer errors: {serializer.errors}")
                return {"status": "error", "message": serializer.errors}

        except Exception as e:
            print(f"DEBUG: Exception occurred: {str(e)}")
            return {"status": "error", "message": str(e)}
        

    @staticmethod
    def get_applied_bank(applied_loan_id):
        """Retrieve applied bank by applied_loan_id"""
        try:
            applied_bank = CustomerAppliedBanksModel.objects.get(applied_loan_id=applied_loan_id)
            try:
                return {"status": "success", "data": CustomerAppliedBanksSerializer(applied_bank).data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": CustomerAppliedBanksSerializer(applied_bank).errors}
        except CustomerAppliedBanksModel.DoesNotExist:
            return {"status": "error", "message": "Applied loan not found"}
        except Exception as e:
            print(f"❌ Error retrieving applied bank: {e}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_applied_bank(applied_loan_id, data,user,role):
        print(data, 'data in service of customer applied banks')
        try:
            applied_bank = CustomerAppliedBanksModel.objects.get(applied_loan_id=applied_loan_id)
            

            # role -> allowed statuses
            role_status_map = {
                "process_associate": [
                    CustomerAppliedBanksModel.ApplicationStatus.READY_FOR_LOGIN,
                    CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY,
                    CustomerAppliedBanksModel.ApplicationStatus.DOCUMENTS_PENDING_FOR_LOGIN,
                    CustomerAppliedBanksModel.ApplicationStatus.FILE_LOGGED_IN_BANK,
                    CustomerAppliedBanksModel.ApplicationStatus.DOCUMENTS_PENDING_FROM_BANK,
                    CustomerAppliedBanksModel.ApplicationStatus.VERIFICATION_IN_PROGRESS,
                    CustomerAppliedBanksModel.ApplicationStatus.APPROVED,
                    CustomerAppliedBanksModel.ApplicationStatus.AGREEMENT,
                    CustomerAppliedBanksModel.ApplicationStatus.DISBURSED,
                    CustomerAppliedBanksModel.ApplicationStatus.REJECT,
                ],
                "loan_advisor": [
                    CustomerAppliedBanksModel.ApplicationStatus.RINGING_NOT_RESPONDING,
                    CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY,
                    CustomerAppliedBanksModel.ApplicationStatus.CALL_BACK,
                    CustomerAppliedBanksModel.ApplicationStatus.READY_FOR_LOGIN,
                    CustomerAppliedBanksModel.ApplicationStatus.NOT_INTERESTED,
                    CustomerAppliedBanksModel.ApplicationStatus.FUTURE_CUSTOMER,
                    CustomerAppliedBanksModel.ApplicationStatus.APPOINTMENT,
                    CustomerAppliedBanksModel.ApplicationStatus.DOCUMENTS_PENDING_FOR_LOGIN,
                    CustomerAppliedBanksModel.ApplicationStatus.REJECT,
                ],
                "bank_coordinator": [
                    CustomerAppliedBanksModel.ApplicationStatus.DOCUMENTS_PENDING_FROM_BANK,
                    CustomerAppliedBanksModel.ApplicationStatus.VERIFICATION_IN_PROGRESS,
                    CustomerAppliedBanksModel.ApplicationStatus.APPROVED,
                    CustomerAppliedBanksModel.ApplicationStatus.AGREEMENT,
                    CustomerAppliedBanksModel.ApplicationStatus.DISBURSED,
                    CustomerAppliedBanksModel.ApplicationStatus.REJECT,
                ],
                "national_sales_manager": [choice[0] for choice in CustomerAppliedBanksModel.ApplicationStatus.choices[0:]],
            }

            # clean up currency fields
            # if "emi" in data and data["emi"]:
            #     data["emi"] = data["emi"].replace('₹', '').replace(',', '')
            # if "processing_fee" in data and data["processing_fee"]:
            #     data["processing_fee"] = data["processing_fee"].replace('₹', '').replace(',', '')
            # if "applied_amount" in data and data["applied_amount"]:
            #     data["applied_amount"] = float(str(data["applied_amount"]).replace('₹', '').replace(',', ''))

            # ✅ Validate application_status by role
            if "application_status" in data and data["application_status"]:
                user_role = Role.objects.get(role_id=role)
                user_role = user_role.role
                print(user_role, 'user role in applied banks service')
                allowed_statuses = role_status_map.get(str(user_role).lower(), [])
                print(allowed_statuses, 'allowed statuses in applied banks service')

                if data["application_status"] not in allowed_statuses:
                    return {
                        "status": "error",
                        "message": f"Role '{user_role}' not allowed to set status '{data['application_status']}'"
                    }

            # ✅ Inject user into instance before saving
            applied_bank._modified_by = user
            applied_bank.comments = data.get('comments')
            serializer = CustomerAppliedBanksSerializer(applied_bank, data=data, partial=True)
            if serializer.is_valid():
                instance = serializer.save()
                return {"status": "success", "data": CustomerAppliedBanksSerializer(instance).data}
            return {"status": "error", "message": serializer.errors}

        except CustomerAppliedBanksModel.DoesNotExist:
            return {"status": "error", "message": "Applied loan not found"}
        except Exception as e:
            print(f"❌ Error updating applied bank: {e}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_applied_bank(applied_loan_id):
        """Delete applied bank by applied_loan_id"""
        try:
            applied_bank = CustomerAppliedBanksModel.objects.get(applied_loan_id=applied_loan_id)
            applied_bank.delete()
            return {"status": "success", "message": "Applied loan deleted successfully"}
        except CustomerAppliedBanksModel.DoesNotExist:
            return {"status": "error", "message": "Applied loan not found"}
        except Exception as e:
            print(f"❌ Error deleting applied bank: {e}")
            return {"status": "error", "message": str(e)}



class CustomerProfileService:
    @staticmethod
    def get_all_customer_profiles():
        try:
            customers = Customer.objects.all()
            serializer = GetCustomerProfileSerializer(customers, many=True)
            return {"status": "success", "data": serializer.data}
        except Exception as e:
            logger.error(f"[ERROR] Fetching customer profiles: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error fetching customer profiles"}

    @staticmethod
    def get_customer_profile(customer_id):
        try:
            customer = Customer.objects.get(customer_id=customer_id)
            try:
                serializer = GetCustomerProfileSerializer(customer)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except Customer.DoesNotExist:
            return {"status": "error", "message": "Customer not found"}
        except Exception as e:
            logger.error(f"[ERROR] Fetching customer profile: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error fetching customer profile"}

    @staticmethod
    def create_customer_profile(data):
        try:
            serializer = CustomerProfileSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetCustomerProfileSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            logger.error(f"[ERROR] Creating customer profile: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error creating customer profile"}

    @staticmethod
    def update_customer_profile(customer_id, data, files=None):
        print(data,'data in customer profile service ')
        try:
            customer = Customer.objects.get(customer_id=customer_id)
            
            # Handle file upload if present
            if files and 'profile_photo' in files:
                customer.save_uploaded_photo(files['profile_photo'])
                
            serializer = CustomerProfileSerializer(customer, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                print(serializer.data,"serializer.instance")
                return {"status": "success", "data": GetCustomerProfileSerializer(serializer.instance).data}
            else:
                return {"status": "error", "errors": serializer.errors}
        except ObjectDoesNotExist:
            return {"status": "error", "message": "Customer not found"}
        except Exception as e:
            logger.error(f"[ERROR] Updating customer profile: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}
        
    @staticmethod
    def delete_customer_profile(customer_id):
        try:
            customer = Customer.objects.get(customer_id=customer_id)
            customer.delete()
            return {"status": "success", "message": "Customer deleted successfully"}
        except Customer.DoesNotExist:
            return {"status": "error", "message": "Customer not found"}
        except Exception as e:
            logger.error(f"[ERROR] Deleting customer profile: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error deleting customer profile"}


class CustomerDetailsService:
    @staticmethod
    def get_full_customer_details(application_id):
        # ✅ existing flow (don’t break this)
        application = CustomerApplicationsModel.objects.get(application_id=application_id)

        # ✅ fetch customer_id from this application
        customer_id = application.customer_id

        # ✅ fetch all applied banks using customer_id
        applied_banks = CustomerAppliedBanksModel.objects.filter(
            application__customer_id=customer_id
        )

        # ✅ attach applied banks to application (temporary attribute, won’t affect DB)
        application.applied_banks_list = applied_banks
        return application
        

class GetCustomerCibilAssetsService:
    @staticmethod
    def get_asset_by_customer_id(customer_id, get_fresh_assets=False):
        print(f">>>>>>>>>>>>>>>>> Fetching asset by customer_id: {customer_id} >>>>>>>>>>>>>>>>>>>>")
        try:
            # Fetch customer
            customer = Customer.objects.get(customer_id=customer_id)

            # Fetch mobile_number from Customer
            mobile_number = None
            try:
                mobile_number = str(customer.phone_number)
                print(f"Found mobile_number {mobile_number} for customer {customer_id}")
            except Exception as e:
                print(f"Error fetching mobile number for customer {customer_id}: {str(e)}")
                mobile_number = None

            # Fetch stored asset (latest)
            stored_asset = (
                CustomerCibilAssets.objects
                .filter(customer_id=customer_id)
                .order_by('-created_at')
                .first()
            )

            # ===== Check for any withdrawal request for this customer =====
            try:
                latest_request = CibilWithdrawalRequest.objects.filter(customer=customer).order_by('-requested_at').first()
            except Exception as e:
                print(f"Error fetching withdrawal request for customer {customer_id}: {e}")
                latest_request = None

            if latest_request:
                print(f"Found withdrawal request {latest_request.withdrawal_request_id} with status={latest_request.status}")

                if latest_request.status == 'accepted' and latest_request.mark_for_delete:
                    # Accepted with mark_for_delete=True: data is marked for deletion. Do not return any assets or call external API.
                    response = {
                        "status": "withdrawal_accepted",
                        "message": (
                            "Your CIBIL data withdrawal request has been accepted by our organization. "
                            
                        ),
                        "withdrawal_request_id": str(latest_request.withdrawal_request_id),
                        "request_status": latest_request.status,
                        "processed_at": (
                            latest_request.processed_at.strftime("%Y-%m-%d %H:%M:%S")
                            if latest_request.processed_at else None
                        ),
                        "data": None
                    }

                    print("Returning withdrawal-accepted response (data marked for deletion)")
                    return response

                # Pending or Rejected: Allow fetching assets, include request_status in response
                response = {
                    "status": "success",
                    "request_status": latest_request.status,
                    "withdrawal_request_id": str(latest_request.withdrawal_request_id),
                    "requested_at": latest_request.requested_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "data": None
                }

                if latest_request.status == 'rejected':
                    response["rejection_reason"] = latest_request.rejection_reason
                    response["processed_at"] = (
                        latest_request.processed_at.strftime("%Y-%m-%d %H:%M:%S")
                        if latest_request.processed_at else None
                    )

                # Include stored asset if available
                if stored_asset:
                    serializer = GetCustomerCibilAssetsForProfileSerializer(stored_asset)
                    serialized_data = serializer.data
                    serialized_data['customer_id'] = str(customer_id)
                    response["data"] = serialized_data

                    if not get_fresh_assets:
                        print(f"Returning stored asset created_at={stored_asset.created_at}")
                        return response

            else:
                # No withdrawal request: Proceed as normal, include request_status as None
                response = {
                    "status": "success",
                    "request_status": None,
                    "data": None
                }

                if stored_asset and not get_fresh_assets:
                    serializer = GetCustomerCibilAssetsForProfileSerializer(stored_asset)
                    serialized_data = serializer.data
                    serialized_data['customer_id'] = str(customer_id)
                    response["data"] = serialized_data
                    print(f"Returning stored asset created_at={stored_asset.created_at}")
                    return response

            # For fresh assets or no stored asset
            try:
                junction = CustomerClientKeyJunctionModel.objects.get(customer_id=customer_id)
                client_key = str(junction.client_key)
                print(f"Found client_key {client_key} for customer {customer_id}")
            except CustomerClientKeyJunctionModel.DoesNotExist:
                print(f"No client key found for customer {customer_id}")
                if stored_asset:
                    serializer = GetCustomerCibilAssetsForProfileSerializer(stored_asset)
                    serialized_data = serializer.data
                    serialized_data['customer_id'] = str(customer_id)
                    response["data"] = serialized_data
                    return response
                else:
                    return {"status": "error", "message": "No client key or stored assets found for this customer."}

            # Determine legal_copy_status from latest history (kept as Accept for now)
            legal_copy_status = 'Accept'
            print(f"Fetching fresh CIBIL assets for client_key={client_key}, legal_copy_status={legal_copy_status}")

            fresh_response = CibilIntegrationService.get_customer_assets(
                client_key=client_key,
                legal_copy_status=legal_copy_status
            )

            if "error" in fresh_response:
                print(f"Failed to fetch fresh CIBIL assets: {fresh_response['error']}")
                if stored_asset:
                    serializer = GetCustomerCibilAssetsForProfileSerializer(stored_asset)
                    serialized_data = serializer.data
                    serialized_data['customer_id'] = str(customer_id)
                    response["data"] = serialized_data
                    return response
                else:
                    return {"status": "error", "message": fresh_response["error"]}

            # Save fresh assets to CustomerCibilAssets
            asset_data = {
                "customer": customer_id,
                "client_key": client_key,
                "mobile_number": mobile_number,
                "cibil_report_data": fresh_response
            }
            asset_result = CustomerCibilAssetsService.create_cibil_assets(asset_data)
            if asset_result["status"] == "error":
                print(f"Failed to store fresh CIBIL assets: {asset_result['message']}")
                return {"status": "error", "message": asset_result["message"]}

            print(f"Saved fresh CIBIL assets for customer_id={customer_id}")
            response["data"] = fresh_response
            return response

        except Customer.DoesNotExist:
            print(f"No customer found for customer_id: {customer_id}")
            return {"status": "error", "message": "No customer found for this ID."}

        except Exception as e:
            print(f"Error in get_asset_by_customer_id: {str(e)}")
            return {"status": "error", "message": str(e)}



class CreateCustomerWithOutVerificationAndLinkingService:

    # ==================== 1. Link Advisor Document (Unchanged) ====================
    @staticmethod
    def link_latest_advisor_doc(application, customer, latest_doc):
        if not latest_doc:
            return False, "No advisor document found for this phone number."

        try:
            logger.info(f"Linking advisor doc {latest_doc.document_id} → customer {customer.customer_id}")

            from django.core.files.base import ContentFile
            files = {
                latest_doc.document_type: [ContentFile(
                    latest_doc.document_url.read(),
                    name=f"{latest_doc.document_id}.{latest_doc.document_extension}"
                )]
            }

            result = CustomerDocumentService.create_documents(
                application_id=application.application_id,
                files=files,
                already_processed=True
            )

            if result["status"] != "success" or not result.get("data"):
                return False, "Document linking failed."

            doc_id = result["data"][0]["document"]
            customer_doc = CustomerDocument.objects.get(customer_document_id=doc_id)

            latest_doc.customer_id = customer
            latest_doc.customer_document = customer_doc
            latest_doc.is_doc_valid = True
            latest_doc.save(update_fields=["customer_id", "customer_document", "is_doc_valid"])

            return True, "Latest advisor document linked successfully."

        except Exception as e:
            logger.error(f"Error linking document: {e}", exc_info=True)
            return False, "Error linking advisor document."

    # ==================== 2. Create/Link Customer (Unchanged) ====================
    @staticmethod
    def handle_customer_creation_or_linking(application, data):
        existing_customer = Customer.objects.filter(
            Q(phone_number=application.phone_number) | Q(email=application.email)
        ).first()

        latest_doc = CustomerDocumentsThroughLoanAdvisor.objects.filter(
            phone_number=application.phone_number
        ).order_by('-created_at').first()

        if existing_customer:
            application.customer_id = existing_customer
            application.save(update_fields=["customer_id"])

            if latest_doc:
                _, doc_msg = CreateCustomerWithOutVerificationAndLinkingService.link_latest_advisor_doc(
                    application, existing_customer, latest_doc
                )
                msg = f"Application linked to existing customer and {doc_msg.lower()}"
            else:
                msg = "Application linked to existing customer. No advisor document found."

            return existing_customer, msg
        salary = None 
        if application.monthly_net_income:
            salary = application.monthly_net_income
        elif application.annual_net_income:
            salary = (application.annual_net_income) // 12

        if application.current_company:
            company_name = AdminCompanyModel.objects.get(company_id = application.current_company).company_name
        elif application.other_current_company:
            company_name = application.other_current_company
        else:
            company_name = None
        
        # New Customer
        payload = {
            "email": application.email,
            "phone_number": application.phone_number,
            "customer_name": f"{application.first_name} {application.last_name}",
            "dob": str(application.dob),
            "gender": application.gender,
            "pan": application.pan,
            "current_address": application.street_address or None,
            "residency_city": application.residence_city,
            "companyname": company_name,
            "age": application.age,
            "region":application.region,
            "postal_code":application.postal_code,
            "salary": salary,
            "created_by": application.created_by,
            "created_by_role": application.role_id.role if application.role_id else None,
        }


        serializer = CustomerCreateByRoleSerializer(data=payload)
        if not serializer.is_valid():
            raise serializers.ValidationError({"customer_creation_error": serializer.errors})

        customer = serializer.save()
        application.customer_id = customer
        application.save(update_fields=["customer_id"])
        logger.info(f"New customer created: {customer.customer_id}")

        if latest_doc:
            _, doc_msg = CreateCustomerWithOutVerificationAndLinkingService.link_latest_advisor_doc(
                application, customer, latest_doc
            )
            msg = f"Customer created and {doc_msg.lower()}"
        else:
            msg = "Customer created successfully. No advisor document found."

        return customer, msg

    
    
    # ==================== 3. NEW: Customer + Immediate Bank Application ====================
    @staticmethod
    def handle_customer_and_bank_application(application, data):
        # Step 1: Create/Link Customer (with optional doc linking)
        customer, base_msg = CreateCustomerWithOutVerificationAndLinkingService.handle_customer_creation_or_linking(
            application, data
        )

        # Step 2: Extract bank application data
        applied_banks_data = data.get("applied_banks_data")
        if not applied_banks_data or not isinstance(applied_banks_data, dict):
            return customer, None, f"{base_msg} Bank application skipped (applied_banks_data missing or invalid)."

        bank_name = applied_banks_data.get("bank_name")
        if not bank_name:
            return customer, None, f"{base_msg} Bank name missing in applied_banks_data."

        bank_payload = {
            "application_id": application.application_id,
            "customer_id": customer.customer_id,
            "bank_name": bank_name,
            "created_by": data.get("created_by") or application.created_by,
        }

        # Credit Card Flow
        if applied_banks_data.get("card_id"):
            required = ["card_id", "card_name"]
            missing = [f for f in required if not applied_banks_data.get(f)]
            if missing:
                raise serializers.ValidationError({
                    "applied_banks_data": f"Missing fields: {', '.join(missing)}"
                })

            bank_payload.update({
                "card_id": applied_banks_data["card_id"],
                "card_name": applied_banks_data.get("card_name"),
                "joining_fee": applied_banks_data.get("joining_fee"),
                "annual_fee": applied_banks_data.get("annual_fee"),
            })

        # Loan Flow
        else:
            required = ["applied_amount", "roi", "tenure", "emi", "processing_fee"]
            missing = [f for f in required if not applied_banks_data.get(f)]
            if missing:
                raise serializers.ValidationError({
                    "applied_banks_data": f"Missing loan fields: {', '.join(missing)}"
                })

            bank_payload.update({
                "applied_amount": applied_banks_data["applied_amount"],
                "roi": applied_banks_data["roi"],
                "tenure": applied_banks_data["tenure"],
                "emi": applied_banks_data["emi"],
                "processing_fee": applied_banks_data["processing_fee"],
            })

        # Apply to Bank
        result = CustomerAppliedBanksService.create_applied_bank(
            customer_id=customer.customer_id,
            data=bank_payload
        )

        if result.get("status") != "success":
            error = result.get("message") or "Bank application failed"
            logger.error(f"Bank apply failed: {error}")
            raise serializers.ValidationError({"applied_banks_data": error})

        ref_id = result["data"].get("application_ref_id", "N/A")
        final_msg = f"{base_msg} Applied to {bank_name} (Ref: {ref_id})."

        return customer, result, final_msg
    


class CustomerApplicationsService:
    @staticmethod
    def get_all_applications(product_id, search=None, ordering=None, customer_id_is_null = None, customer_id = None):
        try:
            queryset = CustomerApplicationsModel.objects.all()

            if customer_id_is_null and product_id:
                queryset = queryset.filter(
                    Q(customer_id__isnull=True) & Q(is_active=True) & Q(product_id=product_id)
            )
                
            if customer_id_is_null:
                queryset = queryset.filter(
                    Q(customer_id__isnull=True) & Q(is_active=True) 
            )
                
            if customer_id:
                queryset = queryset.filter(
                    customer_id=customer_id
                )

            if search:
                queryset = queryset.filter(
                    Q(first_name__icontains=search) |
                    Q(last_name__icontains=search) |
                    Q(email__icontains=search) |
                    Q(phone_number__icontains=search) |
                    Q(pan__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching applications: {e}")
            return CustomerApplicationsModel.objects.none()

    @staticmethod
    def get_application_by_id(application_id):
        try:
            instance = CustomerApplicationsModel.objects.get(application_id=application_id)
            try:
                serializer = CustomerApplicationsSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except CustomerApplicationsModel.DoesNotExist:
            return {"status": "error", "message": "Application not found"}


    @staticmethod
    def create_application(data):
        logger.info(f"create_application received keys: {list(data.keys())}")

        serializer = CustomerApplicationsSerializer(data=data)
        if not serializer.is_valid():
            return {"status": "error", "message": serializer.errors}

        try:
            with transaction.atomic():
                result = serializer.save()
                application = result['application']
                logger.info(f"Application created: {application.application_id}")

                customer = None
                customer_data = None
                applied_bank_response = None
                message = "Application created successfully."

                create_customer_only = data.get("create_customer_without_verification", False)
                create_customer_and_bank = data.get("create_customer_and_apply_bank_without_verification", False)

                if create_customer_and_bank:
                    if not data.get("applied_banks_data"):
                        raise serializers.ValidationError({
                            "applied_banks_data": "This field is required when create_customer_and_apply_bank_without_verification is true."
                        })

                    customer, applied_bank_response, message = CreateCustomerWithOutVerificationAndLinkingService.handle_customer_and_bank_application(
                        application, data
                    )
                    customer_data = CustomerCreateByRoleSerializer(customer).data

                elif create_customer_only:
                    customer, message = CreateCustomerWithOutVerificationAndLinkingService.handle_customer_creation_or_linking(
                        application, data
                    )
                    customer_data = CustomerCreateByRoleSerializer(customer).data if customer else None

                response = {
                    "status": "success",
                    "message": message,
                    "data": {
                        "application": CustomerApplicationsSerializer(application).data,
                        "customer": customer_data,
                    }
                }

                if applied_bank_response and applied_bank_response.get("status") == "success":
                    response["data"]["applied_bank"] = applied_bank_response["data"]

                return response

        except serializers.ValidationError as e:
            return {"status": "error", "message": e.detail}
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            return {"status": "error", "message": "Internal server error."}

    # @staticmethod
    # def create_application(data):
    #     logger.info(f"Data in create_application: {data}")
    #     serializer = CustomerApplicationsSerializer(data=data)

    #     if serializer.is_valid():
    #         try:
    #             with transaction.atomic():
    #                 # ✅ 1. Create Application
    #                 result = serializer.save()
    #                 application = result['application']
    #                 logger.info(f"Application created successfully with ID: {application.application_id}")

    #                 customer = None
    #                 message_detail = "Application created successfully."

    #                 # ✅ 2. If customer creation requested
    #                 if data.get('create_customer_without_verification', False):
    #                     logger.info("create_customer_without_verification flag detected — checking existing customer...")

    #                     # ✅ 3. Check for existing customer first (by phone/email)
    #                     existing_customer = Customer.objects.filter(
    #                         Q(phone_number=application.phone_number) |
    #                         Q(email=application.email)
    #                     ).first()

    #                     # ✅ 4. Find latest advisor document uploaded for same phone number
    #                     latest_doc = (
    #                         CustomerDocumentsThroughLoanAdvisor.objects
    #                         .filter(phone_number=application.phone_number)
    #                         .order_by('-created_at')
    #                         .first()
    #                     )

    #                     if latest_doc:
    #                         logger.info(
    #                             f"Found latest advisor document {latest_doc.document_id} "
    #                             f"for phone number {application.phone_number}"
    #                         )
    #                     else:
    #                         logger.info(f"No advisor documents found for phone {application.phone_number}")

    #                     # ✅ CASE 1: Existing customer → Link application and latest document
    #                     if existing_customer:
    #                         logger.info(
    #                             f"Existing customer found: {existing_customer.customer_id} "
    #                             f"for phone/email {application.phone_number}/{application.email}"
    #                         )

    #                         # Link existing customer to application
    #                         application.customer_id = existing_customer
    #                         application.save(update_fields=["customer_id"])
    #                         customer = existing_customer

    #                         # ✅ Link latest advisor document to existing customer (if found)
    #                         if latest_doc:
    #                             try:
    #                                 logger.info(
    #                                     f"Linking latest advisor document {latest_doc.document_id} "
    #                                     f"to existing customer {customer.customer_id}"
    #                                 )

    #                                 from django.core.files.base import ContentFile
    #                                 files = {
    #                                     latest_doc.document_type: [ContentFile(
    #                                         latest_doc.document_url.read(),
    #                                         name=f"{latest_doc.document_id}.{latest_doc.document_extension}"
    #                                     )]
    #                                 }

    #                                 doc_result = CustomerDocumentService.create_documents(
    #                                     application_id=application.application_id,
    #                                     files=files,
    #                                     already_processed=True
    #                                 )

    #                                 if doc_result["status"] == "success":
    #                                     # Get the created CustomerDocument
    #                                     created_document_id = doc_result["data"][0]["document"] if doc_result["data"] else None
    #                                     if created_document_id:
    #                                         customer_document = CustomerDocument.objects.get(customer_document_id=created_document_id)
                                            
    #                                         # ✅ LINK THE ADVISOR DOCUMENT TO CUSTOMER DOCUMENT
    #                                         latest_doc.customer_id = customer
    #                                         latest_doc.customer_document = customer_document  # NEW: Set the relationship
    #                                         latest_doc.is_doc_valid = True
    #                                         latest_doc.save(update_fields=["customer_id", "customer_document", "is_doc_valid"])
                                            
    #                                         message_detail = (
    #                                             "Application linked to existing customer and latest document mapped successfully."
    #                                         )
    #                                     else:
    #                                         logger.warning("No CustomerDocument ID returned from create_documents")
    #                                         message_detail = (
    #                                             "Application linked to existing customer, "
    #                                             "but document linking failed."
    #                                         )
    #                                 else:
    #                                     logger.warning(f"Document link failed: {doc_result['message']}")
    #                                     message_detail = (
    #                                         "Application linked to existing customer, "
    #                                         "but document linking failed."
    #                                     )

    #                             except Exception as e:
    #                                 logger.error(f"Error linking advisor document: {e}", exc_info=True)
    #                                 message_detail = (
    #                                     "Application linked to existing customer, "
    #                                     "but error occurred while linking document."
    #                                 )
    #                         else:
    #                             message_detail = (
    #                                 "Application linked to existing customer successfully. "
    #                                 "No advisor document found for this phone number."
    #                             )

    #                     # ✅ CASE 2: No existing customer → Create new one
    #                     else:
    #                         logger.info("No existing customer found — proceeding to create new customer...")

    #                         customer_payload = {
    #                             "email": application.email,
    #                             "phone_number": application.phone_number,
    #                             "customer_name": f"{application.first_name} {application.last_name}",
    #                             "dob": str(application.dob),
    #                             "gender": application.gender,
    #                             "pan": application.pan,
    #                             "current_address": application.street_address or None,
    #                             "residency_city": application.residence_city,
    #                             "companyname": application.current_company or application.other_current_company,
    #                             "age": application.age,
    #                             "salary": application.monthly_net_income or application.annual_net_income,
    #                             "created_by": application.created_by,
    #                             "created_by_role": application.role_id.role if application.role_id else None
    #                         }

    #                         customer_serializer = CustomerCreateByRoleSerializer(data=customer_payload)

    #                         if customer_serializer.is_valid():
    #                             customer = customer_serializer.save()
    #                             logger.info(f"New customer created successfully: {customer.customer_id}")

    #                             # Link Customer → Application
    #                             application.customer_id = customer
    #                             application.save(update_fields=["customer_id"])

    #                             # ✅ Link latest document if available
    #                             if latest_doc:
    #                                 try:
    #                                     logger.info(
    #                                         f"Linking latest advisor document {latest_doc.document_id} "
    #                                         f"to new customer {customer.customer_id}"
    #                                     )

    #                                     from django.core.files.base import ContentFile
    #                                     files = {
    #                                         latest_doc.document_type: [ContentFile(
    #                                             latest_doc.document_url.read(),
    #                                             name=f"{latest_doc.document_id}.{latest_doc.document_extension}"
    #                                         )]
    #                                     }

    #                                     doc_result = CustomerDocumentService.create_documents(
    #                                         application_id=application.application_id,
    #                                         files=files,
    #                                         already_processed=True
    #                                     )

    #                                     if doc_result["status"] == "success":
    #                                         # Get the created CustomerDocument
    #                                         created_document_id = doc_result["data"][0]["document"] if doc_result["data"] else None
    #                                         if created_document_id:
    #                                             customer_document = CustomerDocument.objects.get(customer_document_id=created_document_id)
                                                
    #                                             # ✅ LINK THE ADVISOR DOCUMENT TO CUSTOMER DOCUMENT
    #                                             latest_doc.customer_id = customer
    #                                             latest_doc.customer_document = customer_document  # NEW: Set the relationship
    #                                             latest_doc.is_doc_valid = True
    #                                             latest_doc.save(update_fields=["customer_id", "customer_document", "is_doc_valid"])
                                                
    #                                             message_detail = (
    #                                                 "Application, new customer, and latest advisor document linked successfully."
    #                                             )
    #                                         else:
    #                                             logger.warning("No CustomerDocument ID returned from create_documents")
    #                                             message_detail = (
    #                                                 "Application and customer created successfully, "
    #                                                 "but document linking failed."
    #                                             )
    #                                     else:
    #                                         logger.warning(f"Document link failed: {doc_result['message']}")
    #                                         message_detail = (
    #                                             "Application and customer created successfully, "
    #                                             "but document linking failed."
    #                                         )

    #                                 except Exception as e:
    #                                     logger.error(f"Error linking advisor document: {e}", exc_info=True)
    #                                     message_detail = (
    #                                         "Application and customer created successfully, "
    #                                         "but error occurred while linking document."
    #                                     )
    #                             else:
    #                                 message_detail = (
    #                                     "Application and customer created successfully. "
    #                                     "No advisor document found for this phone number."
    #                                 )

    #                         else:
    #                             logger.error(f"Customer creation validation failed: {customer_serializer.errors}")
    #                             raise serializers.ValidationError({
    #                                 "customer_creation_error": customer_serializer.errors
    #                             })

    #                 # ✅ 7. Prepare Unified Response
    #                 application_data = CustomerApplicationsSerializer(application).data
    #                 customer_data = (
    #                     CustomerCreateByRoleSerializer(application.customer_id).data
    #                     if application.customer_id else None
    #                 )

    #                 return {
    #                     "status": "success",
    #                     "message": message_detail,
    #                     "data": {
    #                         "application": application_data,
    #                         "customer": customer_data
    #                     }
    #                 }

    #         except Exception as e:
    #             logger.error(f"Save Exception: {str(e)}", exc_info=True)
    #             return {
    #                 "status": "error",
    #                 "message": str(e)
    #             }

    #     else:
    #         logger.error(f"Validation Errors: {serializer.errors}")
    #         return {
    #             "status": "error",
    #             "message": serializer.errors
    #         }


    # @staticmethod
    # def create_application(data):
    #     logger.info(f"Data in create_application: {data}")
    #     serializer = CustomerApplicationsSerializer(data=data)

    #     if serializer.is_valid():
    #         try:
    #             with transaction.atomic():
    #                 # ✅ 1. Create Application
    #                 result = serializer.save()
    #                 application = result['application']
    #                 logger.info(f"Application created successfully with ID: {application.application_id}")

    #                 customer = None
    #                 message_detail = "Application created successfully."

    #                 # ✅ 2. If customer creation requested
    #                 if data.get('create_customer_without_verification', False):
    #                     logger.info("create_customer_without_verification flag detected — checking existing customer...")

    #                     # ✅ 3. Check for existing customer first (by phone/email)
    #                     existing_customer = Customer.objects.filter(
    #                         Q(phone_number=application.phone_number) |
    #                         Q(email=application.email)
    #                     ).first()

    #                     # ✅ 4. Find latest advisor document uploaded for same phone number
    #                     latest_doc = (
    #                         CustomerDocumentsThroughLoanAdvisor.objects
    #                         .filter(phone_number=application.phone_number)
    #                         .order_by('-created_at')
    #                         .first()
    #                     )

    #                     if latest_doc:
    #                         logger.info(
    #                             f"Found latest advisor document {latest_doc.document_id} "
    #                             f"for phone number {application.phone_number}"
    #                         )
    #                     else:
    #                         logger.info(f"No advisor documents found for phone {application.phone_number}")

    #                     # ✅ CASE 1: Existing customer → Link application and latest document
    #                     if existing_customer:
    #                         logger.info(
    #                             f"Existing customer found: {existing_customer.customer_id} "
    #                             f"for phone/email {application.phone_number}/{application.email}"
    #                         )

    #                         # Link existing customer to application
    #                         application.customer_id = existing_customer
    #                         application.save(update_fields=["customer_id"])
    #                         customer = existing_customer

    #                         # ✅ Link latest advisor document to existing customer (if found)
    #                         if latest_doc:
    #                             try:
    #                                 logger.info(
    #                                     f"Linking latest advisor document {latest_doc.document_id} "
    #                                     f"to existing customer {customer.customer_id}"
    #                                 )

    #                                 from django.core.files.base import ContentFile
    #                                 files = {
    #                                     latest_doc.document_type: [ContentFile(
    #                                         latest_doc.document_url.read(),
    #                                         name=f"{latest_doc.document_id}.{latest_doc.document_extension}"
    #                                     )]
    #                                 }

    #                                 doc_result = CustomerDocumentService.create_documents(
    #                                     application_id=application.application_id,
    #                                     files=files,
    #                                     already_processed=True
    #                                 )

    #                                 if doc_result["status"] == "success":
    #                                     latest_doc.customer_id = customer
    #                                     latest_doc.is_doc_valid = True
    #                                     latest_doc.save(update_fields=["customer_id", "is_doc_valid"])
    #                                     message_detail = (
    #                                         "Application linked to existing customer and latest document mapped successfully."
    #                                     )
    #                                 else:
    #                                     logger.warning(f"Document link failed: {doc_result['message']}")
    #                                     message_detail = (
    #                                         "Application linked to existing customer, "
    #                                         "but document linking failed."
    #                                     )

    #                             except Exception as e:
    #                                 logger.error(f"Error linking advisor document: {e}", exc_info=True)
    #                                 message_detail = (
    #                                     "Application linked to existing customer, "
    #                                     "but error occurred while linking document."
    #                                 )
    #                         else:
    #                             message_detail = (
    #                                 "Application linked to existing customer successfully. "
    #                                 "No advisor document found for this phone number."
    #                             )

    #                     # ✅ CASE 2: No existing customer → Create new one
    #                     else:
    #                         logger.info("No existing customer found — proceeding to create new customer...")

    #                         customer_payload = {
    #                             "email": application.email,
    #                             "phone_number": application.phone_number,
    #                             "customer_name": f"{application.first_name} {application.last_name}",
    #                             "dob": str(application.dob),
    #                             "gender": application.gender,
    #                             "pan": application.pan,
    #                             "current_address": application.street_address or None,
    #                             "residency_city": application.residence_city,
    #                             "companyname": application.current_company or application.other_current_company,
    #                             "age": application.age,
    #                             "salary": application.monthly_net_income or application.annual_net_income,
    #                             "created_by": application.created_by,
    #                             "created_by_role": application.role_id.role if application.role_id else None
    #                         }

    #                         customer_serializer = CustomerCreateByRoleSerializer(data=customer_payload)

    #                         if customer_serializer.is_valid():
    #                             customer = customer_serializer.save()
    #                             logger.info(f"New customer created successfully: {customer.customer_id}")

    #                             # Link Customer → Application
    #                             application.customer_id = customer
    #                             application.save(update_fields=["customer_id"])

    #                             # ✅ Link latest document if available
    #                             if latest_doc:
    #                                 try:
    #                                     logger.info(
    #                                         f"Linking latest advisor document {latest_doc.document_id} "
    #                                         f"to new customer {customer.customer_id}"
    #                                     )

    #                                     from django.core.files.base import ContentFile
    #                                     files = {
    #                                         latest_doc.document_type: [ContentFile(
    #                                             latest_doc.document_url.read(),
    #                                             name=f"{latest_doc.document_id}.{latest_doc.document_extension}"
    #                                         )]
    #                                     }

    #                                     doc_result = CustomerDocumentService.create_documents(
    #                                         application_id=application.application_id,
    #                                         files=files,
    #                                         already_processed=True
    #                                     )

    #                                     if doc_result["status"] == "success":
    #                                         latest_doc.customer_id = customer
    #                                         latest_doc.is_doc_valid = True
    #                                         latest_doc.save(update_fields=["customer_id", "is_doc_valid"])
    #                                         message_detail = (
    #                                             "Application, new customer, and latest advisor document linked successfully."
    #                                         )
    #                                     else:
    #                                         logger.warning(f"Document link failed: {doc_result['message']}")
    #                                         message_detail = (
    #                                             "Application and customer created successfully, "
    #                                             "but document linking failed."
    #                                         )

    #                                 except Exception as e:
    #                                     logger.error(f"Error linking advisor document: {e}", exc_info=True)
    #                                     message_detail = (
    #                                         "Application and customer created successfully, "
    #                                         "but error occurred while linking document."
    #                                     )
    #                             else:
    #                                 message_detail = (
    #                                     "Application and customer created successfully. "
    #                                     "No advisor document found for this phone number."
    #                                 )

    #                         else:
    #                             logger.error(f"Customer creation validation failed: {customer_serializer.errors}")
    #                             raise serializers.ValidationError({
    #                                 "customer_creation_error": customer_serializer.errors
    #                             })

    #                 # ✅ 7. Prepare Unified Response
    #                 application_data = CustomerApplicationsSerializer(application).data
    #                 customer_data = (
    #                     CustomerCreateByRoleSerializer(application.customer_id).data
    #                     if application.customer_id else None
    #                 )

    #                 return {
    #                     "status": "success",
    #                     "message": message_detail,
    #                     "data": {
    #                         "application": application_data,
    #                         "customer": customer_data
    #                     }
    #                 }

    #         except Exception as e:
    #             logger.error(f"Save Exception: {str(e)}", exc_info=True)
    #             return {
    #                 "status": "error",
    #                 "message": str(e)
    #             }

    #     else:
    #         logger.error(f"Validation Errors: {serializer.errors}")
    #         return {
    #             "status": "error",
    #             "message": serializer.errors
    #         }
    
   
   
   
   
    # @staticmethod
    # def create_application(data):
    #     logger.info(f"Data in create_application: {data}")
    #     serializer = CustomerApplicationsSerializer(data=data)

    #     if serializer.is_valid():
    #         try:
    #             with transaction.atomic():
    #                 result = serializer.save()
    #                 application = result['application']
                    
    #                 application_data = CustomerApplicationsSerializer(application).data
    #                 response_data = {
    #                     "status": "success",
    #                     "data": {
    #                         "application": application_data
    #                     }
    #                 }
    #                 logger.info(f"Sending response to frontend: {response_data}")
    #                 return response_data
    #         except Exception as e:
    #             logger.error(f"Save Exception: {str(e)}", exc_info=True)
    #             return {
    #                 "status": "error",
    #                 "message": str(e)
    #             }
    #     else:
    #         logger.error(f"Validation Errors: {serializer.errors}")
    #         return {
    #             "status": "error",
    #             "message": serializer.errors
    #         }
        
    
    
    
    @staticmethod
    def update_application(application_id, data, user=None):
        try:
            instance = CustomerApplicationsModel.objects.get(application_id=application_id)
            serializer = CustomerApplicationsSerializerUpdate(instance, data=data, partial=True)
            instance._modified_by = user
            if serializer.is_valid():
                application = serializer.save()
                # attach user so signal can access it
                
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except CustomerApplicationsModel.DoesNotExist:
            return {"status": "error", "message": "Application not found"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_application(application_id):
        try:
            instance = CustomerApplicationsModel.objects.get(application_id=application_id)
            instance.delete()
            return {"status": "success", "message": "Application deleted successfully"}
        except CustomerApplicationsModel.DoesNotExist:
            return {"status": "error", "message": "Application not found"}
        

    # @staticmethod
    # def get_customer_applications(customer_id, product_id):
    #     try:
    #         # Validate customer_id
    #         if not customer_id:
    #             raise ValidationError("Customer ID is required.")

    #         # Check if customer_id is a valid UUID
    #         try:
    #             from uuid import UUID
    #             UUID(str(customer_id))
    #         except ValueError:
    #             raise ValidationError("Invalid customer ID format.")

    #         # Fetch applications
    #         applications = CustomerApplicationsModel.objects.filter(customer_id=customer_id).order_by("-created_at")

    #         if product_id:
    #             applications = applications.filter(product_id=product_id)

                
    #         if not applications.exists():
    #             return {
    #                 "status": "success",
    #                 "data": CustomerApplicationsModel.objects.none(),
    #                 "message": "No applications found."
    #             }

    #         # Serialize the data (no .is_valid() needed for output serialization)
    #         serializer = GetCustomerApplicationsSerializer(applications, many=True)
    #         return {
    #             "status": "success",
    #             "data": applications,
    #             "message": "Applications retrieved successfully."
    #         }

    #     except ValidationError as ve:
    #         return {
    #             "status": "failure",
    #             "data": None,
    #             "message": str(ve)
    #         }
    #     except Exception as e:
    #         return {
    #             "status": "failure",
    #             "data": None,
    #             "message": f"Unexpected error: {str(e)}"
    #         }


        


class CustomerApplicationListService:
    @staticmethod
    def get_filtered_applications(request, product_id=None, application_id=None, status_filter=None,
                                  search=None, date_filter=None, location=None, page=1, modified_by=None):
        try:
            user = request.user
            role = getattr(user, 'role', None)  # Adjust based on how role is stored
            role_name = getattr(role, 'role', None) 
            logger.info(f"Processing request for user: {user.email}, role: {role_name}")

            # Step 1: Determine models based on role
            if role_name == 'process_associate':
                PersonalInfoModel = ProcessAssociatePersonalInfo
                WorkInfoModel = ProcessAssociateWorkInfo
                work_info_field = 'associate_id'
            elif role_name == 'loan_advisor':
                PersonalInfoModel = LoanAdvisorPersonalInfo
                WorkInfoModel = LoanAdvisorWorkInfo
                work_info_field = 'loan_advisor_id'
            elif role_name == 'bank_coordinator':
                PersonalInfoModel = BankCoordinatorPersonalInfo
                WorkInfoModel = BankCoordinatorWorkInfo
                work_info_field = 'coordinator_id'
            elif role_name == 'national_sales_manager':
                PersonalInfoModel = NationalSalesManagerPersonalInfo
                WorkInfoModel = NationalSalesManagerWorkInfo
                work_info_field = 'national_sales_manager_id'
            else:
                logger.error(f"Unsupported role: {role_name}")
                return {
                    'status': 'error',
                    'message': f'Unsupported role: {role_name}',
                    'data': [],
                    'assigned_locations': [],
                    'search_query': '',
                    'start_date': None,
                    'end_date': None
                }

            # Step 2: Fetch assigned locations for the user
            try:
                personal_info = PersonalInfoModel.objects.get(email=user.email)
                work_info = WorkInfoModel.objects.filter(**{work_info_field: personal_info}).select_related('location')
                assigned_locations = [GetDistrictSerializer(wi.location).data for wi in work_info if wi.location]
            except PersonalInfoModel.DoesNotExist:
                logger.error(f"Profile not found for email: {user.email}, role: {role_name}")
                return {
                    'status': 'error',
                    'message': f'{role_name.replace("_", " ").title()} profile not found',
                    'data': [],
                    'assigned_locations': [],
                    'search_query': '',
                    'start_date': None,
                    'end_date': None
                }

            # Step 3: Filter customer applications by product_id
            applications_qs = CustomerApplicationsModel.objects.all()
            if product_id is not None:
                applications_qs = applications_qs.filter(product_id__product_id=product_id)
            application_ids = applications_qs.values_list("application_id", flat=True)

            # Step 4: Fetch applied banks linked to those applications
            applied_banks_qs = CustomerAppliedBanksModel.objects.filter(application_id__in=application_ids).select_related('customer', 'application')

            # Step 5: Modified by filter (only if provided)
            if modified_by is not None:
                logger.info(f"Filtering by modified_by: {modified_by}")
                modified_loan_ids = ApplicationStatusHistoryModel.objects.filter(
                    modified_by=modified_by
                ).values_list('applied_loan_id', flat=True)
                applied_banks_qs = applied_banks_qs.filter(applied_loan_id__in=modified_loan_ids)

            # Step 6: Status filter (only if provided)
            if status_filter is not None:
                status_filter = status_filter.strip().lower().replace(" ", "_")
                applied_banks_qs = applied_banks_qs.filter(application_status=status_filter)

            # Step 7: Location filter (only if provided)
            if location is not None and location != 'all':
                applied_banks_qs = applied_banks_qs.filter(application__residence_city__iexact=location)

            # Step 8: Application ID filter (only if provided)
            if application_id is not None:
                logger.info(f"Filtering by application_id: {application_id}")
                applied_banks_qs = applied_banks_qs.filter(application__application_id=application_id)

            # Step 9: Date filter (only if provided)
            start_date, end_date = None, None
            if date_filter is not None:
                today = timezone.now().date()
                if date_filter == 'today':
                    start_date = today
                    end_date = today
                elif date_filter == 'yesterday':
                    start_date = today - timedelta(days=1)
                    end_date = start_date
                elif date_filter == 'last_3_days':
                    start_date = today - timedelta(days=3)
                    end_date = today
                elif date_filter == 'this_week':
                    start_date = today - timedelta(days=today.weekday())
                    end_date = start_date + timedelta(days=6)
                elif date_filter == 'this_month':
                    start_date = today.replace(day=1)
                    end_date = (start_date + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                elif date_filter == 'last_30_days':
                    start_date = today - timedelta(days=30)
                    end_date = today
                elif date_filter == 'custom':
                    start_date = request.query_params.get('start_date')
                    end_date = request.query_params.get('end_date')
                    start_date = parse_date(start_date) if start_date else None
                    end_date = parse_date(end_date) if end_date else None
                    if end_date:
                        end_date = datetime.combine(end_date, datetime.max.time())
                if start_date and end_date:
                    applied_banks_qs = applied_banks_qs.filter(updated_at__range=[start_date, end_date])
                elif start_date:
                    applied_banks_qs = applied_banks_qs.filter(updated_at__gte=start_date)
                elif end_date:
                    applied_banks_qs = applied_banks_qs.filter(updated_at__lte=end_date)

            # Step 10: Search filter (only if provided)
            if search is not None:
                applied_banks_qs = applied_banks_qs.filter(
                    Q(customer__customer_name__icontains=search) |
                    Q(customer__email__icontains=search) |
                    Q(customer__pan__icontains=search) |
                    Q(application__application_id__icontains=search) |
                    Q(application_ref_id__icontains=search) |
                    Q(application__phone_number__contains=search)
                )

            # Step 11: Serialize data
            try:
                serializer = GetCustomerAppliedBanksForApplicationsListSerializer(applied_banks_qs, many=True)
                data = serializer.data

                logger.info(f"Retrieved {len(data)} records for role: {role_name}")
                return {
                    'status': 'success',
                    'data': data,
                    'assigned_locations': assigned_locations,
                    'search_query': search or '',
                    'start_date': start_date,
                    'end_date': end_date
                }
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": str(e)}

        except Exception as e:
            logger.error(f"Error in get_filtered_applications at line {inspect.currentframe().f_lineno}: {str(e)}", exc_info=True)
            return {
                'status': 'error',
                'message': str(e),
                'data': [],
                'assigned_locations': [],
                'search_query': '',
                'start_date': None,
                'end_date': None
            }
     
class ApplicationStatusHistoryService:
    @staticmethod
    def get_status_history(application_id):
        try:
            queryset = ApplicationStatusHistoryModel.objects.select_related( 'application_id').filter(
                application_id=application_id
            )
            if not queryset.exists():
                print(f"No status history found for application_id: {application_id}")
                raise Exception(f"No status history found for application ID: {application_id}")
            return queryset.order_by('-changed_at')
        except Exception as e:
            print(f"Error in ApplicationStatusHistoryService: {str(e)}")
            raise Exception(f"Failed to fetch status history: {str(e)}")
        

  
class ContactUsService:

    @staticmethod
    def create_contact_us(data):
        print(data,'data in service')
        try:
            serializer = ContactUsSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"❌ Error creating contact us entry: {e}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def get_filtered_contacts(search=None, start_date=None, end_date=None):
        """
        Returns a queryset filtered by search text and date range.
        Pagination should be applied in the view.
        """
        try:
            query = ContactUsModel.objects.all().order_by('-created_at')

            # Search filter
            if search:
                query = query.filter(
                    Q(name__icontains=search) |
                    Q(email__icontains=search) |
                    Q(phone__icontains=search) |
                    Q(message__icontains=search)
                )

            # Start date filter
            if start_date:
                try:
                    start_date_obj = parse_date(start_date)
                    if not start_date_obj:
                        return {'status': 'error', 'message': 'Invalid start_date format. Use YYYY-MM-DD.'}
                    start_dt = datetime.combine(start_date_obj, datetime.min.time())
                    print(f"Applying start_date filter: {start_dt}")
                    query = query.filter(updated_at__gte=start_dt)
                    print(f"Records after start_date filter: {query.count()}")
                except (ValueError, TypeError) as e:
                    return {'status': 'error', 'message': 'Invalid start_date format. Use YYYY-MM-DD.'}

            # End date filter
            if end_date:
                try:
                    end_date_obj = parse_date(end_date)
                    if not end_date_obj:
                        return {'status': 'error', 'message': 'Invalid end_date format. Use YYYY-MM-DD.'}
                    end_dt = datetime.combine(end_date_obj, datetime.max.time())
                    print(f"Applying end_date filter: {end_dt}")
                    query = query.filter(updated_at__lte=end_dt)
                    print(f"Records after end_date filter: {query.count()}")
                except (ValueError, TypeError) as e:
                    return {'status': 'error', 'message': 'Invalid end_date format. Use YYYY-MM-DD.'}

            return query

        except Exception as e:
            print(f"❌ Error fetching contact us entries: {e}")
            return ContactUsModel.objects.none()
   
    @staticmethod
    def get_contact_by_id(contact_id):
        try:
            contact = ContactUsModel.objects.get(pk=contact_id)
            serializer= ContactUsSerializer(contact)
            return {"status": "success", "data": serializer.data}
        except ContactUsModel.DoesNotExist:
            return {"status": "error", "message": "Contact not found"}
        except Exception as e:
            print(f"❌ Error fetching contact us entry: {e}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_contact_status(contact_id,status):
        try:
            contact = ContactUsModel.objects.get(pk=contact_id)
            serializer = ContactUsSerializer(contact, data={"status": status}, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except ContactUsModel.DoesNotExist:
            return {"status": "error", "message": "Contact not found"}
        except Exception as e:
            print(f"❌ Error updating contact us entry: {e}")
            return {"status": "error", "message": str(e)}
        



    



class CustomerProfileMatchingOffers:
    @staticmethod
    def _monthly_income_from_customer(customer):
        """
        Calculate monthly income from customer model based on employment_type and salary.
        Returns float (defaults to 50000.0 if no salary or error).
        """
        try:
            employment_type = (customer.employment_type or "").lower() if customer.employment_type else ""
            monthly_income = 0.0
            if employment_type == 'salaried':
                if customer.salary:
                    monthly_income = float(customer.salary) / 12.0
            elif employment_type in ['self_employed_business', 'self_employed_professional']:
                if customer.salary:
                    monthly_income = float(customer.salary) / 12.0
            else:
                if customer.salary:
                    monthly_income = float(customer.salary)
            print(f"DEBUG: _monthly_income_from_customer - employment_type: {employment_type}, salary: {customer.salary}, monthly_income: {monthly_income}")
            return monthly_income if monthly_income > 0 else 50000.0
        except Exception as e:
            logger.error(f"_monthly_income_from_customer error: {e}")
            print(f"DEBUG: _monthly_income_from_customer - error: {e}, returning default 50000.0")
            return 50000.0

    @staticmethod
    def _fetch_foir_for_salary(monthly_income, bank_product):
        foir_pct = None
        salary_min = None
        salary_max = None
        print(f"DEBUG: _fetch_foir_for_salary - bank_product_id: {bank_product.bank_product_id}, monthly_income: {monthly_income}")
        try:
            foir_master = AdminFOIRModel.objects.filter(bank_product=bank_product).first()
            print(f"DEBUG: _fetch_foir_for_salary - foir_master exists: {bool(foir_master)}")
            if foir_master:
                foir_junction_qs = foir_master.foir_junctions.filter(
                    salary_range_min__lte=monthly_income,
                ).filter(Q(salary_range_max__gte=monthly_income) | Q(salary_range_max__isnull=True))
                
                foir_junction_qs = foir_junction_qs.filter(bank_product_category_id__isnull=True)
                print(f"DEBUG: _fetch_foir_for_salary - foir_junction_qs count without category: {foir_junction_qs.count()}")
                
                foir_junction = foir_junction_qs.first()
                print(f"DEBUG: _fetch_foir_for_salary - foir_junction exists: {bool(foir_junction)}")
                if foir_junction:
                    foir_pct = getattr(foir_junction, 'foir_percentages', None) or getattr(foir_junction, 'foir_percentage', None)
                    salary_min = foir_junction.salary_range_min
                    salary_max = foir_junction.salary_range_max
                    print(f"DEBUG: _fetch_foir_for_salary - foir_pct: {foir_pct}, salary_min: {salary_min}, salary_max: {salary_max}")
        except Exception as e:
            logger.error(f"_fetch_foir_for_salary error for bank_product_id {bank_product.bank_product_id}: {e}")
            print(f"DEBUG: _fetch_foir_for_salary - error: {e}")
        print(f"DEBUG: _fetch_foir_for_salary - returning foir_pct: {foir_pct}, salary_min: {salary_min}, salary_max: {salary_max}")
        return foir_pct, salary_min, salary_max

    @staticmethod
    def _fetch_salary_norms(bank_product, bank_product_category_id=None, employment_type=None):
        """
        Fetch salary/income norms for a bank product and employment_type.
        Returns AdminSalaryIncomeNormsModel instance or None.
        """
        norms = None
        print(f"DEBUG: _fetch_salary_norms - bank_product_id: {bank_product.bank_product_id}, bank_product_category_id: {bank_product_category_id}, employment_type: {employment_type}")
        try:
            qs = AdminSalaryIncomeNormsModel.objects.filter(bank_product=bank_product)
            if bank_product_category_id:
                qs = qs.filter(bank_product_category_id=bank_product_category_id)
            else:
                qs = qs.filter(bank_product_category_id__isnull=True)
            if employment_type:
                qs = qs.filter(employment_type=employment_type)
            norms = qs.first()
            print(f"DEBUG: _fetch_salary_norms - norms: {norms}")
        except Exception as e:
            logger.error(f"_fetch_salary_norms error for bank_product_id {bank_product.bank_product_id}: {e}")
            print(f"DEBUG: _fetch_salary_norms - error: {e}")
        print(f"DEBUG: _fetch_salary_norms - returning norms: {norms}")
        return norms

    @staticmethod
    def _calculate_max_eligible_loan(monthly_income, foir_pct, roi, tenure_months, existing_emi_amount=0.0):
        """
        Calculate max eligible loan based on max_allowed_emi, ROI, and tenure.
        Returns max_eligible_loan (float).
        """
        print(f"DEBUG: _calculate_max_eligible_loan - monthly_income: {monthly_income}, foir_pct: {foir_pct}, roi: {roi}, tenure_months: {tenure_months}, existing_emi_amount: {existing_emi_amount}")
        try:
            max_allowed_emi = (monthly_income * foir_pct / 100.0) - existing_emi_amount
            max_allowed_emi = max(max_allowed_emi, 0.0)
            print(f"DEBUG: _calculate_max_eligible_loan - max_allowed_emi: {max_allowed_emi}")
            max_eligible_loan = CompareLoanService.calculate_principal(max_allowed_emi, roi, tenure_months)
            print(f"DEBUG: _calculate_max_eligible_loan - max_eligible_loan: {max_eligible_loan}")
            return max_eligible_loan
        except Exception as e:
            logger.error(f"_calculate_max_eligible_loan error: {e}")
            print(f"DEBUG: _calculate_max_eligible_loan - error: {e}")
            return 0.0

    @staticmethod
    def get_offering_data(customer_id):
        """
        Fetch all bank products eligible for the customer based on their salary.
        Returns dictionary with user info, monthly income, banks with nested products, and status message.
        """
        response_data = {
            'user': None,
            'monthly_income': "N/A",
            'banks': [],
            'no_banks_message': None,
            'customer_id': None
        }
        print(f"DEBUG: get_offering_data - customer_id: {customer_id}")
        try:
            customer = Customer.objects.get(customer_id=customer_id)
            response_data['customer_id'] = customer.customer_id
            print(f"DEBUG: get_offering_data - customer found: {customer.customer_id}")

            monthly_income = CustomerProfileMatchingOffers._monthly_income_from_customer(customer)
            response_data['monthly_income'] = f"₹{monthly_income:,.2f}" if monthly_income else "N/A"
            response_data['user'] = {
                'first_name': customer.customer_name.split()[0] if customer.customer_name else '',
                'last_name': ' '.join(customer.customer_name.split()[1:]) if customer.customer_name and len(customer.customer_name.split()) > 1 else '',
                'email': customer.email or '',
                'phone_number': customer.phone_number or ''
            }
            existing_emi_amount = 0.0  # Assume no existing EMI since not available in Customer model
            employment_type = (customer.employment_type or "").lower() if customer.employment_type else ""
            age = customer.age
            experience = customer.experience or 0
            company_name = customer.companyname.strip() if customer.companyname else None
            print(f"DEBUG: get_offering_data - monthly_income: {monthly_income}, existing_emi_amount: {existing_emi_amount}, employment_type: {employment_type}, age: {age}, experience: {experience}, company_name: {company_name}")

            if not customer.salary:
                response_data['no_banks_message'] = "No salary information provided in customer profile. Please update your salary to view eligible bank offerings."
                print(f"DEBUG: get_offering_data - no_banks_message: {response_data['no_banks_message']}")
                return response_data

            company_id = None
            if company_name:
                company = AdminCompanyModel.objects.filter(company_name__iexact=company_name).first()
                if company:
                    company_id = company.company_id
                    print(f"DEBUG: get_offering_data - company found: {company_id}")
                else:
                    print(f"DEBUG: get_offering_data - no company found for name: {company_name}")

            bank_product_data = []
            if company_id:
                junctions = AdminCompanyProductJunctionModel.objects.filter(company_id=company_id).select_related('bank_product_id__product', 'bank_product_id__financial_institution')
                for junction in junctions:
                    bank_product_data.append((junction.bank_product_id, junction.bank_product_category_id))
            else:
                # Use not to be listed category for personal loans
                personal_product = AdminProductMasterModel.objects.filter(product_name__iexact='personal loan').first()
                if personal_product:
                    categories = AdminBankProductCategoryModel.objects.filter(category__category_id=NOT_TO_BE_LISTED_CATEGORY_ID, bank_product__product=personal_product).select_related('bank_product__financial_institution')
                    for category in categories:
                        bank_product_data.append((category.bank_product, category.bank_product_category_id))
                # For other products, perhaps add all, but assuming only personal for now as per request

            print(f"DEBUG: get_offering_data - bank_product_data count: {len(bank_product_data)}")
            if not bank_product_data:
                response_data['no_banks_message'] = "No bank products found based on your profile."
                print(f"DEBUG: get_offering_data - no_banks_message: {response_data['no_banks_message']}")
                return response_data

            bank_offerings = {}
            for bp, category_id in bank_product_data:
                foir_pct, salary_min, salary_max = CustomerProfileMatchingOffers._fetch_foir_for_salary(monthly_income, bp)
                if foir_pct is None:
                    print(f"DEBUG: get_offering_data - skipping bank_product_id {bp.bank_product_id} due to no FOIR")
                    continue

                # Salary norms
                norms = CustomerProfileMatchingOffers._fetch_salary_norms(bp, category_id, employment_type if employment_type else None)
                norms_reason = "There is no salary norm requirement for this bank."
                if norms:
                    if 'salaried' in employment_type:
                        min_req = norms.min_salary_norm
                        value = monthly_income
                    else:
                        min_req = norms.min_net_profit
                        value = monthly_income * 12  # Convert to annual for comparison if needed
                    if min_req is not None and value < min_req:
                        print(f"DEBUG: get_offering_data - skipping due to salary norm not met")
                        continue
                    if min_req is not None:
                        norms_reason = f"Your salary meets our banks salary norms of ₹{min_req:,.2f}."

                # Age check
                age_requirement = AdminAgeRequirementModel.objects.filter(bank_product=bp).first()
                age_reason = "There is no age requirement for this bank."
                if age_requirement:
                    if not (age_requirement.min_age <= age <= age_requirement.max_age):
                        print(f"DEBUG: get_offering_data - skipping due to age not met")
                        continue
                    age_reason = f"Your age of {age} matches our banks age requirement of {age_requirement.min_age} to {age_requirement.max_age} years."

                # Experience check
                exp = AdminExperienceJunctionModel.objects.filter(experience__bank_product=bp).first()
                exp_reason = "There is no experience requirement for this bank."
                if exp:
                    min_exp = exp.min_experience_months
                    max_exp = exp.max_experience_months if exp.max_experience_months else "no upper limit"
                    if exp.max_experience_months:
                        if not (min_exp <= experience <= exp.max_experience_months):
                            print(f"DEBUG: get_offering_data - skipping due to experience not met")
                            continue
                        exp_reason = f"Your experience of {experience} months matches our banks experience requirement of {min_exp} to {max_exp} months."
                    else:
                        if experience < min_exp:
                            print(f"DEBUG: get_offering_data - skipping due to experience not met")
                            continue
                        exp_reason = f"Your experience of {experience} months matches our banks experience requirement of at least {min_exp} months."

                roi_model = AdminRateOfInterestModel.objects.filter(bank_product=bp).first()
                if not roi_model:
                    print(f"DEBUG: get_offering_data - no roi_model for bank_product_id: {bp.bank_product_id}")
                    continue
                roi_junctions = AdminRateOfInterestJunctionModel.objects.filter(rate_of_interest_id=roi_model.rate_of_interest_id)
                print(f"DEBUG: get_offering_data - roi_junctions count for bank_product_id {bp.bank_product_id}: {roi_junctions.count()}")
                for roi_j in roi_junctions:
                    roi = getattr(roi_j, 'rate_of_interest', None) or getattr(roi_j, 'roi', None)
                    if roi is None:
                        print(f"DEBUG: get_offering_data - skipping due to missing roi")
                        continue
                    tenure_data = TenureJunctionModel.objects.filter(tenure__bank_product=bp).first()
                    tenure_months = tenure_data.max_tenures if tenure_data and getattr(tenure_data, 'max_tenures', None) else 60
                    tenure_range = (
                        f"{tenure_data.min_tenures}-{tenure_data.max_tenures} months"
                        if tenure_data and getattr(tenure_data, 'min_tenures', None) and getattr(tenure_data, 'max_tenures', None)
                        else f"{tenure_months} months"
                    )
                    max_eligible_loan = CustomerProfileMatchingOffers._calculate_max_eligible_loan(
                        monthly_income, foir_pct, roi, tenure_months, existing_emi_amount
                    )
                    min_loan_range, max_loan_range = None, None
                    loan_amount_range_str = getattr(roi_j, 'loan_amount_range', None)
                    if loan_amount_range_str and '-' in str(loan_amount_range_str):
                        try:
                            min_loan_str, max_loan_str = str(loan_amount_range_str).split('-')
                            min_loan_range = float(min_loan_str.replace('₹', '').replace(',', '').strip())
                            max_loan_range = float(max_loan_str.replace('₹', '').replace(',', '').strip())
                        except Exception as e:
                            print(f"DEBUG: get_offering_data - error parsing loan_amount_range: {e}")
                            continue
                    if min_loan_range is not None and max_loan_range is not None and not (min_loan_range <= max_eligible_loan <= max_loan_range):
                        print(f"DEBUG: get_offering_data - skipping due to loan range not met")
                        continue

                    bank_name = bp.financial_institution.bank_name
                    if bank_name not in bank_offerings:
                        bank_offerings[bank_name] = {
                            'name': bank_name,
                            'short_name': bp.financial_institution.short_name,
                            'website': bp.financial_institution.website or '#',
                            'logo': bp.financial_institution.logo.url if bp.financial_institution.logo else None,
                            'products': []
                        }
                    eligibility_reason = f"{norms_reason} {age_reason} {exp_reason}"
                    product_data = {
                        'product_name': bp.product.product_name,
                        'product_id': bp.product.product_id,
                        'loan_amount': f"₹{max_eligible_loan:,.2f}",
                        'emi': f"₹{CompareLoanService.calculate_emi(max_eligible_loan, roi, tenure_months):,.2f}",
                        'tenure': tenure_range,
                        'roi': f"{roi}%",
                        'foir_percentage': f"{foir_pct:.2f}%",
                        'processing_fee': f"₹{float(getattr(roi_j, 'processing_fee', 0)):,.2f}" if getattr(roi_j, 'processing_fee', None) is not None else "N/A",
                        'loan_amount_range': f"₹{min_loan_range:,.2f}-₹{max_loan_range:,.2f}" if min_loan_range is not None else "N/A",
                        'eligibility_reason': eligibility_reason
                    }
                    bank_offerings[bank_name]['products'].append(product_data)
                    print(f"DEBUG: get_offering_data - added product: {bp.product.product_name} for bank: {bank_name}")

            response_data['banks'] = list(bank_offerings.values())
            print(f"DEBUG: get_offering_data - banks count: {len(response_data['banks'])}")
            if not response_data['banks']:
                response_data['no_banks_message'] = "No banks offering products for this salary range. Please update your salary in your profile."
                print(f"DEBUG: get_offering_data - no_banks_message: {response_data['no_banks_message']}")
        except Customer.DoesNotExist:
            response_data['no_banks_message'] = f"No customer found with ID: {customer_id}. Please update your profile."
            print(f"DEBUG: get_offering_data - no_banks_message: {response_data['no_banks_message']}")
        except Exception as e:
            logger.error(f"get_offering_data error for customer_id {customer_id}: {e}")
            print(f"DEBUG: get_offering_data - error: {e}")
            response_data['no_banks_message'] = f"Error fetching offering data: {str(e)}. Please update your salary in your profile."
        print(f"DEBUG: get_offering_data - returning response_data with banks count: {len(response_data['banks'])}")
        return response_data




class CustomerDashboardCountService:
    """Service to calculate dashboard analytics for a Customer"""

    @staticmethod
    def get_dashboard_counts(customer_id, start_date=None, end_date=None):
        today = timezone.now().date()

        # --- Helper Functions ---
        def _parse_date(date_str):
            try:
                return parse(date_str).date()
            except (ValueError, TypeError) as e:
                raise ValueError("Invalid date format. Use YYYY-MM-DD.")

        def _filter_by_date(queryset, start_date, end_date):
            if start_date:
                start_dt = datetime.combine(_parse_date(start_date), datetime.min.time())
                queryset = queryset.filter(updated_at__gte=start_dt)
            else:
                queryset = queryset.filter(updated_at__date=today)  # default to today

            if end_date:
                end_dt = datetime.combine(_parse_date(end_date), datetime.max.time())
                queryset = queryset.filter(updated_at__lte=end_dt)
            return queryset

        def _get_applications():
            """Get applications for the customer"""
            return CustomerApplicationsModel.objects.filter(customer_id=customer_id)

        def _get_applied_banks(applications):
            """Get applied banks with bank names, statuses, and additional fields"""
            app_ids = applications.values_list("application_id", flat=True)
            applied_banks = CustomerAppliedBanksModel.objects.filter(application_id__in=app_ids).values(
                "bank_name", "application_status", "applied_amount", "application_ref_id", "created_at"
            )
            return list(applied_banks)

        def _get_status_counts(applied_banks):
            """Count applications by status"""
            counts = {
                "new_enquiry": 0,
                "in_progress": 0,
                "approved": 0,
                "disbursed": 0,
                "rejected": 0,
            }
            for bank in applied_banks:
                status = bank["application_status"]
                if status == CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY:
                    counts["new_enquiry"] += 1
                elif status == CustomerAppliedBanksModel.ApplicationStatus.APPROVED:
                    counts["approved"] += 1
                elif status == CustomerAppliedBanksModel.ApplicationStatus.DISBURSED:
                    counts["disbursed"] += 1
                elif status == CustomerAppliedBanksModel.ApplicationStatus.REJECT:
                    counts["rejected"] += 1
                else:
                    counts["in_progress"] += 1
            return counts

        def _get_documents_status_counts(applications):
            """Count pending and rejected documents"""
            app_ids = applications.values_list("application_id", flat=True)
            docs = ApplicationDocuments.objects.filter(application_id__in=app_ids)
            return {
                "documents_pending": docs.filter(status=ApplicationDocuments.StatusChoices.PENDING).count(),
                "documents_rejected": docs.filter(status=ApplicationDocuments.StatusChoices.REJECTED).count(),
            }

        def _get_total_applied_amount(applied_banks):
            """Sum the applied amounts"""
            total = sum(bank["applied_amount"] or 0 for bank in applied_banks)
            return total

        def _get_product_percentages(applications):
            """Calculate total applied amount and percentage by product type"""
            app_ids = applications.values_list("application_id", flat=True)
            applied_banks = CustomerAppliedBanksModel.objects.filter(application_id__in=app_ids).values(
                "application_id", "applied_amount"
            )
            # Map application_id to product_name
            app_to_product = CustomerApplicationsModel.objects.filter(
                application_id__in=app_ids
            ).select_related("product_id").values(
                "application_id", "product_id__product_name"
            )
            product_map = {app["application_id"]: app["product_id__product_name"] for app in app_to_product}

            # Aggregate amounts by product
            product_totals = {}
            for bank in applied_banks:
                app_id = bank["application_id"]
                amount = bank["applied_amount"] or 0
                product_name = product_map.get(app_id, "Unknown")
                if product_name not in product_totals:
                    product_totals[product_name] = 0
                product_totals[product_name] += amount

            # Calculate percentages
            total_amount = sum(product_totals.values()) or 1  # Avoid division by zero
            product_percentages = {
                product: {
                    "total_amount": amount,
                    "percentage": round((amount / total_amount) * 100, 2)
                }
                for product, amount in product_totals.items()
            }
            return product_percentages

        # --- Main Logic ---
        response = {
            "total_applications": 0,
            "applied_banks": [],
            "status_counts": {},
            "documents": {},
            "total_applied_amount": 0,
            "product_percentages": {},
        }

        applications = _get_applications()
        applications = _filter_by_date(applications, start_date, end_date)

        response["total_applications"] = applications.count()
        response["applied_banks"] = _get_applied_banks(applications)
        response["status_counts"] = _get_status_counts(response["applied_banks"])
        response["documents"] = _get_documents_status_counts(applications)
        response["total_applied_amount"] = _get_total_applied_amount(response["applied_banks"])
        response["product_percentages"] = _get_product_percentages(applications)

        return {"status": "success", "data": response}
    

        
class ExtractionDataComparisonService:
    EXTERNAL_API_URL = os.getenv('DOCUMENT_PROCESSING_API_BASE_URL', 'http://192.168.1.66:8001/api/v1')

    @staticmethod
    def compare_application_with_extracted_data(application_id: str) -> Dict:
        try:
            # 1. Fetch Application
            try:
                application = CustomerApplicationsModel.objects.get(application_id=application_id)
            except CustomerApplicationsModel.DoesNotExist:
                logger.error(f"[COMPARISON] Application not found: {application_id}")
                return {
                    'status': 'error',
                    'message': f'Application {application_id} not found',
                    'data': {}
                }

            customer_id = str(application.customer_id)

            # 2. Fetch Company Name from AdminCompanyModel
            company_name = application.other_current_company
            if application.current_company:
                try:
                    company = AdminCompanyModel.objects.get(company_id=application.current_company)
                    company_name = company.company_name
                except AdminCompanyModel.DoesNotExist:
                    logger.warning(f"[COMPARISON] Company ID {application.current_company} not found for application {application_id}")

            
            tracking_records = DocumentProcessingTracking.objects.filter(
                application_id__in=application_id
            ).values_list('status', flat=True)

            if not tracking_records:
                logger.warning(f"[COMPARISON] No processing records for application {application_id}")
                return {
                    'status': 'pending',
                    'message': 'Document processing has not started yet.',
                    'data': {}
                }

            if any(status in [
                DocumentProcessingTracking.StatusChoices.QUEUED,
                DocumentProcessingTracking.StatusChoices.PROCESSING
            ] for status in tracking_records):
                pending_statuses = [
                    status for status in tracking_records
                    if status in [
                        DocumentProcessingTracking.StatusChoices.QUEUED,
                        DocumentProcessingTracking.StatusChoices.PROCESSING
                    ]
                ]
                logger.warning(f"[COMPARISON] Processing not completed for application {application_id}: {pending_statuses}")
                return {
                    'status': 'pending',
                    'message': f'Document processing in progress. Pending statuses: {", ".join(pending_statuses)}',
                    'data': {}
                }

            # 5. Fetch Latest Extracted Data from External API
            api_url = f"{ExtractionDataComparisonService.EXTERNAL_API_URL}/field-values/"
            params = {
                'customer_id': customer_id,
                'application_id': application_id
            }

            try:
                response = requests.get(api_url, params=params, timeout=15)
                response.raise_for_status()
                extracted_data = response.json()
            except requests.exceptions.RequestException as e:
                logger.error(f"[COMPARISON] Failed to fetch extracted data for application {application_id}: {str(e)}")
                return {
                    'status': 'error',
                    'message': 'Failed to retrieve extracted data from processing service.',
                    'data': {}
                }

            if not extracted_data:
                logger.warning(f"[COMPARISON] No extracted data found for application {application_id}")
                return {
                    'status': 'error',
                    'message': 'No extracted data found.',
                    'data': {}
                }

            # 6. Organize Extracted Data by doc_type and extraction_process_id
            extracted_by_type = {}
            payslip_salary_months = {}
            for item in extracted_data:
                doc_type = item['master_field']['doc_type']
                field_name = item['master_field']['name']
                extraction_process_id = item['extraction_process_id']
                extracted_by_type.setdefault(doc_type, {}).setdefault(extraction_process_id, {})[field_name] = {
                    'final_value': item['final_value'],
                    'confidence': item.get('confidence', 0.0)
                }
                if doc_type == 'payslip' and field_name == 'salary month' and item['final_value']:
                    try:
                        parsed_month = parse(item['final_value'], fuzzy=True).strftime('%B %Y').lower()
                        payslip_salary_months[extraction_process_id] = parsed_month
                    except (ValueError, TypeError):
                        logger.warning(f"[COMPARISON] Invalid salary month format for extraction {extraction_process_id}: {item['final_value']}")

            # 7. Validate Bank Statement Date Range
            three_months_ago = (datetime.now() - timedelta(days=90)).date()
            is_date_valid = True
            bank_statement_end_date = None
            bank_statement_begin_date = None
            for process_id, fields in extracted_by_type.get('three_months_bank_statement', {}).items():
                bank_statement_end_date = fields.get('bank statement end date', {}).get('final_value')
                bank_statement_begin_date = fields.get('bank statement begin date', {}).get('final_value')
                if bank_statement_end_date and bank_statement_begin_date:
                    try:
                        end_date = parse(bank_statement_end_date, fuzzy=True).date()
                        begin_date = parse(bank_statement_begin_date, fuzzy=True).date()
                        if end_date < three_months_ago or (end_date - begin_date).days < 60:
                            is_date_valid = False
                            logger.warning(f"[COMPARISON] Bank statement dates invalid: begin={bank_statement_begin_date}, end={bank_statement_end_date}")
                    except (ValueError, TypeError):
                        is_date_valid = False
                        logger.warning(f"[COMPARISON] Invalid bank statement dates: begin={bank_statement_begin_date}, end={bank_statement_end_date}")

            # 8. Define Fields to Compare
            fields_to_compare = [
                {
                    'app_field': 'full_name',
                    'extracted_field': 'name',
                    'type': 'string',
                    'normalize': lambda x: x.lower().strip() if x else '',
                    'display': 'Name'
                },
                {
                    'app_field': 'pan',
                    'extracted_field': 'pan number',
                    'type': 'string',
                    'normalize': lambda x: x.upper().strip() if x else '',
                    'display': 'PAN'
                },
                {
                    'app_field': 'company_name',
                    'extracted_field': 'company name',
                    'type': 'string',
                    'normalize': lambda x: x.lower().strip() if x else '',
                    'display': 'Company Name'
                },
                {
                    'app_field': 'monthly_net_income',
                    'extracted_field': 'net pay',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Net Pay'
                },
                {
                    'app_field': 'existing_emi',
                    'extracted_field': 'existing emis',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Existing EMI'
                },
                {
                    'app_field': None,
                    'extracted_field': 'salary month',
                    'type': 'string',
                    'normalize': lambda x: parse(x, fuzzy=True).strftime('%B %Y').lower() if x else '',
                    'display': 'Salary Month'
                },
                {
                    'app_field': None,
                    'extracted_field': 'bank name',
                    'type': 'string',
                    'normalize': lambda x: x.lower().strip() if x else '',
                    'display': 'Bank Name'
                },
                {
                    'app_field': None,
                    'extracted_field': 'bank account number',
                    'type': 'string',
                    'normalize': lambda x: x.strip() if x else '',
                    'display': 'Bank Account Number'
                },
                {
                    'app_field': None,
                    'extracted_field': 'designation',
                    'type': 'string',
                    'normalize': lambda x: x.lower().strip() if x else '',
                    'display': 'Designation'
                },
                {
                    'app_field': None,
                    'extracted_field': 'gross salary',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Gross Salary'
                },
                {
                    'app_field': None,
                    'extracted_field': 'over time',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Over Time'
                },
                {
                    'app_field': None,
                    'extracted_field': 'income tax deduction',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Income Tax Deduction'
                },
                {
                    'app_field': None,
                    'extracted_field': 'total deduction',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Total Deduction'
                },
                {
                    'app_field': None,
                    'extracted_field': 'provident fund',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Provident Fund'
                },
                {
                    'app_field': None,
                    'extracted_field': 'professional tax',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Professional Tax'
                },
                {
                    'app_field': None,
                    'extracted_field': 'allowances',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Allowances'
                },
                {
                    'app_field': None,
                    'extracted_field': 'salary credit month 1',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Salary Credit Month 1'
                },
                {
                    'app_field': None,
                    'extracted_field': 'salary credit month 2',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Salary Credit Month 2'
                },
                {
                    'app_field': None,
                    'extracted_field': 'salary credit month 3',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    
                    'display': 'Salary Credit Month 3'
                },
                {
                    'app_field': None,
                    'extracted_field': 'monthly average balance',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Monthly Average Balance'
                },
                {
                    'app_field': None,
                    'extracted_field': 'bank statement begin date',
                    'type': 'date',
                    'normalize': lambda x: parse(x, fuzzy=True).strftime('%d/%m/%Y') if x else '',
                    'display': 'Bank Statement Begin Date'
                },
                {
                    'app_field': None,
                    'extracted_field': 'bank statement end date',
                    'type': 'date',
                    'normalize': lambda x: parse(x, fuzzy=True).strftime('%d/%m/%Y') if x else '',
                    'display': 'Bank Statement End Date'
                },
                {
                    'app_field': None,
                    'extracted_field': 'present address',
                    'type': 'string',
                    'normalize': lambda x: x.lower().strip() if x else '',
                    'display': 'Present Address'
                },
                {
                    'app_field': None,
                    'extracted_field': 'form 26A',
                    'type': 'string',
                    'normalize': lambda x: x.strip() if x else '',
                    'display': 'Form 26A'
                },
                {
                    'app_field': None,
                    'extracted_field': 'pf portal validation form',
                    'type': 'string',
                    'normalize': lambda x: x.strip() if x else '',
                    'display': 'PF Portal Validation Form'
                },
                {
                    'app_field': None,
                    'extracted_field': 'any other additional income',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'Any Other Additional Income'
                },
                {
                    'app_field': None,
                    'extracted_field': 'emis total',
                    'type': 'number',
                    'normalize': lambda x: float(x.replace(',', '')) if x and isinstance(x, (int, float, str)) and str(x).replace(',', '').replace('.', '', 1).isdigit() else 0.0,
                    'display': 'EMIs Total'
                }
            ]

            # 9. Perform Comparison
            rejection_reasons = []
            match_points = []
            response_data = {
                'application_data': {
                    'application_id': str(application.application_id),
                    'customer_id': customer_id,
                    'full_name': f"{application.first_name} {application.last_name}".strip(),
                    'pan': application.pan,
                    'company_name': company_name,
                    'monthly_net_income': application.monthly_net_income,
                    'existing_emi': application.existing_emi
                },
                'payslip_validation_result': {'documents': []},
                'bank_statement_validation_result': {'documents': []},
                'field_value_comparisons': {},
                'status': 'approved' if is_date_valid else 'rejected',
                'description': ''
            }

            # Process Payslip Data
            for extraction_process_id, month in payslip_salary_months.items():
                mismatch_reasons = []
                is_valid = month != 'Unknown' and month.split()[0].lower() in extracted_by_type.get('payslip', {}).get(extraction_process_id, {}).get('salary month', {}).get('final_value', '').lower()
                
                doc_comparisons = {}
                for field in fields_to_compare:
                    app_field = field['app_field']
                    extracted_field = field['extracted_field']
                    normalize = field['normalize']
                    display = field['display']

                    comparison = {
                        'application_value': None,
                        'payslip_value': None,
                        'bank_statement_value': None,
                        'payslip_confidence': 0.0,
                        'bank_statement_confidence': 0.0,
                        'status': 'not_collected_from_user' if not app_field else 'unmatched',
                        'payslip_bank_match': None
                    }

                    # Set application value
                    if app_field == 'full_name':
                        comparison['application_value'] = normalize(f"{application.first_name} {application.last_name}".strip())
                    elif app_field == 'company_name':
                        comparison['application_value'] = normalize(company_name) if company_name else ''
                    elif app_field:
                        comparison['application_value'] = normalize(getattr(application, app_field, ''))

                    # Set payslip value
                    if extracted_field in extracted_by_type.get('payslip', {}).get(extraction_process_id, {}):
                        extracted_value = extracted_by_type['payslip'][extraction_process_id][extracted_field]['final_value']
                        comparison['payslip_value'] = normalize(extracted_value)
                        comparison['payslip_confidence'] = extracted_by_type['payslip'][extraction_process_id][extracted_field]['confidence']

                    # Compare application vs payslip
                    if app_field and comparison['payslip_value'] is not None and comparison['application_value'] is not None:
                        if field['type'] == 'string':
                            comparison['status'] = 'matched' if comparison['application_value'] == comparison['payslip_value'] or fuzz.ratio(str(comparison['application_value']), str(comparison['payslip_value'])) >= 90 else 'unmatched'
                        elif field['type'] == 'number':
                            try:
                                comparison['status'] = 'matched' if abs(float(comparison['application_value']) - float(comparison['payslip_value'])) < 0.01 else 'unmatched'
                            except (ValueError, TypeError):
                                comparison['status'] = 'unmatched'
                        elif field['type'] == 'date':
                            comparison['status'] = 'matched' if comparison['application_value'] == comparison['payslip_value'] else 'unmatched'

                        if comparison['status'] == 'unmatched':
                            mismatch_reasons.append(f"{display}: Application value '{comparison['application_value']}' does not match payslip value '{comparison['payslip_value']}'")
                            is_valid = False

                    response_data['field_value_comparisons'].setdefault(display, []).append(comparison)

                response_data['payslip_validation_result']['documents'].append({
                    'document_id': extraction_process_id,
                    'document_type': 'payslip',
                    'salary_month': month if month else 'Unknown',
                    'is_valid': is_valid,
                    'reasons': mismatch_reasons if not is_valid else []
                })

                if mismatch_reasons:
                    rejection_reasons.extend(mismatch_reasons)

            # Process Bank Statement Data
            for process_id, fields in extracted_by_type.get('three_months_bank_statement', {}).items():
                mismatch_reasons = []
                
                for field in fields_to_compare:
                    app_field = field['app_field']
                    extracted_field = field['extracted_field']
                    normalize = field['normalize']
                    display = field['display']

                    comparison = next((c for c in response_data['field_value_comparisons'].get(display, [])), {
                        'application_value': None,
                        'payslip_value': None,
                        'bank_statement_value': None,
                        'payslip_confidence': 0.0,
                        'bank_statement_confidence': 0.0,
                        'status': 'not_collected_from_user' if not app_field else 'unmatched',
                        'payslip_bank_match': None
                    })

                    # Set application value if not already set
                    if not comparison['application_value']:
                        if app_field == 'full_name':
                            comparison['application_value'] = normalize(f"{application.first_name} {application.last_name}".strip())
                        elif app_field == 'company_name':
                            comparison['application_value'] = normalize(company_name) if company_name else ''
                        elif app_field:
                            comparison['application_value'] = normalize(getattr(application, app_field, ''))

                    # Set bank statement value
                    if extracted_field in fields:
                        extracted_value = fields[extracted_field]['final_value']
                        comparison['bank_statement_value'] = normalize(extracted_value)
                        comparison['bank_statement_confidence'] = fields[extracted_field]['confidence']

                    # Compare application vs bank statement
                    if app_field and comparison['bank_statement_value'] is not None and comparison['application_value'] is not None:
                        if field['type'] == 'string':
                            comparison['status'] = 'matched' if comparison['application_value'] == comparison['bank_statement_value'] or fuzz.ratio(str(comparison['application_value']), str(comparison['bank_statement_value'])) >= 90 else 'unmatched'
                        
                        elif field['type'] == 'number':
                            try:
                                comparison['status'] = 'matched' if abs(float(comparison['application_value']) - float(comparison['bank_statement_value'])) < 0.01 else 'unmatched'
                            except (ValueError, TypeError):
                                comparison['status'] = 'unmatched'
                        elif field['type'] == 'date':
                            comparison['status'] = 'matched' if comparison['application_value'] == comparison['bank_statement_value'] else 'unmatched'

                        if comparison['status'] == 'unmatched':
                            mismatch_reasons.append(f"{display}: Application value '{comparison['application_value']}' does not match bank statement value '{comparison['bank_statement_value']}'")
                            is_date_valid = False

                    # Compare payslip vs bank statement for non-application fields
                    if not app_field and comparison['payslip_value'] is not None and comparison['bank_statement_value'] is not None:
                        if field['type'] == 'string':
                            comparison['payslip_bank_match'] = 'matched' if comparison['payslip_value'] == comparison['bank_statement_value'] or fuzz.ratio(str(comparison['payslip_value']), str(comparison['bank_statement_value'])) >= 90 else 'unmatched'
                        elif field['type'] == 'number':
                            try:
                                comparison['payslip_bank_match'] = 'matched' if abs(float(comparison['payslip_value']) - float(comparison['bank_statement_value'])) < 0.01 else 'unmatched'
                            except (ValueError, TypeError):
                                comparison['payslip_bank_match'] = 'unmatched'
                        elif field['type'] == 'date':
                            comparison['payslip_bank_match'] = 'matched' if comparison['payslip_value'] == comparison['bank_statement_value'] else 'unmatched'

                        if comparison['payslip_bank_match'] == 'matched':
                            match_points.append(f"{display} matches between payslip ('{comparison['payslip_value']}') and bank statement ('{comparison['bank_statement_value']}')")
                        else:
                            mismatch_reasons.append(f"{display}: Payslip value '{comparison['payslip_value']}' does not match bank statement value '{comparison['bank_statement_value']}'")
                            is_date_valid = False

                    response_data['field_value_comparisons'].setdefault(display, []).append(comparison)

                response_data['bank_statement_validation_result']['documents'].append({
                    'document_id': process_id,
                    'document_type': 'three_months_bank_statement',
                    'is_valid': is_date_valid,
                    'reasons': mismatch_reasons if not is_date_valid else []
                })

                if mismatch_reasons:
                    rejection_reasons.extend(mismatch_reasons)

            # 10. Payslip vs Bank Statement Salary Comparison
            payslip_net_pays = []
            for process_id, fields in extracted_by_type.get('payslip', {}).items():
                if 'net pay' in fields and fields['net pay'].get('final_value'):
                    net_pay = fields['net pay']['final_value']
                    if str(net_pay).replace(',', '').replace('.', '', 1).isdigit():
                        payslip_net_pays.append({
                            'value': float(net_pay.replace(',', '')),
                            'month': payslip_salary_months.get(process_id, 'Unknown'),
                            'process_id': process_id
                        })

            bank_salary_credits = []
            for process_id, fields in extracted_by_type.get('three_months_bank_statement', {}).items():
                for field in ['salary credit month 1', 'salary credit month 2', 'salary credit month 3']:
                    if field in fields and fields[field].get('final_value'):
                        credit = fields[field]['final_value']
                        if str(credit).replace(',', '').replace('.', '', 1).isdigit():
                            bank_salary_credits.append({
                                'value': float(credit.replace(',', '')),
                                'field': field,
                                'process_id': process_id
                            })

            salary_matches = []
            unmatched_payslips = payslip_net_pays.copy()
            unmatched_credits = bank_salary_credits.copy()

            for payslip in payslip_net_pays:
                matched = False
                for credit in bank_salary_credits:
                    if abs(payslip['value'] - credit['value']) < 0.01:
                        salary_matches.append({
                            'payslip_month': payslip['month'],
                            'bank_field': credit['field'],
                            'value': payslip['value']
                        })
                        match_points.append(f"Salary match: Payslip net pay {payslip['value']} ({payslip['month']}) matches bank statement {credit['field']} ({credit['value']})")
                        unmatched_credits.remove(credit)
                        unmatched_payslips.remove(payslip)
                        matched = True
                        break
                if not matched:
                    reason = f"No matching bank statement salary credit for payslip net pay {payslip['value']} ({payslip['month']})"
                    rejection_reasons.append(reason)
                    response_data['payslip_validation_result']['documents'] = [
                        {
                            **doc,
                            'is_valid': False,
                            'reasons': doc.get('reasons', []) + [reason]
                        }
                        if doc['document_id'] == payslip['process_id'] else doc
                        for doc in response_data['payslip_validation_result']['documents']
                    ]

            if unmatched_credits:
                for credit in unmatched_credits:
                    reason = f"No matching payslip for bank statement {credit['field']} ({credit['value']})"
                    rejection_reasons.append(reason)
                    response_data['bank_statement_validation_result']['documents'] = [
                        {
                            **doc,
                            'is_valid': False,
                            'reasons': doc.get('reasons', []) + [reason]
                        }
                        if doc['document_id'] == credit['process_id'] else doc
                        for doc in response_data['bank_statement_validation_result']['documents']
                    ]

            # 11. Payslip vs Bank Statement Name Comparison
            payslip_names = {
                fields.get('name', {}).get('final_value', '').lower()
                for process_id, fields in extracted_by_type.get('payslip', {}).items()
                if 'name' in fields and fields['name'].get('final_value')
            }
            bank_names = {
                fields.get('name', {}).get('final_value', '').lower()
                for process_id, fields in extracted_by_type.get('three_months_bank_statement', {}).items()
                if 'name' in fields and fields['name'].get('final_value')
            }
            if payslip_names and bank_names:
                name_match = any(name in bank_names for name in payslip_names)
                if name_match:
                    match_points.append("Name matches between payslip and bank statement")
                else:
                    reason = "Name mismatch between payslip and bank statement"
                    rejection_reasons.append(reason)
                    for doc in response_data['payslip_validation_result']['documents']:
                        doc['is_valid'] = False
                        doc['reasons'].append(reason)
                    for doc in response_data['bank_statement_validation_result']['documents']:
                        doc['is_valid'] = False
                        doc['reasons'].append(reason)

            # 12. EMI Comparison
            user_emi = (
                float(application.existing_emi.replace(',', '')) if application.existing_emi
                and isinstance(application.existing_emi, str)
                and application.existing_emi.replace(',', '').replace('.', '', 1).isdigit()
                else 0.0
            )
            bank_emi = 0.0
            for process_id, fields in extracted_by_type.get('three_months_bank_statement', {}).items():
                if 'existing emis' in fields and fields['existing emis'].get('final_value'):
                    emi_value = fields['existing emis']['final_value']
                    if str(emi_value).replace(',', '').replace('.', '', 1).isdigit():
                        bank_emi = float(emi_value.replace(',', ''))

            if abs(user_emi - bank_emi) > 0.01:
                reason = f"EMI mismatch: Application value ({user_emi}) does not match bank statement value ({bank_emi})"
                rejection_reasons.append(reason)
                for doc in response_data['bank_statement_validation_result']['documents']:
                    doc['is_valid'] = False
                    doc['reasons'].append(reason)
            else:
                match_points.append(f"EMI matches: Application value ({user_emi}) and bank statement value ({bank_emi})")

            # 13. Generate Description
            if not rejection_reasons and is_date_valid:
                response_data['status'] = 'approved'
                response_data['description'] = (
                    "We have successfully validated the application by comparing the provided information with the details extracted from payslips and three-month bank statements. "
                    "The process involved checking key fields such as the applicant's full name, PAN number, company name, monthly net income, and existing EMIs against the extracted data. "
                    "Additionally, we verified that the salary credits in the bank statements correspond to the net pay amounts reported in the payslips for the respective months. "
                    "The bank statement was confirmed to cover the required period of the last three months. "
                    "All comparisons resulted in matches, ensuring consistency across all documents. "
                    f"Key matches include:\n- {'\n- '.join(match_points)}"
                )
            else:
                response_data['status'] = 'rejected'
                description_parts = [
                    "We conducted a thorough validation of the application by comparing the provided information with data extracted from payslips and three-month bank statements. "
                    "The process involved verifying key fields such as the applicant's full name, PAN number, company name, monthly net income, and existing EMIs against the extracted data. "
                    "We also checked that the salary credits in the bank statements match the net pay amounts in the payslips for the corresponding months, and ensured the bank statement covers the last three months."
                ]
                if not is_date_valid:
                    description_parts.append(
                        f"The bank statement does not cover the required period of the last three months, with a begin date of {bank_statement_begin_date} and an end date of {bank_statement_end_date}."
                    )
                if rejection_reasons:
                    description_parts.append("The following discrepancies were identified during the comparison:")
                    description_parts.extend([f"- {reason}" for reason in rejection_reasons])
                if match_points:
                    description_parts.append("The following fields were successfully matched:")
                    description_parts.extend([f"- {point}" for point in match_points])
                response_data['description'] = "\n".join(description_parts)

            # 14. Final Response
            logger.info(f"[COMPARISON] Completed for application {application_id}, found {len(response_data['payslip_validation_result']['documents'])} payslip documents")
            return {
                'status': 'success',
                'message': 'Comparison completed',
                'data': response_data
            }

        except Exception as e:
            logger.error(f"[COMPARISON ERROR] Failed for application {application_id}: {str(e)}", exc_info=True)
            return {
                'status': 'error',
                'message': f'Error during comparison: {str(e)}',
                'data': {}
            }









class CustomerDocumentThroughLoanAdvisorService:
    @staticmethod
    def upload_document(file_obj, doc_type, uploaded_by, role_id, customer_id, application_id, phone_number=None, company_name=None):
        try:
            ext = file_obj.name.split('.')[-1].lower()
            valid_extensions = ['jpg', 'jpeg', 'png', 'pdf']
            if ext not in valid_extensions:
                logger.error(f"Invalid extension: {ext}")
                return {"status": "error", "message": f"Invalid extension. Allowed: {', '.join(valid_extensions)}"}

            try:
                role_instance = Role.objects.get(role_id=role_id)
            except Role.DoesNotExist:
                return {"status": "error", "message": "Role not found or invalid role ID"}

            with transaction.atomic():
                document = CustomerDocumentsThroughLoanAdvisor.objects.create(
                    document_id=str(uuid.uuid4()),
                    uploaded_by=uploaded_by,
                    role_id=role_instance,
                    phone_number=phone_number,
                    document_type=doc_type,
                    document_extension=ext,
                    company_name=company_name if doc_type == 'three_months_bank_statement' else None,
                )
                document.save_uploaded_file(file_obj)

                # ✅ Unified Utility Integration
                UnifiedDocumentProcessingUtility.process_documents(
                    documents=[document],
                    customer_id=customer_id,
                    application_id=application_id,
                    is_advisor=True,
                    company_name=company_name if doc_type == 'three_months_bank_statement' else None,
                )

                logger.info(f"Document {document.document_id} queued for processing")

                return {
                    "status": "success",
                    "message": "Document uploaded and queued for processing",
                    "data": {
                        "document_id": document.document_id,
                        "application_id": application_id,
                        "customer_id": customer_id,
                    },
                }

        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            return {"status": "error", "message": str(e)}
        except Exception as e:
            logger.error(f"Error uploading document: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}


    @staticmethod
    def get_all_documents(document_type,search: Optional[str] = None,
                          ordering: Optional[str] = None,
                          status: Optional[str] = None,
                          mobile_number: Optional[str] = None,
                          start_date=None, end_date=None,days: Optional[str] = None ):
        """
        Returns queryset of CustomerDocumentsThroughLoanAdvisor.
        Actual tracking data (status, estimated_time_seconds) is now
        handled dynamically in the serializer.
        """
        try:
            queryset = CustomerDocumentsThroughLoanAdvisor.objects.all()

            if document_type:
                queryset = queryset.filter(document_type=document_type)

            if mobile_number:
                queryset = queryset.filter(phone_number=mobile_number)

            start_date = parse_date(start_date) if start_date else None
            end_date = parse_date(end_date) if end_date else None

            # If end_date exists → set time to the end of the day
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())

            # days = -7  (last 7 days)
            if days and "-" in days:
                days_int = int(days)
                start_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()

            # days = 7  (next 7 days – rarely used but included)
            elif days and days.isdigit():
                start_date = timezone.now().date()
                end_date = start_date + timedelta(days=int(days))

            # days = all (no date filter)
            elif days == "all":
                start_date = None
                end_date = None

            # days = previous (only before today)
            elif days == "previous":
                start_date = None
                end_date = timezone.now().date() - timedelta(days=1)

            # Apply actual queryset filtering
            if start_date and end_date:
                queryset = queryset.filter(created_at__date__range=[start_date, end_date])
            elif start_date:
                queryset = queryset.filter(created_at__date__gte=start_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            # 🔍 Apply search filter
            if search:
                queryset = queryset.filter(
                    Q(document_id__icontains=search)
                    | Q(uploaded_by__icontains=search)
                    
                    | Q(company_name__icontains=search)
                    | Q(document_type__icontains=search)
                    | Q(phone_number__icontains=search)
                )

            # 🔢 Apply ordering (if valid)
            if ordering and ordering.lstrip('-') in ['created_at', 'updated_at']:
                queryset = queryset.order_by(ordering)

            # 🧠 Status filter will be handled inside serializer (from tracking model)
            # so we don’t filter here — serializer will attach it dynamically.

            return queryset

        except Exception as e:
            logger.error(f"[LOAN_ADVISOR_DOCS] Error retrieving documents: {e}", exc_info=True)
            raise e
        



class DocumentProcessingCallbackService:
    """
    Handles all callback events coming from     the external document processing app.
    Updates tracking status, document status, and logs the callback.
    """

    @staticmethod
    def handle_callback(payload: dict):
        """
        Handle any callback (OCR, structured data, transaction JSON, etc.).
        Updates tracking status, estimated completion time, and pending tasks.
        """
        logger.info(f"[CALLBACK_RECEIVED] Payload: {payload}")

        job_id = payload.get("job_id")
        document_id = payload.get("document_id")
        application_id = payload.get("application_id")
        customer_id = payload.get("customer_id")
        status = payload.get("status", "").lower()
        callback_type = payload.get("callback_type", "").lower()
        transactions_json = payload.get("transactions_json")
        estimated_completion_time = payload.get("estimated_completion_time", {})

        # ✅ 1. Validate
        if not job_id or not document_id:
            logger.error("[CALLBACK_ERROR] Missing job_id or document_id in callback payload.")
            return {"status": "error", "message": "Missing job_id or document_id"}

        try:
            with transaction.atomic():
                # ✅ 2. Update or create tracking entry
                estimated_time_seconds = estimated_completion_time.get("seconds", 0)
                pending_tasks = estimated_completion_time.get("pending_tasks", [])
                tracking, created = DocumentProcessingTracking.objects.get_or_create(
                    job_id=job_id,
                    defaults={
                        "document_id": document_id,
                        "application_id": application_id,
                        "customer_id": customer_id,
                        "status": status,
                        "estimated_time_seconds": estimated_time_seconds,
                        "pending_tasks": pending_tasks,
                    },
                )

                if not created:
                    tracking.status = status
                    tracking.estimated_time_seconds = estimated_time_seconds
                    tracking.pending_tasks = pending_tasks
                    tracking.save(update_fields=["status", "estimated_time_seconds", "pending_tasks", "updated_at"])

                logger.info(
                    f"[CALLBACK_TRACKING] Job {job_id} tracking updated → "
                    f"status={status}, estimated_time_seconds={estimated_time_seconds}, "
                    f"pending_tasks_count={len(pending_tasks)}"
                )

                # ✅ 3. Handle transaction JSON callbacks
                if callback_type == "transaction_json_completed":
                    if transactions_json:
                        logger.info(
                            f"[CALLBACK_JSON] Received transaction JSON for job {job_id} "
                            f"with {len(transactions_json.get('transactions', []))} transactions."
                        )
                        # ⚠️ We don’t store it here; just acknowledge.
                    else:
                        logger.warning(f"[CALLBACK_JSON_EMPTY] Callback had no transaction JSON for {job_id}")

                logger.info(f"[CALLBACK_DONE] Successfully processed callback for job {job_id}")

                return {
                    "status": "success",
                    "message": f"Callback processed successfully for job {job_id}",
                    "data": {
                        "job_id": job_id,
                        "document_id": document_id,
                        "status": status,
                        "callback_type": callback_type,
                        "transactions_received": bool(transactions_json),
                        "estimated_time_seconds": estimated_time_seconds,
                        "pending_tasks_count": len(pending_tasks),
                    },
                }

        except Exception as e:
            logger.error(f"[CALLBACK_EXCEPTION] {e}", exc_info=True)
            return {"status": "error", "message": str(e)}
        

class DocumentProcessingTrackingService:
    """
    Handles fetching live document processing status from backend
    and syncing it with local tracking table.
    """

    @staticmethod
    def fetch_status_from_backend(job_id: str):
        """
        Call the document processing backend API to get live job status.
        """
        try:
            base_url = os.getenv("DOCUMENT_PROCESSING_API_BASE_URL", "")
            if not base_url:
                raise ValueError("DOCUMENT_PROCESSING_API_BASE_URL not configured")

            api_url = f"{base_url}/document-job-status/{job_id}/"
            logger.info(f"[TRACKING_SERVICE] Requesting backend: {api_url}")

            response = requests.get(api_url, timeout=30)
            response.raise_for_status()
            data = response.json()

            logger.info(f"[TRACKING_SERVICE] Response received: {data}")
            return data
        except requests.exceptions.RequestException as e:
            logger.error(f"[TRACKING_SERVICE_ERROR] Backend call failed: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_tracking_record(job_id: str, backend_data: dict):
        """
        Update local tracking record with latest job data.
        """
        try:
            tracking_obj, _ = DocumentProcessingTracking.objects.update_or_create(
                job_id=job_id,
                defaults={
                    "status": backend_data.get("status", "unknown"),
                    "estimated_time_seconds": backend_data.get("estimated_remaining_seconds", 0),
                    "updated_at": timezone.now(),
                },
            )
            logger.info(
                f"[TRACKING_DB_UPDATE] Job={job_id}, "
                f"Status={tracking_obj.status}, ETA={tracking_obj.estimated_time_seconds}s"
            )
            return tracking_obj
        except Exception as e:
            logger.error(f"[TRACKING_DB_ERROR] job_id={job_id}: {e}", exc_info=True)
            return None

    @staticmethod
    def get_tracking_status(document_id: str):
        """
        Unified method:
          - Finds job_id from local tracking table.
          - Fetches live status from backend.
          - Updates DB.
          - Returns frontend-ready response.
        """
        try:
            tracking = (
                DocumentProcessingTracking.objects.filter(document_id=document_id)
                .order_by("-created_at")
                .first()
            )

            if not tracking:
                return {"status": "error", "message": "No tracking record found for this document."}

            job_id = tracking.job_id
            backend_data = DocumentProcessingTrackingService.fetch_status_from_backend(job_id)

            if backend_data.get("status") == "error":
                return {"status": "error", "message": "Failed to contact processing backend."}

            updated = DocumentProcessingTrackingService.update_tracking_record(job_id, backend_data)

            return {
                "document_id": document_id,
                "job_id": job_id,
                "status": backend_data.get("status"),
                "completed_stages": backend_data.get("completed_stages", 0),
                "total_stages": backend_data.get("total_stages", 0),
                "pending_stages": backend_data.get("pending_stages", []),
                "estimated_remaining_seconds": backend_data.get("estimated_remaining_seconds", 0),
                "estimated_remaining_time": backend_data.get("estimated_remaining_time", "N/A"),
                "updated_at": updated.updated_at if updated else None,
            }

        except Exception as e:
            logger.error(f"[TRACKING_SERVICE_FATAL] {e}", exc_info=True)
            return {"status": "error", "message": str(e)}


class SalariedBankStatementAnalysisService:
    """
    Service to analyze bank statements for salaried customers
    using stored transaction JSON from the Document Processing backend.
    """

    @staticmethod
    def analyze_document(document_id: str) -> Dict:
        """
        Main entry point for document analysis.
        Steps:
        1. Fetch job_id from DocumentProcessingTracking.
        2. Call /transaction-json/<job_id>/ in Document Processing backend.
        3. Handle success, in-progress, and failure cases.
        4. Run analysis algorithm if transactions exist with dynamic account details.
        """
        try:
            original_document_id = document_id  # Store the original ID for response
            
            # 1️⃣ Find tracking record
            tracking = (
                DocumentProcessingTracking.objects
                .filter(
                    Q(document_id=document_id) 
                ).order_by("-created_at")
                .first()
            )

            if not tracking:
                # Get CustomerDocument instance, but extract the ID string
                customer_document = CustomerDocument.objects.filter(
                    customer_document_id=document_id
                ).order_by('-created_at').first()
                
                if not customer_document:
                    return {
                        "status": "error",
                        "message": "The document is not mapped with customer documents."
                    }

                loan_advisor_document = CustomerDocumentsThroughLoanAdvisor.objects.filter(
                    customer_document=customer_document.customer_document_id
                ).order_by("-created_at").first()

                if not loan_advisor_document:
                    return {
                        "status": "error",
                        "message": "The customer document is not mapped in customer documents through loan advisor"
                    }

                tracking = DocumentProcessingTracking.objects.filter(
                    document_id=loan_advisor_document.document_id
                ).order_by("-created_at").first()
                
            print(tracking, 'tracking model instance in salaried bankstatement analysis')

            if not tracking:
                logger.warning(f"[SALARIED_ANALYSIS] No tracking record found for document_id={document_id}")
                return {
                    "status": "error",
                    "message": "No processing record found for this document."
                }

            job_id = tracking.job_id
            logger.info(f"[SALARIED_ANALYSIS] Found job_id={job_id} for document_id={original_document_id}")

            # 2️⃣ Load backend base URL from environment variable
            base_url = os.getenv("DOCUMENT_PROCESSING_API_BASE_URL")
            if not base_url:
                logger.error("[SALARIED_ANALYSIS] DOCUMENT_PROCESSING_API_BASE_URL not set in environment")
                return {
                    "status": "error",
                    "message": "Document processing backend URL is not configured."
                }

            backend_url = f"{base_url}/transaction-json/{job_id}/"
            logger.info(f"[SALARIED_ANALYSIS] Calling backend at {backend_url}")

            # 3️⃣ Call backend API to get transaction JSON + status
            try:
                response = requests.get(backend_url, timeout=40)
                response.raise_for_status()
                tx_data = response.json()
            except requests.RequestException as e:
                logger.error(f"[SALARIED_ANALYSIS] Failed to connect to backend: {e}")
                return {
                    "status": "error",
                    "message": "Unable to connect to the document processing backend."
                }

            # 4️⃣ Handle backend response
            if tx_data.get("status") == "error":
                error_message = tx_data.get("message", "Unknown backend error")
                logger.warning(f"[SALARIED_ANALYSIS] Backend reported error for job_id={job_id}: {error_message}")
                return {
                    "status": "error",
                    "message": f"Document processing failed: {error_message}"
                }

            processing_status = tx_data.get("processing_status", "").lower()
            transactions_json = tx_data.get("transactions_json", {})

            # 5️⃣ Handle job state
            if processing_status in ["queued", "processing"]:
                logger.info(f"[SALARIED_ANALYSIS] Job {job_id} still processing...")
                return {
                    "status": "info",
                    "message": "Your document is still being analyzed. Please wait for processing to complete."
                }

            if processing_status == "failed":
                error_message = tx_data.get("error_message", "Unknown failure in document processing.")
                logger.error(f"[SALARIED_ANALYSIS] Job {job_id} failed: {error_message}")
                return {
                    "status": "error",
                    "message": f"Document processing failed: {error_message}"
                }

            if not transactions_json or not transactions_json.get("transactions"):
                logger.warning(f"[SALARIED_ANALYSIS] No transaction data available for job_id={job_id}")
                return {
                    "status": "info",
                    "message": "Transaction data not yet available. Please try again later."
                }

            # 6️⃣ Extract account details and transactions
            account_details = transactions_json.get("account_details", {
                "account_holder_name": "Unknown",
                "account_number": "Unknown",
                "bank_name": "Unknown",
                "ifsc_code": "Unknown"
            })
            transactions = transactions_json.get("transactions", [])

            # 7️⃣ Run Bank Statement Analysis with dynamic account details
            logger.info(f"[SALARIED_ANALYSIS] Running bank statement analysis for job_id={job_id}")
            result = analyze_bank_statement_json(
                transactions_json=transactions,
                account_number=account_details.get("account_number", "Unknown"),
                account_holder=account_details.get("account_holder_name", "Unknown"),
                bank_name=account_details.get("bank_name", "Unknown"),
                ifsc_code=account_details.get("ifsc_code", "Unknown")
            )

            if result["status"] == "error":
                logger.error(f"[SALARIED_ANALYSIS] Analysis failed: {result['message']}")
                return {"status": "error", "message": result["message"]}

            # 8️⃣ Return success - use the original document_id string, not the object
            logger.info(f"[SALARIED_ANALYSIS] Document {original_document_id} analyzed successfully")
            return {
                "status": "success",
                "message": "Document analyzed successfully.",
                "data": {
                    "document_id": original_document_id,  # Use the string ID, not the object
                    "job_id": job_id,
                    "analysis_report": result["data"]
                }
            }

        except Exception as e:
            logger.error(f"[SALARIED_ANALYSIS_FATAL] Unexpected error: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}


class CibilAnalysisService:
    """
    Handles fetching the CIBIL JSON from document-processing backend
    using job_id (resolved via document_id) and runs it through CIBILRiskAnalyzer.
    """

    @staticmethod
    def analyze_cibil_report(document_id: str):
        try:
            logger.info(f"[CIBIL_ANALYSIS_SERVICE] Starting analysis for document_id={document_id}")

            # 1️⃣ Fetch latest tracking entry for the document
            tracking = (
                DocumentProcessingTracking.objects
                .filter(document_id=document_id)
                .order_by("-created_at")
                .first()
            )

            if not tracking:
                return {
                    "status": "error",
                    "message": f"No job found for document ID: {document_id}",
                }

            job_id = str(tracking.job_id)
            logger.info(f"[CIBIL_ANALYSIS_SERVICE] Found job_id={job_id}")

            # 2️⃣ Fetch CIBIL JSON from document-processing backend
            base_url = os.getenv("DOCUMENT_PROCESSING_API_BASE_URL")
            url = f"{base_url}/cibil-json/{job_id}/"
            logger.info(f"[CIBIL_ANALYSIS_SERVICE] Fetching from {url}")

            response = requests.get(url, timeout=90)
            if response.status_code != 200:
                return {
                    "status": "error",
                    "message": "Unable to retrieve CIBIL JSON.",
                    "details": response.text,
                }

            response_data = response.json()

            # 3️⃣ Validate processor response
            if response_data.get("status") != "success":
                return {
                    "status": "info",
                    "message": response_data.get("message", "CIBIL JSON not yet available."),
                    "processing_status": response_data.get("processing_status"),
                }

            cibil_json = response_data.get("cibil_json")
            if not cibil_json:
                return {
                    "status": "info",
                    "message": "CIBIL JSON is empty.",
                }

            # 4️⃣ Run analyzer
            logger.info(f"[CIBIL_ANALYSIS_SERVICE] Running analyzer for job_id={job_id}")
            analyzer = CIBILRiskAnalyzer(cibil_json)
            api_response = analyzer.generate_api_response()  # full response

            # 5️⃣ Compute summary counts - FIXED VERSION
            success_count = 0
            failed_count = 0

            analytics = api_response.get("analytics", {})
            
            def count_metrics(items):
                """Recursively count success/failed metrics in analytics structure"""
                nonlocal success_count, failed_count
                
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict):
                            status = item.get("status")
                            if status == "success":
                                success_count += 1
                            elif status in ["failed", "error"]:
                                failed_count += 1
                            # Recursively check nested structures
                            for value in item.values():
                                if isinstance(value, (list, dict)):
                                    count_metrics(value)
                        # Skip string items that don't have .get() method
                elif isinstance(items, dict):
                    for value in items.values():
                        if isinstance(value, (list, dict)):
                            count_metrics(value)
            
            # Count across all analytics categories
            for category, items in analytics.items():
                count_metrics(items)

            summary = {
                "total_successful_calculations": success_count,
                "total_failed_calculations": failed_count,
            }

            # 6️⃣ Final structured output - RETURN API RESPONSE AS-IS
            return {
                "status": "success",
                "message": "CIBIL report analyzed successfully.",
                "document_id": document_id,
                "job_id": job_id,
                "summary": summary,
                "analysis_results": api_response,   # SEND EVERYTHING TO FRONTEND
            }

        except Exception as e:
            logger.error(f"[CIBIL_ANALYSIS_SERVICE_ERROR] {e}", exc_info=True)
            return {
                "status": "error",
                "message": "Unexpected error while analyzing CIBIL report.",
                "details": str(e),
            }


        