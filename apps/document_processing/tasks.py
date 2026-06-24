# from celery import shared_task
# import logging
# import os
# import tempfile
# import io
# import threading
# import requests
# import re
# import json
# from datetime import datetime, timedelta
# from urllib.parse import urlparse
# from PIL import Image, ImageEnhance, ImageOps
# import fitz  # PyMuPDF
# from paddleocr import PaddleOCR
# from django.db import transaction
# from celery.exceptions import SoftTimeLimitExceeded
# from django.core.files.storage import default_storage
# from django.utils import timezone
# from apps.customer.models.customer_models import DocumentDataExtractionProcess
# from apps.document_processing.models.document_processing_models import DocumentFieldMasterModel, DocumentFieldValueModel
# from .ocr_backend import OCR_ENGINE
# from typing import List, Dict, Tuple
# from dataclasses import dataclass
# from groq import Groq
# import numpy as np
# import cv2
# os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'

# logger = logging.getLogger('celery_tasks')

# _ocr_engine = None
# _ocr_init_lock = threading.Lock()
# _ocr_ready = threading.Event()

# def get_ocr_engine():
#     logger.info("[OCR ENGINE] Retrieving OCR engine")
#     return OCR_ENGINE

# def preprocess_image(image):
#     logger.info("[PREPROCESS] Starting image preprocessing")
#     try:
#         if image.mode != 'RGB':
#             image = image.convert('RGB')
#             logger.info("[PREPROCESS] Converted image to RGB")
#         if image.height > image.width:
#             image = image.rotate(270, expand=True)
#             logger.info("[PREPROCESS] Rotated image 270 degrees for portrait orientation")
#         target_size = (1280, 1280)
#         image.thumbnail(target_size, Image.Resampling.LANCZOS)
#         logger.info(f"[PREPROCESS] Resized image to within {target_size}")
#         delta_w = target_size[0] - image.width
#         delta_h = target_size[1] - image.height
#         padding = (delta_w // 2, delta_h // 2, delta_w - (delta_w // 2), delta_h - (delta_h // 2))
#         image = ImageOps.expand(image, padding, fill='white')
#         logger.info("[PREPROCESS] Added white padding for square frame")
#         gray = ImageOps.grayscale(image)
#         img_cv = np.array(gray)
#         logger.info("[PREPROCESS] Converted image to grayscale")
#         img_cv = cv2.adaptiveThreshold(
#             img_cv, 255,
#             cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
#             cv2.THRESH_BINARY,
#             31, 2
#         )
#         logger.info("[PREPROCESS] Applied adaptive thresholding")
#         img_cv = cv2.fastNlMeansDenoising(img_cv, h=10)
#         logger.info("[PREPROCESS] Applied denoising")
#         processed_image = Image.fromarray(img_cv)
#         logger.info("[PREPROCESS] Converted back to PIL image")
#         processed_image = ImageEnhance.Contrast(processed_image).enhance(1.4)
#         processed_image = ImageEnhance.Sharpness(processed_image).enhance(1.2)
#         logger.info("[PREPROCESS] Enhanced contrast and sharpness")
#         return processed_image
#     except Exception as e:
#         logger.error(f"[PREPROCESS ERROR] Image preprocessing failed: {e}")
#         return image

# @shared_task(
#     bind=True,
#     name='apps.document_processing.tasks.extract_customer_document_data',
#     max_retries=3,
#     default_retry_delay=300,
#     autoretry_for=(Exception,),
#     retry_backoff=True,
#     retry_backoff_max=600,
#     retry_jitter=True,
#     acks_late=True,
#     reject_on_worker_lost=True,
#     soft_time_limit=3000,
#     time_limit=3600,
# )
# def extract_customer_document_data(self, extraction_process_id):
#     task_id = self.request.id
#     worker_pid = os.getpid()
#     logger.info(f"[OCR TASK START] Task {task_id} started for extraction_process_id={extraction_process_id} in worker {worker_pid}")
    
#     try:
#         with transaction.atomic():
#             logger.info(f"[OCR TASK] Attempting to retrieve extraction_process_id={extraction_process_id}")
#             try:
#                 extraction_process = DocumentDataExtractionProcess.objects.select_for_update().get(
#                     extracted_data_id=extraction_process_id
#                 )
#             except DocumentDataExtractionProcess.DoesNotExist:
#                 logger.error(f"[OCR TASK ERROR] No DocumentDataExtractionProcess found for extraction_process_id={extraction_process_id}")
#                 raise DocumentDataExtractionProcess.DoesNotExist(f"No DocumentDataExtractionProcess for {extraction_process_id}")
            
#             doc_id = str(extraction_process.application_document.document.customer_document_id)
#             logger.info(f"[OCR TASK] Retrieved extraction_process_id={extraction_process_id}, customer_document_id={doc_id}, status={extraction_process.processing_status}")
            
#             if extraction_process.processing_status in [
#                 DocumentDataExtractionProcess.ProcessingStatusChoices.OCR_COMPLETED,
#                 DocumentDataExtractionProcess.ProcessingStatusChoices.AI_PROCESSING,
#                 DocumentDataExtractionProcess.ProcessingStatusChoices.COMPLETED
#             ]:
#                 logger.info(f"[OCR TASK] Skipping – process {extraction_process_id} already at {extraction_process.processing_status} for document {doc_id}")
#                 return {
#                     'status': 'skipped',
#                     'message': f'OCR extraction already at {extraction_process.processing_status}',
#                     'extraction_process_id': extraction_process_id,
#                     'customer_document_id': doc_id,
#                     'task_id': task_id
#                 }
            
#             app_doc = extraction_process.application_document
#             document = app_doc.document
#             logger.info(f"[OCR TASK] Processing document customer_document_id={doc_id}, doc_type={document.customer_document_type}")
            
#             if document.customer_document_url:
#                 try:
#                     if hasattr(document.customer_document_url, 'name'):
#                         file_path = document.customer_document_url.name
#                     else:
#                         parsed_url = urlparse(str(document.customer_document_url))
#                         file_path = parsed_url.path.lstrip('/')
#                     logger.info(f"[OCR TASK BLOB CHECK] Checking existence of file_path={file_path} for document {doc_id}")
#                     if not default_storage.exists(file_path):
#                         logger.error(f"[OCR TASK BLOB CHECK] Blob not found: {file_path} for document {doc_id}")
#                         extraction_process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.FAILED
#                         extraction_process.processing_error = f'Blob not found in storage: {file_path}'
#                         extraction_process.processing_task_id = task_id
#                         extraction_process.save(update_fields=[
#                             'processing_status',
#                             'processing_error',
#                             'processing_task_id'
#                         ])
#                         logger.info(f"[OCR TASK] Updated status to 'failed' for extraction_process_id={extraction_process_id}, error=Blob not found")
#                         return {
#                             'status': 'failed',
#                             'error': 'Blob not found in storage',
#                             'extraction_process_id': extraction_process_id,
#                             'customer_document_id': doc_id,
#                             'task_id': task_id
#                         }
#                     logger.info(f"[OCR TASK BLOB CHECK] Blob exists: {file_path} for document {doc_id}")
#                 except Exception as blob_check_error:
#                     logger.error(f"[OCR TASK BLOB CHECK] Blob verification failed for document {doc_id}: {blob_check_error}")
            
