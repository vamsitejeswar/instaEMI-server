from rest_framework import serializers
from apps.national_sales_manager.models.national_sales_manager_models import NationalSalesManagerPersonalInfo, NationalSalesManagerWorkInfo

from apps.admins.serializers.admin_serializers import (
    GetAdminFinancialInstituteForWorkInfoSerializer,GetAdminProductForWorkInfoSerializer,GetLocationForWorkInfoSerializer
)
import logging
logger = logging.getLogger(__name__)
        
class SalesManagerWorkInfoSerializer(serializers.ModelSerializer):
    location = GetLocationForWorkInfoSerializer()
    product = GetAdminProductForWorkInfoSerializer()
    financial_institution = GetAdminFinancialInstituteForWorkInfoSerializer()
    reporting_manager = serializers.StringRelatedField()
    class Meta:
        model = NationalSalesManagerWorkInfo
        fields = "__all__"
        
class SalesManagerPersonalInfoSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = NationalSalesManagerPersonalInfo
        fields = '__all__'
        
class GetSalesManagerPersonalInfoSerializer(serializers.ModelSerializer):
    work_infos = serializers.SerializerMethodField()
    class Meta:
        model = NationalSalesManagerPersonalInfo
        fields = '__all__'
    def get_work_infos(self, obj):
        try:
            work_infos = NationalSalesManagerWorkInfo.objects.filter(national_sales_manager=obj).select_related('product', 'financial_institution', 'location')
            return SalesManagerWorkInfoSerializer(work_infos, many=True).data
        except Exception as e:
            logger.error(f"Error fetching work info for sales_manager_id {obj.national_sales_manager_id}: {str(e)}")
            return []
        
        

        
