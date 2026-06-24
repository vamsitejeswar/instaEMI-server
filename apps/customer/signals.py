
from apps.authentication.models.user_model import Role
from django.utils import timezone
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from apps.customer.utils import EMailContent
from apps.customer.models.customer_models import (
    ApplicationDocuments,
    DocumentStatusHistory,
    ApplicationStatusHistoryModel,
    CustomerAppliedBanksModel
)
from apps.admins.models.admin_models import ContactUsModel
import uuid,logging,threading


logger = logging.getLogger(__name__)

thread_local = threading.local()


@receiver(pre_save, sender=CustomerAppliedBanksModel)
def track_applied_bank_status_change(sender, instance, **kwargs):
    print("Signal triggered for CustomerAppliedBanksModel pre_save")
    print('Modified by:', getattr(instance, "_modified_by", None))  # ✅ FIXED

    if not instance.pk:
        print("Instance has no PK (new object), skipping history creation.")
        return

    try:
        previous_instance = CustomerAppliedBanksModel.objects.get(pk=instance.pk)
        print(f"Previous status: {previous_instance.application_status}, New status: {instance.application_status}")
    except CustomerAppliedBanksModel.DoesNotExist:
        print("Previous instance does not exist, skipping.")
        return

    if previous_instance.application_status != instance.application_status:
        try:
            ApplicationStatusHistoryModel.objects.create(
                application_id=instance.application,   # FK to CustomerApplicationsModel
                applied_loan=instance,                 # FK to CustomerAppliedBanksModel
                # customer=instance.customer,         # FK to Customer
                modified_by=getattr(instance, "_modified_by", None),  # ✅ safe fetch
                comments=getattr(instance, "comments", None),
                previous_status=previous_instance.application_status,
                new_status=instance.application_status,
                changed_at=timezone.now()
            )
            print("✅ ApplicationStatusHistoryModel record created successfully.")
        except Exception as e:
            print(f"❌ Error creating ApplicationStatusHistoryModel record: {e}")
    else:
        print("No status change detected, no history record created.")


@receiver(post_save, sender=ApplicationDocuments)
def create_document_status_history(sender, instance, created, **kwargs):
    """
    Stores a history record every time an ApplicationDocument's status changes.
    """
    if created:
        # Do nothing on creation
        return

    # Try to get previous status from instance._state.db
    try:
        previous_status = instance._state.db.get('status')
    except Exception:
        previous_status = None

    # Only create history if status actually changed
    if previous_status != instance.status:
        instance_role_id_temp = getattr(instance, "_role_id_temp")
        role = Role.objects.get(role_id = instance_role_id_temp)
        DocumentStatusHistory.objects.create(
            document_history_id=str(uuid.uuid4()),
            application_document=instance,
            previous_status=previous_status or "pending",
            new_status=instance.status,
            modified_by=getattr(instance, "_modified_by_temp", None),
            role = role,
            modification_reason=getattr(instance, "_modification_reason_temp", "")
        )


@receiver(post_save, sender=ContactUsModel)
def send_notification_on_contact_us(sender, instance, created, **kwargs):
    if created:
        try:
            # 1️⃣ Email to Loan Advisor
            subject_advisor = f"New Contact Us Message from {instance.name}"
            message_advisor = EMailContent.contact_us_email_content_for_advisor(instance)  # ✅ call it
            advisor_email_list = ['roadwaycars61@gmail.com']  # replace with actual advisor emails
            send_mail(
                subject_advisor,
                message_advisor,
                settings.DEFAULT_FROM_EMAIL,
                advisor_email_list,
                fail_silently=False,
            )
            print(f"✅ Email sent to advisor for ContactUs ID: {instance.contact_id}")

            # 2️⃣ Email to Customer
            subject_customer = "Thank you for contacting InstaEMI!"
            message_customer = EMailContent.contact_us_email_content_for_customer(instance)
            customer_email_list = [instance.email]
            send_mail(
                subject_customer,
                message_customer,
                settings.DEFAULT_FROM_EMAIL,
                customer_email_list,
                fail_silently=False,
            )
            print(f"✅ Email sent to customer: {instance.email}")

        except Exception as e:
            print(f"❌ Error sending emails for ContactUs ID {instance.contact_id}: {e}")