#             extraction_process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.OCR_PROCESSING
#             extraction_process.processing_task_id = task_id
#             extraction_process.processing_started_at = timezone.now()
#             extraction_process.save(update_fields=[
#                 'processing_status',
#                 'processing_task_id',
#                 'processing_started_at'
#             ])
#             logger.info(f"[OCR TASK] Updated DB status to 'ocr_processing' for extraction_process_id={extraction_process_id}, task_id={task_id}")
        
#         if not document.customer_document_url:
#             logger.error(f"[OCR TASK] No document URL for customer_document_id={doc_id}")
#             raise ValueError(f"No document URL for customer_document_id={doc_id}")
        
#         document_url = None
#         try:
#             if hasattr(document.customer_document_url, 'url'):
#                 document_url = document.customer_document_url.url
#             else:
#                 document_url = str(document.customer_document_url)
#             logger.info(f"[OCR TASK] Document URL: {document_url} for customer_document_id={doc_id}")
#         except Exception as url_error:
#             logger.error(f"[OCR TASK] Error getting document URL for {doc_id}: {url_error}")
#             raise ValueError(f"Error getting document URL for {doc_id}: {url_error}")
        
#         result = process_customer_document(
#             document,
#             document_url,
#             extraction_process,
#             task_id
#         )
        
#         with transaction.atomic():
#             extraction_process.refresh_from_db()
#             if result.get('status') == 'success':
#                 extraction_process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.OCR_COMPLETED
#                 extraction_process.processing_completed_at = timezone.now()
#                 extraction_process.save(update_fields=[
#                     'processing_status',
#                     'processing_completed_at'
#                 ])
#                 logger.info(f"[OCR TASK] Marked extraction_process_id={extraction_process_id} as 'ocr_completed' for document {doc_id}")
                
#                 if result.get('markdown_text'):
#                     logger.info(f"[OCR TASK] Queuing AI extraction task for extraction_process_id={extraction_process_id}, document {doc_id}")
#                     ai_task = extract_fields_with_ai_task.delay(str(extraction_process.extracted_data_id))
#                     logger.info(f"[OCR TASK] Queued AI extraction task task_id={ai_task.id} for extraction_process_id={extraction_process_id}")
#             else:
#                 extraction_process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.FAILED
#                 extraction_process.processing_error = result.get('error', 'Unknown error')
#                 extraction_process.save(update_fields=[
#                     'processing_status',
#                     'processing_error'
#                 ])
#                 logger.info(f"[OCR TASK] Marked extraction_process_id={extraction_process_id} as 'failed' for document {doc_id}, error={result.get('error')}")
        
#         return {
#             **result,
#             'ai_task_id': ai_task.id if result.get('status') == 'success' and result.get('markdown_text') else None
#         }
    
#     except DocumentDataExtractionProcess.DoesNotExist:
#         logger.error(f"[OCR TASK ERROR] No DocumentDataExtractionProcess for extraction_process_id={extraction_process_id}")
#         return {
#             'status': 'failed',
#             'error': f'No DocumentDataExtractionProcess for {extraction_process_id}',
#             'extraction_process_id': extraction_process_id,
#             'task_id': task_id
#         }
    
#     except SoftTimeLimitExceeded:
#         logger.error(f"[OCR TASK TIMEOUT] Task {task_id} exceeded time limit for extraction_process_id={extraction_process_id}")
#         if extraction_process:
#             with transaction.atomic():
#                 extraction_process.refresh_from_db()
#                 extraction_process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.FAILED
#                 extraction_process.processing_error = 'Task exceeded time limit'
#                 extraction_process.save(update_fields=['processing_status', 'processing_error'])
#                 logger.info(f"[OCR TASK] Updated status to 'failed' for extraction_process_id={extraction_process_id}, error=Task timeout")
#         return {
#             'status': 'failed',
#             'error': 'Task exceeded time limit',
#             'extraction_process_id': extraction_process_id,
#             'task_id': task_id
#         }
    
#     except Exception as exc:
#         logger.error(f"[OCR TASK ERROR] Error processing extraction_process_id={extraction_process_id}: {exc}")
#         if extraction_process:
#             doc_id = str(extraction_process.application_document.document.customer_document_id)
#             with transaction.atomic():
#                 try:
#                     extraction_process.refresh_from_db()
#                     extraction_process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.FAILED
#                     extraction_process.processing_error = str(exc)
#                     extraction_process.retry_count = (extraction_process.retry_count or 0) + 1
#                     extraction_process.save(update_fields=[
#                         'processing_status',
#                         'processing_error',
#                         'retry_count'
#                     ])
#                     logger.info(f"[OCR TASK] Updated status to 'failed' for extraction_process_id={extraction_process_id}, document {doc_id}, retry_count={extraction_process.retry_count}")
#                 except Exception as save_error:
#                     logger.error(f"[OCR TASK] Failed to update DB for extraction_process_id={extraction_process_id}: {save_error}")
        
#         if self.request.retries < self.max_retries:
#             logger.info(f"[OCR TASK RETRY] Retrying task {task_id} for extraction_process_id={extraction_process_id} (attempt {self.request.retries + 1})")
#             raise self.retry(exc=exc, countdown=300 * (2 ** self.request.retries))
        
#         return {
#             'status': 'failed',
#             'error': str(exc),
#             'extraction_process_id': extraction_process_id,
#             'task_id': task_id
#         }

# def download_file(url, max_size=20_971_520):
#     logger.info(f"[DOWNLOAD] Starting download: {url}")
#     try:
#         if url.startswith('/') or url.startswith('file://'):
#             local_path = url.replace('file://', '')
#             with open(local_path, 'rb') as f:
#                 content = f.read()
#             logger.info(f"[DOWNLOAD] Read local file: {len(content)} bytes")
#             return content
        
#         response = requests.get(
#             url,
#             stream=True,
#             timeout=60,
#             headers={'User-Agent': 'Mozilla/5.0'}
#         )
#         response.raise_for_status()
        
#         content_length = response.headers.get('content-length')
#         if content_length and int(content_length) > max_size:
#             raise ValueError(f"File too large: {content_length} bytes")
        
#         content = b""
#         for chunk in response.iter_content(chunk_size=8192):
#             if chunk:
#                 content += chunk
#                 if len(content) > max_size:
#                     raise ValueError(f"File too large during download")
        
#         logger.info(f"[DOWNLOAD] Downloaded {len(content)} bytes")
#         return content
#     except Exception as e:
#         logger.error(f"[DOWNLOAD ERROR] Failed to download {url}: {e}")
#         raise

# def extract_text_from_image(image_data):
#     tmp_file = None
#     try:
#         ocr = get_ocr_engine()
#         if isinstance(image_data, bytes):
#             tmp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
#             tmp_file.write(image_data)
#             tmp_file.close()
#             path = tmp_file.name
#             logger.info(f"[OCR IMAGE] Using temporary file: {path}")
#         elif isinstance(image_data, Image.Image):
#             tmp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
#             image_data.save(tmp_file.name)
#             tmp_file.close()
#             path = tmp_file.name
#             logger.info(f"[OCR IMAGE] Saved PIL image to temporary file: {path}")
#         elif isinstance(image_data, str):
#             path = image_data
#             logger.info(f"[OCR IMAGE] Using direct file path: {path}")
#         else:
#             logger.error("[OCR IMAGE] Unsupported image type")
#             return ""

