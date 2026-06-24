# from apps.document_processing.tasks import extract_customer_document_data
# from apps.customer.models.customer_models import DocumentDataExtractionProcess
# from django.db import transaction
# import uuid

# def queue_document_processing(instance, app_doc, extraction_process):
#     """
#     Queue document processing for the given extraction process.
#     Args:
#         instance: CustomerDocument instance
#         app_doc: ApplicationDocuments instance
#         extraction_process: DocumentDataExtractionProcess instance
#     Returns:
#         bool: True if successfully queued, False otherwise
#     """
#     doc_id = str(instance.customer_document_id)
#     process_id = str(extraction_process.extracted_data_id)
#     app_doc_id = str(getattr(app_doc, 'application_doc_id', 'unknown'))
#     print(f"[UTILS QUEUE] Starting document processing for customer_document_id={doc_id}, extraction_process_id={process_id}, app_doc_id={app_doc_id}")

#     raw_ext = instance.customer_document_extention_type.strip().lower()
#     ext = raw_ext if raw_ext.startswith('.') else f'.{raw_ext}'
#     print(f"[UTILS QUEUE] Raw extension: '{instance.customer_document_extention_type}' → Normalized: '{ext}'")
    
#     supported_formats = ['.pdf', '.jpg', '.jpeg', '.png']
#     # ext = instance.customer_document_extention_type.lower().strip()
#     print(f"[UTILS QUEUE] File extension: {ext}, supported_formats={supported_formats}")
    
#     if ext not in supported_formats:
#         print(f"[UTILS QUEUE] Unsupported format '{ext}' for document {doc_id}")
#         with transaction.atomic():
#             extraction_process.refresh_from_db()
#             extraction_process.processing_status = 'failed'
#             extraction_process.processing_error = f"Unsupported file format: {ext}"
#             extraction_process.save(update_fields=['processing_status', 'processing_error'])
#             print(f"[UTILS QUEUE] Set status to 'failed' for extraction_process_id={process_id}, error=Unsupported format")
#         return False
    
#     try:
#         with transaction.atomic():
#             print(f"[UTILS QUEUE] Checking existing status for extraction_process_id={process_id}")
#             extraction_process.refresh_from_db()
#             if extraction_process.processing_status == 'completed':
#                 print(f"[UTILS QUEUE] Skipping queueing for {process_id} – already completed")
#                 return False
            
#             extraction_process.processing_status = 'pending'
#             extraction_process.save(update_fields=['processing_status'])
#             print(f"[UTILS QUEUE] Set status to 'pending' for extraction_process_id={process_id}")
        
#         task = extract_customer_document_data.delay(process_id)
#         print(f"[UTILS QUEUE] Task queued with task_id={task.id} for document {doc_id}, extraction_process_id={process_id}")
        
#         with transaction.atomic():
#             extraction_process.refresh_from_db()
#             extraction_process.processing_task_id = task.id
#             extraction_process.save(update_fields=['processing_task_id'])
#             print(f"[UTILS QUEUE] Saved task_id={task.id} to extraction_process_id={process_id}")
        
#         return True
    
#     except Exception as e:
#         print(f"[UTILS QUEUE ERROR] Failed to queue for extraction_process_id={process_id}, document {doc_id}: {e}")
#         with transaction.atomic():
#             extraction_process.refresh_from_db()
#             extraction_process.processing_status = 'failed'
#             extraction_process.processing_error = str(e)
#             extraction_process.save(update_fields=['processing_status', 'processing_error'])
#             print(f"[UTILS QUEUE] Set status to 'failed' for extraction_process_id={process_id}, error={e}")
#         return False