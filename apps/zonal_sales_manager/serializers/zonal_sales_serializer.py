from rest_framework import serializers
from apps.zonal_sales_manager.models.zonal_sales_manager_models import ZonalSalesManagerPersonalInfo
from apps.national_sales_manager.models.national_sales_manager_models import ZonalSalesManagerWorkInfo

class ZonalSalesManagerPersonalInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ZonalSalesManagerPersonalInfo
        fields = '__all__'

class ZonalSalesManagerWorkInfoSerializer(serializers.ModelSerializer):
    product = serializers.StringRelatedField()
    financial_institution = serializers.StringRelatedField()
    location = serializers.StringRelatedField()
    # reporting_manager = serializers.StringRelatedField()
    class Meta:
        model = ZonalSalesManagerWorkInfo
        fields = "__all__"

class GetZonalSalesManagerPersonalInfoSerializer(serializers.ModelSerializer):
    work_info = ZonalSalesManagerWorkInfoSerializer(
        many=True,
        read_only=True,
        source='zonalsalesmanagerworkinfo_set'  # 👈 important
    )
    reporting_manager = serializers.StringRelatedField()
    class Meta:
        model = ZonalSalesManagerPersonalInfo
        fields = ['zonal_sales_manager_id','full_name','mobile',
                  'employee_id','email','dob','current_address','permanent_address','profile_photo_url','reporting_manager','work_info']