#         results = ocr.predict(path)
#         logger.info(f"[OCR IMAGE] OCR predict returned {len(results)} page(s)")
#         texts = []
#         for page in results:
#             for txt, score in zip(page['rec_texts'], page['rec_scores']):
#                 if score > 0.5:
#                     texts.append(txt)
#         final_text = "\n".join(texts)
#         logger.info(f"[OCR IMAGE] Extracted {len(final_text)} characters")
#         return final_text
#     except Exception as e:
#         logger.error(f"[OCR IMAGE ERROR] Failed to process image: {e}")
#         return ""
#     finally:
#         if tmp_file:
#             try:
#                 os.unlink(tmp_file.name)
#                 logger.info(f"[OCR IMAGE] Cleaned up temporary file: {tmp_file.name}")
#             except:
#                 pass

# def extract_text_from_pdf(pdf_content):
#     pdf_document = None
#     try:
#         logger.info("[OCR PDF] Starting PDF text extraction")
#         pdf_document = fitz.open(stream=pdf_content, filetype="pdf")
#         logger.info(f"[OCR PDF] Processing {pdf_document.page_count} page(s)")
#         all_text = []
        
#         for page_num in range(pdf_document.page_count):
#             logger.info(f"[OCR PDF] Processing page {page_num + 1}")
#             page = pdf_document[page_num]
#             text = page.get_text()
            
#             if text.strip():
#                 all_text.append(f"=== Page {page_num + 1} ===")
#                 all_text.append(text.strip())
#                 logger.info(f"[OCR PDF] Page {page_num + 1}: Extracted {len(text)} characters")
#             else:
#                 logger.info(f"[OCR PDF] Page {page_num + 1}: No text, falling back to OCR")
#                 try:
#                     mat = fitz.Matrix(2.5, 2.5)
#                     pix = page.get_pixmap(matrix=mat)
#                     img_data = pix.tobytes("png")
#                     image = Image.open(io.BytesIO(img_data))
#                     image = preprocess_image(image)
#                     ocr_text = extract_text_from_image(image)
#                     if ocr_text.strip():
#                         all_text.append(f"=== Page {page_num + 1} (OCR) ===")
#                         all_text.append(ocr_text.strip())
#                         logger.info(f"[OCR PDF] Page {page_num + 1}: OCR extracted {len(ocr_text)} characters")
#                 except Exception as ocr_error:
#                     logger.error(f"[OCR PDF ERROR] OCR error on page {page_num + 1}: {ocr_error}")
        
#         final_text = "\n\n".join(all_text)
#         logger.info(f"[OCR PDF] Total extracted: {len(final_text)} characters")
#         return final_text
#     except Exception as e:
#         logger.error(f"[OCR PDF ERROR] Failed to process PDF: {e}")
#         return ""
#     finally:
#         if pdf_document:
#             pdf_document.close()
#             logger.info("[OCR PDF] Closed PDF document")

# def convert_to_markdown(text):
#     if not text.strip():
#         logger.info("[MARKDOWN] No text to convert, returning error message")
#         return "*No text could be extracted*"
    
#     lines = text.split('\n')
#     markdown_lines = []
    
#     for line in lines:
#         line = line.strip()
#         if not line:
#             markdown_lines.append("")
#             continue
#         if line.startswith("=== Page") and line.endswith("==="):
#             markdown_lines.append(f"## {line}")
#         elif line.startswith("=== Page") and "(OCR)" in line:
#             markdown_lines.append(f"## {line}")
#         elif len(line) < 50 and line.isupper() and len(line.split()) <= 5:
#             markdown_lines.append(f"### {line}")
#         elif line.endswith(':') and len(line) < 100:
#             markdown_lines.append(f"**{line}**")
#         else:
#             markdown_lines.append(line)
    
#     markdown_text = '\n'.join(markdown_lines)
#     logger.info(f"[MARKDOWN] Converted to markdown, length={len(markdown_text)} characters")
#     return markdown_text

# def process_customer_document(document, document_url, extraction_process, task_id):
#     doc_id = str(document.customer_document_id)
#     process_id = str(extraction_process.extracted_data_id)
#     logger.info(f"[OCR PROCESS] Starting OCR for customer_document_id={doc_id}, extraction_process_id={process_id}, task_id={task_id}")
    
#     try:
#         file_content = download_file(document_url)
#         logger.info(f"[OCR PROCESS] Downloaded {len(file_content)} bytes for document {doc_id}")
        
#         file_extension = None
#         try:
#             parsed_url = urlparse(document_url)
#             file_extension = os.path.splitext(parsed_url.path)[1].lower()
#             logger.info(f"[OCR PROCESS] Detected file extension: {file_extension} for document {doc_id}")
#         except:
#             logger.info(f"[OCR PROCESS] Could not determine extension for document {doc_id}")
        
#         if not file_extension:
#             if file_content.startswith(b'%PDF'):
#                 file_extension = '.pdf'
#             elif file_content.startswith(b'\xff\xd8\xff'):
#                 file_extension = '.jpg'
#             elif file_content.startswith(b'\x89PNG'):
#                 file_extension = '.png'
#             logger.info(f"[OCR PROCESS] Determined file type by content: {file_extension} for document {doc_id}")
        
#         extracted_text = ""
#         if file_extension == '.pdf':
#             logger.info(f"[OCR PROCESS] Processing as PDF for document {doc_id}")
#             extracted_text = extract_text_from_pdf(file_content)
#         elif file_extension in ['.jpg', '.jpeg', '.png']:
#             logger.info(f"[OCR PROCESS] Processing as image ({file_extension}) for document {doc_id}")
#             try:
#                 image = Image.open(io.BytesIO(file_content))
#                 logger.info(f"[OCR PROCESS] Loaded image: size={image.size} for document {doc_id}")
#                 image = preprocess_image(image)
#                 extracted_text = extract_text_from_image(image)
#                 logger.info(f"[OCR PROCESS] Extracted {len(extracted_text)} characters from image for document {doc_id}")
#             except Exception as img_error:
#                 logger.error(f"[OCR PROCESS] Image processing error for document {doc_id}: {img_error}")
#                 extracted_text = ""
#         else:
#             logger.error(f"[OCR PROCESS] Unsupported file type: {file_extension} for document {doc_id}")
#             extracted_text = "*Unsupported file format*"
        
#         markdown_text = convert_to_markdown(extracted_text)
#         if not extracted_text.strip():
#             markdown_text = (
#                 f"*No text could be extracted from {file_extension} file. "
#                 f"Possible reasons: image quality, no readable text, or file corruption*"
#             )
#             logger.info(f"[OCR PROCESS] No text extracted for document {doc_id} – using error message")
        
#         with transaction.atomic():
#             extraction_process.refresh_from_db()
#             extraction_process.raw_extracted_data = {
#                 "extraction_method": "paddleocr",
#                 "content": markdown_text,
#                 "processed_at": timezone.now().isoformat(),
#                 "task_id": task_id,
#                 "file_type": file_extension,
#                 "document_type": document.customer_document_type,
#                 "original_text_length": len(extracted_text),
#                 "file_size_bytes": len(file_content),
#                 "markdown_length": len(markdown_text),
#                 "success": len(extracted_text) > 0,
#                 "worker_pid": os.getpid(),
#             }
#             extraction_process.processed = True
#             extraction_process.save(update_fields=['raw_extracted_data', 'processed'])
#             logger.info(f"[OCR PROCESS] Saved raw_extracted_data for extraction_process_id={process_id}, document {doc_id}")
        
