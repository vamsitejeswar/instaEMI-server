from rest_framework import serializers
from apps.regional_sales_manager.models.regional_sales_manager_models import (
    RegionalSalesManagerPersonalInfo,RegionalSalesManagerWorkInfo
)
from apps.admins.serializers.admin_serializers import (
    GetAdminFinancialInstituteForWorkInfoSerializer,
    GetAdminProductForWorkInfoSerializer,GetLocationForWorkInfoSerializer
)

import logging
logger = logging.getLogger(__name__)


class RegionalSalesManagerWorkInfoSerializer(serializers.ModelSerializer):
    product = GetAdminProductForWorkInfoSerializer()
    financial_institution = GetAdminFinancialInstituteForWorkInfoSerializer()
    location = GetLocationForWorkInfoSerializer()
    
    class Meta:
        model = RegionalSalesManagerWorkInfo
        fields = [
            'working_id',
            'regional_sales_manager_id',
            'date_of_joining',
            'status',
           
            'product',
            'financial_institution',
            'location',
            'created_at',
            'updated_at'
        ]



class RegionalSalesManagerPersonalInfoSerializer(serializers.ModelSerializer):
    profile_photo = serializers.FileField(write_only=True, required=False, allow_null=True)
    reporting_manager = serializers.StringRelatedField()

    class Meta:
        model = RegionalSalesManagerPersonalInfo
        fields = '__all__'
        
class GetRegionalSalesManagerPersonalInfoSerializer(serializers.ModelSerializer):
    work_info = serializers.SerializerMethodField()
    reporting_manager = serializers.StringRelatedField()
    class Meta:
        model = RegionalSalesManagerPersonalInfo
        fields = [
            'regional_sales_manager_id',
            'custom_user_id',
            'full_name',
            'mobile',
            'email',
            'dob',
            'employee_id',
            'current_address',
            'permanent_address',
            'profile_photo_url',
            'reporting_manager',
            'created_at',
            'updated_at',
            'work_info'
        ]

    def get_work_info(self, obj):
        try:
            work_infos = RegionalSalesManagerWorkInfo.objects.filter(regional_sales_manager=obj).select_related('product', 'financial_institution', 'location')
            return RegionalSalesManagerWorkInfoSerializer(work_infos, many=True).data
        except Exception as e:
            logger.error(f"Error fetching work info for regional_sales_manager_id {obj.regional_sales_manager_id}: {str(e)}")
            return []


