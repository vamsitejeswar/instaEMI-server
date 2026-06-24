from rest_framework import serializers
from apps.customer.models.customer_models import (
    CustomerCibilAssets,
    CustomerCibilCheckHistory,
    CustomerClientKeyJunctionModel,
    Customer,
    
)

from apps.cibil_integration.models.cibil_intigration_models import CibilEnquiryLogModel
import logging,json
from apps.cibil_integration.utils import CibilReportEncryptionUtility
logger = logging.getLogger(__name__)
from datetime import date


class CustomerCibilAssetsSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerCibilAssets
        fields = ['customer_cibil_assets_is','cibil_report_data']


class CustomerCibilCheckHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerCibilCheckHistory
        fields = '__all__'
        extra_kwargs = {
            'customer_cibil_check_history_id': {'read_only': False},}

    


class GetCustomerCibilCheckHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerCibilCheckHistory
        fields = '__all__'



class GetCustomerCibilCheckHistoryWithAssetsSerializer(serializers.ModelSerializer):
    cibil_assets = serializers.SerializerMethodField()

    class Meta:
        model = CustomerCibilCheckHistory
        fields = [
            'customer_cibil_check_history_id',
            'mobile_number',
            'first_name',
            'last_name',
            'dob',
            'gender',
            'marital_status',
            'street_address',
            'city',
            'pincode',
            'region_code',
            'pan',
            'legal_copy_status',
            'consent_for_data_sharing',
            'customer_id',
            'created_at',
            'cibil_assets'
        ]

    def get_cibil_assets(self, obj):
        try:
            # Debug: Log and print the history ID
            history_id = getattr(obj, 'customer_cibil_check_history_id', getattr(obj, 'id', None))
            logger.debug(f"Processing get_cibil_assets for history ID: {history_id}")
            print(f"History ID in serializer: {history_id}")

            # Fetch the most recent CustomerCibilAssets record
            latest_asset = CustomerCibilAssets.objects.filter(
                customer_cibil_check_history=history_id
            ).order_by('-created_at').first()

            if latest_asset:
                logger.debug(f"Found latest CustomerCibilAssets for history {history_id}: {latest_asset.customer_cibil_assets_id}")
                return CustomerCibilAssetsSerializer(latest_asset).data
            else:
                logger.info(f"No CustomerCibilAssets found for history {history_id}")
                return None
        except Exception as e:
            logger.error(f"Error fetching CustomerCibilAssets for history {history_id}: {str(e)}", exc_info=True)
            print(f"Error in get_cibil_assets for history {history_id}: {str(e)}")
            return None
        

class GetCustomerCibilAssetsForProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerCibilAssets
        fields = "__all__"

# Encryption serializer for cibil assets
class CustomerCibilAssetsSerializer(serializers.ModelSerializer):
    # Use JSONField to accept JSON input from API
    cibil_report_data = serializers.JSONField()

    class Meta:
        model = CustomerCibilAssets
        fields = ['customer_cibil_assets_id', 'customer', 'mobile_number', 'cibil_report_data', 'created_at']  # Excluded client_key

    def to_internal_value(self, data):
        # Convert cibil_report_data JSON to string before validation
        data = data.copy()  # Make data mutable
        if 'cibil_report_data' in data and data['cibil_report_data'] is not None:
            try:
                # Convert JSON to string
                data['cibil_report_data'] = json.dumps(data['cibil_report_data'])
                logger.debug(f"Converted cibil_report_data to string: {data['cibil_report_data'][:100]}...")
            except Exception as e:
                logger.error(f"Error converting cibil_report_data to string: {str(e)}")
                raise serializers.ValidationError(f"Invalid cibil_report_data: {str(e)}")
        return super().to_internal_value(data)

    def create(self, validated_data):
        # Encrypt cibil_report_data if present
        if 'cibil_report_data' in validated_data and validated_data['cibil_report_data']:
            try:
                logger.debug(f"Encrypting cibil_report_data: {validated_data['cibil_report_data'][:100]}...")
                validated_data['cibil_report_data'] = CibilReportEncryptionUtility.encrypt_data(validated_data['cibil_report_data'])
                logger.info(f"Encrypted cibil_report_data successfully")
            except Exception as e:
                logger.error(f"Error encrypting cibil_report_data: {str(e)}")
                raise serializers.ValidationError(f"Encryption error: {str(e)}")
        return super().create(validated_data)





class CustomerClientKeyJunctionSerializer(serializers.ModelSerializer):
    

    class Meta:
        model = CustomerClientKeyJunctionModel
        fields = '__all__'

class CibilEnquiryLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = CibilEnquiryLogModel
        fields = '__all__'
        
   