#         return {
#             'status': 'success',
#             'extraction_process_id': process_id,
#             'customer_document_id': doc_id,
#             'task_id': task_id,
#             'text_length': len(extracted_text),
#             'file_type': file_extension,
#             'document_type': document.customer_document_type,
#             'markdown_text': markdown_text
#         }
    
#     except Exception as e:
#         logger.error(f"[OCR PROCESS ERROR] Failed for extraction_process_id={process_id}, document {doc_id}: {e}")
#         return {
#             'status': 'failed',
#             'error': str(e),
#             'extraction_process_id': process_id,
#             'customer_document_id': doc_id,
#             'task_id': task_id
#         }

# @shared_task(name='apps.document_processing.tasks.cleanup_stuck_processing')
# def cleanup_stuck_processing():
#     try:
#         threshold = timezone.now() - timedelta(hours=2)
#         logger.info(f"[CLEANUP] Checking for stuck processes older than {threshold}")
#         stuck_processes = DocumentDataExtractionProcess.objects.filter(
#             processing_status__in=[
#                 DocumentDataExtractionProcess.ProcessingStatusChoices.OCR_PROCESSING,
#                 DocumentDataExtractionProcess.ProcessingStatusChoices.AI_PROCESSING
#             ],
#             processing_started_at__lt=threshold
#         )
#         count = stuck_processes.count()
#         logger.info(f"[CLEANUP] Found {count} stuck extraction processes")
        
#         for process in stuck_processes:
#             process_id = str(process.extracted_data_id)
#             doc_id = str(process.application_document.document.customer_document_id)
#             logger.info(f"[CLEANUP] Processing stuck extraction_process_id={process_id}, customer_document_id={doc_id}")
        
#         if count > 0:
#             stuck_processes.update(
#                 processing_status=DocumentDataExtractionProcess.ProcessingStatusChoices.FAILED,
#                 processing_error='Task timeout - stuck in processing'
#             )
#             logger.info(f"[CLEANUP] Cleaned up {count} stuck processes")
        
#         return {'cleaned': count}
#     except Exception as e:
#         logger.error(f"[CLEANUP ERROR] Failed to clean up stuck processes: {e}")
#         return {'error': str(e)}

# @shared_task(name='apps.document_processing.tasks.retry_failed_documents')
# def retry_failed_documents():
#     try:
#         failed_processes = DocumentDataExtractionProcess.objects.filter(
#             processing_status=DocumentDataExtractionProcess.ProcessingStatusChoices.FAILED,
#             retry_count__lt=3
#         )
#         count = 0
#         for process in failed_processes:
#             process_id = str(process.extracted_data_id)
#             doc_id = str(process.application_document.document.customer_document_id)
#             logger.info(f"[RETRY] Attempting to retry extraction_process_id={process_id}, customer_document_id={doc_id}")
#             task = extract_customer_document_data.delay(str(process_id))
#             process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.PENDING
#             process.processing_task_id = task.id
#             process.save(update_fields=['processing_status', 'processing_task_id'])
#             logger.info(f"[RETRY] Queued task {task.id} for extraction_process_id={process_id}, document {doc_id}")
#             count += 1
#         logger.info(f"[RETRY] Queued {count} extraction processes for retry")
#         return {'retried': count}
#     except Exception as e:
#         logger.error(f"[RETRY ERROR] General retry failure: {e}")
#         return {'error': str(e)}

# def extract_aadhar_card(content: str, master_fields: list, extraction_process_id: str) -> list:
#     logger.info(f"[AADHAR EXTRACT] Placeholder called for extraction_process_id={extraction_process_id}")
#     return []

# def extract_pan_card(content: str, master_fields: list, extraction_process_id: str) -> list:
#     logger.info(f"[PAN EXTRACT] Placeholder called for extraction_process_id={extraction_process_id}")
#     return []

# def extract_company_id(content: str, master_fields: list, extraction_process_id: str) -> list:
#     logger.info(f"[COMPANY ID EXTRACT] Placeholder called for extraction_process_id={extraction_process_id}")
#     return []

# @dataclass
# class MasterField:
#     document_field_master_id: str
#     name: str
#     data_type: str
#     is_mandatory: bool
#     validation_schema: Dict

# def clean_markdown(content: str) -> str:
#     logger.info(f"[CLEAN MARKDOWN] Cleaning markdown, input length={len(content)}")
#     content = re.sub(r'^#+\s*', '', content, flags=re.MULTILINE)
#     content = re.sub(r'[*_]', '', content)
#     content = re.sub(r' [ ]+', ' ', content)
#     content = re.sub(r'\n+', '\n', content)
#     cleaned = content.strip()
#     logger.info(f"[CLEAN MARKDOWN] Cleaned content length={len(cleaned)}")
#     return cleaned


# class AIExtractionService:
#     def __init__(self):
#         """
#         Initialize the AI Extraction Service using Groq.
#         """
#         logger.info("[AI SERVICE] Initializing AIExtractionService using provider=groq")
#         # GROQ setup
#         self.api_key = os.getenv("GROQ_API_KEY")
#         if not self.api_key:
#             raise ValueError("GROQ_API_KEY not configured")
#         self.client = Groq(api_key=self.api_key)
#         self.model = "llama-3.3-70b-versatile"

