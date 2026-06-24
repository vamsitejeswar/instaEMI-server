from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.customer.models.customer_models import CustomerCibilAssets
from apps.cibil_integration.utils import CibilReportEncryptionUtility
from apps.cibil_integration.services.cibil_integration_services import CreateCibilDetailsService
import logging,json
logger = logging.getLogger('__name__')


@receiver(post_save, sender=CustomerCibilAssets)
def handle_cibil_assets_creation(sender, instance, created, **kwargs):
    """
    Signal to decrypt cibil_report_data using CibilReportEncryptionUtility and trigger creation of related model instances.
    """
    if created and instance.cibil_report_data:
        try:
            logger.info(f"Processing new CustomerCibilAssets with ID: {instance.customer_cibil_assets_id}")
            
            # Decrypt the cibil_report_data using CibilReportEncryptionUtility
            decrypted_data = CibilReportEncryptionUtility.decrypt_data(instance.cibil_report_data)
            print('---------------------------------------------------decrypted data in signals-----------------------------------------',decrypted_data)
            cibil_data = json.loads(decrypted_data)
            print(f"Decrypted CIBIL data for customer {instance.customer_cibil_assets_id}: {cibil_data}")
            
            # Call service to create related model instances
            CreateCibilDetailsService.create_cibil_details(instance, cibil_data)
            logger.info(f"Successfully processed CIBIL data for customer {instance.customer_cibil_assets_id}")
            
        except Exception as e:
            logger.error(f"Error processing CIBIL data for customer {instance.customer_cibil_assets_id}: {str(e)}", exc_info=True)




# @receiver(post_save, sender=CustomerCibilAssets)
# def handle_cibil_assets_creation(sender, instance, created, **kwargs):
#     """
#     Signal to decrypt cibil_report_data using CibilReportEncryptionUtility and trigger creation of related model instances.
#     """
#     if created and instance.cibil_report_data:
#         try:
#             logger.info(f"Processing new CustomerCibilAssets with ID: {instance.customer_cibil_assets_id}")
            
#             # Decrypt the cibil_report_data using CibilReportEncryptionUtility
#             decrypted_data = CibilReportEncryptionUtility.decrypt_data(instance.cibil_report_data)
#             logger.debug(f"Decrypted data for customer {instance.customer_cibil_assets_id}: {decrypted_data}")
            
#             # Parse the decrypted data into a dictionary
#             try:
#                 cibil_data = json.loads(decrypted_data)
#                 # Handle case where decrypted data is a stringified JSON
#                 if isinstance(cibil_data, str):
#                     logger.warning(f"Decrypted data is a stringified JSON for customer {instance.customer_cibil_assets_id}. Attempting to parse again.")
#                     cibil_data = json.loads(cibil_data)
#             except json.JSONDecodeError as e:
#                 logger.error(f"Failed to parse decrypted CIBIL data for customer {instance.customer_cibil_assets_id}: {str(e)}")
#                 raise ValueError(f"Invalid JSON format in decrypted CIBIL data: {str(e)}")
            
#             # Verify that cibil_data is a dictionary
#             if not isinstance(cibil_data, dict):
#                 logger.error(f"CIBIL data is not a dictionary for customer {instance.customer_cibil_assets_id}: {type(cibil_data)}")
#                 raise ValueError(f"CIBIL data must be a dictionary, got {type(cibil_data)}")
            
#             logger.debug(f"Parsed CIBIL data for customer {instance.customer_cibil_assets_id}: {cibil_data}")
            
#             # Call service to create related model instances
#             CreateCibilDetailsService.create_cibil_details(instance, cibil_data)
#             logger.info(f"Successfully processed CIBIL data for customer {instance.customer_cibil_assets_id}")
            
#         except Exception as e:
#             logger.error(f"Error processing CIBIL data for customer {instance.customer_cibil_assets_id}: {str(e)}", exc_info=True)
#             raise