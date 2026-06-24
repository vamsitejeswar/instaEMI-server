from datetime import date

from apps.authentication.serializers.authentication_serializer import(

    UserSerializer
)
from apps.authentication.services.authentication_service import (
    OTPService
)

from apps.customer.models.customer_models import (
    Customer, 
    CustomerClientKeyJunctionModel, 
    CustomerCibilAssets,
    CustomerCibilCheckHistory,
    CustomerApplicationsModel
)
from apps.customer.utils import ExistingCustomerCheckService

from rest_framework import status
from django.utils import timezone
from datetime import timedelta,datetime
import os,requests,logging,inspect,re,traceback
from django.db import IntegrityError,transaction
from django.db.models import Q
from django.conf import settings
from apps.cibil_integration.serializers.cibil_integration_serializers import (
    CustomerCibilAssetsSerializer,
    GetCustomerCibilCheckHistorySerializer,CustomerCibilCheckHistorySerializer,
    CustomerClientKeyJunctionSerializer,CibilEnquiryLogSerializer
)
from django.utils.dateparse import parse_date
from apps.customer.utils import UserUtilityService
import uuid
from django.core.exceptions import ObjectDoesNotExist
from apps.cibil_integration.models.cibil_intigration_models import (
    CibilEnquiryLogModel,
    CustomerCibilAssetDetails,
    BorrowerAddressDetails,
    BorrowerContactDetails,
    BorrowerEmploymentDetails,
    BorrowerPersonalDetails,
    Tradeline,
    LoanDetails,
    PaymentHistory,
    CreditScoreFactor,
    IdentifierDetails,
    CreditStatementDetails
)
from django.db.models import CharField
from django.db.models.functions import Cast
from apps.customer.utils import CustomUserService
logger = logging.getLogger(__name__)


class ApiClient:
    def __init__(self):
            self.base_url = "https://apiuat.cibilhawk.com"
            self.cert_file = os.path.join(settings.BASE_DIR, "www.instaemi.com.crt")
            self.key_file = os.path.join(settings.BASE_DIR, "instaemi.key")
            # api_client.py
            self.passphrase = os.environ.get('AZURE_CLIENT_PASSWORD')  # Store securely (e.g., in environment variables)
            self.headers = {
                # "Content-Type": "application/json",  # Adjust based on API requirements
                "apikey": os.environ.get('AZURE_APIKEY'),
                "Client-secret": os.environ.get('AZURE_CLIENT_SECRET'), 
                "member-ref-id": os.environ.get('AZURE_MEMBER_REF_ID'),
                "Accept": "application/json",
                "Content-Type": "application/json",
                # Add other headers as required (e.g., Authorization, API keys)
            }

    def make_request(self, endpoint, method="POST", json_data=None):
        """
        Make an API request with client certificate authentication.
        """
        try:
            response = requests.request(
                method=method,
                url=f"{self.base_url}{endpoint}",
                headers=self.headers,
                json=json_data,  # Use json parameter for JSON payloads
                cert=(self.cert_file, self.key_file),
                verify=True
            )
            response.raise_for_status()
            return response.json()  # Return JSON response
        except requests.exceptions.RequestException as e:
            raise Exception(f"API request failed: {str(e)}")
        



class CibilEnquiryLogService:

    @staticmethod
    def create_enquiry_log(start_time, phone_number, customer_id=None, client_key=None,
                           client_public_ip=None, proxy_ips=None, purpose=None):
        """
        Create a new CibilEnquiryLog entry.
        Sets `is_first_enquiry` True if no previous logs exist for this phone number or customer.
        """
        try:
            print(f"DEBUG: Creating enquiry log with customer_id={customer_id}, phone_number={phone_number}, client_key={client_key}, purpose={purpose}")
            
            # Check for existing logs
            if customer_id:
                print(f"DEBUG: Filtering enquiry logs using customer_id={customer_id} or phone_number={phone_number}")
                existing_logs = CibilEnquiryLogModel.objects.filter(
                    Q(customer_id=customer_id) | Q(phone_number=phone_number)
                ).exclude(client_key=client_key)  # Exclude current client_key to avoid self-match
            else:
                print(f"DEBUG: No customer_id provided, filtering enquiry logs using phone_number={phone_number} only")
                existing_logs = CibilEnquiryLogModel.objects.filter(phone_number=phone_number)
            
            exists = existing_logs.exists()
            print(f"DEBUG: Existing logs found: {exists}")
            if exists:
                print(f"DEBUG: Matching log IDs: {[log.cibil_enquiry_log_id for log in existing_logs]}")
            
            is_first = not exists
            print(f"DEBUG: Setting is_first_enquiry={is_first}")

            payload = {
                "customer": customer_id,
                "phone_number": phone_number,
                "client_key": client_key,
                "client_public_ip": client_public_ip,
                "proxy_ips": proxy_ips,
                "enquiry_start_time": start_time,
                "is_first_enquiry": is_first,
                "purpose": purpose
            }
            print(f"DEBUG: Enquiry log payload: {payload}")

            serializer = CibilEnquiryLogSerializer(data=payload)
            serializer.is_valid(raise_exception=True)
            log_instance = serializer.save()
            print(f"DEBUG: CIBIL enquiry log created: ID={log_instance.cibil_enquiry_log_id}, is_first_enquiry={is_first}, purpose={purpose}")
            logger.info(f"CIBIL enquiry log created: {log_instance.cibil_enquiry_log_id}, is_first_enquiry={is_first}, purpose={purpose}")
            return log_instance
        except Exception as e:
            print(f"DEBUG: Error creating CIBIL enquiry log: {str(e)}")
            logger.error(f"Error creating CIBIL enquiry log: {str(e)}", exc_info=True)
            return None

    @staticmethod
    def update_fulfill_offer_response_log(log_instance=None, client_key=None, fulfill_offer_status=None, fulfill_offer_response=None):
        """
        Update the CibilEnquiryLog entry with fulfill offer status and response.
        Does not set enquiry_end_time here as it should only be set on process completion.
        """
        if not log_instance:
            if not client_key:
                logger.error("No log instance or client_key provided for fulfill offer update.")
                return None
            log_instance = CibilEnquiryLogModel.objects.filter(client_key=client_key).order_by('-enquiry_start_time').first()
            if not log_instance:
                logger.error(f"No log instance found for client_key: {client_key}")
                return None

        try:
            payload = {}
            if fulfill_offer_status is not None:
                payload["fulfill_offer_status"] = fulfill_offer_status
            if fulfill_offer_response is not None:
                payload["fulfill_offer_response"] = fulfill_offer_response

            serializer = CibilEnquiryLogSerializer(log_instance, data=payload, partial=True)
            serializer.is_valid(raise_exception=True)
            updated_instance = serializer.save()
            logger.info(f"CIBIL enquiry log updated: {updated_instance.cibil_enquiry_log_id}, fulfill_status={fulfill_offer_status}")
            return updated_instance
        except Exception as e:
            logger.error(f"Error updating CIBIL enquiry log: {str(e)}", exc_info=True)
            return None

    @staticmethod
    def update_otp_verification_log(log_instance=None, client_key=None, otp_verification_status=None,
                                    otp_verification_time=None, otp_failure_count=None, otp_failure_response=None):
        """
        Update the CibilEnquiryLog entry with OTP verification fields.
        """
        if not log_instance:
            if not client_key:
                logger.error("No log instance or client_key provided for OTP verification update.")
                return None
            log_instance = CibilEnquiryLogModel.objects.filter(client_key=client_key).order_by('-enquiry_start_time').first()
            if not log_instance:
                logger.error(f"No log instance found for client_key: {client_key}")
                return None

        try:
            payload = {}
            if otp_verification_status is not None:
                payload["otp_verification_status"] = otp_verification_status
            if otp_verification_time is not None:
                payload["otp_verification_time"] = otp_verification_time
            if otp_failure_count is not None:
                payload["otp_failure_count"] = otp_failure_count
            if otp_failure_response is not None:
                payload["otp_failure_response"] = otp_failure_response

            serializer = CibilEnquiryLogSerializer(log_instance, data=payload, partial=True)
            serializer.is_valid(raise_exception=True)
            updated_instance = serializer.save()
            logger.info(f"CIBIL enquiry OTP log updated: {updated_instance.cibil_enquiry_log_id}, otp_status={otp_verification_status}, failure_count={otp_failure_count}")
            return updated_instance
        except Exception as e:
            logger.error(f"Error updating CIBIL OTP verification log: {str(e)}", exc_info=True)
            return None

    @staticmethod
    def update_assets_retrieval_log(log_instance=None, client_key=None, assets_retrieved=False, failure_reason=None):
        """
        Update the CibilEnquiryLog entry with assets retrieval status, time, and failure reason if applicable.
        """
        if not log_instance:
            if not client_key:
                logger.error("No log instance or client_key provided for assets update.")
                return None
            log_instance = CibilEnquiryLogModel.objects.filter(client_key=client_key).order_by('-enquiry_start_time').first()
            if not log_instance:
                logger.error(f"No log instance found for client_key: {client_key}")
                return None

        try:
            current_time = timezone.now()
            payload = {
                "assets_retrieved": assets_retrieved,
                "assets_response_retrieval_time": current_time,
            }
            if not assets_retrieved:
                payload["assets_failure_reason"] = failure_reason or "Unknown failure"

            serializer = CibilEnquiryLogSerializer(log_instance, data=payload, partial=True)
            serializer.is_valid(raise_exception=True)
            updated_instance = serializer.save()
            logger.info(f"CIBIL enquiry log assets updated: {updated_instance.cibil_enquiry_log_id}, retrieved={assets_retrieved}")
            return updated_instance
        except Exception as e:
            logger.error(f"Error updating CIBIL assets log: {str(e)}", exc_info=True)
            return None

    @staticmethod
    def update_process_completion_log(log_instance=None, client_key=None, completion_reason=None):
        """
        Update the CibilEnquiryLog entry to mark process as completed with a reason and ending time.
        Sets process_completed to True, process_completion_reason, and enquiry_end_time if not set.
        """
        if not log_instance:
            if not client_key:
                logger.error("No log instance or client_key provided for process completion update.")
                return None
            log_instance = CibilEnquiryLogModel.objects.filter(client_key=client_key).order_by('-enquiry_start_time').first()
            if not log_instance:
                logger.error(f"No log instance found for client_key: {client_key}")
                return None

        try:
            payload = {
                "process_completed": True,
            }
            if completion_reason is not None:
                payload["process_completion_reason"] = completion_reason
            if not log_instance.enquiry_end_time:
                payload["enquiry_end_time"] = timezone.now()

            serializer = CibilEnquiryLogSerializer(log_instance, data=payload, partial=True)
            serializer.is_valid(raise_exception=True)
            updated_instance = serializer.save()
            logger.info(f"CIBIL enquiry process completed: {updated_instance.cibil_enquiry_log_id}, reason={completion_reason}")
            return updated_instance
        except Exception as e:
            logger.error(f"Error updating CIBIL process completion: {str(e)}", exc_info=True)
            return None

    @staticmethod
    def get_failure_count(client_key):
        """
        Helper method to get current OTP failure count for a client_key.
        """
        try:
            log_instance = CibilEnquiryLogModel.objects.filter(client_key=client_key).order_by('-enquiry_start_time').first()
            return log_instance.otp_failure_count if log_instance else 0
        except Exception as e:
            logger.error(f"Error retrieving OTP failure count for client_key {client_key}: {str(e)}")
            return 0
        



        