#         # Common mappings
#         self.field_name_mappings = {
#             'salary_credit_month_1': ['salary_credit_1', 'salary_month_1', 'latest_salary', 'salary_1', 'month_1_salary'],
#             'salary_credit_month_2': ['salary_credit_2', 'salary_month_2', 'salary_2', 'month_2_salary'],
#             'salary_credit_month_3': ['salary_credit_3', 'salary_month_3', 'salary_3', 'month_3_salary'],
#             'salary_company_month_1': ['salary_from_1', 'salary_company_1', 'employer_1', 'company_1'],
#             'salary_company_month_2': ['salary_from_2', 'salary_company_2', 'employer_2', 'company_2'],
#             'salary_company_month_3': ['salary_from_3', 'salary_company_3', 'employer_3', 'company_3'],
#             'total_emi_debits': ['total_emi', 'emi_debits', 'emi_total', 'total_loan_debits'],
#             'average_monthly_balance': ['amb', 'average_balance', 'avg_balance', 'avg_monthly_balance'],
#             'account_number': ['acc_number', 'account_no', 'ac_no', 'savings_account'],
#             'ifsc_code': ['ifsc', 'bank_code', 'branch_code'],
#             'account_holder_name': ['acc_holder_name', 'account_holder', 'holder_name'],
#             'employee_name': ['employee_name', 'emp_name', 'name', 'staff_name', 'full_name'],
#             'first_name': ['first_name', 'fname', 'given_name'],
#             'last_name': ['last_name', 'lname', 'surname', 'family_name'],
#             'employee_code': ['emp_code', 'employee_id', 'emp_id', 'staff_id', 'employee_number'],
#             'company_name': ['company_name', 'employer_name', 'organization', 'employer', 'company'],
#             'salary_month': ['month', 'pay_month', 'period', 'salary_period', 'payslip_month', 'month_year'],
#             'basic_salary': ['basic', 'basic_pay', 'base_salary', 'basic_amount'],
#             'house_rent_allowance': ['hra', 'house_rent', 'rent_allowance', 'house_allowance'],
#             'conveyance_allowance': ['conveyance', 'conv_allowance', 'transport_allowance'],
#             'medical_allowance': ['medical', 'med_allowance', 'medical_expense'],
#             'special_allowance': ['special', 'spl_allowance', 'special_pay'],
#             'other_allowance': ['other_allowances', 'additional_allowance', 'misc_allowance'],
#             'total_allowances': ['total_allowance', 'allowances_total', 'gross_allowances'],
#             'pf_deduction': ['pf', 'epf', 'provident_fund', 'pf_amount', 'epf_deduction'],
#             'professional_tax': ['prof_tax', 'pt', 'p_tax', 'professional_tax_deduction'],
#             'income_tax_deduction': ['tds', 'tax_deduction', 'income_tax', 'tax_deducted'],
#             'total_deductions': ['total_deduct', 'deductions_total', 'net_deductions'],
#             'net_salary': ['net_pay', 'take_home', 'net_amount', 'take_home_salary'],
#             'gross_salary': ['gross_pay', 'gross_amount', 'total_earnings'],
#             'salary_deposit_date': ['deposit_date', 'payment_date', 'credit_date', 'salary_date'],
#             'check_bounces': ['cheque_bounce', 'check_bounce', 'returned_cheque', 'bounced_check']
#         }

#     def extract_all_fields(self, content: str, doc_type: str, master_fields: List, extraction_process_id: str) -> List[Dict]:
#         try:
#             logger.info(f"[AI EXTRACT] Starting extraction for extraction_process_id={extraction_process_id}, doc_type={doc_type}")
#             mandatory_fields = [f.name for f in master_fields if getattr(f, "is_mandatory", False)]
#             print('started prompt building method execution')
#             system_prompt, user_prompt = self._build_extraction_prompts(content, doc_type, master_fields, mandatory_fields, extraction_process_id)
#             logger.info(f"[AI EXTRACT] Built prompts, system_length={len(system_prompt)}, user_length={len(user_prompt)} for {extraction_process_id}")

#             # =============== AI Request using Groq ===============
#             response = self.client.chat.completions.create(
#                 model=self.model,
#                 messages=[
#                     {"role": "system", "content": system_prompt},
#                     {"role": "user", "content": user_prompt}
#                 ],
#                 temperature=0.05,
#                 max_tokens=4096,
#                 top_p=0.8
#             )
#             ai_text = response.choices[0].message.content
#             # ============================================================

#             logger.info(f"[AI EXTRACT] Received AI response, length={len(ai_text)} characters for {extraction_process_id}")
#             extracted_data = self._parse_ai_response(ai_text)
#             logger.info(f"[AI EXTRACT] Parsed {len(extracted_data)} items from AI response for {extraction_process_id}")
#             db_payload = self._prepare_db_payload(extracted_data, master_fields, extraction_process_id)
#             logger.info(f"[AI EXTRACT] Prepared {len(db_payload)} DB payload items for {extraction_process_id}")

#             self._log_extraction_summary(db_payload, master_fields, mandatory_fields, doc_type, extraction_process_id)

#             if hasattr(response, "usage") and getattr(response, "usage", None):
#                 logger.info(f"[AI EXTRACT] Tokens used: {response.usage.total_tokens} for {extraction_process_id}")

#             return db_payload

