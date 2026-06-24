# # signals.py or wherever the signal is defined
# from django.db.models.signals import post_save
# from django.dispatch import receiver
# from django.db import transaction
# from django.db.transaction import on_commit
# from apps.customer.models.customer_models import (
#     CustomerDocument,
#     ApplicationDocuments,
#     DocumentDataExtractionProcess,
#     DocumentDataExtractionLogModel,
#     CustomerDocumentLog,
# )
# from apps.document_processing.tasks import extract_customer_document_data
# import uuid
# import logging

# logger = logging.getLogger(__name__)

# @receiver(post_save, sender=CustomerDocument)
# def handle_document_extraction(sender, instance, created, update_fields, **kwargs):
#     """Automatically handle OCR extraction when document is created or updated."""
#     doc_id = str(instance.customer_document_id)
#     logger.info(f"[SIGNAL] Triggered for document customer_document_id={doc_id}, created={created}, update_fields={update_fields}, "
#                 f"doc_type='{instance.customer_document_type}', extension='{instance.customer_document_extention_type}', "
#                 f"has_url={bool(instance.customer_document_url)}")
    
#     if created and not instance.customer_document_url:
#         logger.info(f"[SIGNAL] Skipping initial creation for {doc_id} (waiting for file upload)")
#         return
    
#     if update_fields and 'customer_document_url' in update_fields:
#         if hasattr(instance, '_extraction_triggered'):
#             logger.info(f"[SIGNAL] Skipping duplicate trigger for {doc_id}")
#             return
    
#     if not instance.customer_document_extention_type:
#         logger.info(f"[SIGNAL] No extension type for document {doc_id}")
#         return
    
#     supported_formats = ['.pdf', '.jpg', '.jpeg', '.png']
#     raw_ext = instance.customer_document_extention_type.strip().lower()
#     ext = raw_ext if raw_ext.startswith('.') else f'.{raw_ext}'
#     logger.info(f"[SIGNAL] Raw extension: '{instance.customer_document_extention_type}' → Normalized: '{ext}'")
    
#     if ext not in supported_formats:
#         logger.info(f"[SIGNAL] Unsupported format '{ext}' for document {doc_id}")
#         return
    
#     if not instance.customer_document_url:
#         logger.info(f"[SIGNAL] No document URL for {doc_id}")
#         return
    
#     if not instance.customer_document_type:
#         logger.info(f"[SIGNAL] No document type for {doc_id}")
#         return
    
#     instance._extraction_triggered = True
    
#     try:
#         app_documents = ApplicationDocuments.objects.filter(document=instance)
        
#         if not app_documents.exists():
#             logger.info(f"[SIGNAL] No ApplicationDocuments found for customer_document_id={doc_id}")
#             return
        
#         for app_doc in app_documents:
#             extraction_process, process_created = DocumentDataExtractionProcess.objects.get_or_create(
#                 application_document=app_doc,
#                 defaults={
#                     'extracted_data_id': uuid.uuid4(),
#                     'processing_status': 'pending',
#                     'processed': False,
#                     'retry_count': 0,
#                     'doc_type': instance.customer_document_type
#                 }
#             )
#             process_id = str(extraction_process.extracted_data_id)
            
#             if process_created:
#                 logger.info(f"[SIGNAL] Created extraction process extracted_data_id={process_id}, doc_type='{instance.customer_document_type}' for document {doc_id}")
#                 create_extraction_log(extraction_process, 'initial_creation', None)
#             else:
#                 if extraction_process.doc_type != instance.customer_document_type:
#                     logger.info(f"[SIGNAL] Updating doc_type from '{extraction_process.doc_type}' to '{instance.customer_document_type}' for {process_id}")
#                     extraction_process.doc_type = instance.customer_document_type
#                     extraction_process.save(update_fields=['doc_type'])
                
#                 logger.info(f"[SIGNAL] Updating extraction process {process_id} for document {doc_id}")
#                 create_extraction_log(extraction_process, 'document_updated', None)
#                 reset_extraction_process(extraction_process, instance.customer_document_type)
            