class CustomerCibilAssetsService:
    @staticmethod
    def get_all_cibil_assets(search=None, ordering=None, from_date=None, end_date=None, days=None):
        try:
            queryset = CustomerCibilAssets.objects.all()
            
            if search:
                queryset = queryset.filter(
                    Q(mobile_number__icontains=search) |
                    Q(customer_cibil_check_history__first_name__icontains=search) |
                    Q(customer_cibil_check_history__last_name__icontains=search) |
                    Q(customer_cibil_check_history__email__icontains=search) |
                    Q(customer_cibil_check_history__pan__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching CIBIL assets: {e}")
            return CustomerCibilAssets.objects.none()


        


    @staticmethod
    def get_cibil_assets_by_id(cibil_assets_id=None, mobile_number=None):
        try:
            if cibil_assets_id:
                # Get by assets ID (single record)
                instance = CustomerCibilAssets.objects.get(customer_cibil_assets_id=cibil_assets_id)
                try:
                    serializer = CustomerCibilAssetsSerializer(instance)
                    return {"status": "success", "data": serializer.data}
                except Exception as e:
                    logger.error(
                        f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                        exc_info=True
                    )
                    return {"status": "error", "message": serializer.errors}

            elif mobile_number:
                # Filter by mobile number via related model (may return multiple records)
                instances = CustomerCibilAssets.objects.filter(customer_cibil_check_history__mobile_number=mobile_number)
                try:
                    serializer = CustomerCibilAssetsSerializer(instances, many=True)
                    return {"status": "success", "data": serializer.data}
                except Exception as e:
                    logger.error(
                        f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                        exc_info=True
                    )
                    return {"status": "error", "message": serializer.errors}

            else:
                return {"status": "error", "message": "Provide either cibil_assets_id or mobile_number"}

        except CustomerCibilAssets.DoesNotExist:
            return {"status": "error", "message": "CIBIL assets record not found"}

        except Exception as e:
            print(f"❌ Error retrieving CIBIL assets: {e}")
            return {"status": "error", "message": str(e)}


    # @staticmethod
    # def create_cibil_assets(data):
    #     print(data)
    #     try:
    #         serializer = CustomerCibilAssetsSerializer(data=data)
           
    #         if serializer.is_valid():
    #             serializer.save()
    #             return {"status": "success", "data": serializer.data}
    #         return {"status": "error", "message": serializer.errors}
    #     except IntegrityError as e:
    #         print(f"❌ Database IntegrityError: {e}")
    #         print(f"error in the create_cibil_assets: {serializer.errors}")
    #         return {"status": "error", "message": f"Database error: {str(e)}"}
    #     except Exception as e:
    #         print(f"❌ Error creating CIBIL assets: {e}")
    #         return {"status": "error", "message": str(e)}
        


    # cibil assets storing as encrypted form
    @staticmethod
    def create_cibil_assets(data):
        logger.debug(f"Received data for CIBIL assets creation: {data}")
        try:
            # Remove client_key if present, as it's not in the model
            data = {k: v for k, v in data.items() if k != 'client_key'}
            serializer = CustomerCibilAssetsSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                logger.info(f"CIBIL assets created successfully: {serializer.data['customer_cibil_assets_id']}")
                return {"status": "success", "data": serializer.data}
            logger.error(f"Serializer validation errors: {serializer.errors}")
            return {"status": "error", "message": serializer.errors}
        except IntegrityError as e:
            logger.error(f"Database IntegrityError: {str(e)}")
            return {"status": "error", "message": f"Database error: {str(e)}"}
        except Exception as e:
            logger.error(f"Error creating CIBIL assets: {str(e)}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_cibil_assets(cibil_assets_id, data):
        print('before the update request data ', data)
        try:
            instance = CustomerCibilAssets.objects.get(customer_cibil_assets_id=cibil_assets_id)
            serializer = CustomerCibilAssetsSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except CustomerCibilAssets.DoesNotExist:
            return {"status": "error", "message": "CIBIL assets record not found"}
        except IntegrityError as e:
            print(f"❌ Database IntegrityError: {e}")
            return {"status": "error", "message": f"Database error: {str(e)}"}
        except Exception as e:
            print(f"❌ Error updating CIBIL assets: {e}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_cibil_assets(cibil_assets_id):
        try:
            instance = CustomerCibilAssets.objects.get(customer_cibil_assets_id=cibil_assets_id)
            instance.delete()
            return {"status": "success", "message": "CIBIL assets record deleted successfully"}
        except CustomerCibilAssets.DoesNotExist:
            return {"status": "error", "message": "CIBIL assets record not found"}
        except Exception as e:
            print(f"❌ Error deleting CIBIL assets: {e}")
            return {"status": "error", "message": str(e)}






class CibilIntegrationService:



    # @staticmethod
    # def process_fulfill_offer(data, purpose='application'):
    #     print('[data in cibil integration service]', data)
    #     logger.info(f"Processing fulfill offer for purpose: {purpose}")

    #     # Extract client IPs passed from view
    #     client_public_ip = data.get('client_public_ip')
    #     proxy_ips = data.get('proxy_ips')

    #     # Determine legal copy status
    #     legal_copy_status = 'Accept' if data.get("legal_copy_status") else 'Decline'

    #     # Validate required fields for application purpose
    #     if purpose == 'application':
    #         required_fields = ["first_name", "last_name", "phone_number", "user_consent", "customer_info", "pan", "email"]
    #         missing_fields = [field for field in required_fields if not data.get(field)]
    #         if missing_fields:
    #             logger.error(f"Missing required fields: {missing_fields}")
    #             return {
    #                 "status": "error",
    #                 "message": f"Missing required fields: {', '.join(missing_fields)}",
    #                 "data": {}
    #             }

    #         # Check for existing customer
    #         check_result = ExistingCustomerCheckService.is_existing_customer(
    #             phone_number=data.get("phone_number"),
    #             pan=data.get("pan"),
    #             email=data.get("email") or data.get('Email')
    #         )
    #         if check_result['code'] != 200:
    #             logger.error(f"Customer check failed: {check_result['message']}")
    #             return {
    #                 "status": "error",
    #                 "message": check_result['message'],
    #                 "data": {}
    #             }

    #         # Determine client_key based on customer existence
    #         if check_result['exists']:
    #             customer = check_result['customer']
    #             client_key_result = CustomerClientKeyService.get_client_key_by_customer(customer)
    #             client_key = client_key_result['data']['client_key'] if client_key_result['status'] == 'success' else str(uuid.uuid4())
    #             logger.info(f"Using client_key {client_key} for existing customer {customer.customer_id}")

    #             # Check for fresh assets (within 30 days)
    #             existing_assets = CustomerCibilAssets.objects.filter(customer=customer).order_by('-created_at').first()
    #             if existing_assets and (timezone.now() - existing_assets.created_at).days <= 30:
    #                 logger.info(f"Found fresh assets for customer {customer.customer_id}, skipping fulfill offer and sending custom OTP")
    #                 sms_success, message = OTPService.send_otp(data.get("phone_number"), client_key)
    #                 result = {
    #                     "status": "success",
    #                     "client_key": client_key,
    #                     "message": "Fresh assets found, custom OTP sent for verification",
    #                     "purpose": purpose,
    #                     "phone_number": data.get("phone_number"),
    #                     "pan": data.get("pan"),
    #                     "email": data.get("email"),
    #                     "otp_type": "sms"
    #                 }
    #                 if sms_success:
    #                     result.update(message)
    #                 else:
    #                     result["error"] = message
    #                 logger.info(f"Custom OTP sent for client_key: {client_key}, result: {result}")
    #                 return result
    #         else:
    #             customer = None
    #             client_key = str(uuid.uuid4())
    #             logger.info(f"New customer, generated client_key: {client_key}")

    #     try:
    #         start_time = datetime.now()
    #         log_instance = CibilEnquiryLogService.create_enquiry_log(
    #             start_time=start_time,
    #             phone_number=data.get("phone_number"),
    #             customer_id=getattr(customer, 'customer_id', None),
    #             client_key=client_key,
    #             client_public_ip=client_public_ip,
    #             proxy_ips=proxy_ips,
    #             purpose=purpose
    #         )

    #         # Use customer_info directly from FulfillDataService
    #         customer_info = data.get("customer_info")
            
    #         payload = {
    #             "FulfillOfferRequest": {
    #                 "ProductConfigurationId": "INSTAEMI01",
    #                 "SiteName": "WealthhuntIn",
    #                 "AccountName": "GCVD_WealthhuntIn",
    #                 "AccountCode": "R0NWRF9XZWFsdGhodW50",
    #                 "ClientKey": client_key,
    #                 "RequestKey": client_key,
    #                 "PartnerCustomerId": client_key,
    #                 "CustomerInfo": customer_info,
    #                 "LegalCopyStatus": legal_copy_status,
    #                 "UserConsentForDataSharing": str(data.get("user_consent")).lower()
    #             }
    #         }
    #         print(payload, 'payload in the cibil integration service for fulfill offer')
    #         api_client = ApiClient()
    #         logger.debug(f"Sending fulfill offer payload: {payload}")
    #         response = api_client.make_request(
    #             endpoint="/consumer/dtc/v4/fulfilloffer",
    #             method="POST",
    #             json_data=payload
    #         )
    #         print(f"Raw CIBIL fulfill offer response: {response}")

    #         fulfill_response = response.get("FulfillOfferResponse", {})
    #         status_value = fulfill_response.get("ResponseStatus")
    #         if status_value == 'Success':
    #             status_value = fulfill_response.get('FulfillOfferSuccess', {}).get('Status')
    #         if not status_value:
    #             failure_info = fulfill_response.get("FulfillOfferError", {}).get("Failure", {})
    #             status_value = failure_info.get("FailureEnum")

    #         if not status_value:
    #             error_data = fulfill_response.get("FulfillOfferError", {})
    #             error_message = error_data.get("Message", "No status provided")
    #             logger.error(f"Missing status in CIBIL response: {response}, error: {error_message}")
    #             return {
    #                 "status": "unknown",
    #                 "client_key": client_key,
    #                 "message": error_message,
    #                 "data": response,
    #                 "purpose": purpose,
    #                 "phone_number": data.get("phone_number"),
    #                 "pan": data.get("pan"),
    #                 "email": data.get("email")
    #             }

    #         CibilEnquiryLogService.update_fulfill_offer_response_log(
    #             log_instance=log_instance,
    #             client_key=client_key,
    #             fulfill_offer_status=status_value,
    #             fulfill_offer_response=response
    #         )

    #         print(f"status_value: {status_value}, client_key: {client_key}")
    #         result = {
    #             "status": status_value.lower() if status_value else "unknown",
    #             "client_key": client_key,
    #             "data": response,
    #             "purpose": purpose,
    #             "phone_number": data.get("phone_number"),
    #             "pan": data.get("pan"),
    #             "email": data.get("email")
    #         }

    #         # New logic: Handle based on status
    #         if result["status"] in ["no_hit", "failure"]:
    #             # Update process completion for no_hit or failure
    #             completion_reason = f"Process terminated due to fulfill offer status: {result['status']}. No further processing required."
    #             CibilEnquiryLogService.update_process_completion_log(
    #                 log_instance=log_instance,
    #                 client_key=client_key,
    #                 completion_reason=completion_reason
    #             )
    #             result["message"] = completion_reason

    #         elif result["status"] == "success":
    #             # Fetch and store assets, similar to verify_otp
    #             try:
    #                 assets_response = CibilIntegrationService.get_customer_assets(client_key, legal_copy_status)
    #                 if "error" in assets_response:
    #                     logger.error(f"Asset fetch failed for client_key {client_key}: {assets_response['error']}")
    #                     CibilEnquiryLogService.update_assets_retrieval_log(
    #                         log_instance=log_instance,
    #                         client_key=client_key,
    #                         assets_retrieved=False,
    #                         failure_reason=assets_response['error']
    #                     )
    #                     # Update process completion for asset failure
    #                     completion_reason = f"Process terminated due to asset retrieval failure: {assets_response['error']}"
    #                     CibilEnquiryLogService.update_process_completion_log(
    #                         log_instance=log_instance,
    #                         client_key=client_key,
    #                         completion_reason=completion_reason
    #                     )
    #                     result["message"] = f"Failed to fetch assets: {assets_response['error']}"
    #                 else:
    #                     # Store assets in CustomerCibilAssets model
    #                     print('assets response from get customer assets',assets_response)
    #                     asset_data = {
    #                         "customer": str(customer.customer_id) if customer else None,
    #                         "client_key": str(client_key),
    #                         "mobile_number": data.get("phone_number"),
    #                         "cibil_report_data": assets_response
    #                     }
    #                     print(f"DEBUG: Preparing to create CustomerCibilAssets with data: {asset_data}")
    #                     asset_result = CustomerCibilAssetsService.create_cibil_assets(asset_data)
    #                     if asset_result["status"] == "error":
    #                         logger.error(f"Failed to store CIBIL assets for client_key {client_key}: {asset_result['message']}")
    #                         CibilEnquiryLogService.update_assets_retrieval_log(
    #                             log_instance=log_instance,
    #                             client_key=client_key,
    #                             assets_retrieved=False,
    #                             failure_reason=asset_result['message']
    #                         )
    #                         # Update process completion for asset storage failure
    #                         completion_reason = f"Process terminated due to failure in storing assets: {asset_result['message']}"
    #                         CibilEnquiryLogService.update_process_completion_log(
    #                             log_instance=log_instance,
    #                             client_key=client_key,
    #                             completion_reason=completion_reason
    #                         )
    #                         result["message"] = f"Failed to store assets: {asset_result['message']}"
    #                     else:
    #                         CibilEnquiryLogService.update_assets_retrieval_log(
    #                             log_instance=log_instance,
    #                             client_key=client_key,
    #                             assets_retrieved=True
    #                         )
    #                         # Update process completion for successful asset retrieval and storage
    #                         completion_reason = "Process completed successfully: User verified by CIBIL, fulfill offer response success, and assets retrieved and stored."
    #                         CibilEnquiryLogService.update_process_completion_log(
    #                             log_instance=log_instance,
    #                             client_key=client_key,
    #                             completion_reason=completion_reason
    #                         )
    #                         result["message"] = "Assets retrieved and stored successfully"
    #             except Exception as asset_err:
    #                 logger.error(f"Error retrieving assets for client_key {client_key}: {str(asset_err)}")
    #                 CibilEnquiryLogService.update_assets_retrieval_log(
    #                     log_instance=log_instance,
    #                     client_key=client_key,
    #                     assets_retrieved=False,
    #                     failure_reason=str(asset_err)
    #                 )
    #                 # Update process completion for exception in assets
    #                 completion_reason = f"Process terminated due to error in asset retrieval: {str(asset_err)}"
    #                 CibilEnquiryLogService.update_process_completion_log(
    #                     log_instance=log_instance,
    #                     client_key=client_key,
    #                     completion_reason=completion_reason
    #                 )
    #                 result["message"] = f"Error retrieving assets: {str(asset_err)}"

    #         if result["status"] in ["success", "failure", "no_hit", "site_not_found"]:
    #             sms_success, message = OTPService.send_otp(data.get("phone_number"), client_key)
    #             if sms_success:
    #                 result.update(message)
    #                 result["otp_type"] = "sms"
    #             else:
    #                 result["error"] = message
    #             logger.info(f"Status is {status_value}, custom OTP sent for client_key: {client_key}")

    #         elif result["status"] in ["inprogress", "pending"]:
    #             logger.info(f"Status is {status_value}, fetching authentication questions for client_key: {client_key}")
    #             auth_response = CibilIntegrationService.get_authentication_questions(client_key)
    #             result["auth_questions"] = auth_response
    #             result["otp_type"] = "cibil"

    #         return result

    #     except Exception as e:
    #         error_str = str(e)
    #         logger.error(f"CIBIL fulfill offer error: {error_str}", exc_info=True)
    #         result = {
    #             "status": "error",
    #             "client_key": client_key,
    #             "message": f"CIBIL API error: {error_str}",
    #             "data": {},
    #             "purpose": purpose,
    #             "phone_number": data.get("phone_number"),
    #             "pan": data.get("pan"),
    #             "email": data.get("email")
    #         }
    #         match = re.search(r'(\d{3}) ', error_str)
    #         if match:
    #             code = int(match.group(1))
    #             if code in [400, 403, 404, 405, 413, 415, 418, 500, 503]:
    #                 sms_success, message = OTPService.send_otp(data.get("phone_number"), client_key)
    #                 if sms_success:
    #                     result["status"] = "failure"
    #                     result.update(message)
    #                     result["otp_type"] = "sms"
    #                 else:
    #                     result["error"] = message
    #                 # Update process completion for error cases
    #                 completion_reason = f"Process terminated due to API error (code {code}): {error_str}"
    #                 CibilEnquiryLogService.update_process_completion_log(
    #                     log_instance=log_instance,
    #                     client_key=client_key,
    #                     completion_reason=completion_reason
    #                 )
    #         if "HTTPSConnectionPool" in error_str and "port=443" in error_str:
    #             sms_success, message = OTPService.send_otp(data.get("phone_number"), client_key)
    #             if sms_success:
    #                 result["status"] = "failure"
    #                 result.update(message)
    #                 result["otp_type"] = "sms"
    #             else:
    #                 result["error"] = message
    #             # Update process completion for connection error
    #             completion_reason = f"Process terminated due to connection error: {error_str}"
    #             CibilEnquiryLogService.update_process_completion_log(
    #                 log_instance=log_instance,
    #                 client_key=client_key,
    #                 completion_reason=completion_reason
    #             )
    #         return result

    @staticmethod
    def process_fulfill_offer(data, purpose='application'):
        print('[data in cibil integration service]', data)
        logger.info(f"Processing fulfill offer for purpose: {purpose}")
        # Extract client IPs passed from view
        client_public_ip = data.get('client_public_ip')
        proxy_ips = data.get('proxy_ips')
        # Determine legal copy status
        legal_copy_status = 'Accept' if data.get("legal_copy_status") else 'Decline'
        # Validate required fields for application purpose
        if purpose == 'application':
            required_fields = ["first_name", "last_name", "phone_number", "user_consent", "customer_info", "pan", "email"]
            missing_fields = [field for field in required_fields if not data.get(field)]
            if missing_fields:
                logger.error(f"Missing required fields: {missing_fields}")
                return {
                    "status": "error",
                    "message": f"Missing required fields: {', '.join(missing_fields)}",
                    "data": {}
                }
            # Check for existing customer
            check_result = ExistingCustomerCheckService.is_existing_customer(
                phone_number=data.get("phone_number"),
                pan=data.get("pan"),
                email=data.get("email") or data.get('Email')
            )
            if check_result['code'] != 200:
                logger.error(f"Customer check failed: {check_result['message']}")
                return {
                    "status": "error",
                    "message": check_result['message'],
                    "data": {}
                }
            # Determine client_key based on customer existence
            if check_result['exists']:
                customer = check_result['customer']
                client_key_result = CustomerClientKeyService.get_client_key_by_customer(customer)
                client_key = client_key_result['data']['client_key'] if client_key_result['status'] == 'success' else str(uuid.uuid4())
                logger.info(f"Using client_key {client_key} for existing customer {customer.customer_id}")
                # Check for fresh assets (within 30 days)
                existing_assets = CustomerCibilAssets.objects.filter(customer=customer).order_by('-created_at').first()
                if existing_assets and (timezone.now() - existing_assets.created_at).days <= 30:
                    logger.info(f"Found fresh assets for customer {customer.customer_id}, skipping fulfill offer and sending custom OTP")
                    sms_success, message = OTPService.send_otp(data.get("phone_number"), client_key)
                    result = {
                        "status": "success",
                        "client_key": client_key,
                        "message": "Fresh assets found, custom OTP sent for verification",
                        "purpose": purpose,
                        "phone_number": data.get("phone_number"),
                        "pan": data.get("pan"),
                        "email": data.get("email"),
                        "otp_type": "sms"
                    }
                    if sms_success:
                        result.update(message)
                    else:
                        result["error"] = message
                    logger.info(f"Custom OTP sent for client_key: {client_key}, result: {result}")
                    return result
            else:
                customer = None
                client_key = str(uuid.uuid4())
                logger.info(f"New customer, generated client_key: {client_key}")
        try:
            start_time = datetime.now()
            log_instance = CibilEnquiryLogService.create_enquiry_log(
                start_time=start_time,
                phone_number=data.get("phone_number"),
                customer_id=getattr(customer, 'customer_id', None),
                client_key=client_key,
                client_public_ip=client_public_ip,
                proxy_ips=proxy_ips,
                purpose=purpose
            )
            # Use customer_info directly from FulfillDataService
            customer_info = data.get("customer_info")
        
            payload = {
                "FulfillOfferRequest": {
                    "ProductConfigurationId": "INSTAEMI01",
                    "SiteName": "WealthhuntIn",
                    "AccountName": "GCVD_WealthhuntIn",
                    "AccountCode": "R0NWRF9XZWFsdGhodW50",
                    "ClientKey": client_key,
                    "RequestKey": client_key,
                    "PartnerCustomerId": client_key,
                    "CustomerInfo": customer_info,
                    "LegalCopyStatus": legal_copy_status,
                    "UserConsentForDataSharing": str(data.get("user_consent")).lower()
                }
            }
            print(payload, 'payload in the cibil integration service for fulfill offer')
            api_client = ApiClient()
            logger.debug(f"Sending fulfill offer payload: {payload}")
            
            # Isolate the API request to handle client preparation (request) failures specifically
            try:
                response = api_client.make_request(
                    endpoint="/consumer/dtc/v4/fulfilloffer",
                    method="POST",
                    json_data=payload
                )
            except Exception as request_err:
                error_str = str(request_err)
                logger.error(f"CIBIL fulfill offer request error (client preparation failed): {error_str}", exc_info=True)
                # Stop fulfill offer and update logger model
                completion_reason = f"Process terminated due to fulfill offer API request failure (client preparation failed): {error_str}"
                CibilEnquiryLogService.update_process_completion_log(
                    log_instance=log_instance,
                    client_key=client_key,
                    completion_reason=completion_reason
                )
                # Send custom OTP
                sms_success, message = OTPService.send_otp(data.get("phone_number"), client_key)
                result = {
                    "status": "failure",
                    "client_key": client_key,
                    "message": f"CIBIL API request failed (client preparation failed): {error_str}",
                    "data": {},
                    "purpose": purpose,
                    "phone_number": data.get("phone_number"),
                    "pan": data.get("pan"),
                    "email": data.get("email"),
                    "otp_type": "sms"
                }
                if sms_success:
                    result.update(message)
                else:
                    result["error"] = message
                logger.info(f"Custom OTP sent due to client preparation failure for client_key: {client_key}, result: {result}")
                return result
            
            print(f"Raw CIBIL fulfill offer response: {response}")
            fulfill_response = response.get("FulfillOfferResponse", {})
            status_value = fulfill_response.get("ResponseStatus")
            if status_value == 'Success':
                status_value = fulfill_response.get('FulfillOfferSuccess', {}).get('Status')
            if not status_value:
                failure_info = fulfill_response.get("FulfillOfferError", {}).get("Failure", {})
                status_value = failure_info.get("FailureEnum")
            if not status_value:
                error_data = fulfill_response.get("FulfillOfferError", {})
                error_message = error_data.get("Message", "No status provided")
                logger.error(f"Missing status in CIBIL response: {response}, error: {error_message}")
                return {
                    "status": "unknown",
                    "client_key": client_key,
                    "message": error_message,
                    "data": response,
                    "purpose": purpose,
                    "phone_number": data.get("phone_number"),
                    "pan": data.get("pan"),
                    "email": data.get("email")
                }
            CibilEnquiryLogService.update_fulfill_offer_response_log(
                log_instance=log_instance,
                client_key=client_key,
                fulfill_offer_status=status_value,
                fulfill_offer_response=response
            )
            print(f"status_value: {status_value}, client_key: {client_key}")
            result = {
                "status": status_value.lower() if status_value else "unknown",
                "client_key": client_key,
                "data": response,
                "purpose": purpose,
                "phone_number": data.get("phone_number"),
                "pan": data.get("pan"),
                "email": data.get("email")
            }
            # New logic: Handle based on status
            if result["status"] in ["no_hit", "failure"]:
                # Update process completion for no_hit or failure
                completion_reason = f"Process terminated due to fulfill offer status: {result['status']}. No further processing required."
                CibilEnquiryLogService.update_process_completion_log(
                    log_instance=log_instance,
                    client_key=client_key,
                    completion_reason=completion_reason
                )
                result["message"] = completion_reason
            elif result["status"] == "success":
                # Fetch and store assets, similar to verify_otp
                try:
                    assets_response = CibilIntegrationService.get_customer_assets(client_key, legal_copy_status)
                    if "error" in assets_response:
                        logger.error(f"Asset fetch failed for client_key {client_key}: {assets_response['error']}")
                        CibilEnquiryLogService.update_assets_retrieval_log(
                            log_instance=log_instance,
                            client_key=client_key,
                            assets_retrieved=False,
                            failure_reason=assets_response['error']
                        )
                        # Update process completion for asset failure
                        completion_reason = f"Process terminated due to asset retrieval failure: {assets_response['error']}"
                        CibilEnquiryLogService.update_process_completion_log(
                            log_instance=log_instance,
                            client_key=client_key,
                            completion_reason=completion_reason
                        )
                        result["message"] = f"Failed to fetch assets: {assets_response['error']}"
                    else:
                        # Store assets in CustomerCibilAssets model
                        print('assets response from get customer assets',assets_response)
                        asset_data = {
                            "customer": str(customer.customer_id) if customer else None,
                            "client_key": str(client_key),
                            "mobile_number": data.get("phone_number"),
                            "cibil_report_data": assets_response
                        }
                        print(f"DEBUG: Preparing to create CustomerCibilAssets with data: {asset_data}")
                        asset_result = CustomerCibilAssetsService.create_cibil_assets(asset_data)
                        if asset_result["status"] == "error":
                            logger.error(f"Failed to store CIBIL assets for client_key {client_key}: {asset_result['message']}")
                            CibilEnquiryLogService.update_assets_retrieval_log(
                                log_instance=log_instance,
                                client_key=client_key,
                                assets_retrieved=False,
                                failure_reason=asset_result['message']
                            )
                            # Update process completion for asset storage failure
                            completion_reason = f"Process terminated due to failure in storing assets: {asset_result['message']}"
                            CibilEnquiryLogService.update_process_completion_log(
                                log_instance=log_instance,
                                client_key=client_key,
                                completion_reason=completion_reason
                            )
                            result["message"] = f"Failed to store assets: {asset_result['message']}"
                        else:
                            CibilEnquiryLogService.update_assets_retrieval_log(
                                log_instance=log_instance,
                                client_key=client_key,
                                assets_retrieved=True
                            )
                            # Update process completion for successful asset retrieval and storage
                            completion_reason = "Process completed successfully: User verified by CIBIL, fulfill offer response success, and assets retrieved and stored."
                            CibilEnquiryLogService.update_process_completion_log(
                                log_instance=log_instance,
                                client_key=client_key,
                                completion_reason=completion_reason
                            )
                            result["message"] = "Assets retrieved and stored successfully"
                except Exception as asset_err:
                    logger.error(f"Error retrieving assets for client_key {client_key}: {str(asset_err)}")
                    CibilEnquiryLogService.update_assets_retrieval_log(
                        log_instance=log_instance,
                        client_key=client_key,
                        assets_retrieved=False,
                        failure_reason=str(asset_err)
                    )
                    # Update process completion for exception in assets
                    completion_reason = f"Process terminated due to error in asset retrieval: {str(asset_err)}"
                    CibilEnquiryLogService.update_process_completion_log(
                        log_instance=log_instance,
                        client_key=client_key,
                        completion_reason=completion_reason
                    )
                    result["message"] = f"Error retrieving assets: {str(asset_err)}"
            if result["status"] in ["success", "failure", "no_hit", "site_not_found"]:
                sms_success, message = OTPService.send_otp(data.get("phone_number"), client_key)
                if sms_success:
                    result.update(message)
                    result["otp_type"] = "sms"
                else:
                    result["error"] = message
                logger.info(f"Status is {status_value}, custom OTP sent for client_key: {client_key}")
            elif result["status"] in ["inprogress", "pending"]:
                logger.info(f"Status is {status_value}, fetching authentication questions for client_key: {client_key}")
                auth_response = CibilIntegrationService.get_authentication_questions(client_key)
                result["auth_questions"] = auth_response
                result["otp_type"] = "cibil"
            return result
        except Exception as e:
            error_str = str(e)
            logger.error(f"CIBIL fulfill offer error: {error_str}", exc_info=True)
            result = {
                "status": "error",
                "client_key": client_key,
                "message": f"CIBIL API error: {error_str}",
                "data": {},
                "purpose": purpose,
                "phone_number": data.get("phone_number"),
                "pan": data.get("pan"),
                "email": data.get("email")
            }
            match = re.search(r'(\d{3}) ', error_str)
            if match:
                code = int(match.group(1))
                if code in [400, 403, 404, 405, 413, 415, 418, 500, 503, 525]:  # Added 525
                    sms_success, message = OTPService.send_otp(data.get("phone_number"), client_key)
                    if sms_success:
                        result["status"] = "failure"
                        result.update(message)
                        result["otp_type"] = "sms"
                    else:
                        result["error"] = message
                    # Update process completion for error cases
                    completion_reason = f"Process terminated due to API error (code {code}): {error_str}"
                    CibilEnquiryLogService.update_process_completion_log(
                        log_instance=log_instance,
                        client_key=client_key,
                        completion_reason=completion_reason
                    )
            if "HTTPSConnectionPool" in error_str and "port=443" in error_str:
                sms_success, message = OTPService.send_otp(data.get("phone_number"), client_key)
                if sms_success:
                    result["status"] = "failure"
                    result.update(message)
                    result["otp_type"] = "sms"
                else:
                    result["error"] = message
                # Update process completion for connection error
                completion_reason = f"Process terminated due to connection error: {error_str}"
                CibilEnquiryLogService.update_process_completion_log(
                    log_instance=log_instance,
                    client_key=client_key,
                    completion_reason=completion_reason
                )
            return result
    
    
    @staticmethod
    def get_previous_token_level(history):
        """
        Determine the previous token level based on submitted fields in history.
        """
        if history.pan and history.dob and history.street_address and history.city and history.pincode and history.region_code and history.email and history.gender:
            return 6
        if history.pan and history.dob:
            return 4
        if history.pan:
            return 3
        if history.first_name and history.last_name and history.mobile_number:
            return 2
        return None

    
    @staticmethod
    def handle_token_level_2(data, client_key, phone_number):
        print(client_key,'client_key in the token level 2')
        """
        Handle logic for token level 2: retrieves fields from history or data, and calls FulfillOffer.
        """
        try:
            history = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)
            first_name = history.first_name or data.get("first_name")
            last_name = history.last_name or data.get("last_name")
            phone_number = history.mobile_number or data.get("phone_number")
            print(f"DEBUG: Retrieved fields: first_name={first_name}, last_name={last_name}, phone_number={phone_number}")
        except CustomerCibilCheckHistory.DoesNotExist:
            print(f"DEBUG: No CustomerCibilCheckHistory found for client_key {client_key}")
            return {
                "status": "error",
                "client_key": client_key,
                "message": "No history record found for provided client_key",
                "data": {}
            }

        missing_fields = []
        if not first_name:
            missing_fields.append("first_name")
        if not last_name:
            missing_fields.append("last_name")
        if not phone_number:
            missing_fields.append("phone_number")
        if missing_fields:
            print(f"DEBUG: Missing required fields for token_level 2: {missing_fields}")
            return {
                "status": "error",
                "client_key": client_key,
                "message": f"Missing required fields for token_level 2: {', '.join(missing_fields)}",
                "data": {}
            }

        customer_info = {
            "Name": {
                "Forename": first_name,
                "Surname": last_name
            },
            "PhoneNumber": {
                "Number": phone_number
            }
        }
        print(f"DEBUG: CustomerInfo for token_level 2: {customer_info}")
        return CibilIntegrationService.process_fulfill_offer_for_credit_score(data, client_key, customer_info)

    
    @staticmethod
    def handle_token_level_3(data, client_key, phone_number):
        """
        Handle logic for token level 3: requires pan from data, retrieves other fields from history.
        """
        pan = data.get("pan")
        if not pan:
            print(f"DEBUG: Missing required fields for token_level 3: ['pan']")
            return {
                "status": "error",
                "client_key": client_key,
                "message": "Missing required fields for token_level 3: pan",
                "data": {}
            }

        try:
            history = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)
            first_name = history.first_name
            last_name = history.last_name
            phone_number = history.mobile_number
            print(f"DEBUG: Retrieved previous fields: first_name={first_name}, last_name={last_name}, phone_number={phone_number}")
        except CustomerCibilCheckHistory.DoesNotExist:
            print(f"DEBUG: No CustomerCibilCheckHistory found for client_key {client_key}")
            return {
                "status": "error",
                "client_key": client_key,
                "message": "No history record found for provided client_key",
                "data": {}
            }

        if not first_name or not last_name or not phone_number:
            print(f"DEBUG: Missing base fields in history for token_level 3")
            return {
                "status": "error",
                "client_key": client_key,
                "message": "Missing base fields in history for token_level 3",
                "data": {}
            }

        customer_info = {
            "Name": {
                "Forename": first_name,
                "Surname": last_name
            },
            "PhoneNumber": {
                "Number": phone_number
            },
            "IdentificationNumber": {
                "IdentifierName": "TaxId",
                "Id": pan
            }
        }
        print(f"DEBUG: CustomerInfo for token_level 3: {customer_info}")
        return CibilIntegrationService.process_fulfill_offer_for_credit_score(data, client_key, customer_info)



    @staticmethod
    def handle_token_level_4(data, client_key, phone_number):
        """
        Handle logic for token level 4: requires dob from data, retrieves other fields from history.
        """
        date_of_birth = data.get("dob")
        if not date_of_birth:
            print(f"DEBUG: Missing required fields for token_level 4: ['dob']")
            return {
                "status": "error",
                "client_key": client_key,
                "message": "Missing required fields for token_level 4: dob",
                "data": {}
            }

        try:
            history = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)
            first_name = history.first_name
            last_name = history.last_name
            phone_number = history.mobile_number
            pan = history.pan
            print(f"DEBUG: Retrieved previous fields: first_name={first_name}, last_name={last_name}, phone_number={phone_number}, pan={pan}")
        except CustomerCibilCheckHistory.DoesNotExist:
            print(f"DEBUG: No CustomerCibilCheckHistory found for client_key {client_key}")
            return {
                "status": "error",
                "client_key": client_key,
                "message": "No history record found for provided client_key",
                "data": {}
            }

        if not first_name or not last_name or not phone_number or not pan:
            print(f"DEBUG: Missing base fields in history for token_level 4")
            return {
                "status": "error",
                "client_key": client_key,
                "message": "Missing base fields in history for token_level 4",
                "data": {}
            }

        customer_info = {
            "Name": {
                "Forename": first_name,
                "Surname": last_name
            },
            "PhoneNumber": {
                "Number": phone_number
            },
            "IdentificationNumber": {
                "IdentifierName": "TaxId",
                "Id": pan
            },
            "DateOfBirth": date_of_birth  # Already a string from data.get("dob")
        }
        print(f"DEBUG: CustomerInfo for token_level 4: {customer_info}")
        return CibilIntegrationService.process_fulfill_offer_for_credit_score(data, client_key, customer_info)

    @staticmethod
    def handle_token_level_6(data, client_key, phone_number):
        """
        Handle logic for token level 6: requires street_address, city, postal_code, region, email, gender from data, retrieves other fields from history.
        """
        street_address = data.get("street_address")
        city = data.get("city")
        postal_code = data.get("pincode")
        region = data.get("region_code")
        email = data.get("email")
        gender = data.get("gender")

        missing_fields = []
        if not street_address: missing_fields.append("street_address")
        if not city: missing_fields.append("city")
        if not postal_code: missing_fields.append("postal_code")
        if not region: missing_fields.append("region")
        if not email: missing_fields.append("email")
        if not gender: missing_fields.append("gender")
        if gender == 'male':
            gender = 'Male'
        if missing_fields:
            print(f"DEBUG: Missing required fields for token_level 6: {missing_fields}")
            return {
                "status": "error",
                "client_key": client_key,
                "message": f"Missing required fields for token_level 6: {', '.join(missing_fields)}",
                "data": {}
            }

        try:
            history = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)
            first_name = history.first_name
            last_name = history.last_name
            phone_number = history.mobile_number
            pan = history.pan
            date_of_birth = history.dob
            print(f"DEBUG: Retrieved previous fields: first_name={first_name}, last_name={last_name}, phone_number={phone_number}, pan={pan}, date_of_birth={date_of_birth}")
        except CustomerCibilCheckHistory.DoesNotExist:
            print(f"DEBUG: No CustomerCibilCheckHistory found for client_key {client_key}")
            return {
                "status": "error",
                "client_key": client_key,
                "message": "No history record found for provided client_key",
                "data": {}
            }

        if not first_name or not last_name or not phone_number or not pan or not date_of_birth:
            print(f"DEBUG: Missing base fields in history for token_level 6")
            return {
                "status": "error",
                "client_key": client_key,
                "message": "Missing base fields in history for token_level 6",
                "data": {}
            }

        # Convert date_of_birth to string if it is a datetime.date object
        if isinstance(date_of_birth, date):
            date_of_birth = date_of_birth.strftime("%Y-%m-%d")

        customer_info = {
            "Name": {
                "Forename": first_name,
                "Surname": last_name
            },
            "PhoneNumber": {
                "Number": phone_number
            },
            "IdentificationNumber": {
                "IdentifierName": "TaxId",
                "Id": pan
            },
            "DateOfBirth": date_of_birth,
            "Address": {
                "StreetAddress": street_address,
                "City": city,
                "PostalCode": postal_code,
                "Region": region
            },
            "Email": email,
            "Gender": gender
        }
        print(f"DEBUG: CustomerInfo for token_level 6: {customer_info}")
        return CibilIntegrationService.process_fulfill_offer_for_credit_score(data, client_key, customer_info)



    @staticmethod
    def process_fulfill_offer_for_credit_score(data, client_key, customer_info):
        """
        Process FulfillOffer API call with the provided customer_info.
        """
        legal_copy_status = 'Accept' if data.get("legal_copy_status", False) else 'Decline'
        print(f"DEBUG: Legal copy status: {legal_copy_status}")
        token_level = data.get("token_level", 2)
        required_fields_by_level = {
            2: ["first_name", "last_name", "phone_number"],
            3: ["pan"],
            4: ["date_of_birth"],
            6: ["street_address", "city", "postal_code", "region", "email", "gender"]
        }

        payload = {
            "FulfillOfferRequest": {
                "ProductConfigurationId": "INSTAEMI01",
                "SiteName": "WealthhuntIn",
                "AccountName": "GCVD_WealthhuntIn",
                "AccountCode": "R0NWRF9XZWFsdGhodW50",
                "ClientKey": client_key,
                "RequestKey": client_key,
                "PartnerCustomerId": client_key,
                "CustomerInfo": customer_info,
                "LegalCopyStatus": legal_copy_status,
                "UserConsentForDataSharing": str(data.get("user_consent", False)).lower()
            }
        }
        print(f"DEBUG: FulfillOffer payload: {payload}")

        try:
            api_client = ApiClient()
            print(f"DEBUG: Making API request to /consumer/dtc/v4/fulfilloffer")
            response = api_client.make_request(
                endpoint="/consumer/dtc/v4/fulfilloffer",
                method="POST",
                json_data=payload
            )
            print(f"DEBUG: Raw CIBIL fulfill offer response: {response}")

            fulfill_response = response.get("FulfillOfferResponse", {})
            print(f"DEBUG: FulfillOfferResponse: {fulfill_response}")
            
            if fulfill_response.get('ResponseStatus') == 'Success':
                status = fulfill_response.get("FulfillOfferSuccess", {}).get("Status")
                print(f"DEBUG: Status from response: {status}")

                # Store assets in CustomerCibilAssets model only if status is Success
                if status == "Success":
                    existing_history = CustomerCibilCheckHistory.objects.filter(customer_cibil_check_history_id=client_key).first()
                    asset_data = {
                        "customer_id": str(existing_history.customer_id.customer_id) if existing_history and existing_history.customer_id else None,
                        "client_key": client_key,
                        "mobile_number": existing_history.mobile_number if existing_history else data.get("phone_number"),
                        "cibil_report_data": response
                    }
                    print(f"DEBUG: Preparing to create CustomerCibilAssets with data: {asset_data}")
                    asset_result = CustomerCibilAssetsService.create_cibil_assets(asset_data)
                    if asset_result["status"] == "error":
                        print(f"DEBUG: Error storing assets for phone_number {data.get('phone_number')}: {asset_result['message']}")
                        return {
                            "status": "partial_success",
                            "message": "FulfillOffer succeeded but failed to store assets",
                            "client_key": client_key,
                            "data": response,
                            "asset_storage_error": asset_result["message"]
                        }
            else:
                failure_info = fulfill_response.get("FulfillOfferError", {}).get("Failure", {})
                status = failure_info.get("FailureEnum")
                print(f"DEBUG: Status from response: {status}")

            if not status:
                error_data = fulfill_response.get("FulfillOfferError", {})
                error_message = error_data.get("Message", "No status provided")
                print(f"DEBUG: Missing status, error message: {error_message}")
                return {
                    "status": "unknown",
                    "client_key": client_key,
                    "message": error_message,
                    "data": response
                }

            result = {
                "status": status.lower() if status else "unknown",
                "client_key": client_key,
                "data": response
            }
            print(f"DEBUG: Initial result: {result}")

            if result["status"] in ["inprogress", "pending"]:
                print(f"DEBUG: Status is {status}, calling get_authentication_questions for client_key: {client_key}")
                auth_response = CibilIntegrationService.get_authentication_questions(client_key)
                print(f"DEBUG: Authentication questions response: {auth_response}")
                result["auth_questions"] = auth_response
                result["otp_type"] = "cibil"

            if result["status"] in ["no_hit", "failure"] and token_level < 6:
                if token_level == 2:
                    next_level = 3
                    additional_fields = ["pan"]
                elif token_level == 3:
                    next_level = 4
                    additional_fields = ["date_of_birth"]
                elif token_level == 4:
                    next_level = 6
                    additional_fields = ["street_address", "city", "postal_code", "region", "email", "gender"]
                print(f"DEBUG: {result['status'].capitalize()} detected, escalating to token_level {next_level}, additional fields: {additional_fields}")
                return {
                    f"{token_level}-token_verification_response": {
                        "result": result,
                        f"required_fields_for_{next_level}-token": additional_fields
                    }
                }

            print(f"DEBUG: Final FulfillOffer API response: {result}")
            return result

        except Exception as e:
            error_str = str(e)
            print(f"DEBUG: Exception in process_fulfill_offer: {error_str}")
            print(f"DEBUG: Stack trace: {traceback.format_exc()}")
            match = re.search(r'(\d{3}) ', error_str)
            result = {
                "status": "error",
                "client_key": client_key,
                "message": f"CIBIL API error: {error_str}",
                "data": {}
            }
            if match:
                code = int(match.group(1))
                if code in [400, 403, 404, 405, 413, 415, 418, 500, 503]:
                    result["status"] = "failure"
                    result["message"] = f"No OTP sent for credit_score purpose, proceed with {token_level + 1}-token verification"
                    if token_level < 6:
                        if token_level == 2:
                            next_level = 3
                            additional_fields = ["pan"]
                        elif token_level == 3:
                            next_level = 4
                            additional_fields = ["date_of_birth"]
                        elif token_level == 4:
                            next_level = 6
                            additional_fields = ["street_address", "city", "postal_code", "region", "email", "gender"]
                        result[f"required_fields_for_{next_level}-token"] = additional_fields
            return result
   
    @staticmethod
    def process_credit_score_fulfill_offer(data, process_without_token=False):
        """
        Original token-level flow is untouched.
        New flag transparently routes to the straight 6-token path.
        """
        if process_without_token:
            print(f"DEBUG: Starting process_credit_score_with out token level")
            return CibilIntegrationService._credit_score_no_token_level(data)

        # ---- everything below this line is the existing code ----
        

        print(f"DEBUG: Starting process_credit_score_fulfill_offer with client_key: {data.get('client_key', 'None')}")
        print(f"DEBUG: Input data: {data}")

        phone_number = data.get("phone_number")
        client_key = data.get("client_key")
        is_verified = data.get("is_verified", False)

        existing_history = None

        # If client_key is provided, use it directly; otherwise, check for existing history by phone_number
        if client_key:
            print(f"DEBUG: Using provided client_key: {client_key}")
            try:
                existing_history = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)
                print(f"DEBUG: Found existing history for client_key: {client_key}")
            except CustomerCibilCheckHistory.DoesNotExist:
                print(f"DEBUG: No existing history found for client_key: {client_key}")
                return {
                    "status": "error",
                    "client_key": client_key,
                    "message": "No history record found for provided client_key",
                    "data": {}
                }
        else:
            if phone_number:
                existing_history = CustomerCibilCheckHistory.objects.filter(mobile_number=phone_number).order_by('-created_at').first()
                if existing_history:
                    client_key = str(existing_history.customer_cibil_check_history_id)
                    print(f"DEBUG: Using existing client_key (history_id) {client_key} for phone_number {phone_number}")
                else:
                    client_key = str(uuid.uuid4())
                    print(f"DEBUG: New customer, generated client_key (history_id): {client_key}")
            else:
                client_key = str(uuid.uuid4())
                print(f"DEBUG: No phone_number or client_key provided, generated client_key: {client_key}")

        # If is_verified is False, proceed with original token level routing
        if not is_verified:
            token_level = int(data.get("token_level", 2))
            # Create or update history record
            history_data = CustomerCibilCheckHistoryService.prepare_history_data(data, client_key)
            if existing_history:
                print(f"DEBUG: Updating existing CustomerCibilCheckHistory for client_key {client_key}")
                result = CustomerCibilCheckHistoryService.update_history(client_key, history_data)
                if result["status"] == "error":
                    print(f"DEBUG: Failed to update CustomerCibilCheckHistory: {result['message']}")
                    return result
                print(f"DEBUG: Updated CustomerCibilCheckHistory record with ID {client_key}")
                existing_history = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)
            else:
                result = CustomerCibilCheckHistoryService.create_history(history_data)
                if result["status"] == "error":
                    print(f"DEBUG: Failed to create CustomerCibilCheckHistory: {result['message']}")
                    return result
                print(f"DEBUG: Created CustomerCibilCheckHistory record with ID {client_key}")
                existing_history = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)

            # Use history's phone_number if not provided
            if phone_number is None and existing_history:
                phone_number = existing_history.mobile_number

            # Route to appropriate helper function based on token level
            if token_level == 2:
                return CibilIntegrationService.handle_token_level_2(data, client_key, phone_number)
            elif token_level == 3:
                return CibilIntegrationService.handle_token_level_3(data, client_key, phone_number)
            elif token_level == 4:
                return CibilIntegrationService.handle_token_level_4(data, client_key, phone_number)
            elif token_level == 6:
                return CibilIntegrationService.handle_token_level_6(data, client_key, phone_number)
            else:
                print(f"DEBUG: Invalid token_level: {token_level}")
                return {
                    "status": "error",
                    "client_key": client_key,
                    "message": f"Invalid token_level: {token_level}",
                    "data": {}
                }

        # If is_verified is True, proceed with user creation/linking
        # Update history record with provided data
        history_data = CustomerCibilCheckHistoryService.prepare_history_data(data, client_key)
        if existing_history:
            print(f"DEBUG: Updating existing CustomerCibilCheckHistory for client_key {client_key}")
            result = CustomerCibilCheckHistoryService.update_history(client_key, history_data)
            if result["status"] == "error":
                print(f"DEBUG: Failed to update CustomerCibilCheckHistory: {result['message']}")
                return result
            print(f"DEBUG: Updated CustomerCibilCheckHistory record with ID {client_key}")
            existing_history = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)
        else:
            result = CustomerCibilCheckHistoryService.create_history(history_data)
            if result["status"] == "error":
                print(f"DEBUG: Failed to create CustomerCibilCheckHistory: {result['message']}")
                return result
            print(f"DEBUG: Created CustomerCibilCheckHistory record with ID {client_key}")
            existing_history = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)

        # Use history's phone_number if not provided
        if phone_number is None and existing_history:
            phone_number = existing_history.mobile_number

        # Check if all required fields for token level 6 are present
        required_fields_level_6 = [
            "first_name", "last_name", "mobile_number", "pan", "dob",
            "street_address", "city", "pincode", "region_code", "email", "gender"
        ]
        missing_fields = [f for f in required_fields_level_6 if not getattr(existing_history, f, None)]
        if missing_fields:
            print(f"DEBUG: Missing required fields for client_key {client_key}: {missing_fields}")
            return {
                "status": "error",
                "client_key": client_key,
                "message": f"Missing required fields for full verification: {', '.join(missing_fields)}",
                "data": {}
            }

        # All required fields are present, proceed with user creation/linking
        legal_copy_status = 'Accept' if data.get("legal_copy_status", False) else 'Decline'

        # Check for existing customer
        check_result = ExistingCustomerCheckService.is_existing_customer(
            phone_number=phone_number,
            pan=data.get('pan'),
            email=data.get('email')
        )
        if check_result['code'] != 200:
            print(f"DEBUG: Customer check failed for client_key {client_key}: {check_result['message']}")
            return {
                "status": "error",
                "message": check_result['message']
            }

        # Handle user creation or linking
        if check_result['exists']:
            user = check_result['customer'].custom_user_id
            print(f"DEBUG: Existing user found for client_key {client_key}: {user.Customuser_id}")
        else:
            register_data = UserUtilityService._prepare_register_data(data, 'credit_score', history_id=client_key)
            if "error" in register_data:
                print(f"DEBUG: Error preparing register data for client_key {client_key}: {register_data['error']}")
                return {
                    "status": "error",
                    "message": register_data["error"]
                }

            user_creation_result = UserUtilityService._create_new_user(register_data)
            if isinstance(user_creation_result, dict) and "error" in user_creation_result:
                print(f"DEBUG: User creation failed for client_key {client_key}: {user_creation_result['error']}")
                return {
                    "status": "error",
                    "message": user_creation_result["error"]
                }

            user = user_creation_result
            print(f"DEBUG: New user created successfully: {user.Customuser_id}")

            # Send login credentials
            password = register_data.get('password', "123456")
            UserUtilityService._send_login_credentials(user, password)

        # Link user to model
        link_result = UserUtilityService._link_user_to_model(client_key, user, 'credit_score')
        if not link_result["success"]:
            print(f"DEBUG: Failed to link user to model for client_key {client_key}: {link_result['message']}")
            return {
                "status": "error",
                "message": link_result["message"]
            }

        customer = Customer.objects.get(custom_user_id=user.Customuser_id)
        junction_data = {
            "customer": customer.customer_id,
            "client_key": client_key,
            "source": 'credit_score',
            "status": "active"
        }
        print(f"DEBUG: Preparing to create client key junction with data: {junction_data}")
        junction_result = CustomerClientKeyService.create_client_key(junction_data)
        if junction_result["status"] == "error":
            print(f"DEBUG: Failed to create client key junction for client_key {client_key}: {junction_result['message']}")
            return {
                "status": "error",
                "message": f"Failed to link customer to client key: {junction_result['message']}"
            }
        print(f"DEBUG: Successfully created client key junction for client_key {client_key}")

        # Fetch and store assets
        assets_response = CibilIntegrationService.get_customer_assets(client_key, legal_copy_status)
        if "error" in assets_response:
            print(f"DEBUG: Asset fetch failed for client_key {client_key}: {assets_response['error']}")
            return {
                "status": "error",
                "message": "Failed to fetch assets"
            }

        asset_data = {
            "customer": str(customer.customer_id),
            "client_key": str(client_key),
            "mobile_number": phone_number,
            "cibil_report_data": assets_response
        }
        print(f"DEBUG: Preparing to create CustomerCibilAssets with data: {asset_data}")
        asset_result = CustomerCibilAssetsService.create_cibil_assets(asset_data)
        if asset_result["status"] == "error":
            print(f"DEBUG: Failed to store CIBIL assets for client_key {client_key}: {asset_result['message']}")
            return {
                "status": "success",
                "message": "User linked and junction created, but failed to store assets",
                "asset_storage_error": asset_result["message"]
            }

        # Extract score
        try:
            
            true_link_report = (
                assets_response
                .get('GetCustomerAssetsResponse', {})
                .get('GetCustomerAssetsSuccess', {})
                .get('Asset', {})
                .get('TrueLinkCreditReport', {})
            )
            borrower_data = true_link_report.get('Borrower') or true_link_report.get('ns7:Borrower', {})
            score_data = borrower_data.get('CreditScore') or borrower_data.get('ns7:CreditScore', {})
            score = score_data.get('riskScore') if score_data.get('riskScore') else None
            if not score:
                print(f"DEBUG: No riskScore found in CreditScore for client_key {client_key}")
        except Exception as e:
            print(f"DEBUG: Failed to extract riskScore for client_key {client_key}: {str(e)}")
            score = None


        # Get report URL
        token_result = CibilWebTokenService.get_report_url(client_key)
        if token_result['status'] != 'success':
            print(f"DEBUG: Token service error for client_key {client_key}: {token_result['message']}")
            return {
                "status": "error",
                "message": token_result["message"]
            }

        response_data = {
            "status": "success",
            "message": "User linked, junction created, assets fetched and stored successfully",
            "client_key": client_key,
            "score": score,
            "report_url": token_result['report_url'],
            "purpose": "credit_score"
        }

        print(f"DEBUG: Final response for client_key {client_key}: {response_data}")
        return response_data
    
    
    
    
    @staticmethod
    def _credit_score_no_token_level(data: dict) -> dict:
        """
        Straight 6-token fulfil-offer flow without any level escalation.
        Returns the same shape the front-end already expects.
        """
        print(f"DEBUG: Starting _credit_score_no_token_level with data: {data}")
        
        purpose = "credit_score"
        client_public_ip = data.get('client_public_ip')
        proxy_ips = data.get('proxy_ips')
        print(f"DEBUG: Purpose: {purpose}, Client Public IP: {client_public_ip}, Proxy IPs: {proxy_ips}")

        if data.get('process_alternative_mobile_fulfill_offer') and data.get('client_key') and data.get('phone_number'):
            client_key = data.get('client_key')
            new_phone = data.get('phone_number')
            print(f"DEBUG: Processing alternative mobile fulfill offer with client_key: {client_key}, new_phone: {new_phone}")
            try:
                history_instance = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)
                print(f"DEBUG: Found history instance for client_key: {client_key}")
                history_instance.mobile_number = new_phone
                pan = history_instance.pan if history_instance.pan else None
                email = history_instance.email if history_instance.email else None
                print(f"DEBUG: Checking existing customer for new_phone={new_phone}, pan={pan}, email={email}")
                check_result = ExistingCustomerCheckService.is_existing_customer(
                    phone_number=new_phone,
                    pan=pan,
                    email=email
                )
                print(f"DEBUG: Customer check result for alternative mobile: exists={check_result['exists']}, message={check_result['message']}, code={check_result['code']}")
                if check_result['code'] == 400 and 'PAN mismatch' in check_result['message']:
                    print(f"DEBUG: PAN mismatch detected for alternative mobile: {check_result['message']}")
                    return {
                        "status": "error",
                        "message": check_result['message']
                    }
                customer = check_result['customer'] if check_result['exists'] else None
                customer_id = getattr(customer, 'customer_id', None)
                if customer_id:
                    customer = Customer.objects.get(customer_id=customer_id)
                    print(f"DEBUG: Assigning customer_id={customer_id} to history for client_key={client_key}")
                history_instance.customer_id = customer
                history_instance.save()
                print(f"DEBUG: Updated mobile_number to {new_phone} and customer_id={customer_id} for client_key: {client_key}")

                # Fetch required fields from updated history
                phone = history_instance.mobile_number
                email = history_instance.email
                pan = history_instance.pan
                dob = history_instance.dob
                gender = history_instance.gender
                first_name = history_instance.first_name
                last_name = history_instance.last_name
                address = history_instance.street_address
                city = history_instance.city
                pincode = history_instance.pincode
                region = history_instance.region_code
                legal_copy_status = history_instance.legal_copy_status
                user_consent = history_instance.consent_for_data_sharing
                print(f"DEBUG: Fetched fields from history: phone={phone}, email={email}, pan={pan}, dob={dob}, gender={gender}, first_name={first_name}, last_name={last_name}, address={address}, city={city}, pincode={pincode}, region={region}, legal_copy_status={legal_copy_status}, user_consent={user_consent}")
            except ObjectDoesNotExist:
                print(f"DEBUG: CustomerCibilCheckHistory not found for client_key: {client_key}")
                return {
                    "status": "error",
                    "message": "CIBIL check history not found for provided client key"
                }
        else:
            if not data.get('client_key'):
                phone = data.get("phone_number")
                email = data.get("email")
                pan = data.get("pan")
                dob = data.get("dob")
                gender = data.get("gender")
                first_name = data.get("first_name")
                last_name = data.get("last_name")
                address = data.get("street_address")
                city = data.get("city")
                pincode = data.get("pincode")
                region = data.get("region_code")
                legal_copy_status = data.get("legal_copy_status")
                user_consent = data.get("user_consent")
                print(f"DEBUG: Using provided fields: phone={phone}, email={email}, pan={pan}, dob={dob}, gender={gender}, first_name={first_name}, last_name={last_name}, address={address}, city={city}, pincode={pincode}, region={region}, legal_copy_status={legal_copy_status}, user_consent={user_consent}")

                # Basic mandatory field check
                required = {
                    "phone_number": phone, "email": email, "pan": pan, "dob": dob,
                    "gender": gender, "first_name": first_name, "last_name": last_name,
                    "street_address": address, "city": city, "pincode": pincode, "region_code": region
                }
                missing = [k for k, v in required.items() if not v]
                if missing:
                    print(f"DEBUG: Missing mandatory fields: {missing}")
                    return {
                        "status": "error",
                        "message": f"Missing mandatory 6-token fields: {', '.join(missing)}"
                    }

        # Check for existing customer (for non-alternative mobile flow)
        print(f"DEBUG: Checking for existing customer with phone={phone}, pan={pan}, email={email}")
        check_result = ExistingCustomerCheckService.is_existing_customer(
            phone_number=phone,
            pan=pan,
            email=email
        )
        print(f"DEBUG: Customer check result: exists={check_result['exists']}, message={check_result['message']}, code={check_result['code']}")
        if check_result['code'] == 400:
            print(f"DEBUG: PAN mismatch detected: {check_result['message']}")
            return {
                "status": "error",
                "message": check_result['message']
            }
        customer = check_result['customer'] if check_result['exists'] else None
        customer_id = getattr(customer, 'customer_id', None)
        print(f"DEBUG: Customer ID: {customer_id}")

        # Create / update history
        client_key = data.get("client_key") or str(uuid.uuid4())
        print(f"DEBUG: Using client_key: {client_key}")
        hist_data = CustomerCibilCheckHistoryService.prepare_history_data(data, client_key)
        print(f"DEBUG: Prepared history data: {hist_data}")
        if CustomerCibilCheckHistory.objects.filter(customer_cibil_check_history_id=client_key).exists():
            print(f"DEBUG: Updating existing history for client_key: {client_key}")
            CustomerCibilCheckHistoryService.update_history(client_key, hist_data)
        else:
            print(f"DEBUG: Creating new history for client_key: {client_key}")
            CustomerCibilCheckHistoryService.create_history(hist_data)

        # Create enquiry log
        start_time = datetime.now()
        print(f"DEBUG: Creating enquiry log at {start_time}")
        log_instance = CibilEnquiryLogService.create_enquiry_log(
            start_time=start_time,
            phone_number=phone,
            customer_id=customer_id,
            client_key=client_key,
            client_public_ip=client_public_ip,
            proxy_ips=proxy_ips,
            purpose=purpose
        )
        print(f"DEBUG: Enquiry log created: {log_instance.cibil_enquiry_log_id if log_instance else 'None'}")

        # Build customerInfo
        if isinstance(dob, date):
            dob = dob.strftime("%Y-%m-%d")
        customer_info = {
            "Name": {"Forename": first_name, "Surname": last_name},
            "PhoneNumber": {"Number": phone},
            "IdentificationNumber": {"IdentifierName": "TaxId", "Id": pan},
            "DateOfBirth": dob,
            "Address": {"StreetAddress": address, "City": city, "PostalCode": pincode, "Region": region},
            "Email": email,
            "Gender": gender.capitalize() if gender.lower() in ("male", "female") else gender
        }
        print(f"DEBUG: Built customer_info: {customer_info}")

        # Call fulfil-offer
        legal = "Accept" if legal_copy_status else "Decline"
        user_consent_value = str(user_consent).lower() if user_consent is not None else "false"
        payload = {
            "FulfillOfferRequest": {
                "ProductConfigurationId": "INSTAEMI01",
                "SiteName": "WealthhuntIn",
                "AccountName": "GCVD_WealthhuntIn",
                "AccountCode": "R0NWRF9XZWFsdGhodW50",
                "ClientKey": client_key,
                "RequestKey": client_key,
                "PartnerCustomerId": client_key,
                "CustomerInfo": customer_info,
                "LegalCopyStatus": legal,
                "UserConsentForDataSharing": user_consent_value
            }
        }
        print(f"DEBUG: Fulfill offer payload: {payload}")
        api_client = ApiClient()
        try:
            print(f"DEBUG: Making fulfill offer request to /consumer/dtc/v4/fulfilloffer")
            resp = api_client.make_request(
                endpoint="/consumer/dtc/v4/fulfilloffer",
                method="POST",
                json_data=payload
            )
            print(f"DEBUG: Fulfill offer response: {resp}")
        except Exception as e:
            print(f"DEBUG: CIBIL API error: {str(e)}")
            completion_reason = f"Process terminated due to CIBIL API error: {str(e)}"
            CibilEnquiryLogService.update_process_completion_log(
                log_instance=log_instance,
                client_key=client_key,
                completion_reason=completion_reason
            )
            print(f"DEBUG: Updated process completion log with reason: {completion_reason}")
            return {"status": "error", "message": f"CIBIL API error: {e}"}

        # Parse status
        fulfill = resp.get("FulfillOfferResponse", {})
        status = None
        if fulfill.get("ResponseStatus") == "Success":
            status = fulfill.get("FulfillOfferSuccess", {}).get("Status")
            print(f"DEBUG: Fulfill offer response status: Success, Status: {status}")
        else:
            status = fulfill.get("FulfillOfferError", {}).get("Failure", {}).get("FailureEnum")
            print(f"DEBUG: Fulfill offer response status: Error, FailureEnum: {status}")

        if not status:
            msg = fulfill.get("FulfillOfferError", {}).get("Message", "Unknown error")
            print(f"DEBUG: No status provided in response, error message: {msg}")
            completion_reason = f"Process terminated due to missing status in CIBIL response: {msg}"
            CibilEnquiryLogService.update_process_completion_log(
                log_instance=log_instance,
                client_key=client_key,
                completion_reason=completion_reason
            )
            print(f"DEBUG: Updated process completion log with reason: {completion_reason}")
            return {"status": "unknown", "client_key": client_key, "message": msg, "data": resp}

        # Update fulfill offer response log
        print(f"DEBUG: Updating fulfill offer response log with status: {status}")
        CibilEnquiryLogService.update_fulfill_offer_response_log(
            log_instance=log_instance,
            client_key=client_key,
            fulfill_offer_status=status,
            fulfill_offer_response=resp
        )
        print(f"DEBUG: Fulfill offer response log updated for client_key: {client_key}")

        status = status.lower()
        result = {
            "status": status,
            "client_key": client_key,
            "data": resp,
            "purpose": purpose,
            "phone_number": phone,
            "pan": pan,
            "email": email
        }
        print(f"DEBUG: Initial result: {result}")

        # Handle no_hit or failure
        if status in ("no_hit", "failure", "site_not_found"):
            completion_reason = f"Process terminated due to fulfill offer status: {status}. No further processing required."
            print(f"DEBUG: Status {status}, updating process completion log with reason: {completion_reason}")
            CibilEnquiryLogService.update_process_completion_log(
                log_instance=log_instance,
                client_key=client_key,
                completion_reason=completion_reason
            )
            result["message"] = completion_reason
            print(f"DEBUG: Final result for no_hit/failure: {result}")
            return result

        # Pending / InProgress -> send auth questions
        if status in ("inprogress", "pending"):
            print(f"DEBUG: Status {status}, fetching authentication questions for client_key: {client_key}")
            auth = CibilIntegrationService.get_authentication_questions(client_key)
            if "error" in auth:
                completion_reason = f"Process terminated due to error fetching authentication questions: {auth['error']}"
                print(f"DEBUG: Error fetching auth questions: {auth['error']}")
                CibilEnquiryLogService.update_process_completion_log(
                    log_instance=log_instance,
                    client_key=client_key,
                    completion_reason=completion_reason
                )
                print(f"DEBUG: Updated process completion log with reason: {completion_reason}")
                return {"status": "error", "message": auth["error"]}
            result["auth_questions"] = auth
            result["otp_type"] = "cibil"
            print(f"DEBUG: Final result for inprogress/pending: {result}")
            return result

        # Success -> return as-is
        if status == "success":
            print(f"DEBUG: Status success, returning result: {result}")
            return result

        # Any other unexpected status
        completion_reason = f"Process terminated due to unexpected fulfill offer status: {status}"
        print(f"DEBUG: Unexpected status {status}, updating process completion log with reason: {completion_reason}")
        CibilEnquiryLogService.update_process_completion_log(
            log_instance=log_instance,
            client_key=client_key,
            completion_reason=completion_reason
        )
        print(f"DEBUG: Final result for unexpected status: {result}")
        return result
    
    
   
    @staticmethod
    def get_authentication_questions(client_key):
        print(">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>", "Fetching authentication questions for client_key:", client_key, ">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>")
        try:
            payload = {
                "GetAuthenticationQuestionsRequest": {
                    "SiteName": "WealthhuntIn",
                    "AccountName": "GCVD_WealthhuntIn",
                    "AccountCode": "R0NWRF9XZWFsdGhodW50",
                    "ClientKey": client_key,
                    "RequestKey": client_key,
                    "PartnerCustomerId": client_key
                }
            }
            api_client = ApiClient()
            logger.info(f"Sending get authentication questions payload: {payload}")
            response = api_client.make_request(
                endpoint="/consumer/dtc/v4/GetAuthenticationQuestions",
                method="POST",
                json_data=payload
            )
            logger.info(f"Raw CIBIL authentication questions response: {response}")

            question_data = response.get("GetAuthenticationQuestionsResponse", {})
            success_data = question_data.get("GetAuthenticationQuestionsSuccess", {})
            question_key = success_data.get("question", {}).get("Key")
            answer_key = success_data.get("question", {}).get("AnswerChoice", {}).get("AnswerChoiceId")
            challenge_config_guid = success_data.get("ChallengeConfigGUID")

            if not question_key or not challenge_config_guid:
                error_message = question_data.get("GetAuthenticationQuestionsError", {}).get("Message", "No response data available")
                logger.error(f"Invalid authentication questions response: {response}")
                return {"error": f"CIBIL API error: {error_message}"}

            return {
                "question_key": question_key,
                "answer_key": answer_key,
                "otp_type": "cibil",
                "challenge_config_guid": challenge_config_guid,
                "data": response
            }
        except Exception as e:
            logger.error(f"CIBIL authentication questions error: {str(e)}")
            return {"error": str(e)}

    
    @staticmethod
    def verify_otp(data):
        """
        Verify CIBIL OTP, handle token level verification for credit_score purpose, and update CibilEnquiryLogModel.
        Tracks OTP failure count, updates verification status, and terminates process if max attempts (5) are reached.
        """
        print(f"DEBUG: Verifying CIBIL OTP with data: {data}")
        
        # Extract data
        client_key = data.get('client_key')
        otp = data.get('otp') or data.get('otp_code')
        question_key = data.get('question_key')
        answer_key = data.get('answer_key')
        challenge_config_guid = data.get('challenge_config_guid')
        purpose = data.get('purpose', 'credit_score')
        phone_number = data.get('phone_number')
        pan = data.get('pan')
        legal_copy_status = data.get('legal_copy_status', 'Accept')

        # Fetch phone_number and pan from history if not provided for credit_score
        if purpose == 'credit_score' and not (phone_number and pan):
            try:
                instance = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=client_key)
                phone_number = phone_number or instance.mobile_number
                pan = pan or instance.pan
                print(f"DEBUG: Fetched phone_number {phone_number} and pan {pan} from history for client_key {client_key}")
            except ObjectDoesNotExist:
                print(f"DEBUG: CustomerCibilCheckHistory not found for client_key: {client_key}")
                CibilEnquiryLogService.update_process_completion_log(
                    client_key=client_key,
                    completion_reason="Process terminated: CIBIL check history not found, unable to retrieve customer details."
                )
                return {
                    "status": "error",
                    "message": "CIBIL check history not found, unable to retrieve customer details"
                }

        # Validate required fields
        missing_fields = []
        for field, name in [
            (client_key, "client_key"),
            (otp, "otp"),
            (question_key, "question_key"),
            (answer_key, "answer_key"),
            (challenge_config_guid, "challenge_config_guid")
        ]:
            if not field:
                missing_fields.append(name)
        
        if missing_fields:
            print(f"DEBUG: Missing required fields for client_key {client_key}: {missing_fields}")
            log_instance = CibilEnquiryLogService.update_otp_verification_log(
                client_key=client_key,
                otp_verification_status="pending",
                otp_failure_count=CibilEnquiryLogService.get_failure_count(client_key) + 1,
                otp_failure_response={"reason": f"Missing required fields: {', '.join(missing_fields)}"}
            )
            failure_count = log_instance.otp_failure_count if log_instance else 1
            if failure_count >= 2:
                CibilEnquiryLogService.update_process_completion_log(
                    client_key=client_key,
                    completion_reason="Process terminated: Maximum OTP verification attempts (2) reached."
                )
                return {
                    "status": "error",
                    "message": f"Missing required fields: {', '.join(missing_fields)}. Maximum attempts reached.",
                    "otp_verification_status": "blocked",
                    "failure_count": failure_count,
                    "remaining_attempts": 0
                }
            return {
                "status": "error",
                "message": f"Missing required fields: {', '.join(missing_fields)}",
                "otp_verification_status": "pending",
                "failure_count": failure_count,
                "remaining_attempts": 2 - failure_count
            }

        # Validate OTP format
        if not isinstance(otp, str) or not otp.isdigit() or len(otp) != 6:
            print(f"DEBUG: Invalid OTP format for client_key {client_key}: {otp}")
            log_instance = CibilEnquiryLogService.update_otp_verification_log(
                client_key=client_key,
                otp_verification_status="pending",
                otp_failure_count=CibilEnquiryLogService.get_failure_count(client_key) + 1,
                otp_failure_response={"reason": "Invalid OTP format. Must be a 6-digit number."}
            )
            failure_count = log_instance.otp_failure_count if log_instance else 1
            if failure_count >= 2:
                CibilEnquiryLogService.update_process_completion_log(
                    client_key=client_key,
                    completion_reason="Process terminated: Maximum OTP verification attempts (2) reached."
                )
                return {
                    "status": "error",
                    "message": "Invalid OTP format. Maximum attempts reached.",
                    "otp_verification_status": "blocked",
                    "failure_count": failure_count,
                    "remaining_attempts": 0
                }
            return {
                "status": "error",
                "message": "Invalid OTP format. Must be a 6-digit number.",
                "otp_verification_status": "pending",
                "failure_count": failure_count,
                "remaining_attempts": 2 - failure_count
            }

        # Validate other fields
        for field, name in [
            (question_key, "question_key"),
            (answer_key, "answer_key"),
            (challenge_config_guid, "challenge_config_guid")
        ]:
            if not isinstance(field, str) or not field.strip():
                print(f"DEBUG: Invalid {name} for client_key {client_key}: {field}")
                log_instance = CibilEnquiryLogService.update_otp_verification_log(
                    client_key=client_key,
                    otp_verification_status="pending",
                    otp_failure_count=CibilEnquiryLogService.get_failure_count(client_key) + 1,
                    otp_failure_response={"reason": f"Invalid {name}. Must be a non-empty string."}
                )
                failure_count = log_instance.otp_failure_count if log_instance else 1
                if failure_count >= 2:
                    CibilEnquiryLogService.update_process_completion_log(
                        client_key=client_key,
                        completion_reason="Process terminated: Maximum OTP verification attempts (2) reached."
                    )
                    return {
                        "status": "error",
                        "message": f"Invalid {name}. Maximum attempts reached.",
                        "otp_verification_status": "blocked",
                        "failure_count": failure_count,
                        "remaining_attempts": 0
                    }
                return {
                    "status": "error",
                    "message": f"Invalid {name}. Must be a non-empty string.",
                    "otp_verification_status": "pending",
                    "failure_count": failure_count,
                    "remaining_attempts": 2 - failure_count
                }

        try:
            # Verify OTP via CIBIL API
            client = ApiClient()
            payload = {
                "VerifyAuthenticationAnswersRequest": {
                    "SiteName": "WealthhuntIn",
                    "AccountName": "GCVD_WealthhuntIn",
                    "AccountCode": "R0NWRF9XZWFsdGhodW50",
                    "ClientKey": client_key,
                    "RequestKey": client_key,
                    "PartnerCustomerId": client_key,
                    "IVAnswer": {
                        "questionKey": question_key,
                        "answerKey": answer_key,
                        "UserInputAnswer": otp
                    },
                    "ChallengeConfigGUID": challenge_config_guid
                }
            }
            print(f"DEBUG: Verify OTP payload: {payload}")
            response = client.make_request(
                endpoint="/consumer/dtc/v4/VerifyAuthenticationAnswers",
                method="POST",
                json_data=payload
            )
            print(f"DEBUG: Verify OTP response: {response}")

            verify_success = response.get("VerifyAuthenticationAnswersResponse", {}).get("VerifyAuthenticationAnswersSuccess", {})
            if not verify_success or verify_success.get("IVStatus") != "Success":
                iv_status = verify_success.get("IVStatus") if verify_success else "Unknown"
                print(f"DEBUG: OTP verification failed for client_key: {client_key}, IVStatus: {iv_status}")
                log_instance = CibilEnquiryLogService.update_otp_verification_log(
                    client_key=client_key,
                    otp_verification_status="pending",
                    otp_failure_count=CibilEnquiryLogService.get_failure_count(client_key) + 1,
                    otp_failure_response={"reason": f"OTP verification failed, IVStatus: {iv_status}"}
                )
                failure_count = log_instance.otp_failure_count if log_instance else 1
                if failure_count >= 2:
                    CibilEnquiryLogService.update_process_completion_log(
                        client_key=client_key,
                        completion_reason="Process terminated: Maximum OTP verification attempts (5) reached."
                    )
                    return {
                        "status": "error",
                        "message": "OTP verification failed. Maximum attempts reached.",
                        "otp_verification_status": "blocked",
                        "failure_count": failure_count,
                        "remaining_attempts": 0
                    }
                return {
                    "status": "error",
                    "message": "OTP verification failed or invalid OTP.",
                    "otp_verification_status": "pending",
                    "failure_count": failure_count,
                    "remaining_attempts": 2 - failure_count
                }

            # OTP verification successful, reset failure count and update status
            CibilEnquiryLogService.update_otp_verification_log(
                client_key=client_key,
                otp_verification_status="success",
                otp_verification_time=timezone.now(),
                otp_failure_count=0,  # Reset failure count on success
                otp_failure_response=None
            )

            # For credit_score purpose, check token level and remaining fields
            if purpose == "credit_score":
                required_fields_level_6 = [
                    "first_name", "last_name", "mobile_number", "pan", "dob",
                    "street_address", "city", "pincode", "region_code", "email", "gender"
                ]
                try:
                    instance = CustomerCibilCheckHistory.objects.get(
                        customer_cibil_check_history_id=client_key
                    )
                    current_token_level = CibilIntegrationService.get_previous_token_level(instance)
                    print(f"DEBUG: Current token level for client_key {client_key}: {current_token_level}")
                    remaining_fields = [f for f in required_fields_level_6 if not getattr(instance, f, None)]
                except ObjectDoesNotExist:
                    print(f"DEBUG: CustomerCibilCheckHistory not found for client_key: {client_key}")
                    CibilEnquiryLogService.update_process_completion_log(
                        client_key=client_key,
                        completion_reason="Process terminated: CIBIL check history not found for provided client key."
                    )
                    return {
                        "status": "error",
                        "message": "CIBIL check history not found for provided client key"
                    }

                # If not at token level 6, return with is_verified flag and remaining fields
                if current_token_level != 6:
                    response_data = {
                        "status": "success",
                        "message": "OTP verified successfully, additional fields required",
                        "client_key": client_key,
                        "is_verified": True,
                        "remaining_fields": remaining_fields
                    }
                    print(f"DEBUG: Response for client_key {client_key} with remaining fields: {response_data}")
                    return response_data

            # If at token level 6 or not credit_score purpose, proceed with user creation/linking
            if not legal_copy_status:
                legal_copy_status = 'Accept'

            # Fetch and store assets
            assets_response = CibilIntegrationService.get_customer_assets(client_key, legal_copy_status)
            if "error" in assets_response:
                print(f"DEBUG: Asset fetch failed for client_key {client_key}: {assets_response['error']}")
                CibilEnquiryLogService.update_assets_retrieval_log(
                    client_key=client_key,
                    assets_retrieved=False,
                    failure_reason=assets_response['error']
                )
                CibilEnquiryLogService.update_process_completion_log(
                    client_key=client_key,
                    completion_reason=f"Process terminated: Failed to fetch assets: {assets_response['error']}"
                )
                return {
                    "status": "error",
                    "message": "OTP verified successfully but failed to fetch assets",
                    "asset_storage_error": assets_response['error']
                }

            # Check for existing customer
            check_result = ExistingCustomerCheckService.is_existing_customer(
                phone_number=phone_number,
                pan=pan,
                email=data.get('email')
            )
            if check_result['code'] != 200:
                print(f"DEBUG: Customer check failed for client_key {client_key}: {check_result['message']}")
                CibilEnquiryLogService.update_process_completion_log(
                    client_key=client_key,
                    completion_reason=f"Process terminated: Customer check failed: {check_result['message']}"
                )
                return {
                    "status": "error",
                    "message": check_result['message']
                }

            # Handle user creation or linking
            if check_result['exists']:
                user = check_result['customer'].custom_user_id
                print(f"DEBUG: Existing user found for client_key {client_key}: {user.Customuser_id}")
            else:
                register_data = UserUtilityService._prepare_register_data(data, purpose, history_id=client_key)
                if "error" in register_data:
                    print(f"DEBUG: Error preparing register data for client_key {client_key}: {register_data['error']}")
                    CibilEnquiryLogService.update_process_completion_log(
                        client_key=client_key,
                        completion_reason=f"Process terminated: Error preparing register data: {register_data['error']}"
                    )
                    return {
                        "status": "error",
                        "message": register_data["error"]
                    }

                user_creation_result = UserUtilityService._create_new_user(register_data)
                if isinstance(user_creation_result, dict) and "error" in user_creation_result:
                    print(f"DEBUG: User creation failed for client_key {client_key}: {user_creation_result['error']}")
                    CibilEnquiryLogService.update_process_completion_log(
                        client_key=client_key,
                        completion_reason=f"Process terminated: User creation failed: {user_creation_result['error']}"
                    )
                    return {
                        "status": "error",
                        "message": user_creation_result["error"]
                    }

                user = user_creation_result
                if purpose == "credit_score":
                    password = register_data.get('password', "123456")
                    UserUtilityService._send_login_credentials(user, password)

            # Link user to model
            link_result = UserUtilityService._link_user_to_model(client_key, user, purpose)
            if not link_result["success"]:
                print(f"DEBUG: Failed to link user to model for client_key {client_key}: {link_result['message']}")
                CibilEnquiryLogService.update_process_completion_log(
                    client_key=client_key,
                    completion_reason=f"Process terminated: Failed to link user to model: {link_result['message']}"
                )
                return {
                    "status": "error",
                    "message": link_result["message"]
                }

            customer = Customer.objects.get(custom_user_id=user.Customuser_id)
            junction_data = {
                "customer": customer.customer_id,
                "client_key": client_key,
                "source": purpose,
                "status": "active"
            }
            print(f"DEBUG: Preparing to create client key junction with data: {junction_data}")
            junction_result = CustomerClientKeyService.create_client_key(junction_data)
            if junction_result["status"] == "error":
                print(f"DEBUG: Failed to create client key junction for client_key {client_key}: {junction_result['message']}")
                CibilEnquiryLogService.update_process_completion_log(
                    client_key=client_key,
                    completion_reason=f"Process terminated: Failed to link customer to client key: {junction_result['message']}"
                )
                return {
                    "status": "error",
                    "message": f"Failed to link customer to client key: {junction_result['message']}"
                }
            print(f"DEBUG: Successfully created client key junction for client_key {client_key}")

            # Store assets with customer
            asset_data = {
                "customer": str(customer.customer_id),
                "client_key": str(client_key),
                "mobile_number": phone_number,
                "cibil_report_data": assets_response
            }
            print(f"DEBUG: Preparing to create CustomerCibilAssets with data: {asset_data}")
            asset_result = CustomerCibilAssetsService.create_cibil_assets(asset_data)
            if asset_result["status"] == "error":
                print(f"DEBUG: Failed to store CIBIL assets for client_key {client_key}: {asset_result['message']}")
                CibilEnquiryLogService.update_assets_retrieval_log(
                    client_key=client_key,
                    assets_retrieved=False,
                    failure_reason=asset_result['message']
                )
                CibilEnquiryLogService.update_process_completion_log(
                    client_key=client_key,
                    completion_reason=f"Process terminated: Failed to store assets: {asset_result['message']}"
                )
                return {
                    "status": "success",
                    "message": "OTP verified but failed to store assets",
                    "asset_storage_error": asset_result["message"]
                }

            # Update log with successful asset retrieval
            CibilEnquiryLogService.update_assets_retrieval_log(
                client_key=client_key,
                assets_retrieved=True
            )
            # Update process completion for successful verification and asset storage
            CibilEnquiryLogService.update_process_completion_log(
                client_key=client_key,
                completion_reason="Process completed successfully: OTP verified, customer linked, and assets retrieved and stored."
            )

            # Prepare response data
            response_data = {
                "status": "success",
                "message": "OTP verified and customer linked successfully",
                "user": UserSerializer(user).data,
            }

            if purpose == "credit_score":
                # Extract score
                print('<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<',assets_response,'>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>')
                try:
                    true_link_report = (
                        assets_response
                        .get('GetCustomerAssetsResponse', {})
                        .get('GetCustomerAssetsSuccess', {})
                        .get('Asset', {})
                        .get('TrueLinkCreditReport', {})
                    )
                    print(true_link_report,'???????????????????????')
                    borrower_data = true_link_report.get('Borrower') or true_link_report.get('ns7:Borrower', {})
                    score_data = borrower_data.get('CreditScore') or borrower_data.get('ns7:CreditScore', {})
                    score = score_data.get('riskScore') if score_data.get('riskScore') else None
                    if not score:
                        print(f"DEBUG: No riskScore found in CreditScore for client_key {client_key}")
                except Exception as e:
                    print(f"DEBUG: Failed to extract riskScore for client_key {client_key}: {str(e)}")
                    score = None

                # Get report URL
                token_result = CibilWebTokenService.get_report_url(client_key)
                if token_result['status'] != 'success':
                    print(f"DEBUG: Token service error for client_key {client_key}: {token_result['message']}")
                    CibilEnquiryLogService.update_process_completion_log(
                        client_key=client_key,
                        completion_reason=f"Process terminated: Failed to get report URL: {token_result['message']}"
                    )
                    return {
                        "status": "error",
                        "message": token_result["message"]
                    }

                response_data = {
                    'status': 'success',
                    'message': 'OTP verified, customer linked, junction created, assets fetched and stored successfully',
                    "client_key": client_key,
                    "score": score,
                    "report_url": token_result['report_url'],
                    "purpose": purpose,
                    "is_verified": True
                }

            print(f"DEBUG: Response for client_key {client_key}: {response_data}")
            return response_data

        except Exception as e:
            print(f"DEBUG: Error in verify_otp for client_key {client_key}: {str(e)}")
            log_instance = CibilEnquiryLogService.update_otp_verification_log(
                client_key=client_key,
                otp_verification_status="pending",
                otp_failure_count=CibilEnquiryLogService.get_failure_count(client_key) + 1,
                otp_failure_response={"reason": f"Internal server error: {str(e)}"}
            )
            failure_count = log_instance.otp_failure_count if log_instance else 1
            if failure_count >= 2:
                CibilEnquiryLogService.update_process_completion_log(
                    client_key=client_key,
                    completion_reason="Process terminated: Maximum OTP verification attempts (2) reached."
                )
                return {
                    "status": "error",
                    "message": "Internal server error: Maximum attempts reached.",
                    "otp_verification_status": "blocked",
                    "failure_count": failure_count,
                    "remaining_attempts": 0
                }
            return {
                "status": "error",
                "message": f"Internal server error: {str(e)}",
                "otp_verification_status": "pending",
                "failure_count": failure_count,
                "remaining_attempts": 2 - failure_count
            }
    
    
    @staticmethod
    def resend_otp(payload):
        """
        Handle OTP resend for CIBIL type only.
        """
        print(f"DEBUG: Resend OTP payload: {payload}")
        
        # Extract data
        otp_type = payload.get('otp_type')
        client_key = payload.get('client_key')
        question_key = payload.get('question_key')
        answer_key = payload.get('answer_key')
        challenge_config_guid = payload.get('challenge_config_guid')

        # Validate base fields
        missing_fields = []
        if not client_key:
            missing_fields.append("client_key")
        if not otp_type or otp_type != 'cibil':
            missing_fields.append("otp_type")
            logger.warning(f"Invalid or missing otp_type: {otp_type}")
        
        if missing_fields:
            print(f"DEBUG: Missing required fields for client_key {client_key}: {missing_fields}")
            return {
                "status": "error",
                "message": f"Missing or invalid required fields: {', '.join(missing_fields)}"
            }

        # Validate CIBIL-specific fields
        missing_cibil_fields = []
        for field, name in [
            (question_key, "question_key"),
            (answer_key, "answer_key"),
            (challenge_config_guid, "challenge_config_guid")
        ]:
            if not field:
                missing_cibil_fields.append(name)
        
        if missing_cibil_fields:
            print(f"DEBUG: Missing CIBIL fields for client_key {client_key}: {missing_cibil_fields}")
            return {
                "status": "error",
                "message": f"Missing required fields for CIBIL OTP resend: {', '.join(missing_cibil_fields)}"
            }

        try:
            # Construct payload for CIBIL API
            resend_payload = {
                "VerifyAuthenticationAnswersRequest": {
                    "SiteName": "WealthhuntIn",
                    "AccountName": "GCVD_WealthhuntIn",
                    "AccountCode": "R0NWRF9XZWFsdGhodW50",
                    "ClientKey": client_key,
                    "RequestKey": client_key,
                    "PartnerCustomerId": client_key,
                    "IVAnswer": {
                        "questionKey": question_key,
                        "answerKey": answer_key,
                        "resendOTP": "true"
                    },
                    "ChallengeConfigGUID": challenge_config_guid
                }
            }
            print(f"DEBUG: CIBIL resend OTP payload: {resend_payload}")

            # Make API request
            client = ApiClient()
            resend_response = client.make_request(
                endpoint="/consumer/dtc/v4/VerifyAuthenticationAnswers",
                method="POST",
                json_data=resend_payload
            )
            print(f"DEBUG: CIBIL resend OTP response: {resend_response}")

            # Check response
            verify_response = resend_response.get("VerifyAuthenticationAnswersResponse", {})
            if "VerifyAuthenticationAnswersSuccess" in verify_response and verify_response["VerifyAuthenticationAnswersSuccess"].get("IVStatus") == "InProgress":
                return {
                    "status": "success",
                    "message": "CIBIL OTP resent successfully",
                    "client_key": client_key,
                    "otp_type": "cibil",
                    "data": resend_response
                }
            else:
                error_message = verify_response.get("VerifyAuthenticationAnswersError", {}).get("ErrorMessage", "CIBIL OTP resend failed")
                print(f"DEBUG: CIBIL OTP resend failed for client_key {client_key}: {error_message}")
                return {
                    "status": "error",
                    "message": error_message
                }

        except Exception as e:
            print(f"DEBUG: Error in resend_otp for client_key {client_key}: {str(e)}")
            logger.error(f"Internal error in ResendOTPService: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "message": f"Internal server error: {str(e)}"
            }
    
    
    @staticmethod
    def get_customer_assets(client_key, legal_copy_status):
        print(">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>", "Fetching customer assets for client_key:", client_key, ">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>")
        try:
            payload = {
                "GetCustomerAssetsRequest": {
                    "SiteName": "WealthhuntIn",
                    "AccountName": "GCVD_WealthhuntIn",
                    "AccountCode": "R0NWRF9XZWFsdGhodW50",
                    "ClientKey": client_key,
                    "RequestKey": client_key,
                    "PartnerCustomerId": client_key,
                    "LegalCopyStatus": legal_copy_status
                }
            }
            api_client = ApiClient()
            logger.info(f"Sending get customer assets payload: {payload}")
            response = api_client.make_request(
                endpoint="/consumer/dtc/v4/GetCustomerAssets",
                method="POST",
                json_data=payload
            )
            logger.info(f"Raw CIBIL get customer assets response: {response}")
            return response
        except Exception as e:
            logger.error(f"CIBIL customer assets error: {str(e)}")
            return {"error": str(e)} 
        
    
    
    @staticmethod
    def skip_question(client_key, question_key, answer_key, challenge_config_guid):
        print(f">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> Skipping question for client_key: {client_key} >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>")
        try:
            payload = {
                "VerifyAuthenticationAnswersRequest": {
                    "SiteName": "WealthhuntIn",
                    "AccountName": "GCVD_WealthhuntIn",
                    "AccountCode": "R0NWRF9XZWFsdGhodW50",
                    "ClientKey": client_key,
                    "RequestKey": client_key,
                    "PartnerCustomerId": client_key,
                    "IVAnswer": {
                        "questionKey": question_key,
                        "answerKey": answer_key,
                        "skipQuestion": "true"
                    },
                    "ChallengeConfigGUID": challenge_config_guid
                }
            }
            client = ApiClient()
            logger.info(f"Sending skip question payload: {payload}")
            response = client.make_request(
                endpoint="/consumer/dtc/v4/VerifyAuthenticationAnswers",
                method="POST",
                json_data=payload
            )
            logger.info(f"Skip question response: {response}")

            # After skipping, fetch new authentication questions
            auth_response = CibilIntegrationService.get_authentication_questions(client_key)
            logger.info(f"New authentication questions response for client_key {client_key}: {auth_response}")
            if auth_response.get("error"):
                return {"error": auth_response["error"]}
            
            return {
                "question_key": auth_response.get("question_key"),
                "answer_key": auth_response.get("answer_key"),
                "otp_type": "cibil",
                "challenge_config_guid": auth_response.get("challenge_config_guid"),
                "data": auth_response.get("data")
            }
        except Exception as e:
            logger.error(f"Error in skip_question: {str(e)}", exc_info=True)
            return {"error": str(e)}
        
    