#         except Exception as e:
#             logger.error(f"[AI EXTRACT ERROR] Failed for extraction_process_id={extraction_process_id}: {e}")
#             return self._fallback_extraction(content, master_fields, doc_type, extraction_process_id)



    # def _build_extraction_prompts(self, content: str, doc_type: str, master_fields: List[MasterField], mandatory_fields: List[str], extraction_process_id: str) -> Tuple[str, str]:
    #     """
    #     Build system and user prompts instructing AI to extract, validate, normalize, and prepare DB payload.
    #     """
    #     if not extraction_process_id or not isinstance(extraction_process_id, str):
    #         logger.error(f"[BUILD PROMPT ERROR] Invalid extraction_process_id: {extraction_process_id}")
    #         raise ValueError("Invalid extraction_process_id")

    #     field_descriptions = {}
    #     for f in master_fields:
    #         alternates = self.field_name_mappings.get(f.name, [])
    #         validation = f.validation_schema or {}
    #         desc = {
    #             "master_field_id": f.document_field_master_id,
    #             "name": f.name,
    #             "data_type": f.data_type,
    #             "is_mandatory": f.is_mandatory,
    #             "alternates": alternates,
    #             "validation": validation
    #         }
    #         field_descriptions[f.name] = desc

    #     mandatory_text = f"CRITICAL MANDATORY FIELDS (must extract and validate these): {', '.join(mandatory_fields)}\n\n"

    #     # --- UPDATED payslip guide ---
    #     payslip_guide = """
    #     PAYSLIP EXTRACTION GUIDELINES:
    #     - Extract 'salary month' from phrases like 'PAYSLIP FOR THE MONTH OF NOVEMBER 2024'.
    #     - Extract each earning component separately: BASIC, HRA, MEDICAL ALLOWANCE, CONVEYANCE ALLOWANCE, EDUCATION ALLOWANCE, OTHER ALLOWANCE, etc.
    #     - Compute 'total allowances' as the SUM of all individual allowance components (HRA + MEDICAL ALLOWANCE + CONVEYANCE ALLOWANCE + EDUCATION ALLOWANCE + OTHER ALLOWANCE + any other allowance-type fields).
    #     - DO NOT use 'TOTAL EARNINGS' or 'GROSS SALARY' as 'total allowances'.
    #     - Compute 'gross salary' using total earnings (sum of base salary + all allowances).
    #     - Compute 'net pay' as 'gross salary - total deductions'.
    #     - Map alternates using field_descriptions (e.g., 'HRA' → 'House Rent Allowance').
    #     - If a field is not found, set extracted_value to '' (text) or '0' (number) with confidence 0.0.
    #     """

    #     bank_guide = """
    #     BANK STATEMENT EXTRACTION GUIDELINES:
    #     - Identify salary credits and EMIs from transaction descriptions (e.g., 'SALARY CREDIT').
    #     - Extract totals like 'average_monthly_balance' if explicitly labeled.
    #     - Use validation schemas to check values.
    #     """

    #     # --- JSON TEMPLATE (same as before) ---
    #     json_template = json.dumps([
    #         {
    #             "extraction_process_id": extraction_process_id,
    #             "master_field_id": "f9e2b7a1-4d3c-4e9a-8f5b-2c1d6e8f9a0b",  # base_salary
    #             "name": "base_salary",
    #             "extracted_value": "raw_extracted",
    #             "final_value": "validated_value_or_null",
    #             "confidence": 0.95,
    #             "validator_score": 0,
    #             "is_override": False,
    #             "override_by_id": None,
    #             "override_comment": None
    #         },
    #         {
    #             "extraction_process_id": extraction_process_id,
    #             "master_field_id": "1029d941-9631-447e-8d6d-f13f755bd5e3",  # total allowances
    #             "name": "total allowances",
    #             "extracted_value": "sum(all individual allowances like HRA, medical allowance, conveyance allowance, etc.)",
    #             "final_value": "validated_value_or_null",
    #             "confidence": 0.95,
    #             "validator_score": 0,
    #             "is_override": False,
    #             "override_by_id": None,
    #             "override_comment": None
    #         },
    #         {
    #             "extraction_process_id": extraction_process_id,
    #             "master_field_id": "6b6fb8ad-543e-4a70-bf1f-3dac28428230",  # gross salary
    #             "name": "gross salary",
    #             "extracted_value": "base_salary + total_allowances",
    #             "final_value": "validated_value_or_null",
    #             "confidence": 0.95,
    #             "validator_score": 0,
    #             "is_override": False,
    #             "override_by_id": None,
    #             "override_comment": None
    #         },
    #         {
    #             "extraction_process_id": extraction_process_id,
    #             "master_field_id": "616c7ce3-c716-4e2f-b557-072c5e6f0daf",  # net pay
    #             "name": "net pay",
    #             "extracted_value": "gross_salary - total_deduction",
    #             "final_value": "validated_value_or_null",
    #             "confidence": 0.95,
    #             "validator_score": 0,
    #             "is_override": False,
    #             "override_by_id": None,
    #             "override_comment": None
    #         }
    #     ], indent=2)

    #     # --- UPDATED CALCULATION RULES ---
    #     calculation_rules = """
    #     CALCULATION RULES:
    #     - Identify all allowance-related fields (e.g., HRA, Medical Allowance, Conveyance Allowance, Education Allowance, Other Allowance).
    #     - total_allowances = sum of all these allowance components.
    #     - gross_salary = base_salary + total_allowances.
    #     - net_pay = gross_salary - total_deductions.
    #     - Do NOT treat 'Total Earnings' or 'Gross Salary' as 'Total Allowances'.
    #     - If any allowance field is missing, assume value = 0.
    #     - Use extracted numeric values directly for summation.
    #     """

    #     system_prompt = f"""
    #     You are a precise document extraction expert for Indian financial documents (payslips and bank statements).
    #     Extract fields using canonical names from field_descriptions. Recognize alternate names and map to canonical.
    #     Validate each extracted_value using the validation schema provided. Assign confidence:
    #     - If value matches all validation rules and label is clear, use >= confidence_threshold (default 0.85).
    #     - If partial match or uncertain, confidence = 0.5.
    #     - If not found or invalid, set extracted_value to '' (text) or '0' (number), confidence 0.0.
    #     Set final_value to extracted_value if valid, else '' or '0'. Use defaults: validator_score=0, is_override=false, override_by_id=null, override_comment=null.
    #     Do NOT hallucinate. Extract only from content.

    #     DOCUMENT-SPECIFIC RULES:
    #     {payslip_guide if 'payslip' in doc_type.lower() else ''}
    #     {bank_guide if 'bank' in doc_type.lower() or 'statement' in doc_type.lower() else ''}

    #     FIELD DESCRIPTIONS (with master_id, alternates, validation):
    #     {json.dumps(field_descriptions, indent=2)}

    #     {calculation_rules}

    #     RETURN ONLY VALID JSON ARRAY of objects for DB insertion into document_field_value:
    #     {json_template}
    #     Include one object per master_field, even if not extracted (use defaults).
    #     IMPORTANT: Return ONLY the JSON array. No explanations, no extra text, no markdown fences (```json).
    #     """

    #     user_prompt = f"""
    #     CURRENT DATE: {datetime.utcnow().strftime('%Y-%m-%d')}
    #     DOCUMENT TYPE: {doc_type.upper()}
    #     EXTRACTION_PROCESS_ID: {extraction_process_id}

    #     {mandatory_text}
    #     DOCUMENT CONTENT:
    #     {content}
    #     """

    #     logger.info(f"[BUILD PROMPT] Generated prompts for extraction_process_id={extraction_process_id}, system_length={len(system_prompt)}, user_length={len(user_prompt)}")
    #     return system_prompt, user_prompt

    
#     def _parse_ai_response(self, response_text: str) -> List[Dict]:
#         try:
#             text = response_text.strip()
#             logger.info(f"[AI PARSE] Raw AI response (first 1000 chars): {text[:1000]}")
#             logger.info(f"[AI PARSE] Parsing AI response, length={len(text)} characters")

#             # Remove markdown code fences
#             if text.startswith("```json"):
#                 text = text[7:].rstrip("```").strip()
#                 logger.info("[AI PARSE] Stripped ```json markers")
#             elif text.startswith("```"):
#                 text = text[3:].rstrip("```").strip()
#                 logger.info("[AI PARSE] Stripped ``` markers")

#             # Extract JSON array using regex
#             json_match = re.search(r'\[\s*{[\s\S]*?}\s*\]', text)
#             if json_match:
#                 text = json_match.group(0)
#                 logger.info("[AI PARSE] Extracted JSON array using regex")
#             elif not text.startswith("["):
#                 logger.error("[AI PARSE ERROR] No valid JSON array found in response")
#                 raise ValueError("No valid JSON array found")

#             # Validate JSON before parsing
#             try:
#                 data = json.loads(text)
#             except json.JSONDecodeError as json_err:
#                 logger.error(f"[AI PARSE ERROR] Invalid JSON: {json_err}")
#                 raise

#             if not isinstance(data, list):
#                 logger.error("[AI PARSE ERROR] AI response is not a list")
#                 raise ValueError("AI response not a list")

#             validated_data = []
#             for item in data:
#                 if not isinstance(item, dict):
#                     logger.info(f"[AI PARSE] Skipped invalid item: {item}")
#                     continue
#                 required_keys = ['master_field_id', 'extracted_value', 'final_value', 'confidence']
#                 if all(key in item for key in required_keys):
#                     validated_data.append({
#                         'extraction_process_id': item.get('extraction_process_id', ''),
#                         'master_field_id': item['master_field_id'],
#                         'extracted_value': item['extracted_value'],
#                         'final_value': item['final_value'],
#                         'confidence': float(item['confidence']),
#                         'validator_score': item.get('validator_score', 0),
#                         'is_override': item.get('is_override', False),
#                         'override_by_id': item.get('override_by_id', None),
#                         'override_comment': item.get('override_comment', None)
#                     })
#                     logger.info(f"[AI PARSE] Validated item for field_id={item['master_field_id']}, extracted_value={item['extracted_value']}")
#                 else:
#                     logger.info(f"[AI PARSE] Skipped invalid item: {item}")

#             logger.info(f"[AI PARSE] Successfully parsed {len(validated_data)} items")
#             return validated_data
#         except Exception as e:
#             logger.error("[AI PARSE ERROR] JSON parse failed: %s", str(e))
#             return self._extract_fields_from_text(response_text)
    
#     def _extract_fields_from_text(self, text: str) -> List[Dict]:
#         logger.info("[AI FALLBACK PARSE] Starting fallback text parsing")
#         data = []
#         lines = text.split('\n')
#         extracted_data = {}
        
