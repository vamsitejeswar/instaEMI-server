from apps.credit_manager.models.credit_manager_models import (
    CreditManagerPersonalInfo,CreditManagerWorkInfo
)
from apps.admins.serializers.admin_serializers import (
    GetAdminFinancialInstituteForWorkInfoSerializer,
    GetAdminProductForWorkInfoSerializer,
    GetLocationForWorkInfoSerializer

)

from rest_framework import serializers
import logging
logger = logging.getLogger(__name__)
class CreditManagerWorkInfoSerializer(serializers.ModelSerializer):
    product = GetAdminProductForWorkInfoSerializer()
    financial_institution = GetAdminFinancialInstituteForWorkInfoSerializer()
    location = GetLocationForWorkInfoSerializer()

    class Meta:
        model = CreditManagerWorkInfo
        fields = [
            'working_id',
            'credit_manager_id',
            'date_of_joining',
            'status',
            'reporting_manager',
            'product',
            'financial_institution',
            'location',
            'created_at',
            'updated_at'
        ]



class CreditManagerPersonalInfoSerializer(serializers.ModelSerializer):
    profile_photo = serializers.FileField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = CreditManagerPersonalInfo
        fields = [
            'credit_manager_id',
            'custom_user_id',
            'full_name',
            'mobile',
            'email',
            'dob',
            'employee_id',
            'address',
            'profile_photo',
            'profile_photo_url',
            'created_at',
            'updated_at'
        ]


class GetCreditManagerPersonalInfoSerializer(serializers.ModelSerializer):
    work_info = serializers.SerializerMethodField()

    class Meta:
        model = CreditManagerPersonalInfo
        fields = [
            'credit_manager_id',
            'custom_user_id',
            'full_name',
            'mobile',
            'email',
            'dob',
            'employee_id',
            'address',
            'profile_photo_url',
            'created_at',
            'updated_at',
            'work_info'
        ]

    def get_work_info(self, obj):
        try:
            work_infos = CreditManagerWorkInfo.objects.filter(credit_manager=obj).select_related('product', 'financial_institution', 'location')
            return CreditManagerWorkInfoSerializer(work_infos, many=True).data
        except Exception as e:
            logger.error(f"Error fetching work info for credit_manager_id {obj.credit_manager_id}: {str(e)}")
            return []