#             # Set to pending (this will be committed with the transaction)
#             extraction_process.processing_status = 'pending'
#             extraction_process.save(update_fields=['processing_status'])
#             logger.info(f"[SIGNAL] Set status to 'pending' for extraction_process_id={process_id}")
            
#             # Defer queuing until after commit
#             on_commit(lambda: queue_task_after_commit(process_id, doc_id))

#     except Exception as e:
#         logger.error(f"[SIGNAL ERROR] Error processing document {doc_id}: {e}")

# def queue_task_after_commit(process_id, doc_id):
#     """Queue the Celery task after transaction commit."""
#     try:
#         task = extract_customer_document_data.delay(process_id)
#         logger.info(f"[SIGNAL QUEUE] Task queued with task_id={task.id} for document {doc_id}, extraction_process_id={process_id}")
        
#         # Update task_id in a new transaction (post-commit)
#         extraction_process = DocumentDataExtractionProcess.objects.get(extracted_data_id=process_id)
#         extraction_process.processing_task_id = task.id
#         extraction_process.save(update_fields=['processing_task_id'])
#         logger.info(f"[SIGNAL QUEUE] Saved task_id={task.id} to extraction_process_id={process_id}")
#     except Exception as e:
#         logger.error(f"[SIGNAL QUEUE ERROR] Failed to queue or update for extraction_process_id={process_id}, document {doc_id}: {e}")
#         # Optionally set to failed here, but the task will handle retries

# def create_extraction_log(extraction_process, change_reason, customer_doc_log=None):
#     """Create extraction log entry"""
#     process_id = str(extraction_process.extracted_data_id)
#     try:
#         with transaction.atomic():
#             modified_by = None
#             modified_by_role = None
            
#             if customer_doc_log:
#                 modified_by = customer_doc_log.modified_by
#                 modified_by_role = customer_doc_log.role
            
#             log_entry = DocumentDataExtractionLogModel.objects.create(
#                 data_extraction_log_id=uuid.uuid4(),
#                 extraction_process=extraction_process,
#                 application_document=extraction_process.application_document,
#                 old_raw_extracted_data=extraction_process.raw_extracted_data,
#                 old_processing_status=extraction_process.processing_status,
#                 old_structured_data=extraction_process.structured_data,
#                 change_reason=change_reason,
#                 modified_by=modified_by,
#                 modified_by_role=modified_by_role,
#                 metadata={
#                     'retry_count': extraction_process.retry_count,
#                     'processing_task_id': extraction_process.processing_task_id,
#                     'processing_error': extraction_process.processing_error,
#                     'doc_type': extraction_process.doc_type,
#                     'customer_document_log_id': str(customer_doc_log.log_id) if customer_doc_log else None,
#                 }
#             )
#             logger.info(f"[LOG] Created extraction log for extraction_process_id={process_id}, reason={change_reason}, log_id={str(log_entry.data_extraction_log_id)}")
#     except Exception as e:
#         logger.error(f"[LOG ERROR] Failed to create extraction log for {process_id}: {e}")

# def reset_extraction_process(extraction_process, doc_type):
#     """Reset extraction process for re-processing"""
#     process_id = str(extraction_process.extracted_data_id)
#     try:
#         extraction_process.processing_status = 'pending'
#         extraction_process.processed = False
#         extraction_process.processing_task_id = None
#         extraction_process.processing_started_at = None
#         extraction_process.processing_completed_at = None
#         extraction_process.processing_error = None
#         extraction_process.retry_count = 0
#         extraction_process.raw_extracted_data = None
#         extraction_process.structured_data = None
#         extraction_process.doc_type = doc_type
#         extraction_process.save()
#         logger.info(f"[RESET] Reset extraction process {process_id} with doc_type='{doc_type}'")
#     except Exception as e:
#         logger.error(f"[RESET ERROR] Failed to reset extraction process {process_id}: {e}")