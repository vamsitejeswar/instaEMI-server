from rest_framework import serializers 
from apps.bank_coordinator.models.bank_coordinator_models import BankCoordinatorPersonalInfo,BankCoordinatorWorkInfo




from apps.admins.models.admin_models import AdminCompanyModel
class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminCompanyModel
        fields = ['company_name']
        


    
    


class BankCoordinatorPersonalInfoSerializer(serializers.ModelSerializer):
    profile_photo_url = serializers.FileField(required=False, allow_null=True)
    reporting_manager = serializers.StringRelatedField()
    class Meta:
        model = BankCoordinatorPersonalInfo
        fields = [
            'coordinator_id', 'custom_user_id', 'full_name', 'mobile', 'email', 'dob',
            'employee_id', 'current_address','permanent_address', 'profile_photo_url', 'created_at', 'updated_at', 'reporting_manager'  
        ]
        read_only_fields = ['coordinator_id', 'created_at', 'updated_at']

    def create(self, validated_data):
        file_obj = self.context.get('request').FILES.get('profile_photo_url') if self.context.get('request') else validated_data.pop('profile_photo_url', None)
        instance = super().create(validated_data)
        if file_obj:
            instance.save_uploaded_photo(file_obj)
        return instance

    def update(self, instance, validated_data):
        file_obj = self.context.get('request').FILES.get('profile_photo_url') if self.context.get('request') else validated_data.pop('profile_photo_url', None)
        instance = super().update(instance, validated_data)
        if file_obj:
            instance.save_uploaded_photo(file_obj)
        return instance

class BankCoordinatorWorkInfoSerializer(serializers.ModelSerializer):
    product = serializers.StringRelatedField()
    financial_institution = serializers.StringRelatedField()
    location = serializers.StringRelatedField()
    
    # reporting_manager = serializers.StringRelatedField()
    reporting_manager = serializers.StringRelatedField()
    class Meta:
        model = BankCoordinatorWorkInfo
        fields = ['working_id', 'date_of_joining', 'status', 'product', 'financial_institution', 'location','reporting_manager']

class GetBankCoordinatorPersonalInfoSerializer(serializers.ModelSerializer):
    profile_photo_url = serializers.SerializerMethodField()
    work_info = BankCoordinatorWorkInfoSerializer(
        many=True,
        read_only=True,
        source='bankcoordinatorworkinfo_set'  # 👈 important
    )
    reporting_manager = serializers.StringRelatedField()

    class Meta:
        model = BankCoordinatorPersonalInfo
        fields = [
            'coordinator_id', 'full_name', 'mobile', 'email', 'dob',
            'employee_id', 'current_address','permanent_address', 'profile_photo_url', 'created_at', 'updated_at','work_info','reporting_manager'
        ]

    def get_profile_photo_url(self, obj):
        if obj.profile_photo_url:
            # If using default FileField storage, return full URL
            request = self.context.get('request')
            return request.build_absolute_uri(obj.profile_photo_url.url) if request else obj.profile_photo_url.url
        return None