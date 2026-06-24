from rest_framework import serializers 

from apps.customer.models.customer_models import Customer

from apps.process_associate.models.process_associate_models import ProcessAssociatePersonalInfo, ProcessAssociateWorkInfo
from apps.admins.models.admin_models import AdminCompanyModel
from django.core.files.storage import default_storage

class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminCompanyModel
        fields = ['company_name']
        
# class GetLocationSerilaizer(serializers.ModelSerializer):
#     class Meta:
#         model=LocationModel
#         fields=['location_name']
        
class GetCustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model=Customer
        fields="__all__"
        


    
    



class ProcessAssociatePersonalInfoSerializer(serializers.ModelSerializer):
    profile_photo_url = serializers.FileField(required=False, allow_null=True)

    class Meta:
        model = ProcessAssociatePersonalInfo
        fields = '__all__'

    # def create(self, validated_data):
    #     file_obj = validated_data.pop('profile_photo_url', None)
    #     instance = super().create(validated_data)
    #     if file_obj:
    #         instance.save_uploaded_photo(file_obj)
    #     return instance

    def get_profile_photo_url(self, obj):
        if obj.profile_photo_url:
            return default_storage.url(obj.profile_photo_url.name)
        return None

class ProcessAssociateWorkInfoSerializer(serializers.ModelSerializer):
    product = serializers.StringRelatedField()
    financial_institution = serializers.StringRelatedField()
    location = serializers.StringRelatedField()
    reporting_manager = serializers.StringRelatedField()

    class Meta:
        model = ProcessAssociateWorkInfo
        fields = [
            'working_id', 'date_of_joining', 'status', 'reporting_manager',
            'product', 'financial_institution', 'location',
            'created_at', 'updated_at'
        ]



class GetProcessAssociatePersonalInfoSerializer(serializers.ModelSerializer):
    profile_photo_url = serializers.SerializerMethodField()
    reporting_manager = serializers.StringRelatedField()
    work_info = ProcessAssociateWorkInfoSerializer(
        read_only=True,
        source='processassociateworkinfo_set',  # reverse relation name
        many=True
    )
    reporting_manager = serializers.StringRelatedField()

    class Meta:
        model = ProcessAssociatePersonalInfo
        fields = '__all__'

    def get_profile_photo_url(self, obj):
        if obj.profile_photo_url and hasattr(obj.profile_photo_url, 'url'):
            return obj.profile_photo_url.url
        return None

    

