from rest_framework import serializers
from apps.admins.serializers.admin_serializers import (
    GetAdminFinancialInstituteForWorkInfoSerializer,
    GetAdminProductForWorkInfoSerializer
)
from apps.admins.serializers.admin_serializers import GetLocationForWorkInfoSerializer

from apps.executive.models.executive_models import (
    ExecutivePersonalInfo,
    ExecutiveWorkInfo,
    ExecutiveEnteries
)
import logging
logger = logging.getLogger(__name__)

class ExecutivePersonalInfoSerializer(serializers.ModelSerializer):
    profile_photo = serializers.FileField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = ExecutivePersonalInfo
        fields = [
            'executive_id',
            'custom_user_id',
            'full_name',
            'mobile',
            'email',
            'dob',
            'employee_id',
            'current_address',
            'permanent_address',
            'profile_photo',
            'profile_photo_url',
            'created_at',
            'updated_at'
        ]


class ExecutiveWorkInfoSerializer(serializers.ModelSerializer):
    product = GetAdminProductForWorkInfoSerializer()
    financial_institution = GetAdminFinancialInstituteForWorkInfoSerializer()
    location = GetLocationForWorkInfoSerializer()
    reporting_manager = serializers.StringRelatedField()
    class Meta:
        model = ExecutiveWorkInfo
        fields = [
            'working_id',
            'executive_id',
            'date_of_joining',
            'status',
            'reporting_manager',
            'product',
            'financial_institution',
            'location',
            'created_at',
            'updated_at'
        ]

class GetExecutivePersonalInfoSerializer(serializers.ModelSerializer):
    work_info = serializers.SerializerMethodField()

    class Meta:
        model = ExecutivePersonalInfo
        fields = [
            'executive_id',
            'custom_user_id',
            'full_name',
            'mobile',
            'email',
            'dob',
            'employee_id',
            'current_address',
            'permanent_address',
            'profile_photo_url',
            'created_at',
            'updated_at',
            'work_info'
        ]

    def get_work_info(self, obj):
        try:
            work_infos = ExecutiveWorkInfo.objects.filter(
                executive=obj
            ).select_related('product', 'financial_institution', 'location')
            return ExecutiveWorkInfoSerializer(work_infos, many=True).data
        except Exception as e:
            logger.error(f"Error fetching work info for executive_id {obj.executive_id}: {str(e)}")
            return []
        
class ExecutiveEnteriesSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExecutiveEnteries
        fields = '__all__'