class CibilWebTokenService:
    @staticmethod
    def get_report_url(client_key):
        """
        Fetches the report URL by calling the GetProductWebToken API using ApiClient.
        """
        endpoint = "/consumer/dtc/v4/GetProductWebToken"
        payload = {
            "GetProductWebTokenRequest": {
                "SiteName": "WealthhuntIn",
                "AccountName": "GCVD_WealthhuntIn",
                "AccountCode": "R0NWRF9XZWFsdGhodW50",
                "ClientKey": str(client_key),
                "RequestKey": str(client_key),
                "PartnerCustomerId": str(client_key)
            }
        }
        try:
            api_client = ApiClient()
            logger.debug(f"Sending GetProductWebToken request for client_key {client_key}: {payload}")
            response = api_client.make_request(
                endpoint=endpoint,
                method="POST",
                json_data=payload
            )
            logger.debug(f"GetProductWebToken response for client_key {client_key}: {response}")
            response_status = response.get('GetProductWebTokenResponse', {}).get('ResponseStatus')
            if response_status == 'Success':
                try:
                    web_token = response['GetProductWebTokenResponse']['GetProductWebTokenSuccess']['WebToken']
                    report_url = f"https://atlasls-in-live.sd.demo.truelink.com/CreditView/webtokenasset.page?enterprise=WealthhuntIn&offer=INSTAEMI01&pcc={client_key}&webtoken={web_token}"
                    logger.debug(f"Generated report URL for client_key {client_key}: {report_url}")
                    return {"status": "success", "report_url": report_url}
                except KeyError as e:
                    message = f"Failed to extract WebToken for client_key {client_key}: {str(e)}. Response: {response}"
                    logger.error(message, exc_info=True)
                    return {"status": "error", "message": message}
            else:
                message = f"GetProductWebToken failed with status: {response_status}. Response: {response}"
                logger.error(message)
                return {"status": "error", "message": message}
        except Exception as e:
            message = f"Error calling GetProductWebToken API for client_key {client_key}: {str(e)}. Response: {response if 'response' in locals() else 'No response'}"
            logger.error(message, exc_info=True)
            return {"status": "error", "message": message}
        
        


