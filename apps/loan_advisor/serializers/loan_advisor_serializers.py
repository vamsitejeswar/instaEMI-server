from rest_framework import serializers
from apps.loan_advisor.models.loan_advisor_models import LoanAdvisorPersonalInfo, profile_photo_upload_path,LoanAdvisorWorkInfo



class LoanAdvisorWorkInfoSerializer(serializers.ModelSerializer):
    product = serializers.StringRelatedField()
    financial_institution = serializers.StringRelatedField()
    location = serializers.StringRelatedField()
    class Meta:
        model=LoanAdvisorWorkInfo
        fields=[
            'working_id', 'date_of_joining', 'status',
            'product', 'financial_institution', 'location',
            'created_at', 'updated_at','location'
        ]

class GetLoanAdvisorPersonalInfoSerializer(serializers.ModelSerializer):
    profile_photo_url = serializers.SerializerMethodField()
    reporting_manager = serializers.StringRelatedField()
    
    work_info = LoanAdvisorWorkInfoSerializer(
        read_only=True,
        many=True,
        source='loan_advisor_work_info',
    )
    class Meta:
        model = LoanAdvisorPersonalInfo
        fields = [
            'loan_advisor_id', 'full_name', 'mobile', 'email', 'dob',
            'employee_id', 'permanent_address','current_address', 'profile_photo_url',
            'created_at', 'updated_at', 'work_info', 'reporting_manager'
        ]

    def get_profile_photo_url(self, obj):
        if obj.profile_photo_url and hasattr(obj.profile_photo_url, 'url'):
            return obj.profile_photo_url.url
        return None

class LoanAdvisorPersonalInfoSerializer(serializers.ModelSerializer):
    profile_photo_url = serializers.FileField(required=False, allow_null=True)

    class Meta:
        model = LoanAdvisorPersonalInfo
        fields = [
            'loan_advisor_id', 'custom_user_id', 'full_name', 'mobile', 'email', 'dob',
            'employee_id','current_address','permanent_address', 'profile_photo_url', 'created_at', 'updated_at'
        ]
        read_only_fields = ['loan_advisor_id', 'created_at', 'updated_at']

    def create(self, validated_data):
        file_obj = validated_data.pop('profile_photo_url', None)
        instance = super().create(validated_data)
        if file_obj:
            instance.profile_photo_url = file_obj
            instance.save()
        return instance

    def update(self, instance, validated_data):
        file_obj = validated_data.pop('profile_photo_url', None)
        instance = super().update(instance, validated_data)
        if file_obj:
            instance.profile_photo_url = file_obj
            instance.save()
        return instance