#         for line in lines:
#             line = line.strip()
#             if not line:
#                 continue
#             match = re.match(r'(\w+)\s*:\s*(.+)', line)
#             if match:
#                 field_name = match.group(1).lower()
#                 value = match.group(2).strip()
#                 extracted_data[field_name] = value
#                 logger.info(f"[AI FALLBACK PARSE] Extracted field: {field_name} = {value}")
#             elif line.startswith("{") and line.endswith("}"):
#                 try:
#                     item = json.loads(line)
#                     if 'master_field_id' in item and 'extracted_value' in item:
#                         data.append({
#                             'extraction_process_id': item.get('extraction_process_id', ''),
#                             'master_field_id': item.get('master_field_id', ''),
#                             'extracted_value': item.get('extracted_value', ''),
#                             'final_value': item.get('final_value', ''),
#                             'confidence': float(item.get('confidence', 0.0)),
#                             'validator_score': item.get('validator_score', 0),
#                             'is_override': item.get('is_override', False),
#                             'override_by_id': item.get('override_by_id', None),
#                             'override_comment': item.get('override_comment', None)
#                         })
#                         logger.info(f"[AI FALLBACK PARSE] Parsed JSON item: {item['master_field_id']}")
#                 except json.JSONDecodeError:
#                     logger.info("[AI FALLBACK PARSE] Failed to parse line as JSON")
        
#         logger.info(f"[AI FALLBACK PARSE] Extracted {len(data)} structured items")
#         if data:
#             return data
#         else:
#             logger.info("[AI FALLBACK PARSE] No structured data extracted")
#             return []

#     def _prepare_db_payload(self, extracted_data: List[Dict], master_fields: List[MasterField], extraction_process_id: str) -> List[Dict]:
#         field_map = {item['master_field_id']: item for item in extracted_data}
#         payload = []
#         for f in master_fields:
#             item = field_map.get(f.document_field_master_id, {})
#             extracted_value = item.get('extracted_value', '' if f.data_type == 'string' else '0')
#             final_value = item.get('final_value', extracted_value or None)
#             valid = True
#             if 'regex' in f.validation_schema and extracted_value:
#                 valid = bool(re.match(f.validation_schema['regex'], str(extracted_value)))
#             if not valid:
#                 extracted_value = '' if f.data_type == 'string' else '0'
#                 final_value = None
#             default_item = {
#                 "extraction_process_id": extraction_process_id,
#                 "master_field_id": f.document_field_master_id,
#                 "extracted_value": extracted_value,
#                 "final_value": final_value,
#                 "confidence": item.get('confidence', 0.9 if extracted_value and valid else 0.0),
#                 "validator_score": item.get('validator_score', 0),
#                 "is_override": item.get('is_override', False),
#                 "override_by_id": item.get('override_by_id', None),
#                 "override_comment": item.get('override_comment', None)
#             }
#             payload.append(default_item)
#             logger.info(f"[AI DB PAYLOAD] Prepared item for field {f.name}, master_field_id={f.document_field_master_id}, extracted_value={extracted_value}, confidence={default_item['confidence']}")
#         logger.info(f"[AI DB PAYLOAD] Total {len(payload)} items prepared for extraction_process_id={extraction_process_id}")
#         return payload

#     def _log_extraction_summary(self, db_payload: List[Dict], master_fields: List[MasterField], mandatory_fields: List[str], doc_type: str, extraction_process_id: str):
#         mandatory_missing = []
#         extracted_count = 0
#         for item in db_payload:
#             field_name = next((f.name for f in master_fields if f.document_field_master_id == item['master_field_id']), 'unknown')
#             if item['confidence'] > 0.0 and item['final_value'] is not None:
#                 extracted_count += 1
#             if field_name in mandatory_fields and (item['final_value'] is None or item['confidence'] == 0.0):
#                 mandatory_missing.append(field_name)
#         summary = (
#             f"[AI SUMMARY] Extraction for {extraction_process_id}, doc_type={doc_type}: "
#             f"Extracted {extracted_count}/{len(master_fields)} fields. "
#             f"Mandatory fields missing: {mandatory_missing if mandatory_missing else 'None'}"
#         )
#         logger.info(summary)
#         if mandatory_missing:
#             logger.info(f"[AI SUMMARY] Warning: Missing mandatory fields for {extraction_process_id}: {mandatory_missing}")

#     def _fallback_extraction(self, content: str, master_fields: List[MasterField], doc_type: str, extraction_process_id: str) -> List[Dict]:
#         logger.info(f"[AI FALLBACK] Starting fallback extraction for extraction_process_id={extraction_process_id}, doc_type={doc_type}")
#         cleaned_content = clean_markdown(content)
#         payload = []
#         for f in master_fields:
#             payload.append({
#                 "extraction_process_id": extraction_process_id,
#                 "master_field_id": f.document_field_master_id,
#                 "extracted_value": "" if f.data_type == 'string' else "0",
#                 "final_value": None,
#                 "confidence": 0.0,
#                 "validator_score": 0,
#                 "is_override": False,
#                 "override_by_id": None,
#                 "override_comment": None
#             })
#             logger.info(f"[AI FALLBACK] Added default item for field {f.name}, master_field_id={f.document_field_master_id} for {extraction_process_id}")
#         return payload



# @shared_task(
#     bind=True,
#     name='apps.document_processing.tasks.extract_fields_with_ai_task',
#     max_retries=3,
#     default_retry_delay=300,
#     autoretry_for=(Exception,),
#     retry_backoff=True,
#     retry_backoff_max=600,
#     retry_jitter=True,
#     acks_late=True,
#     reject_on_worker_lost=True,
#     soft_time_limit=1800,
#     time_limit=2000,
# )
# def extract_fields_with_ai_task(self, extraction_process_id):
#     task_id = self.request.id
#     worker_pid = os.getpid()
#     logger.info(f"[AI TASK START] Task {task_id} started for extraction_process_id={extraction_process_id} in worker {worker_pid}")
    
#     try:
#         with transaction.atomic():
#             logger.info(f"[AI TASK] Attempting to retrieve extraction_process_id={extraction_process_id}")
#             try:
#                 extraction_process = DocumentDataExtractionProcess.objects.select_for_update().get(
#                     extracted_data_id=extraction_process_id
#                 )
#             except DocumentDataExtractionProcess.DoesNotExist:
#                 logger.error(f"[AI TASK ERROR] No DocumentDataExtractionProcess for extraction_process_id={extraction_process_id}")
#                 return {
#                     'status': 'failed',
#                     'error': f'No DocumentDataExtractionProcess for {extraction_process_id}',
#                     'extraction_process_id': extraction_process_id,
#                     'task_id': task_id
#                 }
            
#             doc_id = str(extraction_process.application_document.document.customer_document_id)
#             logger.info(f"[AI TASK] Retrieved extraction_process_id={extraction_process_id}, customer_document_id={doc_id}, status={extraction_process.processing_status}")
            
#             if extraction_process.processing_status == DocumentDataExtractionProcess.ProcessingStatusChoices.COMPLETED:
#                 logger.info(f"[AI TASK] Skipping – process {extraction_process_id} already completed for document {doc_id}")
#                 return {
#                     'status': 'skipped',
#                     'message': 'AI extraction already completed',
#                     'extraction_process_id': extraction_process_id,
#                     'customer_document_id': doc_id,
#                     'task_id': task_id
#                 }
            