class CustomerCibilCheckHistoryService:

    @staticmethod
    def prepare_history_data(data, client_key):
        """
        Prepare data for CustomerCibilCheckHistory creation or update based on provided data.
        """
        print(data, 'data in prepare history')
        token_level = data.get("token_level", 2)
        if data.get('gender') == 'Male':
            data['gender'] = 'male'

        if data.get('gender') == 'Female':
            data['gender'] = 'female'

        history_data = {
            'customer_cibil_check_history_id': client_key,
            'client_key': client_key
        }

        print(type(data.get('legal_copy_status')),'legal copy status type in prepare history service method')
        
        if data.get('legal_copy_status') == 'Accept' or data.get('legal_copy_status') == 'true' or data.get('legal_copy_status') == True or data.get('legal_copy_status') == '1':
            print('passed legal copy status assinging True in db')
            data['legal_copy_status'] = True

        
        # Define all possible fields across token levels, matching input data keys
        all_fields = [
            "phone_number", "first_name", "last_name", "pan", "dob",
            "street_address", "city", "pincode", "region_code", "email", "gender"
        ]
        
        # Map payload field names to model field names
        field_mapping = {
            "phone_number": "mobile_number",
            "date_of_birth": "dob",
            "dob": "dob",
            "pincode": "pincode",
            "region_code": "region_code"
        }
        
        # Include all provided fields from the input data
        for field in all_fields:
            if field in data and data[field] is not None:
                model_field = field_mapping.get(field, field)
                history_data[model_field] = data[field]
            else:
                print(f"DEBUG: Field {field} is missing or None in input data")
        
        # Include optional fields if provided
        optional_fields = {
            "legal_copy_status": "legal_copy_status",
            "user_consent": "consent_for_data_sharing",
            "consent_for_data_sharing": "consent_for_data_sharing"
        }
        for payload_field, model_field in optional_fields.items():
            if payload_field in data:
                history_data[model_field] = data[payload_field]
        
        print(f"DEBUG: Prepared history data: {history_data}")
        return history_data


    @staticmethod
    def get_all_histories(search=None, ordering=None, from_date=None, end_date=None, days=None, customers_with_out_application = None, customer_is_null=None):
        try:
            queryset = CustomerCibilCheckHistory.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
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
                queryset = queryset.filter(created_at__date__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)

            if customers_with_out_application:
            # Get customer IDs that have applications
                customers_with_apps = CustomerApplicationsModel.objects.values_list(
                    'customer_id', 
                    flat=True
                ).distinct().exclude(customer_id__isnull=True)
                
                # Filter histories to exclude those with customers who have applications
                queryset = queryset.exclude(
                    customer_id__in=customers_with_apps
                ).filter(customer_id__isnull=False)  # Ensure we only get records with valid customer_id
                
                logger.info(f"Filtered to {queryset.count()} records for customers without applications")

            if customer_is_null:
                queryset = queryset.filter(customer_id__isnull=True)

            if search:
                queryset = queryset.filter(
                    Q(first_name__icontains=search) |
                    Q(last_name__icontains=search) |
                    Q(mobile_number__icontains=search) |
                    Q(email__icontains=search) |
                    Q(pan__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)
            else:
                queryset = queryset.order_by('-created_at')

            logger.info(f"Retrieved queryset with {queryset.count()} CustomerCibilCheckHistory records")
            return queryset

        except Exception as e:
            logger.error(f"❌ Error fetching histories: {str(e)} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            print(f"❌ Error fetching histories: {e}")
            return CustomerCibilCheckHistory.objects.none()

    
    
    @staticmethod
    def get_history_by_id(history_id):
        try:
            instance = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=history_id)
            serializer = GetCustomerCibilCheckHistorySerializer(instance)
            return {"status": "success", "data": serializer.data}
        except CustomerCibilCheckHistory.DoesNotExist:
            return {"status": "error", "message": "History not found"}
        except Exception as e:
            logger.error(f"Serialization error at line {inspect.currentframe().f_lineno}: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def create_history(data):
        try:
            serializer = CustomerCibilCheckHistorySerializer(data=data)
            if serializer.is_valid():
                instance = serializer.save()
                logger.info(f"Created CustomerCibilCheckHistory record with ID {instance.customer_cibil_check_history_id}")
                return {
                    "status": "success",
                    "data": GetCustomerCibilCheckHistorySerializer(instance).data
                }
            logger.error(f"Failed to create CustomerCibilCheckHistory: {serializer.errors}")
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            logger.error(f"Error creating CustomerCibilCheckHistory: {str(e)}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_history(history_id, data):
        try:
            instance = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=history_id)
            serializer = CustomerCibilCheckHistorySerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetCustomerCibilCheckHistorySerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except CustomerCibilCheckHistory.DoesNotExist:
            return {"status": "error", "message": "History not found"}
        except Exception as e:
            logger.error(f"❌ Error updating history {history_id}: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_history(history_id):
        try:
            instance = CustomerCibilCheckHistory.objects.get(customer_cibil_check_history_id=history_id)
            instance.delete()
            return {"status": "success", "message": "History deleted successfully"}
        except CustomerCibilCheckHistory.DoesNotExist:
            return {"status": "error", "message": "History not found"}
        except Exception as e:
            logger.error(f"❌ Error deleting history {history_id}: {e} | Line: {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": str(e)}
        





class CustomerCibilAssetsByMobileService:
    @staticmethod
    def fetch_customer_assets(mobile_number=None, pan=None, email=None):
        """
        Fetch customer CIBIL assets based on mobile number, PAN, or email and determine token level.
        """
        print(f"DEBUG: Fetching customer assets for mobile_number: {mobile_number}, pan: {pan}, email: {email}")

        # Step 1: Validate input
        if not (mobile_number or pan or email):
            return {
                "status": "error",
                "message": "At least one of phone number, PAN, or email is required",
                "code": status.HTTP_400_BAD_REQUEST,
            }

        # Step 2: Check user existence using CustomUserService
        user_check = CustomUserService.get_user_by_phone_pan_email(mobile_number, pan, email)
        print(f"DEBUG: User check result: {user_check}")

        client_key = None
        customer = None
        next_token_level = 2
        submitted_fields = []
        remaining_fields = [
            "first_name", "last_name", "mobile_number", "pan", "dob",
            "street_address", "city", "pincode", "region_code", "email", "gender"
        ]

        # Step 3: Handle user check response
        if user_check["status"] == "success":
            try:
                if mobile_number:
                    customer = Customer.objects.get(phone_number=mobile_number)
                elif pan:
                    customer = Customer.objects.get(pan=pan)
                elif email:
                    customer = Customer.objects.get(email=email)
                print(f"DEBUG: Found customer {customer.customer_id}")
                try:
                    junction = CustomerClientKeyJunctionModel.objects.get(customer=customer)
                    client_key = str(junction.client_key)
                    print(f"DEBUG: Found client_key {client_key} for customer {customer.customer_id}")
                except CustomerClientKeyJunctionModel.DoesNotExist:
                    print(f"DEBUG: No client key found for customer {customer.customer_id}")
                    return {
                        "status": "error",
                        "message": "No client key found for this customer",
                        "next_token_level": next_token_level,
                        "submitted_fields": submitted_fields,
                        "remaining_fields": remaining_fields,
                        "code": status.HTTP_404_NOT_FOUND,
                    }
            except Customer.DoesNotExist:
                print(f"DEBUG: Customer not found after user check")
                return {
                    "status": "error",
                    "message": "Customer not found",
                    "next_token_level": next_token_level,
                    "submitted_fields": submitted_fields,
                    "remaining_fields": remaining_fields,
                    "code": status.HTTP_404_NOT_FOUND,
                }
        elif user_check["status"] == "partial_match":
            # Handle partial match cases
            mismatch_message = user_check["message"]
            try:
                if "phone" in mismatch_message and mobile_number:
                    customer = Customer.objects.get(phone_number=mobile_number)
                elif "PAN" in mismatch_message and pan:
                    customer = Customer.objects.get(pan=pan)
                elif "email" in mismatch_message and email:
                    customer = Customer.objects.get(email=email)
                print(f"DEBUG: Found customer {customer.customer_id} in partial match")
                try:
                    junction = CustomerClientKeyJunctionModel.objects.get(customer=customer)
                    client_key = str(junction.client_key)
                    print(f"DEBUG: Found client_key {client_key} for customer {customer.customer_id}")
                except CustomerClientKeyJunctionModel.DoesNotExist:
                    print(f"DEBUG: No client key found for customer {customer.customer_id}")
                    return {
                        "status": "error",
                        "message": "No client key found for this customer",
                        "next_token_level": next_token_level,
                        "submitted_fields": submitted_fields,
                        "remaining_fields": remaining_fields,
                        "code": status.HTTP_404_NOT_FOUND,
                    }
            except Customer.DoesNotExist:
                print(f"DEBUG: Customer not found in partial match")
                # Create history record for new user
                history_data = {
                    "mobile_number": mobile_number,
                    "pan": pan,
                    "email": email,
                }
                history = CustomerCibilCheckHistory.objects.create(**{k: v for k, v in history_data.items() if v})
                print(f"DEBUG: Created history record: {history}")
                return {
                    "status": "partial_match",
                    "message": mismatch_message,
                    "next_token_level": next_token_level,
                    "submitted_fields": [k for k in ["mobile_number", "pan", "email"] if locals().get(k)],
                    "remaining_fields": remaining_fields,
                    "code": status.HTTP_400_BAD_REQUEST,
                }
        else:
            # User not found or error
            print(f"DEBUG: User not found or error: {user_check['message']}")
            # Create history record for new user
            history_data = {
                "mobile_number": mobile_number,
                "pan": pan,
                "email": email,
            }
            history = CustomerCibilCheckHistory.objects.create(**{k: v for k, v in history_data.items() if v})
            print(f"DEBUG: Created history record: {history}")
            return {
                "status": user_check["status"],
                "message": user_check["message"],
                "next_token_level": next_token_level,
                "submitted_fields": [k for k in ["mobile_number", "pan", "email"] if locals().get(k)],
                "remaining_fields": remaining_fields,
                "code": status.HTTP_404_NOT_FOUND,
            }

        # Step 4: Update history with submitted fields
        history = CustomerCibilCheckHistory.objects.filter(
            mobile_number=mobile_number
        ).order_by('-created_at').first() or CustomerCibilCheckHistory.objects.create(
            mobile_number=mobile_number, pan=pan, email=email, customer_id=customer
        )
        if mobile_number:
            history.mobile_number = mobile_number
            submitted_fields.append("mobile_number")
        if pan:
            history.pan = pan
            submitted_fields.append("pan")
        if email:
            history.email = email
            submitted_fields.append("email")
        history.save()
        remaining_fields = [f for f in remaining_fields if f not in submitted_fields]
        print(f"DEBUG: Updated history: {history}, submitted_fields: {submitted_fields}, remaining_fields: {remaining_fields}")

        # Step 5: Determine next token level
        if history.first_name and history.last_name and history.mobile_number:
            next_token_level = 3
            if history.pan:
                next_token_level = 4
                if history.dob:
                    next_token_level = 6
                    if history.street_address and history.city and history.pincode and history.region_code and history.email and history.gender:
                        next_token_level = None
        remaining_fields = [f for f in remaining_fields if not getattr(history, f, None)]
        print(f"DEBUG: Token level: {next_token_level}, submitted: {submitted_fields}, remaining: {remaining_fields}")

        # Step 6: Check for existing local assets and their age
        if client_key:
            existing_assets = CustomerCibilAssets.objects.filter(customer=customer).order_by('-created_at').first()
            existing_assets = False
            if existing_assets and (timezone.now() - existing_assets.created_at).days <= 30:
                print(f"DEBUG: Using local assets for mobile {mobile_number} as they are within 30 days")
                response_data = {
                    "status": "success",
                    "message": "Local CIBIL assets retrieved successfully",
                    "client_key": client_key,
                    "cibil_report_data": existing_assets.cibil_report_data,  # Send encrypted data only
                    "next_token_level": next_token_level,
                    "submitted_fields": submitted_fields,
                    "remaining_fields": remaining_fields,
                    "code": status.HTTP_200_OK,
                }
                if user_check["status"] == "partial_match":
                    response_data["status"] = "partial_match"
                    response_data["message"] = f"{user_check['message']}; Local CIBIL assets retrieved successfully"
                print(f"DEBUG: Returning local encrypted assets: {response_data}")
                return response_data

        # Step 7: Fetch fresh assets if no valid local assets
        if client_key:
            print("DEBUG: Fetching fresh assets for client_key")
            legal_copy_status = "Accept"
            cibil_response = CibilIntegrationService.get_customer_assets(client_key, legal_copy_status)
            print(f"DEBUG: CIBIL response: {cibil_response}")
            if not isinstance(cibil_response, dict) or "error" in cibil_response:
                print(f"DEBUG: Failed to fetch CIBIL assets → {cibil_response}")
                return {
                    "status": "error",
                    "message": "Failed to fetch CIBIL assets",
                    "details": cibil_response.get("error"),
                    "next_token_level": next_token_level,
                    "submitted_fields": submitted_fields,
                    "remaining_fields": remaining_fields,
                    "code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                }

            # Step 8: Save assets
            asset_data = {
                "customer": str(customer.customer_id) if customer else None,
                "mobile_number": mobile_number,
                "cibil_report_data": cibil_response,

            }
            print(f"DEBUG: Saving new CustomerCibilAssets → {asset_data}")
            asset_result = CustomerCibilAssetsService.create_cibil_assets(asset_data)
            if asset_result["status"] == "error":
                print(f"DEBUG: Failed to create CustomerCibilAssets → {asset_result['message']}")
                return {
                    "status": "error",
                    "message": "Failed to store CIBIL assets",
                    "details": asset_result["message"],
                    "next_token_level": next_token_level,
                    "submitted_fields": submitted_fields,
                    "remaining_fields": remaining_fields,
                    "code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                }

            # Step 9: Prepare response data with score and report URL
            try:
                cibil_data = cibil_response
                print(f"DEBUG: cibil_response: {cibil_data}")
                true_link_report = (
                    cibil_data
                    .get('GetCustomerAssetsResponse', {})
                    .get('GetCustomerAssetsSuccess', {})
                    .get('Asset', {})
                    .get('TrueLinkCreditReport', {})
                )
                print(f"DEBUG: Extracted TrueLinkCreditReport: {true_link_report}")
                borrower_data = true_link_report.get('Borrower', {})
                print(f"DEBUG: Extracted Borrower: {borrower_data}")
                score_data = borrower_data.get('CreditScore', {})
                print(f"DEBUG: Extracted CreditScore: {score_data}")
                score = score_data.get('riskScore', None)
                print(f"DEBUG: Extracted riskScore: {score}")
                if not score:
                    print(f"DEBUG: No riskScore found in CreditScore for client_key {client_key}")
            except Exception as e:
                print(f"DEBUG: Failed to extract riskScore for client_key {client_key}: {str(e)}")
                score = None

            # Get report URL
            token_result = CibilWebTokenService.get_report_url(client_key)
            if token_result['status'] != 'success':
                print(f"DEBUG: Token service error for client_key {client_key}: {token_result['message']}")
                return {
                    "status": "error",
                    "message": token_result["message"],
                    "next_token_level": next_token_level,
                    "submitted_fields": submitted_fields,
                    "remaining_fields": remaining_fields,
                    "code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                }

            print(f"DEBUG: CustomerCibilAssets created successfully for mobile {mobile_number}")
            response_data = {
                "status": "success",
                "message": "CIBIL assets fetched and stored successfully",
                "client_key": client_key,
                "score": score,
                "report_url": token_result['report_url'],
                "next_token_level": next_token_level,
                "submitted_fields": submitted_fields,
                "remaining_fields": remaining_fields,
                "code": status.HTTP_200_OK,
            }
            if user_check["status"] == "partial_match":
                response_data["status"] = "partial_match"
                response_data["message"] = f"{user_check['message']}; CIBIL assets fetched and stored successfully"
            return response_data

        # Step 10: Return error if no client_key
        return {
            "status": "error",
            "message": f"No user found, proceed with {next_token_level or 2}-token verification",
            "next_token_level": next_token_level,
            "submitted_fields": submitted_fields,
            "remaining_fields": remaining_fields,
            "code": status.HTTP_404_NOT_FOUND,
        }



class CustomerClientKeyService:
    @staticmethod
    @transaction.atomic
    def create_client_key(data):
        print(f"Data in create_client_key: {data}")
        serializer = CustomerClientKeyJunctionSerializer(data=data)
        if serializer.is_valid():
            try:
                with transaction.atomic():
                    client_key = serializer.save()
                    logger.info(f"Created client key {client_key.client_key} for customer {client_key.customer.customer_id}")
                    return {
                        "status": "success",
                        "data": serializer.data
                    }
            except Exception as e:
                logger.error(f"Error creating client key: {str(e)}", exc_info=True)
                return {
                    "status": "error",
                    "message": str(e)
                }
        logger.error(f"Validation Errors: {serializer.errors}")
        return {
            "status": "error",
            "message": serializer.errors
        }

    @staticmethod
    def get_client_key_by_customer(customer, source='application'):
        try:
            junction = CustomerClientKeyJunctionModel.objects.get(customer=customer, source=source)
            client_key = str(junction.client_key)
            logger.info(f"Retrieved client_key {client_key} for customer {customer.customer_id}, source: {source}")
            return {
                "status": "success",
                "data": {"client_key": client_key}
            }
        except CustomerClientKeyJunctionModel.DoesNotExist:
            logger.info(f"No client_key found for customer {customer.customer_id}, source: {source}")
            return {
                "status": "error",
                "message": "No client key found for this customer and source"
            }
        except Exception as e:
            logger.error(f"Error retrieving client_key for customer {customer.customer_id}: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "message": str(e)
            }





class CreateCibilDetailsService:
    """
    Service to process decrypted CIBIL JSON data and create records in respective models.
    """

    @staticmethod
    def _parse_date(date_str, field_name, model_name):
        """
        Safely parse a date string to a timezone-aware datetime object or None if invalid.
        
        Args:
            date_str: The date string to parse (e.g., '2027-10-27T12:01:05.235+05:30', '2025-10-27+05:30').
            field_name: Name of the field for logging context.
            model_name: Name of the model for logging context.
        
        Returns:
            datetime: Timezone-aware datetime object or None if parsing fails.
        """
        if not date_str:
            logger.debug(f"Date field '{field_name}' for {model_name} is empty or None")
            return None
        
        try:
            # Handle different date formats
            if 'T' in date_str and '+' in date_str:  # Format: 2027-10-27T12:01:05.235+05:30
                parsed_date = datetime.strptime(date_str, '%Y-%m-%dT%H:%M:%S.%f%z')
            elif '+' in date_str:  # Format: 2025-10-27+05:30
                parsed_date = datetime.strptime(date_str, '%Y-%m-%d%z')
            else:  # Format: 2025-10-27
                parsed_date = datetime.strptime(date_str, '%Y-%m-%d')
                parsed_date = timezone.make_aware(parsed_date, timezone=timezone.get_current_timezone())
            
            # Ensure timezone-aware datetime
            if parsed_date.tzinfo is None:
                parsed_date = timezone.make_aware(parsed_date, timezone=timezone.get_current_timezone())
            
            logger.debug(f"Parsed date for '{field_name}' in {model_name}: {date_str} → {parsed_date}")
            return parsed_date
        
        except ValueError as e:
            logger.error(f"Invalid date format for '{field_name}' in {model_name}: {date_str}, error: {str(e)}")
            return None

    @staticmethod
    def create_cibil_details(customer_cibil_assets, cibil_data):
        """
        Main method to process CIBIL data and create records in all related models.
        
        Args:
            customer_cibil_assets (CustomerCibilAssets): The CustomerCibilAssets instance.
            cibil_data (dict): Decrypted JSON data containing CIBIL details.
        """
        logger.info(f"Starting CIBIL data processing for customer_cibil_assets_id: {customer_cibil_assets.customer_cibil_assets_id}")
        print(type(cibil_data), 'cibil data type in create cibil details service method')
        print(cibil_data, 'cibil data in create cibil details service method')

        # Create CustomerCibilAssetDetails
        cibil_asset_detail = CreateCibilDetailsService._create_cibil_asset_details(customer_cibil_assets, cibil_data)

        # Create related records if cibil_asset_detail was created
        if cibil_asset_detail:
            report = cibil_data.get('GetCustomerAssetsResponse', {}).get('GetCustomerAssetsSuccess', {}).get('Asset', {}).get('TrueLinkCreditReport', {})
            CreateCibilDetailsService._create_personal_details(cibil_asset_detail, report.get('Borrower', {}))
            CreateCibilDetailsService._create_address_details(cibil_asset_detail, report.get('BorrowerAddress', {}))
            CreateCibilDetailsService._create_employment_details(cibil_asset_detail, report.get('Employer', {}))
            CreateCibilDetailsService._create_tradelines(cibil_asset_detail, report.get('TradeLinePartition', {}))
            CreateCibilDetailsService._create_credit_score_factors(cibil_asset_detail, report.get('CreditScore', {}).get('CreditScoreFactor', []))
            CreateCibilDetailsService._create_identifier_details(cibil_asset_detail, report.get('IdentifierPartition', {}).get('Identifier', []))
            CreateCibilDetailsService._create_contact_details(cibil_asset_detail, report.get('BorrowerTelephone', {}), report.get('EmailAddress', {}))
            CreateCibilDetailsService._create_credit_statement_details(cibil_asset_detail, report.get('CreditStatement', {}))
            
        logger.info(f"Completed CIBIL data processing for customer_cibil_assets_id: {customer_cibil_assets.customer_cibil_assets_id}")

    @staticmethod
    def _create_cibil_asset_details(customer_cibil_assets, cibil_data):
        """
        Helper method to create CustomerCibilAssetDetails record.
        """
        logger.debug(f"Creating CustomerCibilAssetDetails for customer_cibil_assets_id: {customer_cibil_assets.customer_cibil_assets_id}")
        print("Starting extraction for CustomerCibilAssetDetails")
        
        data = {'customer_cibil_assets': customer_cibil_assets}
        
        # --- Root Level ---
        response_status = cibil_data.get('GetCustomerAssetsResponse', {}).get('ResponseStatus')
        if response_status is None:
            print("Reason for response_status None: Key not found or value empty")
        print(f"Extracted response_status: {response_status}")
        data['response_status'] = response_status
        
        response_key = cibil_data.get('GetCustomerAssetsResponse', {}).get('ResponseKey')
        if response_key is None:
            print("Reason for response_key None: Key not found or value empty")
        print(f"Extracted response_key: {response_key}")
        data['response_key'] = response_key
        
        # --- Asset Level ---
        asset = cibil_data.get('GetCustomerAssetsResponse', {}) \
            .get('GetCustomerAssetsSuccess', {}) \
            .get('Asset', {})
        
        asset_status = asset.get('Status')
        if asset_status is None:
            print("Reason for asset_status None: Key not found or value empty")
        print(f"Extracted asset_status: {asset_status}")
        data['asset_status'] = asset_status
        
        safety_check_failure_str = asset.get('SafetyCheckFailure')
        safety_check_failure = bool(safety_check_failure_str) if safety_check_failure_str is not None else None
        if safety_check_failure is None:
            print("Reason for safety_check_failure None: Key not found or value empty")
        print(f"Extracted safety_check_failure: {safety_check_failure}")
        data['safety_check_failure'] = safety_check_failure
        
        expiration_date_str = asset.get('ExpirationDate')
        if expiration_date_str is None:
            print("Reason for expiration_date None: Key not found or value empty")
        expiration_date = CreateCibilDetailsService._parse_date(expiration_date_str, 'expiration_date', 'CustomerCibilAssetDetails') if expiration_date_str else None
        print(f"Extracted expiration_date: {expiration_date}")
        data['expiration_date'] = expiration_date
        
        creation_date_str = asset.get('CreationDate')
        if creation_date_str is None:
            print("Reason for creation_date None: Key not found or value empty")
        creation_date = CreateCibilDetailsService._parse_date(creation_date_str, 'creation_date', 'CustomerCibilAssetDetails') if creation_date_str else None
        print(f"Extracted creation_date: {creation_date}")
        data['creation_date'] = creation_date
        
        # --- TrueLinkCreditReport Level ---
        true_link_report = asset.get('TrueLinkCreditReport', {})
        
        reference_key = true_link_report.get('ReferenceKey')
        if reference_key is None:
            print("Reason for reference_key None: Key not found or value empty")
        print(f"Extracted reference_key: {reference_key}")
        data['reference_key'] = reference_key
        
        current_version = true_link_report.get('currentversion')
        if current_version is None:
            print("Reason for current_version None: Key not found or value empty")
        print(f"Extracted current_version: {current_version}")
        data['current_version'] = current_version
        
        # --- Borrower Level (CreditScore is here!) ---
        borrower = true_link_report.get('Borrower', {})
        
        credit_score_dict = borrower.get('CreditScore', {})
        print(f"CreditScore dict: {credit_score_dict}")
        if not credit_score_dict:
            print("Reason for CreditScore dict empty: 'CreditScore' key not found in Borrower or empty")
        
        # --- Credit Score Fields ---
        credit_score_str = credit_score_dict.get('riskScore')
        if credit_score_str is None:
            print("Reason for credit_score None: 'riskScore' key not found in CreditScore or value empty")
        credit_score = int(credit_score_str) if credit_score_str and credit_score_str.isdigit() else None
        print(f"Extracted credit_score: {credit_score}")
        data['credit_score'] = credit_score
        
        score_name = credit_score_dict.get('scoreName')
        if score_name is None:
            print("Reason for score_name None: Key not found or value empty")
        print(f"Extracted score_name: {score_name}")
        data['score_name'] = score_name
        
        population_rank_str = credit_score_dict.get('populationRank')
        if population_rank_str is None:
            print("Reason for population_rank None: Key not found or value empty")
        population_rank = int(population_rank_str) if population_rank_str and population_rank_str.isdigit() else None
        print(f"Extracted population_rank: {population_rank}")
        data['population_rank'] = population_rank
        
        credit_score_model_symbol = credit_score_dict.get('CreditScoreModel', {}).get('symbol')
        if credit_score_model_symbol is None:
            print("Reason for credit_score_model_symbol None: Key not found or value empty")
        print(f"Extracted credit_score_model_symbol: {credit_score_model_symbol}")
        data['credit_score_model_symbol'] = credit_score_model_symbol
        
        credit_score_model_description = credit_score_dict.get('CreditScoreModel', {}).get('description')
        if credit_score_model_description is None:
            print("Reason for credit_score_model_description None: Key not found or value empty")
        print(f"Extracted credit_score_model_description: {credit_score_model_description}")
        data['credit_score_model_description'] = credit_score_model_description
        
        no_score_reason_symbol = credit_score_dict.get('NoScoreReason', {}).get('symbol')
        if no_score_reason_symbol is None:
            print("Reason for no_score_reason_symbol None: Key not found or value empty")
        print(f"Extracted no_score_reason_symbol: {no_score_reason_symbol}")
        data['no_score_reason_symbol'] = no_score_reason_symbol
        
        no_score_reason_description = credit_score_dict.get('NoScoreReason', {}).get('description')
        if no_score_reason_description is None:
            print("Reason for no_score_reason_description None: Key not found or value empty")
        print(f"Extracted no_score_reason_description: {no_score_reason_description}")
        data['no_score_reason_description'] = no_score_reason_description
        
        credit_score_source_reference = credit_score_dict.get('Source', {}).get('Reference')
        if credit_score_source_reference is None:
            print("Reason for credit_score_source_reference None: Key not found or value empty")
        print(f"Extracted credit_score_source_reference: {credit_score_source_reference}")
        data['credit_score_source_reference'] = credit_score_source_reference
        
        credit_score_inquiry_date_str = credit_score_dict.get('Source', {}).get('InquiryDate')
        if credit_score_inquiry_date_str is None:
            print("Reason for credit_score_inquiry_date None: Key not found or value empty")
        credit_score_inquiry_date = CreateCibilDetailsService._parse_date(credit_score_inquiry_date_str, 'credit_score_inquiry_date', 'CustomerCibilAssetDetails') if credit_score_inquiry_date_str else None
        print(f"Extracted credit_score_inquiry_date: {credit_score_inquiry_date}")
        data['credit_score_inquiry_date'] = credit_score_inquiry_date
        
        credit_score_locale = credit_score_dict.get('Source', {}).get('Locale')
        if credit_score_locale is None:
            print("Reason for credit_score_locale None: Key not found or value empty")
        print(f"Extracted credit_score_locale: {credit_score_locale}")
        data['credit_score_locale'] = credit_score_locale
        
        credit_score_bureau_symbol = credit_score_dict.get('Source', {}).get('Bureau', {}).get('symbol')
        if credit_score_bureau_symbol is None:
            print("Reason for credit_score_bureau_symbol None: Key not found or value empty")
        print(f"Extracted credit_score_bureau_symbol: {credit_score_bureau_symbol}")
        data['credit_score_bureau_symbol'] = credit_score_bureau_symbol
        
        # --- Safety & Fraud (from TrueLinkCreditReport, not Borrower) ---
        safety_check_passed_str = true_link_report.get('SafetyCheckPassed')
        safety_check_passed = bool(safety_check_passed_str) if safety_check_passed_str is not None else False
        if safety_check_passed is None:
            print("Reason for safety_check_passed None: Key not found or value empty")
        print(f"Extracted safety_check_passed: {safety_check_passed}")
        data['safety_check_passed'] = safety_check_passed
        
        frozen = true_link_report.get('Frozen')
        if frozen is None:
            print("Reason for frozen None: Key not found or value empty")
        print(f"Extracted frozen: {frozen}")
        data['frozen'] = frozen
        
        deceased_indicator_str = true_link_report.get('DeceasedIndicator')
        deceased_indicator = bool(deceased_indicator_str) if deceased_indicator_str is not None else None
        if deceased_indicator is None:
            print("Reason for deceased_indicator None: Key not found or value empty")
        print(f"Extracted deceased_indicator: {deceased_indicator}")
        data['deceased_indicator'] = deceased_indicator
        
        fraud_indicator_str = true_link_report.get('FraudIndicator')
        fraud_indicator = bool(fraud_indicator_str) if fraud_indicator_str is not None else None
        if fraud_indicator is None:
            print("Reason for fraud_indicator None: Key not found or value empty")
        print(f"Extracted fraud_indicator: {fraud_indicator}")
        data['fraud_indicator'] = fraud_indicator
        
        # --- Asset ID & Type ---
        asset_id = asset.get('AssetId')
        if asset_id is None:
            print("Reason for asset_id None: Key not found or value empty")
        print(f"Extracted asset_id: {asset_id}")
        data['asset_id'] = asset_id
        
        asset_type = asset.get('Type')
        if asset_type is None:
            print("Reason for asset_type None: Key not found or value empty")
        print(f"Extracted asset_type: {asset_type}")
        data['asset_type'] = asset_type
        
        # --- Final Save ---
        try:
            cibil_asset_detail = CustomerCibilAssetDetails.objects.create(**data)
            logger.info(f"Created CustomerCibilAssetDetails with ID: {cibil_asset_detail.cibil_asset_detail_id}")
            print("Created CustomerCibilAssetDetails")
            return cibil_asset_detail
        
        except Exception as e:
            logger.error(f"Error creating CustomerCibilAssetDetails: {str(e)}, data: {data}", exc_info=True)
            print(f"Error creating CustomerCibilAssetDetails: {str(e)}")
            return None
    
    @staticmethod
    def _create_personal_details(cibil_asset_detail, borrower_data):
        """
        Helper method to create BorrowerPersonalDetails record.
        """
        logger.debug(f"Creating BorrowerPersonalDetails for cibil_asset_detail_id: {cibil_asset_detail.cibil_asset_detail_id}")
        print("Starting extraction for BorrowerPersonalDetails")
        
        data = {'cibil_asset_detail': cibil_asset_detail}
        
        # Manual extraction
        borrower_key = borrower_data.get('borrowerKey')
        if borrower_key is None:
            print("Reason for borrower_key None: Key not found or value empty")
        print(f"Extracted borrower_key: {borrower_key}")
        data['borrower_key'] = borrower_key
        
        birth_date_str = borrower_data.get('Birth', {}).get('date')
        if birth_date_str is None:
            print("Reason for birth_date None: Key not found or value empty")
        birth_date = CreateCibilDetailsService._parse_date(birth_date_str, 'birth_date', 'BorrowerPersonalDetails') if birth_date_str else None
        print(f"Extracted birth_date: {birth_date}")
        data['birth_date'] = birth_date
        
        birth_month_str = borrower_data.get('Birth', {}).get('BirthDate', {}).get('month')
        if birth_month_str is None:
            print("Reason for birth_month None: Key not found or value empty")
        birth_month = int(birth_month_str) if birth_month_str and birth_month_str.isdigit() else None
        print(f"Extracted birth_month: {birth_month}")
        data['birth_month'] = birth_month
        
        birth_year_str = borrower_data.get('Birth', {}).get('BirthDate', {}).get('year')
        if birth_year_str is None:
            print("Reason for birth_year None: Key not found or value empty")
        birth_year = int(birth_year_str) if birth_year_str and birth_year_str.isdigit() else None
        print(f"Extracted birth_year: {birth_year}")
        data['birth_year'] = birth_year
        
        birth_day_str = borrower_data.get('Birth', {}).get('BirthDate', {}).get('day')
        if birth_day_str is None:
            print("Reason for birth_day None: Key not found or value empty")
        birth_day = int(birth_day_str) if birth_day_str and birth_day_str.isdigit() else None
        print(f"Extracted birth_day: {birth_day}")
        data['birth_day'] = birth_day
        
        birth_partition_set = borrower_data.get('Birth', {}).get('partitionSet')
        if birth_partition_set is None:
            print("Reason for birth_partition_set None: Key not found or value empty")
        print(f"Extracted birth_partition_set: {birth_partition_set}")
        data['birth_partition_set'] = birth_partition_set
        
        birth_source_reference = borrower_data.get('Birth', {}).get('Source', {}).get('Reference')
        if birth_source_reference is None:
            print("Reason for birth_source_reference None: Key not found or value empty")
        print(f"Extracted birth_source_reference: {birth_source_reference}")
        data['birth_source_reference'] = birth_source_reference
        
        birth_inquiry_date_str = borrower_data.get('Birth', {}).get('Source', {}).get('InquiryDate')
        if birth_inquiry_date_str is None:
            print("Reason for birth_inquiry_date None: Key not found or value empty")
        birth_inquiry_date = CreateCibilDetailsService._parse_date(birth_inquiry_date_str, 'birth_inquiry_date', 'BorrowerPersonalDetails') if birth_inquiry_date_str else None
        print(f"Extracted birth_inquiry_date: {birth_inquiry_date}")
        data['birth_inquiry_date'] = birth_inquiry_date
        
        birth_locale = borrower_data.get('Birth', {}).get('Source', {}).get('Locale')
        if birth_locale is None:
            print("Reason for birth_locale None: Key not found or value empty")
        print(f"Extracted birth_locale: {birth_locale}")
        data['birth_locale'] = birth_locale
        
        birth_bureau_symbol = borrower_data.get('Birth', {}).get('Source', {}).get('Bureau', {}).get('symbol')
        if birth_bureau_symbol is None:
            print("Reason for birth_bureau_symbol None: Key not found or value empty")
        print(f"Extracted birth_bureau_symbol: {birth_bureau_symbol}")
        data['birth_bureau_symbol'] = birth_bureau_symbol
        
        birth_bureau_description = borrower_data.get('Birth', {}).get('Source', {}).get('Bureau', {}).get('description')
        if birth_bureau_description is None:
            print("Reason for birth_bureau_description None: Key not found or value empty")
        print(f"Extracted birth_bureau_description: {birth_bureau_description}")
        data['birth_bureau_description'] = birth_bureau_description
        
        borrower_age_str = borrower_data.get('age')
        if borrower_age_str is None:
            print("Reason for borrower_age None: Key not found or value empty")
        borrower_age = int(borrower_age_str) if borrower_age_str and borrower_age_str.isdigit() else None
        print(f"Extracted borrower_age: {borrower_age}")
        data['borrower_age'] = borrower_age
        
        gender = borrower_data.get('Gender')
        if gender is None:
            print("Reason for gender None: Key not found or value empty")
        print(f"Extracted gender: {gender}")
        data['gender'] = gender
        
        borrower_name = borrower_data.get('BorrowerName', {}).get('Name', {}).get('Forename')
        if borrower_name is None:
            print("Reason for borrower_name None: Key not found or value empty")
        print(f"Extracted borrower_name: {borrower_name}")
        data['borrower_name'] = borrower_name
        
        name_partition_set = borrower_data.get('BorrowerName', {}).get('partitionSet')
        if name_partition_set is None:
            print("Reason for name_partition_set None: Key not found or value empty")
        print(f"Extracted name_partition_set: {name_partition_set}")
        data['name_partition_set'] = name_partition_set
        
        name_type_symbol = borrower_data.get('BorrowerName', {}).get('NameType', {}).get('symbol')
        if name_type_symbol is None:
            print("Reason for name_type_symbol None: Key not found or value empty")
        print(f"Extracted name_type_symbol: {name_type_symbol}")
        data['name_type_symbol'] = name_type_symbol
        
        name_type_description = borrower_data.get('BorrowerName', {}).get('NameType', {}).get('description')
        if name_type_description is None:
            print("Reason for name_type_description None: Key not found or value empty")
        print(f"Extracted name_type_description: {name_type_description}")
        data['name_type_description'] = name_type_description
        
        dispute_remarks_code = borrower_data.get('BorrowerName', {}).get('DisputeRemarks', {}).get('remarksCode', {}).get('symbol')
        if dispute_remarks_code is None:
            print("Reason for dispute_remarks_code None: Key not found or value empty")
        print(f"Extracted dispute_remarks_code: {dispute_remarks_code}")
        data['dispute_remarks_code'] = dispute_remarks_code
        
        dispute_remarks_date_str = borrower_data.get('BorrowerName', {}).get('DisputeRemarks', {}).get('remarksCode', {}).get('dateUpdated')
        if dispute_remarks_date_str is None:
            print("Reason for dispute_remarks_date None: Key not found or value empty")
        dispute_remarks_date = CreateCibilDetailsService._parse_date(dispute_remarks_date_str, 'dispute_remarks_date', 'BorrowerPersonalDetails') if dispute_remarks_date_str else None
        print(f"Extracted dispute_remarks_date: {dispute_remarks_date}")
        data['dispute_remarks_date'] = dispute_remarks_date
        
        try:
            personal_detail = BorrowerPersonalDetails.objects.create(**data)
            logger.info(f"Created BorrowerPersonalDetails with ID: {personal_detail.personal_detail_id}")
            print("Created BorrowerPersonalDetails")
            
        except Exception as e:
            logger.error(f"Error creating BorrowerPersonalDetails: {str(e)}, data: {data}", exc_info=True)
            print(f"Error creating BorrowerPersonalDetails: {str(e)}")

    @staticmethod
    def _create_address_details(cibil_asset_detail, address_data):
        """
        Helper method to create BorrowerAddressDetails records (handles single or list).
        """
        logger.debug(f"Creating BorrowerAddressDetails for cibil_asset_detail_id: {cibil_asset_detail.cibil_asset_detail_id}")
        print("Starting extraction for BorrowerAddressDetails")
        
        address_list = address_data if isinstance(address_data, list) else [address_data] if address_data else []
        
        for addr_item in address_list:
            data = {'cibil_asset_detail': cibil_asset_detail}
            
            dwelling_symbol = addr_item.get('Dwelling', {}).get('symbol')
            if dwelling_symbol is None:
                print("Reason for dwelling_symbol None: Key not found or value empty")
            print(f"Extracted dwelling_symbol: {dwelling_symbol}")
            data['dwelling_symbol'] = dwelling_symbol
            
            dwelling_description = addr_item.get('Dwelling', {}).get('description')
            if dwelling_description is None:
                print("Reason for dwelling_description None: Key not found or value empty")
            print(f"Extracted dwelling_description: {dwelling_description}")
            data['dwelling_description'] = dwelling_description
            
            dwelling_rank_str = addr_item.get('Dwelling', {}).get('rank')
            if dwelling_rank_str is None:
                print("Reason for dwelling_rank None: Key not found or value empty")
            dwelling_rank = int(dwelling_rank_str) if dwelling_rank_str and dwelling_rank_str.isdigit() else None
            print(f"Extracted dwelling_rank: {dwelling_rank}")
            data['dwelling_rank'] = dwelling_rank
            
            ownership_symbol = addr_item.get('Ownership', {}).get('symbol')
            if ownership_symbol is None:
                print("Reason for ownership_symbol None: Key not found or value empty")
            print(f"Extracted ownership_symbol: {ownership_symbol}")
            data['ownership_symbol'] = ownership_symbol
            
            ownership_description = addr_item.get('Ownership', {}).get('description')
            if ownership_description is None:
                print("Reason for ownership_description None: Key not found or value empty")
            print(f"Extracted ownership_description: {ownership_description}")
            data['ownership_description'] = ownership_description
            
            address_order_str = addr_item.get('addressOrder')
            if address_order_str is None:
                print("Reason for address_order None: Key not found or value empty")
            address_order = int(address_order_str) if address_order_str and address_order_str.isdigit() else None
            print(f"Extracted address_order: {address_order}")
            data['address_order'] = address_order
            
            date_reported_str = addr_item.get('dateReported')
            if date_reported_str is None:
                print("Reason for date_reported None: Key not found or value empty")
            date_reported = CreateCibilDetailsService._parse_date(date_reported_str, 'date_reported', 'BorrowerAddressDetails') if date_reported_str else None
            print(f"Extracted date_reported: {date_reported}")
            data['date_reported'] = date_reported
            
            partition_set = addr_item.get('partitionSet')
            if partition_set is None:
                print("Reason for partition_set None: Key not found or value empty")
            print(f"Extracted partition_set: {partition_set}")
            data['partition_set'] = partition_set
            
            address_serial_number = addr_item.get('CreditAddress', {}).get('SerialNumber')
            if address_serial_number is None:
                print("Reason for address_serial_number None: Key not found or value empty")
            print(f"Extracted address_serial_number: {address_serial_number}")
            data['address_serial_number'] = address_serial_number
            
            address_type = addr_item.get('CreditAddress', {}).get('AddressType')
            if address_type is None:
                print("Reason for address_type None: Key not found or value empty")
            print(f"Extracted address_type: {address_type}")
            data['address_type'] = address_type
            
            street_address = addr_item.get('CreditAddress', {}).get('StreetAddress')
            if street_address is None:
                print("Reason for street_address None: Key not found or value empty")
            print(f"Extracted street_address: {street_address}")
            data['street_address'] = street_address
            
            city = addr_item.get('CreditAddress', {}).get('City')
            if city is None:
                print("Reason for city None: Key not found or value empty")
            print(f"Extracted city: {city}")
            data['city'] = city
            
            postal_code = addr_item.get('CreditAddress', {}).get('PostalCode')
            if postal_code is None:
                print("Reason for postal_code None: Key not found or value empty")
            print(f"Extracted postal_code: {postal_code}")
            data['postal_code'] = postal_code
            
            region = addr_item.get('CreditAddress', {}).get('Region')
            if region is None:
                print("Reason for region None: Key not found or value empty")
            print(f"Extracted region: {region}")
            data['region'] = region
            
            origin_symbol = addr_item.get('Origin', {}).get('symbol')
            if origin_symbol is None:
                print("Reason for origin_symbol None: Key not found or value empty")
            print(f"Extracted origin_symbol: {origin_symbol}")
            data['origin_symbol'] = origin_symbol
            
            origin_description = addr_item.get('Origin', {}).get('description')
            if origin_description is None:
                print("Reason for origin_description None: Key not found or value empty")
            print(f"Extracted origin_description: {origin_description}")
            data['origin_description'] = origin_description
            
            enrich_mode = addr_item.get('enrichMode')
            if enrich_mode is None:
                print("Reason for enrich_mode None: Key not found or value empty")
            print(f"Extracted enrich_mode: {enrich_mode}")
            data['enrich_mode'] = enrich_mode
            
            source_reference = addr_item.get('Source', {}).get('Reference')
            if source_reference is None:
                print("Reason for source_reference None: Key not found or value empty")
            print(f"Extracted source_reference: {source_reference}")
            data['source_reference'] = source_reference
            
            source_inquiry_date_str = addr_item.get('Source', {}).get('InquiryDate')
            if source_inquiry_date_str is None:
                print("Reason for source_inquiry_date None: Key not found or value empty")
            source_inquiry_date = CreateCibilDetailsService._parse_date(source_inquiry_date_str, 'source_inquiry_date', 'BorrowerAddressDetails') if source_inquiry_date_str else None
            print(f"Extracted source_inquiry_date: {source_inquiry_date}")
            data['source_inquiry_date'] = source_inquiry_date
            
            source_locale = addr_item.get('Source', {}).get('Locale')
            if source_locale is None:
                print("Reason for source_locale None: Key not found or value empty")
            print(f"Extracted source_locale: {source_locale}")
            data['source_locale'] = source_locale
            
            source_bureau_symbol = addr_item.get('Source', {}).get('Bureau', {}).get('symbol')
            if source_bureau_symbol is None:
                print("Reason for source_bureau_symbol None: Key not found or value empty")
            print(f"Extracted source_bureau_symbol: {source_bureau_symbol}")
            data['source_bureau_symbol'] = source_bureau_symbol
            
            try:
                address_detail = BorrowerAddressDetails.objects.create(**data)
                logger.info(f"Created BorrowerAddressDetails with ID: {address_detail.address_id}")
                print("Created BorrowerAddressDetails")
                
            except Exception as e:
                logger.error(f"Error creating BorrowerAddressDetails: {str(e)}, data: {data}", exc_info=True)
                print(f"Error creating BorrowerAddressDetails: {str(e)}")

    @staticmethod
    def _create_employment_details(cibil_asset_detail, employer_data):
        """
        Helper method to create BorrowerEmploymentDetails records (handles single or list).
        """
        logger.debug(f"Creating BorrowerEmploymentDetails for cibil_asset_detail_id: {cibil_asset_detail.cibil_asset_detail_id}")
        print("Starting extraction for BorrowerEmploymentDetails")
        
        employer_list = employer_data if isinstance(employer_data, list) else [employer_data] if employer_data else []
        
        for emp_item in employer_list:
            data = {'cibil_asset_detail': cibil_asset_detail}
            
            income_str = emp_item.get('income')
            if income_str is None:
                print("Reason for income None: Key not found or value empty")
            income = float(income_str) if income_str else None
            print(f"Extracted income: {income}")
            data['income'] = income
            
            serial_number = emp_item.get('serialNumber')
            if serial_number is None:
                print("Reason for serial_number None: Key not found or value empty")
            print(f"Extracted serial_number: {serial_number}")
            data['serial_number'] = serial_number
            
            income_freq_symbol = emp_item.get('IncomeFreqIndicator', {}).get('symbol')
            if income_freq_symbol is None:
                print("Reason for income_freq_symbol None: Key not found or value empty")
            print(f"Extracted income_freq_symbol: {income_freq_symbol}")
            data['income_freq_symbol'] = income_freq_symbol
            
            income_freq_description = emp_item.get('IncomeFreqIndicator', {}).get('description')
            if income_freq_description is None:
                print("Reason for income_freq_description None: Key not found or value empty")
            print(f"Extracted income_freq_description: {income_freq_description}")
            data['income_freq_description'] = income_freq_description
            
            net_gross_symbol = emp_item.get('NetGrossIndicator', {}).get('symbol')
            if net_gross_symbol is None:
                print("Reason for net_gross_symbol None: Key not found or value empty")
            print(f"Extracted net_gross_symbol: {net_gross_symbol}")
            data['net_gross_symbol'] = net_gross_symbol
            
            net_gross_description = emp_item.get('NetGrossIndicator', {}).get('description')
            if net_gross_description is None:
                print("Reason for net_gross_description None: Key not found or value empty")
            print(f"Extracted net_gross_description: {net_gross_description}")
            data['net_gross_description'] = net_gross_description
            
            date_reported_str = emp_item.get('dateReported')
            if date_reported_str is None:
                print("Reason for date_reported None: Key not found or value empty")
            date_reported = CreateCibilDetailsService._parse_date(date_reported_str, 'date_reported', 'BorrowerEmploymentDetails') if date_reported_str else None
            print(f"Extracted date_reported: {date_reported}")
            data['date_reported'] = date_reported
            
            employer_name = emp_item.get('name')
            if employer_name is None:
                print("Reason for employer_name None: Key not found or value empty")
            print(f"Extracted employer_name: {employer_name}")
            data['employer_name'] = employer_name
            
            occupation_symbol = emp_item.get('OccupationCode', {}).get('symbol')
            if occupation_symbol is None:
                print("Reason for occupation_symbol None: Key not found or value empty")
            print(f"Extracted occupation_symbol: {occupation_symbol}")
            data['occupation_symbol'] = occupation_symbol
            
            occupation_description = emp_item.get('OccupationCode', {}).get('description')
            if occupation_description is None:
                print("Reason for occupation_description None: Key not found or value empty")
            print(f"Extracted occupation_description: {occupation_description}")
            data['occupation_description'] = occupation_description
            
            partition_set = emp_item.get('partitionSet')
            if partition_set is None:
                print("Reason for partition_set None: Key not found or value empty")
            print(f"Extracted partition_set: {partition_set}")
            data['partition_set'] = partition_set
            
            employer_address_type = emp_item.get('CreditAddress', {}).get('AddressType')
            if employer_address_type is None:
                print("Reason for employer_address_type None: Key not found or value empty")
            print(f"Extracted employer_address_type: {employer_address_type}")
            data['employer_address_type'] = employer_address_type
            
            employer_street_address = emp_item.get('CreditAddress', {}).get('StreetAddress')
            if employer_street_address is None:
                print("Reason for employer_street_address None: Key not found or value empty")
            print(f"Extracted employer_street_address: {employer_street_address}")
            data['employer_street_address'] = employer_street_address
            
            employer_city = emp_item.get('CreditAddress', {}).get('City')
            if employer_city is None:
                print("Reason for employer_city None: Key not found or value empty")
            print(f"Extracted employer_city: {employer_city}")
            data['employer_city'] = employer_city
            
            employer_postal_code = emp_item.get('CreditAddress', {}).get('PostalCode')
            if employer_postal_code is None:
                print("Reason for employer_postal_code None: Key not found or value empty")
            print(f"Extracted employer_postal_code: {employer_postal_code}")
            data['employer_postal_code'] = employer_postal_code
            
            employer_region = emp_item.get('CreditAddress', {}).get('Region')
            if employer_region is None:
                print("Reason for employer_region None: Key not found or value empty")
            print(f"Extracted employer_region: {employer_region}")
            data['employer_region'] = employer_region
            
            employer_account = emp_item.get('account')
            if employer_account is None:
                print("Reason for employer_account None: Key not found or value empty")
            print(f"Extracted employer_account: {employer_account}")
            data['employer_account'] = employer_account
            
            source_reference = emp_item.get('Source', {}).get('Reference')
            if source_reference is None:
                print("Reason for source_reference None: Key not found or value empty")
            print(f"Extracted source_reference: {source_reference}")
            data['source_reference'] = source_reference
            
            source_inquiry_date_str = emp_item.get('Source', {}).get('InquiryDate')
            if source_inquiry_date_str is None:
                print("Reason for source_inquiry_date None: Key not found or value empty")
            source_inquiry_date = CreateCibilDetailsService._parse_date(source_inquiry_date_str, 'source_inquiry_date', 'BorrowerEmploymentDetails') if source_inquiry_date_str else None
            print(f"Extracted source_inquiry_date: {source_inquiry_date}")
            data['source_inquiry_date'] = source_inquiry_date
            
            source_locale = emp_item.get('Source', {}).get('Locale')
            if source_locale is None:
                print("Reason for source_locale None: Key not found or value empty")
            print(f"Extracted source_locale: {source_locale}")
            data['source_locale'] = source_locale
            
            source_bureau_symbol = emp_item.get('Source', {}).get('Bureau', {}).get('symbol')
            if source_bureau_symbol is None:
                print("Reason for source_bureau_symbol None: Key not found or value empty")
            print(f"Extracted source_bureau_symbol: {source_bureau_symbol}")
            data['source_bureau_symbol'] = source_bureau_symbol
            
            try:
                employment_detail = BorrowerEmploymentDetails.objects.create(**data)
                logger.info(f"Created BorrowerEmploymentDetails with ID: {employment_detail.employment_id}")
                print("Created BorrowerEmploymentDetails")
                
            except Exception as e:
                logger.error(f"Error creating BorrowerEmploymentDetails: {str(e)}, data: {data}", exc_info=True)
                print(f"Error creating BorrowerEmploymentDetails: {str(e)}")

    @staticmethod
    def _create_tradelines(cibil_asset_detail, tradeline_data):
        """
        Helper method to create Tradeline records and their associated LoanDetails and PaymentHistory.
        """
        logger.debug(f"Creating Tradelines for cibil_asset_detail_id: {cibil_asset_detail.cibil_asset_detail_id}")
        print("Starting extraction for Tradeline")
        
        tradeline_list = tradeline_data.get('Tradeline', []) if isinstance(tradeline_data.get('Tradeline'), list) else [tradeline_data.get('Tradeline')] if tradeline_data.get('Tradeline') else []
        
        for tradeline_item in tradeline_list:
            if not isinstance(tradeline_item, dict):
                logger.warning(f"Invalid Tradeline item: {tradeline_item}")
                print(f"Invalid Tradeline item: {tradeline_item}")
                continue
            data = {'cibil_asset_detail': cibil_asset_detail}
            
            creditor_name = tradeline_item.get('creditorName')
            if creditor_name is None:
                print("Reason for creditor_name None: Key not found or value empty")
            print(f"Extracted creditor_name: {creditor_name}")
            data['creditor_name'] = creditor_name
            
            branch = tradeline_item.get('branch')
            if branch is None:
                print("Reason for branch None: Key not found or value empty")
            print(f"Extracted branch: {branch}")
            data['branch'] = branch
            
            account_number = tradeline_item.get('accountNumber')
            if account_number is None:
                print("Reason for account_number None: Key not found or value empty")
            print(f"Extracted account_number: {account_number}")
            data['account_number'] = account_number
            
            account_type_symbol = tradeline_item.get('GrantedTrade', {}).get('AccountType', {}).get('symbol')
            if account_type_symbol is None:
                print("Reason for account_type_symbol None: Key not found or value empty")
            print(f"Extracted account_type_symbol: {account_type_symbol}")
            data['account_type_symbol'] = account_type_symbol
            
            account_type_description = tradeline_item.get('GrantedTrade', {}).get('AccountType', {}).get('description')
            if account_type_description is None:
                print("Reason for account_type_description None: Key not found or value empty")
            print(f"Extracted account_type_description: {account_type_description}")
            data['account_type_description'] = account_type_description
            
            current_balance_str = tradeline_item.get('currentBalance')
            if current_balance_str is None:
                print("Reason for current_balance None: Key not found or value empty")
            current_balance = float(current_balance_str) if current_balance_str else None
            print(f"Extracted current_balance: {current_balance}")
            data['current_balance'] = current_balance
            
            high_balance_str = tradeline_item.get('highBalance')
            if high_balance_str is None:
                print("Reason for high_balance None: Key not found or value empty")
            high_balance = float(high_balance_str) if high_balance_str else None
            print(f"Extracted high_balance: {high_balance}")
            data['high_balance'] = high_balance
            
            date_opened_str = tradeline_item.get('dateOpened')
            if date_opened_str is None:
                print("Reason for date_opened None: Key not found or value empty")
            date_opened = CreateCibilDetailsService._parse_date(date_opened_str, 'date_opened', 'Tradeline') if date_opened_str else None
            print(f"Extracted date_opened: {date_opened}")
            data['date_opened'] = date_opened
            
            date_reported_str = tradeline_item.get('dateReported')
            if date_reported_str is None:
                print("Reason for date_reported None: Key not found or value empty")
            date_reported = CreateCibilDetailsService._parse_date(date_reported_str, 'date_reported', 'Tradeline') if date_reported_str else None
            print(f"Extracted date_reported: {date_reported}")
            data['date_reported'] = date_reported
            
            date_account_status_str = tradeline_item.get('dateAccountStatus')
            if date_account_status_str is None:
                print("Reason for date_account_status None: Key not found or value empty")
            date_account_status = CreateCibilDetailsService._parse_date(date_account_status_str, 'date_account_status', 'Tradeline') if date_account_status_str else None
            print(f"Extracted date_account_status: {date_account_status}")
            data['date_account_status'] = date_account_status
            
            accounts_sold_to = tradeline_item.get('accountsSoldTo')
            if accounts_sold_to is None:
                print("Reason for accounts_sold_to None: Key not found or value empty")
            print(f"Extracted accounts_sold_to: {accounts_sold_to}")
            data['accounts_sold_to'] = accounts_sold_to
            
            bureau = tradeline_item.get('bureau')
            if bureau is None:
                print("Reason for bureau None: Key not found or value empty")
            print(f"Extracted bureau: {bureau}")
            data['bureau'] = bureau
            
            subscriber_code = tradeline_item.get('subscriberCode')
            if subscriber_code is None:
                print("Reason for subscriber_code None: Key not found or value empty")
            print(f"Extracted subscriber_code: {subscriber_code}")
            data['subscriber_code'] = subscriber_code
            
            account_designator_symbol = tradeline_item.get('AccountDesignator', {}).get('symbol')
            if account_designator_symbol is None:
                print("Reason for account_designator_symbol None: Key not found or value empty")
            print(f"Extracted account_designator_symbol: {account_designator_symbol}")
            data['account_designator_symbol'] = account_designator_symbol
            
            account_designator_description = tradeline_item.get('AccountDesignator', {}).get('description')
            if account_designator_description is None:
                print("Reason for account_designator_description None: Key not found or value empty")
            print(f"Extracted account_designator_description: {account_designator_description}")
            data['account_designator_description'] = account_designator_description
            
            account_condition_symbol = tradeline_item.get('AccountCondition', {}).get('symbol')
            if account_condition_symbol is None:
                print("Reason for account_condition_symbol None: Key not found or value empty")
            print(f"Extracted account_condition_symbol: {account_condition_symbol}")
            data['account_condition_symbol'] = account_condition_symbol
            
            account_condition_description = tradeline_item.get('AccountCondition', {}).get('description')
            if account_condition_description is None:
                print("Reason for account_condition_description None: Key not found or value empty")
            print(f"Extracted account_condition_description: {account_condition_description}")
            data['account_condition_description'] = account_condition_description
            
            source_reference = tradeline_item.get('Source', {}).get('Reference')
            if source_reference is None:
                print("Reason for source_reference None: Key not found or value empty")
            print(f"Extracted source_reference: {source_reference}")
            data['source_reference'] = source_reference
            
            source_inquiry_date_str = tradeline_item.get('Source', {}).get('InquiryDate')
            if source_inquiry_date_str is None:
                print("Reason for source_inquiry_date None: Key not found or value empty")
            source_inquiry_date = CreateCibilDetailsService._parse_date(source_inquiry_date_str, 'source_inquiry_date', 'Tradeline') if source_inquiry_date_str else None
            print(f"Extracted source_inquiry_date: {source_inquiry_date}")
            data['source_inquiry_date'] = source_inquiry_date
            
            source_locale = tradeline_item.get('Source', {}).get('Locale')
            if source_locale is None:
                print("Reason for source_locale None: Key not found or value empty")
            print(f"Extracted source_locale: {source_locale}")
            data['source_locale'] = source_locale
            
            source_bureau_symbol = tradeline_item.get('Source', {}).get('Bureau', {}).get('symbol')
            if source_bureau_symbol is None:
                print("Reason for source_bureau_symbol None: Key not found or value empty")
            print(f"Extracted source_bureau_symbol: {source_bureau_symbol}")
            data['source_bureau_symbol'] = source_bureau_symbol
            
            try:
                tradeline_obj = Tradeline.objects.create(**data)
                logger.info(f"Created Tradeline with ID: {tradeline_obj.tradeline_id}")
                print("Created Tradeline")
                
                # Create associated LoanDetails
                CreateCibilDetailsService._create_loan_details(tradeline_obj, tradeline_item.get('GrantedTrade', {}))
                
            except Exception as e:
                logger.error(f"Error creating Tradeline: {str(e)}, data: {data}", exc_info=True)
                print(f"Error creating Tradeline: {str(e)}")

    @staticmethod
    def _create_loan_details(tradeline, granted_trade_data):
        """
        Helper method to create LoanDetails records and their associated PaymentHistory (handles single or list).
        """
        logger.debug(f"Creating LoanDetails for tradeline_id: {tradeline.tradeline_id}")
        print("Starting extraction for LoanDetails")
        
        loan_list = granted_trade_data if isinstance(granted_trade_data, list) else [granted_trade_data] if granted_trade_data else []
        
        for loan_item in loan_list:
            data = {'tradeline': tradeline}
            
            loan_type_symbol = loan_item.get('AccountType', {}).get('symbol')
            if loan_type_symbol is None:
                print("Reason for loan_type_symbol None: Key not found or value empty")
            print(f"Extracted loan_type_symbol: {loan_type_symbol}")
            data['loan_type_symbol'] = loan_type_symbol
            
            loan_type_description = loan_item.get('AccountType', {}).get('description')
            if loan_type_description is None:
                print("Reason for loan_type_description None: Key not found or value empty")
            print(f"Extracted loan_type_description: {loan_type_description}")
            data['loan_type_description'] = loan_type_description
            
            credit_type_symbol = loan_item.get('CreditType', {}).get('symbol')
            if credit_type_symbol is None:
                print("Reason for credit_type_symbol None: Key not found or value empty")
            print(f"Extracted credit_type_symbol: {credit_type_symbol}")
            data['credit_type_symbol'] = credit_type_symbol
            
            credit_type_description = loan_item.get('CreditType', {}).get('description')
            if credit_type_description is None:
                print("Reason for credit_type_description None: Key not found or value empty")
            print(f"Extracted credit_type_description: {credit_type_description}")
            data['credit_type_description'] = credit_type_description
            
            interest_rate_str = loan_item.get('interestRate')
            if interest_rate_str is None:
                print("Reason for interest_rate None: Key not found or value empty")
            interest_rate = float(interest_rate_str) if interest_rate_str else None
            print(f"Extracted interest_rate: {interest_rate}")
            data['interest_rate'] = interest_rate
            
            emi_amount_str = loan_item.get('EMIAmount')
            if emi_amount_str is None:
                print("Reason for emi_amount None: Key not found or value empty")
            emi_amount = float(emi_amount_str) if emi_amount_str else None
            print(f"Extracted emi_amount: {emi_amount}")
            data['emi_amount'] = emi_amount
            
            credit_limit_str = loan_item.get('CreditLimit')
            if credit_limit_str is None:
                print("Reason for credit_limit None: Key not found or value empty")
            credit_limit = float(credit_limit_str) if credit_limit_str else None
            print(f"Extracted credit_limit: {credit_limit}")
            data['credit_limit'] = credit_limit
            
            cash_limit_str = loan_item.get('CashLimit')
            if cash_limit_str is None:
                print("Reason for cash_limit None: Key not found or value empty")
            cash_limit = float(cash_limit_str) if cash_limit_str else None
            print(f"Extracted cash_limit: {cash_limit}")
            data['cash_limit'] = cash_limit
            
            term_months_str = loan_item.get('termMonths')
            if term_months_str is None:
                print("Reason for term_months None: Key not found or value empty")
            term_months = int(term_months_str) if term_months_str and term_months_str.isdigit() else None
            print(f"Extracted term_months: {term_months}")
            data['term_months'] = term_months
            
            amount_past_due_str = loan_item.get('amountPastDue')
            if amount_past_due_str is None:
                print("Reason for amount_past_due None: Key not found or value empty")
            amount_past_due = float(amount_past_due_str) if amount_past_due_str else None
            print(f"Extracted amount_past_due: {amount_past_due}")
            data['amount_past_due'] = amount_past_due
            
            actual_payment_amount_str = loan_item.get('actualPaymentAmount')
            if actual_payment_amount_str is None:
                print("Reason for actual_payment_amount None: Key not found or value empty")
            actual_payment_amount = float(actual_payment_amount_str) if actual_payment_amount_str else None
            print(f"Extracted actual_payment_amount: {actual_payment_amount}")
            data['actual_payment_amount'] = actual_payment_amount
            
            collateral_type_symbol = loan_item.get('CollateralType', {}).get('symbol')
            if collateral_type_symbol is None:
                print("Reason for collateral_type_symbol None: Key not found or value empty")
            print(f"Extracted collateral_type_symbol: {collateral_type_symbol}")
            data['collateral_type_symbol'] = collateral_type_symbol
            
            collateral_type_description = loan_item.get('CollateralType', {}).get('description')
            if collateral_type_description is None:
                print("Reason for collateral_type_description None: Key not found or value empty")
            print(f"Extracted collateral_type_description: {collateral_type_description}")
            data['collateral_type_description'] = collateral_type_description
            
            collateral_str = loan_item.get('collateral')
            if collateral_str is None:
                print("Reason for collateral None: Key not found or value empty")
            collateral = float(collateral_str) if collateral_str else None
            print(f"Extracted collateral: {collateral}")
            data['collateral'] = collateral
            
            term_type_symbol = loan_item.get('TermType', {}).get('symbol')
            if term_type_symbol is None:
                print("Reason for term_type_symbol None: Key not found or value empty")
            print(f"Extracted term_type_symbol: {term_type_symbol}")
            data['term_type_symbol'] = term_type_symbol
            
            term_type_description = loan_item.get('TermType', {}).get('description')
            if term_type_description is None:
                print("Reason for term_type_description None: Key not found or value empty")
            print(f"Extracted term_type_description: {term_type_description}")
            data['term_type_description'] = term_type_description
            
            payment_frequency_symbol = loan_item.get('PaymentFrequency', {}).get('symbol')
            if payment_frequency_symbol is None:
                print("Reason for payment_frequency_symbol None: Key not found or value empty")
            print(f"Extracted payment_frequency_symbol: {payment_frequency_symbol}")
            data['payment_frequency_symbol'] = payment_frequency_symbol
            
            payment_frequency_description = loan_item.get('PaymentFrequency', {}).get('description')
            if payment_frequency_description is None:
                print("Reason for payment_frequency_description None: Key not found or value empty")
            print(f"Extracted payment_frequency_description: {payment_frequency_description}")
            data['payment_frequency_description'] = payment_frequency_description
            
            serial_number = loan_item.get('serialNumber')
            if serial_number is None:
                print("Reason for serial_number None: Key not found or value empty")
            print(f"Extracted serial_number: {serial_number}")
            data['serial_number'] = serial_number
            
            date_last_payment_str = loan_item.get('dateLastPayment')
            if date_last_payment_str is None:
                print("Reason for date_last_payment None: Key not found or value empty")
            date_last_payment = CreateCibilDetailsService._parse_date(date_last_payment_str, 'date_last_payment', 'LoanDetails') if date_last_payment_str else None
            print(f"Extracted date_last_payment: {date_last_payment}")
            data['date_last_payment'] = date_last_payment
            
            try:
                loan_detail = LoanDetails.objects.create(**data)
                logger.info(f"Created LoanDetails with ID: {loan_detail.loan_detail_id}")
                print("Created LoanDetails")
                
                # Create associated PaymentHistory
                CreateCibilDetailsService._create_payment_histories(loan_detail, loan_item.get('PayStatusHistory', {}))
                
            except Exception as e:
                logger.error(f"Error creating LoanDetails: {str(e)}, data: {data}", exc_info=True)
                print(f"Error creating LoanDetails: {str(e)}")

    @staticmethod
    def _create_payment_histories(loan_detail, pay_status_data):
        """
        Helper method to create PaymentHistory records (handles single or list for MonthlyPayStatus).
        """
        logger.debug(f"Creating PaymentHistory for loan_detail_id: {loan_detail.loan_detail_id}")
        print("Starting extraction for PaymentHistory")
        
        pay_list = pay_status_data.get('MonthlyPayStatus', []) if isinstance(pay_status_data.get('MonthlyPayStatus'), list) else [pay_status_data.get('MonthlyPayStatus', {})] if pay_status_data.get('MonthlyPayStatus') else []
        
        pay_status_history_start_date_str = pay_status_data.get('startDate')
        if pay_status_history_start_date_str is None:
            print("Reason for pay_status_history_start_date None: Key not found or value empty")
        pay_status_history_start_date = CreateCibilDetailsService._parse_date(pay_status_history_start_date_str, 'pay_status_history_start_date', 'PaymentHistory') if pay_status_history_start_date_str else None
        print(f"Extracted pay_status_history_start_date: {pay_status_history_start_date}")
        
        pay_status_history_end_date_str = pay_status_data.get('endDate')
        if pay_status_history_end_date_str is None:
            print("Reason for pay_status_history_end_date None: Key not found or value empty")
        pay_status_history_end_date = CreateCibilDetailsService._parse_date(pay_status_history_end_date_str, 'pay_status_history_end_date', 'PaymentHistory') if pay_status_history_end_date_str else None
        print(f"Extracted pay_status_history_end_date: {pay_status_history_end_date}")
        
        monthly_pay_status_description = pay_status_data.get('status')
        if monthly_pay_status_description is None:
            print("Reason for monthly_pay_status_description None: Key not found or value empty")
        print(f"Extracted monthly_pay_status_description: {monthly_pay_status_description}")
        
        worst_pay_status_symbol = pay_status_data.get('WorstPayStatus', {}).get('symbol')
        if worst_pay_status_symbol is None:
            print("Reason for worst_pay_status_symbol None: Key not found or value empty")
        print(f"Extracted worst_pay_status_symbol: {worst_pay_status_symbol}")
        
        worst_pay_status_description = pay_status_data.get('WorstPayStatus', {}).get('description')
        if worst_pay_status_description is None:
            print("Reason for worst_pay_status_description None: Key not found or value empty")
        print(f"Extracted worst_pay_status_description: {worst_pay_status_description}")
        
        payment_status = pay_status_data.get('status')
        if payment_status is None:
            print("Reason for payment_status None: Key not found or value empty")
        print(f"Extracted payment_status: {payment_status}")
        
        for pay_item in pay_list:
            data = {'loan_detail': loan_detail}
            
            data['pay_status_history_start_date'] = pay_status_history_start_date
            
            data['pay_status_history_end_date'] = pay_status_history_end_date
            
            monthly_pay_status_date_str = pay_item.get('date') if isinstance(pay_item, dict) else None
            if monthly_pay_status_date_str is None:
                print("Reason for monthly_pay_status_date None: Key not found or value empty")
            monthly_pay_status_date = CreateCibilDetailsService._parse_date(monthly_pay_status_date_str, 'monthly_pay_status_date', 'PaymentHistory') if monthly_pay_status_date_str else None
            print(f"Extracted monthly_pay_status_date: {monthly_pay_status_date}")
            data['monthly_pay_status_date'] = monthly_pay_status_date
            
            monthly_pay_status = pay_item.get('status') if isinstance(pay_item, dict) else None
            if monthly_pay_status is None:
                print("Reason for monthly_pay_status None: Key not found or value empty")
            print(f"Extracted monthly_pay_status: {monthly_pay_status}")
            data['monthly_pay_status'] = monthly_pay_status
            
            data['monthly_pay_status_description'] = monthly_pay_status_description
            
            data['worst_pay_status_symbol'] = worst_pay_status_symbol
            
            data['worst_pay_status_description'] = worst_pay_status_description
            
            data['payment_status'] = payment_status
            
            try:
                payment_history = PaymentHistory.objects.create(**data)
                logger.info(f"Created PaymentHistory with ID: {payment_history.payment_history_id}")
                print("Created PaymentHistory")
                
            except Exception as e:
                logger.error(f"Error creating PaymentHistory: {str(e)}, data: {data}", exc_info=True)
                print(f"Error creating PaymentHistory: {str(e)}")

    @staticmethod
    def _create_credit_score_factors(cibil_asset_detail, credit_score_factors_data):
        """
        Helper method to create CreditScoreFactor records.
        """
        logger.debug(f"Creating CreditScoreFactor for cibil_asset_detail_id: {cibil_asset_detail.cibil_asset_detail_id}")
        print("Starting extraction for CreditScoreFactor")
        
        factors_list = credit_score_factors_data if isinstance(credit_score_factors_data, list) else []
        
        for factor_item in factors_list:
            data = {'cibil_asset_detail': cibil_asset_detail}
            
            bureau_code = factor_item.get('bureauCode')
            if bureau_code is None:
                print("Reason for bureau_code None: Key not found or value empty")
            print(f"Extracted bureau_code: {bureau_code}")
            data['bureau_code'] = bureau_code
            
            factor_symbol = factor_item.get('Factor', {}).get('symbol')
            if factor_symbol is None:
                print("Reason for factor_symbol None: Key not found or value empty")
            print(f"Extracted factor_symbol: {factor_symbol}")
            data['factor_symbol'] = factor_symbol
            
            factor_description = factor_item.get('Factor', {}).get('description')
            if factor_description is None:
                print("Reason for factor_description None: Key not found or value empty")
            print(f"Extracted factor_description: {factor_description}")
            data['factor_description'] = factor_description
            
            factor_rank_str = factor_item.get('Factor', {}).get('rank')
            if factor_rank_str is None:
                print("Reason for factor_rank None: Key not found or value empty")
            factor_rank = int(factor_rank_str) if factor_rank_str and factor_rank_str.isdigit() else None
            print(f"Extracted factor_rank: {factor_rank}")
            data['factor_rank'] = factor_rank
            
            factor_abbreviation = factor_item.get('Factor', {}).get('abbreviation')
            if factor_abbreviation is None:
                print("Reason for factor_abbreviation None: Key not found or value empty")
            print(f"Extracted factor_abbreviation: {factor_abbreviation}")
            data['factor_abbreviation'] = factor_abbreviation
            
            factor_explain = factor_item.get('FactorText', [None, None])[0]
            if factor_explain is None:
                print("Reason for factor_explain None: Key not found or value empty")
            print(f"Extracted factor_explain: {factor_explain}")
            data['factor_explain'] = factor_explain
            
            factor_text = factor_item.get('FactorText', [None, None])[1]
            if factor_text is None:
                print("Reason for factor_text None: Key not found or value empty")
            print(f"Extracted factor_text: {factor_text}")
            data['factor_text'] = factor_text
            
            try:
                credit_score_factor = CreditScoreFactor.objects.create(**data)
                logger.info(f"Created CreditScoreFactor with ID: {credit_score_factor.factor_id}")
                print("Created CreditScoreFactor")
                
            except Exception as e:
                logger.error(f"Error creating CreditScoreFactor: {str(e)}, data: {data}", exc_info=True)
                print(f"Error creating CreditScoreFactor: {str(e)}")

    @staticmethod
    def _create_identifier_details(cibil_asset_detail, identifier_data):
        """
        Helper method to create IdentifierDetails records.
        """
        logger.debug(f"Creating IdentifierDetails for cibil_asset_detail_id: {cibil_asset_detail.cibil_asset_detail_id}")
        print("Starting extraction for IdentifierDetails")
        
        identifiers_list = identifier_data if isinstance(identifier_data, list) else []
        
        for id_item in identifiers_list:
            data = {'cibil_asset_detail': cibil_asset_detail}
            
            identifier_name = id_item.get('ID', {}).get('IdentifierName')
            if identifier_name is None:
                print("Reason for identifier_name None: Key not found or value empty")
            print(f"Extracted identifier_name: {identifier_name}")
            data['identifier_name'] = identifier_name
            
            identifier_id_value = id_item.get('ID', {}).get('Id')
            if identifier_id_value is None:
                print("Reason for identifier_id_value None: Key not found or value empty")
            print(f"Extracted identifier_id_value: {identifier_id_value}")
            data['identifier_id_value'] = identifier_id_value
            
            serial_number = id_item.get('ID', {}).get('SerialNumber')
            if serial_number is None:
                print("Reason for serial_number None: Key not found or value empty")
            print(f"Extracted serial_number: {serial_number}")
            data['serial_number'] = serial_number
            
            enrich_mode = id_item.get('enrichMode')
            if enrich_mode is None:
                print("Reason for enrich_mode None: Key not found or value empty")
            print(f"Extracted enrich_mode: {enrich_mode}")
            data['enrich_mode'] = enrich_mode
            
            source_reference = id_item.get('Source', {}).get('Reference')
            if source_reference is None:
                print("Reason for source_reference None: Key not found or value empty")
            print(f"Extracted source_reference: {source_reference}")
            data['source_reference'] = source_reference
            
            source_inquiry_date_str = id_item.get('Source', {}).get('InquiryDate')
            if source_inquiry_date_str is None:
                print("Reason for source_inquiry_date None: Key not found or value empty")
            source_inquiry_date = CreateCibilDetailsService._parse_date(source_inquiry_date_str, 'source_inquiry_date', 'IdentifierDetails') if source_inquiry_date_str else None
            print(f"Extracted source_inquiry_date: {source_inquiry_date}")
            data['source_inquiry_date'] = source_inquiry_date
            
            source_locale = id_item.get('Source', {}).get('Locale')
            if source_locale is None:
                print("Reason for source_locale None: Key not found or value empty")
            print(f"Extracted source_locale: {source_locale}")
            data['source_locale'] = source_locale
            
            source_borrower_key = id_item.get('Source', {}).get('BorrowerKey')
            if source_borrower_key is None:
                print("Reason for source_borrower_key None: Key not found or value empty")
            print(f"Extracted source_borrower_key: {source_borrower_key}")
            data['source_borrower_key'] = source_borrower_key
            
            source_bureau_symbol = id_item.get('Source', {}).get('Bureau', {}).get('symbol')
            if source_bureau_symbol is None:
                print("Reason for source_bureau_symbol None: Key not found or value empty")
            print(f"Extracted source_bureau_symbol: {source_bureau_symbol}")
            data['source_bureau_symbol'] = source_bureau_symbol
            
            try:
                identifier_detail = IdentifierDetails.objects.create(**data)
                logger.info(f"Created IdentifierDetails with ID: {identifier_detail.identifier_id}")
                print("Created IdentifierDetails")
                
            except Exception as e:
                logger.error(f"Error creating IdentifierDetails: {str(e)}, data: {data}", exc_info=True)
                print(f"Error creating IdentifierDetails: {str(e)}")

    @staticmethod
    def _create_contact_details(cibil_asset_detail, telephone_data, email_data):
        """
        Helper method to create BorrowerContactDetails record (assumes single for simplicity).
        """
        logger.debug(f"Creating BorrowerContactDetails for cibil_asset_detail_id: {cibil_asset_detail.cibil_asset_detail_id}")
        print("Starting extraction for BorrowerContactDetails")
        
        data = {'cibil_asset_detail': cibil_asset_detail}
        
        # Email fields from email_data
        email_serial_number = email_data.get('serialNumber')
        if email_serial_number is None:
            print("Reason for email_serial_number None: Key not found or value empty")
        print(f"Extracted email_serial_number: {email_serial_number}")
        data['email_serial_number'] = email_serial_number
        
        email = email_data.get('Email')
        if email is None:
            print("Reason for email None: Key not found or value empty")
        print(f"Extracted email: {email}")
        data['email'] = email
        
        # Phone fields from telephone_data
        phone_partition_set = telephone_data.get('partitionSet')
        if phone_partition_set is None:
            print("Reason for phone_partition_set None: Key not found or value empty")
        print(f"Extracted phone_partition_set: {phone_partition_set}")
        data['phone_partition_set'] = phone_partition_set
        
        phone_serial_number = telephone_data.get('PhoneNumber', {}).get('SerialNumber')
        if phone_serial_number is None:
            print("Reason for phone_serial_number None: Key not found or value empty")
        print(f"Extracted phone_serial_number: {phone_serial_number}")
        data['phone_serial_number'] = phone_serial_number
        
        phone_number = telephone_data.get('PhoneNumber', {}).get('Number')
        if phone_number is None:
            print("Reason for phone_number None: Key not found or value empty")
        print(f"Extracted phone_number: {phone_number}")
        data['phone_number'] = phone_number
        
        phone_enrich_mode = telephone_data.get('enrichMode')
        if phone_enrich_mode is None:
            print("Reason for phone_enrich_mode None: Key not found or value empty")
        print(f"Extracted phone_enrich_mode: {phone_enrich_mode}")
        data['phone_enrich_mode'] = phone_enrich_mode
        
        phone_type_symbol = telephone_data.get('PhoneType', {}).get('symbol')
        if phone_type_symbol is None:
            print("Reason for phone_type_symbol None: Key not found or value empty")
        print(f"Extracted phone_type_symbol: {phone_type_symbol}")
        data['phone_type_symbol'] = phone_type_symbol
        
        phone_type_description = telephone_data.get('PhoneType', {}).get('description')
        if phone_type_description is None:
            print("Reason for phone_type_description None: Key not found or value empty")
        print(f"Extracted phone_type_description: {phone_type_description}")
        data['phone_type_description'] = phone_type_description
        
        phone_source_reference = telephone_data.get('Source', {}).get('Reference')
        if phone_source_reference is None:
            print("Reason for phone_source_reference None: Key not found or value empty")
        print(f"Extracted phone_source_reference: {phone_source_reference}")
        data['phone_source_reference'] = phone_source_reference
        
        phone_source_inquiry_date_str = telephone_data.get('Source', {}).get('InquiryDate')
        if phone_source_inquiry_date_str is None:
            print("Reason for phone_source_inquiry_date None: Key not found or value empty")
        phone_source_inquiry_date = CreateCibilDetailsService._parse_date(phone_source_inquiry_date_str, 'phone_source_inquiry_date', 'BorrowerContactDetails') if phone_source_inquiry_date_str else None
        print(f"Extracted phone_source_inquiry_date: {phone_source_inquiry_date}")
        data['phone_source_inquiry_date'] = phone_source_inquiry_date
        
        phone_source_locale = telephone_data.get('Source', {}).get('Locale')
        if phone_source_locale is None:
            print("Reason for phone_source_locale None: Key not found or value empty")
        print(f"Extracted phone_source_locale: {phone_source_locale}")
        data['phone_source_locale'] = phone_source_locale
        
        phone_source_bureau_symbol = telephone_data.get('Source', {}).get('Bureau', {}).get('symbol')
        if phone_source_bureau_symbol is None:
            print("Reason for phone_source_bureau_symbol None: Key not found or value empty")
        print(f"Extracted phone_source_bureau_symbol: {phone_source_bureau_symbol}")
        data['phone_source_bureau_symbol'] = phone_source_bureau_symbol
        
        try:
            contact_detail = BorrowerContactDetails.objects.create(**data)
            logger.info(f"Created BorrowerContactDetails with ID: {contact_detail.contact_id}")
            print("Created BorrowerContactDetails")
            
        except Exception as e:
            logger.error(f"Error creating BorrowerContactDetails: {str(e)}, data: {data}", exc_info=True)
            print(f"Error creating BorrowerContactDetails: {str(e)}")

    @staticmethod
    def _create_credit_statement_details(cibil_asset_detail, statement_data):
        """
        Helper method to create CreditStatementDetails record.
        """
        logger.debug(f"Creating CreditStatementDetails for cibil_asset_detail_id: {cibil_asset_detail.cibil_asset_detail_id}")
        print("Starting extraction for CreditStatementDetails")
        
        data = {'cibil_asset_detail': cibil_asset_detail}
        
        statement_type_symbol = statement_data.get('StatementType', {}).get('symbol')
        if statement_type_symbol is None:
            print("Reason for statement_type_symbol None: Key not found or value empty")
        print(f"Extracted statement_type_symbol: {statement_type_symbol}")
        data['statement_type_symbol'] = statement_type_symbol
        
        statement_type_description = statement_data.get('StatementType', {}).get('description')
        if statement_type_description is None:
            print("Reason for statement_type_description None: Key not found or value empty")
        print(f"Extracted statement_type_description: {statement_type_description}")
        data['statement_type_description'] = statement_type_description
        
        statement = statement_data.get('statement')
        if statement is None:
            print("Reason for statement None: Key not found or value empty")
        print(f"Extracted statement: {statement}")
        data['statement'] = statement
        
        statement_date_updated_str = statement_data.get('dateUpdated')
        if statement_date_updated_str is None:
            print("Reason for statement_date_updated None: Key not found or value empty")
        statement_date_updated = CreateCibilDetailsService._parse_date(statement_date_updated_str, 'statement_date_updated', 'CreditStatementDetails') if statement_date_updated_str else None
        print(f"Extracted statement_date_updated: {statement_date_updated}")
        data['statement_date_updated'] = statement_date_updated
        
        statement_source_reference = statement_data.get('Source', {}).get('Reference')
        if statement_source_reference is None:
            print("Reason for statement_source_reference None: Key not found or value empty")
        print(f"Extracted statement_source_reference: {statement_source_reference}")
        data['statement_source_reference'] = statement_source_reference
        
        statement_source_inquiry_date_str = statement_data.get('Source', {}).get('InquiryDate')
        if statement_source_inquiry_date_str is None:
            print("Reason for statement_source_inquiry_date None: Key not found or value empty")
        statement_source_inquiry_date = CreateCibilDetailsService._parse_date(statement_source_inquiry_date_str, 'statement_source_inquiry_date', 'CreditStatementDetails') if statement_source_inquiry_date_str else None
        print(f"Extracted statement_source_inquiry_date: {statement_source_inquiry_date}")
        data['statement_source_inquiry_date'] = statement_source_inquiry_date
        
        statement_source_locale = statement_data.get('Source', {}).get('Locale')
        if statement_source_locale is None:
            print("Reason for statement_source_locale None: Key not found or value empty")
        print(f"Extracted statement_source_locale: {statement_source_locale}")
        data['statement_source_locale'] = statement_source_locale
        
        statement_source_bureau_symbol = statement_data.get('Source', {}).get('Bureau', {}).get('symbol')
        if statement_source_bureau_symbol is None:
            print("Reason for statement_source_bureau_symbol None: Key not found or value empty")
        print(f"Extracted statement_source_bureau_symbol: {statement_source_bureau_symbol}")
        data['statement_source_bureau_symbol'] = statement_source_bureau_symbol
        
        message_code_symbol = statement_data.get('Message', {}).get('Code', {}).get('symbol')
        if message_code_symbol is None:
            print("Reason for message_code_symbol None: Key not found or value empty")
        print(f"Extracted message_code_symbol: {message_code_symbol}")
        data['message_code_symbol'] = message_code_symbol
        
        message_code_description = statement_data.get('Message', {}).get('Code', {}).get('description')
        if message_code_description is None:
            print("Reason for message_code_description None: Key not found or value empty")
        print(f"Extracted message_code_description: {message_code_description}")
        data['message_code_description'] = message_code_description
        
        message_text = statement_data.get('Message', {}).get('text')
        if message_text is None:
            print("Reason for message_text None: Key not found or value empty")
        print(f"Extracted message_text: {message_text}")
        data['message_text'] = message_text
        
        message_type_symbol = statement_data.get('Message', {}).get('Type', {}).get('symbol')
        if message_type_symbol is None:
            print("Reason for message_type_symbol None: Key not found or value empty")
        print(f"Extracted message_type_symbol: {message_type_symbol}")
        data['message_type_symbol'] = message_type_symbol
        
        message_type_description = statement_data.get('Message', {}).get('Type', {}).get('description')
        if message_type_description is None:
            print("Reason for message_type_description None: Key not found or value empty")
        print(f"Extracted message_type_description: {message_type_description}")
        data['message_type_description'] = message_type_description
        
        source_inquiry_date_str = statement_data.get('Source', {}).get('InquiryDate')
        if source_inquiry_date_str is None:
            print("Reason for source_inquiry_date None: Key not found or value empty")
        source_inquiry_date = CreateCibilDetailsService._parse_date(source_inquiry_date_str, 'source_inquiry_date', 'CreditStatementDetails') if source_inquiry_date_str else None
        print(f"Extracted source_inquiry_date: {source_inquiry_date}")
        data['source_inquiry_date'] = source_inquiry_date
        
        source_bureau_symbol = statement_data.get('Source', {}).get('Bureau', {}).get('symbol')
        if source_bureau_symbol is None:
            print("Reason for source_bureau_symbol None: Key not found or value empty")
        print(f"Extracted source_bureau_symbol: {source_bureau_symbol}")
        data['source_bureau_symbol'] = source_bureau_symbol
        
        try:
            credit_statement_detail = CreditStatementDetails.objects.create(**data)
            logger.info(f"Created CreditStatementDetails with ID: {credit_statement_detail.statement_id}")
            print("Created CreditStatementDetails")
            
        except Exception as e:
            logger.error(f"Error creating CreditStatementDetails: {str(e)}, data: {data}", exc_info=True)
            print(f"Error creating CreditStatementDetails: {str(e)}")