# @receiver(post_save, sender=CustomerDocument)
# def trigger_document_processing(sender, instance, created, **kwargs):
#     """
#     Signal handler to trigger document processing API call after CustomerDocument save.
#     Only processes documents with 'payslip' in the document type or 'three_months_bank_statement'.
#     Batches multiple documents in a transaction and chooses single or bulk API.
#     """
#     logger.info(f"[SIGNAL] Processing document {instance.customer_document_id}, created={created}")

#     # Check if document type contains 'payslip' (case-insensitive) or is 'three_months_bank_statement'
#     doc_type = instance.customer_document_type.lower()
#     if 'payslip' not in doc_type and doc_type != 'three_months_bank_statement':
#         logger.info(
#             f"[SIGNAL] Skipping document {instance.customer_document_id} "
#             f"with type {instance.customer_document_type} (not a payslip or bank statement)"
#         )
#         return

#     # Initialize thread-local storage for this transaction
#     if not hasattr(thread_local, 'documents'):
#         thread_local.documents = []

#     # Collect document data
#     try:
#         app_doc = ApplicationDocuments.objects.filter(document=instance).first()
#         if not app_doc:
#             logger.error(f"[SIGNAL] No ApplicationDocuments for document {instance.customer_document_id}")
#             return

#         document_data = {
#             "document_id": str(instance.customer_document_id),
#             "application_id": str(app_doc.application.application_id),
#             "customer_id": str(instance.customer.customer_id),
#             "document_type": instance.customer_document_type,
#             "document_url": instance.customer_document_url.url,
#             "document_extension": instance.customer_document_extention_type,
#             "priority": 2
#         }
#         thread_local.documents.append(document_data)
#         logger.info(f"[SIGNAL] Added document {instance.customer_document_id} to processing queue")
#     except Exception as e:
#         logger.error(f"[SIGNAL] Error collecting document {instance.customer_document_id}: {e}")
#         return

#     def send_api_request():
#         """
#         Send API request after transaction commits.
#         Chooses single or bulk API based on document count.
#         """
#         try:
#             documents = getattr(thread_local, 'documents', [])
#             if not documents:
#                 logger.warning("[SIGNAL] No documents to process")
#                 return

#             # Get base URL from environment variable
#             base_url = os.getenv('DOCUMENT_PROCESSING_API_BASE_URL')
#             print(base_url,'calling to external document processing api')
#             if not base_url:
#                 logger.error("[SIGNAL] DOCUMENT_PROCESSING_API_BASE_URL not set in environment")
#                 return

#             headers = {'Content-Type': 'application/json'}

#             if len(documents) == 1:
#                 # Single document API
#                 api_url = f"{base_url}/documents/process/"
#                 payload = documents[0]
#                 logger.info(f"[SIGNAL] Sending single document POST to {api_url} for {payload['document_id']}")
#                 response = requests.post(api_url, json=payload, headers=headers, timeout=30)
#             else:
#                 # Bulk document API
#                 api_url = f"{base_url}/documents/process/bulk/"
#                 payload = {"documents": documents, "priority": 2}
#                 logger.info(f"[SIGNAL] Sending bulk POST to {api_url} for {len(documents)} documents")
#                 response = requests.post(api_url, json=payload, headers=headers, timeout=30)

#             if response.status_code == 202:
#                 logger.info(f"[SIGNAL] Successfully queued documents: {response.json()}")
#             else:
#                 logger.error(f"[SIGNAL] API call failed: {response.status_code} - {response.text}")

#         except Exception as e:
#             logger.error(f"[SIGNAL] Error sending API request: {e}", exc_info=True)
#         finally:
#             # Clear thread-local storage
#             thread_local.documents = []

#     # Queue API call after transaction
#     transaction.on_commit(send_api_request)