#             if extraction_process.processing_status == DocumentDataExtractionProcess.ProcessingStatusChoices.OCR_PROCESSING:
#                 if self.request.retries < self.max_retries:
#                     logger.info(f"[AI TASK] Status is 'ocr_processing', retrying task {task_id} for extraction_process_id={extraction_process_id} (attempt {self.request.retries + 1})")
#                     raise self.retry(countdown=30 * (2 ** self.request.retries), exc=Exception("Waiting for OCR completion"))
#                 else:
#                     logger.error(f"[AI TASK ERROR] Max retries reached with status 'ocr_processing' for extraction_process_id={extraction_process_id}, document {doc_id}")
#                     extraction_process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.FAILED
#                     extraction_process.processing_error = "Max retries reached waiting for OCR completion"
#                     extraction_process.save(update_fields=['processing_status', 'processing_error'])
#                     return {
#                         'status': 'failed',
#                         'error': 'Max retries reached waiting for OCR completion',
#                         'extraction_process_id': extraction_process_id,
#                         'customer_document_id': doc_id,
#                         'task_id': task_id
#                     }
            
#             if extraction_process.processing_status != DocumentDataExtractionProcess.ProcessingStatusChoices.OCR_COMPLETED:
#                 logger.error(f"[AI TASK ERROR] Invalid status {extraction_process.processing_status} for AI processing, expected 'ocr_completed' for document {doc_id}")
#                 return {
#                     'status': 'failed',
#                     'error': f'Invalid status {extraction_process.processing_status} for AI processing',
#                     'extraction_process_id': extraction_process_id,
#                     'customer_document_id': doc_id,
#                     'task_id': task_id
#                 }
            
#             extraction_process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.AI_PROCESSING
#             extraction_process.processing_task_id = task_id
#             extraction_process.processing_started_at = timezone.now()
#             extraction_process.save(update_fields=[
#                 'processing_status',
#                 'processing_task_id',
#                 'processing_started_at'
#             ])
#             logger.info(f"[AI TASK] Updated DB status to 'ai_processing' for extraction_process_id={extraction_process_id}, task_id={task_id}")
        
#         raw_data = extraction_process.raw_extracted_data or {}
#         content = raw_data.get('content', '')
#         doc_type = raw_data.get('document_type', extraction_process.doc_type or 'unknown')
#         logger.info(f"[AI TASK] Content length={len(content)}, doc_type={doc_type} for extraction_process_id={extraction_process_id}")
        
#         logger.info(f"[AI TASK] Starting AI extraction for extraction_process_id={extraction_process_id}, doc_type={doc_type}")
#         if 'payslip' in doc_type:
#             doc_type = 'payslip'
#         master_fields_qs = DocumentFieldMasterModel.objects.filter(doc_type=doc_type)
#         master_fields = [
#             MasterField(
#                 document_field_master_id=str(f.document_field_master_id),
#                 name=f.name,
#                 data_type=f.data_type,
#                 is_mandatory=f.is_mandatory,
#                 validation_schema=f.validation_schema or {}
#             ) for f in master_fields_qs
#         ]
#         logger.info(f"[AI TASK] Loaded {len(master_fields)} master fields for doc_type={doc_type}, extraction_process_id={extraction_process_id}")
        
#         groq_service = AIExtractionService()
#         extracted_fields = groq_service.extract_all_fields(content, doc_type, master_fields, extraction_process_id)
#         logger.info(f"[AI TASK] Extracted {len(extracted_fields)} fields for extraction_process_id={extraction_process_id}")
        
#         with transaction.atomic():
#             extraction_process.refresh_from_db()
#             extraction_process.structured_data = {
#                 'fields': extracted_fields,
#                 'processed_at': timezone.now().isoformat(),
#                 'task_id': task_id,
#                 'worker_pid': worker_pid
#             }
#             extraction_process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.COMPLETED
#             extraction_process.processing_completed_at = timezone.now()
#             extraction_process.processed = Truef
#             extraction_process.save(update_fields=[
#                 'structured_data',
#                 'processing_status',
#                 'processing_completed_at',
#                 'processed'
#             ])
#             logger.info(f"[AI TASK] Saved structured_data and marked 'completed' for extraction_process_id={extraction_process_id}, document {doc_id}")
            
#             for field in extracted_fields:
#                 try:
#                     DocumentFieldValueModel.objects.update_or_create(
#                         extraction_process_id=extraction_process_id,
#                         master_field_id=field['master_field_id'],
#                         defaults={
#                             'extracted_value': field['extracted_value'],
#                             'final_value': field['final_value'],
#                             'confidence': field['confidence'],
#                             'validator_score': field['validator_score'],
#                             'is_override': field['is_override'],
#                             'override_by_id': field['override_by_id'],
#                             'override_comment': field['override_comment']
#                         }
#                     )
#                     logger.info(f"[AI TASK] Saved field value for master_field_id={field['master_field_id']}, extracted_value={field['extracted_value']}")
#                 except Exception as db_error:
#                     logger.error(f"[AI TASK DB ERROR] Failed to save field value for master_field_id={field['master_field_id']}: {db_error}")
#             logger.info(f"[AI TASK] Saved {len(extracted_fields)} field values to DocumentFieldValueModel for extraction_process_id={extraction_process_id}")
        
#         logger.info(f"[AI TASK SUCCESS] Completed AI extraction for extraction_process_id={extraction_process_id}, customer_document_id={doc_id}")
#         return {
#             'status': 'success',
#             'extraction_process_id': extraction_process_id,
#             'customer_document_id': doc_id,
#             'task_id': task_id,
#             'extracted_fields': len(extracted_fields)
#         }
    
#     except Exception as exc:
#         logger.error(f"[AI TASK ERROR] Error processing extraction_process_id={extraction_process_id}: {exc}")
#         with transaction.atomic():
#             try:
#                 extraction_process = DocumentDataExtractionProcess.objects.get(
#                     extracted_data_id=extraction_process_id
#                 )
#                 doc_id = str(extraction_process.application_document.document.customer_document_id)
#                 extraction_process.processing_status = DocumentDataExtractionProcess.ProcessingStatusChoices.FAILED
#                 extraction_process.processing_error = str(exc)
#                 extraction_process.retry_count = (extraction_process.retry_count or 0) + 1
#                 extraction_process.save(update_fields=[
#                     'processing_status',
#                     'processing_error',
#                     'retry_count'
#                 ])
#                 logger.info(f"[AI TASK] Updated status to 'failed' for extraction_process_id={extraction_process_id}, document {doc_id}, retry_count={extraction_process.retry_count}")
#             except DocumentDataExtractionProcess.DoesNotExist:
#                 logger.error(f"[AI TASK ERROR] No DocumentDataExtractionProcess for extraction_process_id={extraction_process_id} during error handling")
        
#         if self.request.retries < self.max_retries:
#             logger.info(f"[AI TASK RETRY] Retrying task {task_id} for extraction_process_id={extraction_process_id} (attempt {self.request.retries + 1})")
#             raise self.retry(exc=exc, countdown=300 * (2 ** self.request.retries))
        
#         return {
#             'status': 'failed',
#             'error': str(exc),
#             'extraction_process_id': extraction_process_id,
#             'task_id': task_id
#         }