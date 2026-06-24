


from itertools import product
from django.core.files.storage import default_storage   
from os import read
from uuid import UUID
import uuid
from unicodedata import category
from rest_framework import serializers
from apps.admins.models.admin_models import (
    AdminFinancialInstitutionModel,
    AdminLoanAmountRangeMasterModel,
    AdminPayoutSlabsModel,
    AdminMultiplierModel,
    AdminFOIRJunctionModel,
    AdminPayoutSlabsJunctionModel,
    AdminMultiplierJunctionModel,
    AdminSalaryRangeModel,
    AdminAgeRequirementModel,
    AdminCategoryMasterModel,
    AdminPayoutSlabsModel,
    AdminBankProductCategoryModel,
    AdminMultiplierModel,
    AdminFOIRModel,
    AdminProductMasterModel,
    AdminBankProductsModel,
    AdminCompanyModel,
    AdminPersonalInfo,
    AdminExperienceModel,
    AdminExperienceJunctionModel,
    CibilWithdrawalRequest,
    TenureModel,
    AdminCIBILScoreRequirementJunctionModel,
    AdminCIBILScoreRequirementModel,
    TenureJunctionModel,
    AdminRateOfInterestModel,
    AdminRateOfInterestJunctionModel,
    AdminAmountBasedROIModel,
    AdminAmountBasedROIJunctionModel,
    AdminBalanceTransferROIModel,
    AdminBalanceTransferROIJunctionModel,
    AdminSalaryRangeJunctionModel,
    AdminCompanyProductJunctionModel,
    Cards,
    AdminWorkInfo,
    AdminSalaryRangeMasterModel,
    AdminSalaryIncomeNormsModel,
    CibilWithdrawalLog,
    District,
    ActivityLog


)
from apps.cibil_integration.models.cibil_intigration_models import CibilEnquiryLogModel

from apps.authentication.models.user_model import Role
from apps.customer.models.customer_models import Customer


class AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(serializers.ModelSerializer):
    class Meta:
        model = AdminPersonalInfo
        fields = ['admin_id', 'full_name']

class AdminFinancialInstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminFinancialInstitutionModel
        fields = '__all__'


class AdminLoanAmountRangeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminLoanAmountRangeMasterModel
        fields = '__all__'

class GetAdminLoanAmountRangeSerializer(serializers.ModelSerializer):
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    class Meta:
        model = AdminLoanAmountRangeMasterModel
        fields = '__all__'




# age
class AdminAgeRequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminAgeRequirementModel
        fields = '__all__'

    def validate(self, data):
        if data.get('max_age') and data.get('min_age') and data['max_age'] <= data['min_age']:
            raise serializers.ValidationError({"max_age": "max_age must be greater than min_age."})
        return data
        

class GetAdminAgeRequirementSerializer(serializers.ModelSerializer):
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    class Meta:
        model = AdminAgeRequirementModel
        fields = '__all__'

    def validate(self, data):
        if data.get('max_age') and data.get('min_age') and data['max_age'] <= data['min_age']:
            raise serializers.ValidationError({"max_age": "max_age must be greater than min_age."})
        return data
#category serializer
class AdminCategoryMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminCategoryMasterModel
        fields = '__all__'

class GetAdminCategoryMasterForBankProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminCategoryMasterModel
        fields = ['category_id','category_name']



#payout slabs 
class AdminPayoutSlabsSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminPayoutSlabsModel
        fields = '__all__'


#BankProductCategory
class AdminBankProductCategorySerializer(serializers.ModelSerializer):
   
    class Meta:
        model = AdminBankProductCategoryModel
        fields = '__all__'
class GetAdminBankProductCategorySerializer(serializers.ModelSerializer):
    category = AdminCategoryMasterSerializer()
    
    class Meta:
        model = AdminBankProductCategoryModel
        fields = '__all__'
#Multiplier 
class AdminMultiplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminMultiplierModel
        fields = '__all__'

class AdminFOIRSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminFOIRModel
        fields = '__all__'

#######admin product serializers
class GetAdminProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminProductMasterModel
        fields = '__all__'


class GetAdminProductForWorkInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminProductMasterModel
        fields = ['product_name','product_id']
    

class GetAdminFinancialInstituteForWorkInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminFinancialInstitutionModel
        fields = ['financial_institution_id','bank_name']

class AdminProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminProductMasterModel
        fields = '__all__'
        
# related to admin bank product serializers     
class GetAdminFinancialInstitutionSerializerForBankProduct(serializers.ModelSerializer):
    class Meta:
        model = AdminFinancialInstitutionModel
        fields = '__all__'
        


        
class GetAdminBankProductSerializer(serializers.ModelSerializer):
    product = GetAdminProductSerializer(read_only=True)
    
    financial_institution = GetAdminFinancialInstitutionSerializerForBankProduct(read_only=True)

    class Meta:
        model = AdminBankProductsModel
        fields = '__all__'

class GetAdminBankProductForLoanDetailsSerializer(serializers.ModelSerializer):
    product = GetAdminProductForWorkInfoSerializer(read_only=True)
    
    

    class Meta:
        model = AdminBankProductsModel
        fields = ['product','bank_product_id']




class AdminBankProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminBankProductsModel
        fields = '__all__'


### admin company serializers
class GetAdminCompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminCompanyModel
        fields = ['company_id','company_name']

class AdminCompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminCompanyModel
        fields = '__all__'

#admin experience serializers
class GetAdminExperienceSerializer(serializers.ModelSerializer):
    #bank_product = GetAdminBankProductSerializer(read_only=True)

    class Meta:
        model = AdminExperienceModel
        fields = '__all__'

class AdminExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminExperienceModel
        fields = '__all__'

    def validate_bank_product(self, value):
        if not value:
            raise serializers.ValidationError("bank_product is required.")
        return value
    
#admin experience junction serializers

# Serializer for reading AdminExperienceJunctionModel
class GetAdminExperienceJunctionSerializer(serializers.ModelSerializer):
    # experience = GetAdminExperienceSerializer()
    

    class Meta:
        model = AdminExperienceJunctionModel
        fields = "__all__"

# Serializer for creating/updating AdminExperienceJunctionModel
class AdminExperienceJunctionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminExperienceJunctionModel
        fields = "__all__"

    # def validate(self, data):
    #     if 'min_experience_months' in data and 'max_experience_months' in data and data['max_experience_months'] is not None and data['max_experience_months'] <= data['min_experience_months']:
    #         raise serializers.ValidationError("max_experience_months must be greater than min_experience_months.")
    #     return data

    # def validate_experience_id(self, value):
    #     if not value:
    #         raise serializers.ValidationError("experience_id is required.")
    #     return value

    # def validate_bank_product_category_id(self, value):
    #     if value is None:
    #         return None  # Allow null as per model definition
    #     if not value:
    #         raise serializers.ValidationError("bank_product_category_id must be valid if provided.")
    #     return value
    
class GetTenureSerializer(serializers.ModelSerializer):
    # bank_product = GetAdminBankProductSerializer(read_only=True)

    class Meta:
        model = TenureModel
        fields = "__all__"

class TenureSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenureModel
        fields = "__all__"

    # def validate_bank_product_id(self, value):
    #     if not value:
    #         raise serializers.ValidationError("bank_product_id is required.")
    #     return value

class AdminBankProductCategoryForNestedSerializer(serializers.ModelSerializer):
    category = GetAdminCategoryMasterForBankProductCategorySerializer(read_only=True)
    class Meta:
        model = AdminBankProductCategoryModel
        fields = ['bank_product_category_id', 'category', 'created_at', 'updated_at']

class GetTenureJunctionSerializer(serializers.ModelSerializer):
    # tenure = GetTenureSerializer()
    bank_product_category = AdminBankProductCategoryForNestedSerializer()
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)

    class Meta:
        model = TenureJunctionModel
        fields = "__all__"

class TenureJunctionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenureJunctionModel
        fields = "__all__"

    # def validate(self, data):
    #     if 'min_tenures' in data and 'max_tenures' in data and data['max_tenures'] is not None and data['max_tenures'] < data['min_tenures']:
    #         raise serializers.ValidationError("max_tenures must be greater than or equal to min_tenures.")
    #     return data

    # def validate_tenure_id(self, value):
    #     if not value:
    #         raise serializers.ValidationError("tenure_id is required.")
    #     return value

    # def validate_bank_product_category_id(self, value):
    #     if value is None:
    #         return None  # Allow null as per model definition
    #     if not value:
    #         raise serializers.ValidationError("bank_product_category_id must be valid if provided.")
    #     return value

class AdminCompanyNameSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminCompanyModel
        fields = ['company_id', 'company_name']

class AdminProductNameSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminProductMasterModel
        fields = ['product_id', 'product_name']

class AdminCIBILScoreRequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminCIBILScoreRequirementModel
        fields = '__all__'
        extra_kwargs = {
            'bank_product': {'required': True}
        }

    # def validate_bank_product(self, value):
    #     if not value:
    #         raise serializers.ValidationError("Bank product is required.")
    #     return value

class AdminCIBILScoreRequirementJunctionSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = AdminCIBILScoreRequirementJunctionModel
        fields = '__all__'


class GetAdminCIBILScoreRequirementJunctionSerializer(serializers.ModelSerializer):
    bank_product_category = AdminBankProductCategoryForNestedSerializer(read_only=True)
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    class Meta:
        model = AdminCIBILScoreRequirementJunctionModel
        fields = '__all__'



class AdminRateOfInterestSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminRateOfInterestModel
        fields = ['rate_of_interest_id', 'bank_product', 'created_at', 'updated_at']
        extra_kwargs = {
            'bank_product': {'required': True}
        }

    def validate_bank_product(self, value):
        if not value:
            raise serializers.ValidationError("Bank product is required.")
        return value

class AdminRateOfInterestJunctionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminRateOfInterestJunctionModel
        fields = '__all__'



class GetAdminRateOfInterestJunctionSerializer(serializers.ModelSerializer):
    bank_product_category = AdminBankProductCategoryForNestedSerializer()
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    class Meta:
        model = AdminRateOfInterestJunctionModel
        fields = '__all__'

class AdminAmountBasedROISerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminAmountBasedROIModel
        fields = ['amount_based_roi_id', 'bank_product', 'created_at', 'updated_at']
        extra_kwargs = {
            'bank_product': {'required': True}
        }

    def validate_bank_product(self, value):
        if not value:
            raise serializers.ValidationError("Bank product is required.")
        return value

class AdminAmountBasedROIJunctionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminAmountBasedROIJunctionModel
        fields = '__all__'

class GetAdminAmountBasedROIJunctionSerializer(serializers.ModelSerializer):
    bank_product_category = AdminBankProductCategoryForNestedSerializer()
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    class Meta:
        model = AdminAmountBasedROIJunctionModel
        fields = '__all__'



# balance transfer roi
class AdminBalanceTransferROISerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminBalanceTransferROIModel
        fields = '__all__'

class AdminBalanceTransferROIJunctionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminBalanceTransferROIJunctionModel
        fields = '__all__'


class GetAdminBalanceTransferROIJunctionSerializer(serializers.ModelSerializer):
    bank_product_category = AdminBankProductCategoryForNestedSerializer()
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    class Meta:
        model = AdminBalanceTransferROIJunctionModel
        fields = '__all__'


# salary master
class AdminSalaryRangeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminSalaryRangeModel
        fields = '__all__'

class AdminSalaryRangeJunctionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminSalaryRangeJunctionModel
        fields = '__all__'

class GetAdminSalaryRangeJunctionSerializer(serializers.ModelSerializer):
    bank_product_category = AdminBankProductCategoryForNestedSerializer(read_only=True)
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    class Meta:
        model = AdminSalaryRangeJunctionModel
        fields = '__all__'

# #PAYOUT SLABS JUNCTION 
# class AdminPayoutSlabsJunctionWriteSerializer(serializers.ModelSerializer):
    
#     class Meta:
#         model = AdminPayoutSlabsJunctionModel
#         fields = ['slab','min_amount', 'max_amount', 'payout_percentage']

#     def validate_bank_product_id(self, value):
#         try:
#             UUID(value)
#         except ValueError:
#             raise serializers.ValidationError("bank_product_id must be a valid UUID")
#         return value

class AdminPayoutSlabsJunctionSerializer(serializers.ModelSerializer):

        

    class Meta:
        model = AdminPayoutSlabsJunctionModel
        fields = '__all__'

class GetAdminPayoutSlabsJunctionSerializer(serializers.ModelSerializer):
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
        

    class Meta:
        model = AdminPayoutSlabsJunctionModel
        fields = '__all__'


#Multiplier JUNCTION
# class AdminMultiplierJunctionWriteSerializer(serializers.ModelSerializer):
#     bank_product_category_id = serializers.CharField(write_only=True, required=False)

#     class Meta:
#         model = AdminMultiplierJunctionModel
#         fields = ['multiplier', 'bank_product_category_id', 'salary_range_min', 'salary_range_max', 'multiplier_values', 'salary_range']

#     def validate_bank_product_category_id(self, value):
#         if value:
#             try:
#                 uuid.UUID(value)
#                 if not AdminBankProductCategoryModel.objects.filter(bank_product_category_id=value).exists():
#                     raise serializers.ValidationError("Invalid bank_product_category_id: Category does not exist")
#             except ValueError:
#                 raise serializers.ValidationError("bank_product_category_id must be a valid UUID")
#         return value

#     def create(self, validated_data):
#         # Map bank_product_category_id to bank_product_category
#         bank_product_category_id = validated_data.pop('bank_product_category_id', None)
#         if bank_product_category_id:
#             validated_data['bank_product_category'] = AdminBankProductCategoryModel.objects.get(bank_product_category_id=bank_product_category_id)
#         return super().create(validated_data)

# class AdminMultiplierJunctionReadSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = AdminMultiplierJunctionModel
#         fields = '__all__'

class AdminMultiplierJunctionSearilizer(serializers.ModelSerializer):
    created_by = serializers.PrimaryKeyRelatedField(
        queryset=AdminPersonalInfo.objects.all()
    )
    class Meta:
        model = AdminMultiplierJunctionModel
        fields = '__all__'

class GetAdminMultiplierJunctionSearilizer(serializers.ModelSerializer):
    bank_product_category = AdminBankProductCategoryForNestedSerializer()
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    class Meta:
        model = AdminMultiplierJunctionModel
        fields = '__all__'
        
#FOIR JUNCTION
# class AdminFOIRJunctionWriteSerializer(serializers.ModelSerializer):
#     bank_product_category = serializers.CharField(write_only=True, required=False)
#     class Meta:
#         model = AdminFOIRJunctionModel
#         fields = ['foir',  'bank_product_category', 'salary_range_min', 'salary_range_max', 'foir_percentages']

#     def validate_bank_product_id(self, value):
#         try:
#             UUID(value)
#         except ValueError:
#             raise serializers.ValidationError("bank_product_id must be a valid UUID")
#         return value

#     def validate_bank_product_category_id(self, value):
#         if value:
#             try:
#                 UUID(value)
#                 if not AdminBankProductCategoryModel.objects.filter(bank_product_category_id=value).exists():
#                     raise serializers.ValidationError("Invalid bank_product_category_id: Category does not exist")
#             except ValueError:
#                 raise serializers.ValidationError("bank_product_category_id must be a valid UUID")
#         return value

    # def validate_foir(self, value):
    #     try:
    #         UUID(value)
    #         if not AdminFOIRModel.objects.filter(foir_id=value).exists():
    #             raise serializers.ValidationError("Invalid foir_id: FOIR does not exist")
    #     except ValueError:
    #         raise serializers.ValidationError("foir must be a valid UUID")
    #     return value

# class AdminFOIRJunctionReadSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = AdminFOIRJunctionModel
#         fields = '__all__'


class AdminFoirJunctionSerailizer(serializers.ModelSerializer):
    class Meta:
        model = AdminFOIRJunctionModel
        fields = '__all__'

class GetAdminFoirJunctionSerailizer(serializers.ModelSerializer):
    bank_product_category = AdminBankProductCategoryForNestedSerializer(read_only=True)
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    class Meta:
        model = AdminFOIRJunctionModel
        fields = '__all__'

class GetAdminExperienceJunctionSerializer(serializers.ModelSerializer):
    # experience = GetAdminExperienceSerializer()
    bank_product_category = AdminBankProductCategoryForNestedSerializer()
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    

    class Meta:
        model = AdminExperienceJunctionModel
        fields = "__all__"




# Serializer for creating/updating AdminExperienceJunctionModel
class AdminExperienceJunctionSerializer(serializers.ModelSerializer):
    # bank_product_category = AdminBankProductCategorySerializer()
    class Meta:
        model = AdminExperienceJunctionModel
        fields = "__all__"

class AdminWorkInfoSerializer(serializers.ModelSerializer):
    product = serializers.StringRelatedField()
    financial_institution = serializers.StringRelatedField()
    location = serializers.StringRelatedField()

    class Meta:
        model = AdminWorkInfo
        fields = "__all__"

class AdminPersonalInfoSerializer(serializers.ModelSerializer):
    profile_photo_url = serializers.FileField(required=False, allow_null=True)

    class Meta:
        model = AdminPersonalInfo
        fields = ['admin_id', 'custom_user_id', 'full_name', 'mobile', 'email', 'dob', 'employee_id', 'address', 'profile_photo_url', 'created_at', 'updated_at']
        read_only_fields = ['admin_id', 'created_at', 'updated_at']

# class GetAdminPersonalInfoSerializer(serializers.ModelSerializer):
#     print("in serializer")


#     class Meta:
#         model = AdminPersonalInfo
#         fields = ['admin_id', 'full_name', 'mobile', 'email', 'dob', 'employee_id', 'address', 'created_at', 'updated_at','profile_photo_url']

#     def get_profile_photo_url(self, obj):
#         if obj.profile_photo_url:
#             return default_storage.url(obj.profile_photo_url.name)
#         return None

class GetAdminPersonalInfoSerializer(serializers.ModelSerializer):
    work_info = AdminWorkInfoSerializer(
        many=True,
        read_only=True,
        source='adminworkinfo_set'  
    )

    class Meta:
        model = AdminPersonalInfo
        fields = [
            'admin_id', 'full_name', 'mobile', 'email', 'dob',
            'employee_id', 'permanent_address','current_address', 'created_at', 'updated_at',
            'profile_photo_url', 'work_info'
        ]

    def get_profile_photo_url(self, obj):
        if obj.profile_photo_url:
            return default_storage.url(obj.profile_photo_url.name)
        return None


# class GetAdminPersonalInfoSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = AdminPersonalInfo
#         fields = '__all__'

# class AdminPersonalInfoSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = AdminPersonalInfo
#         fields = '__all__'

#     def validate_custom_user_id(self, value):
#         try:
#             if not value:
#                 raise serializers.ValidationError("custom_user_id is required.")
#             return value
#         except Exception as e:
#             raise serializers.ValidationError(f"Validation error: {str(e)}")
        
# class GetAdminCompanyProductJunctionSerializer(serializers.ModelSerializer):
#     company_id = serializers.StringRelatedField()  # Readable representation of company
#     bank_product_id = serializers.StringRelatedField()  # Readable representation of bank product
#     bank_product_category_id = serializers.StringRelatedField()  # Readable representation of category

#     class Meta:
#         model = AdminCompanyProductJunctionModel
#         fields = "__all__"


        
class GetAdminSalaries(serializers.ModelSerializer):
    class Meta:
        model=AdminSalaryRangeJunctionModel
        fields='__all__'
        
class GetAdminCibilValuesSerilaizer(serializers.ModelSerializer):
    class Meta:
        model=AdminCIBILScoreRequirementJunctionModel
        fields= '__all__'
        
        
        
#credit card serializers
class CreditCardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cards
        fields = '__all__'


class GetCreditCardSerializer(serializers.ModelSerializer):
    created_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    updated_by = AdminPersonalInfoSerializerForCreatedByAndUpdatedBY(read_only=True)
    class Meta:
        model=Cards
        fields="__all__"

class GetCardDetailsForAppliedBanksSerializer(serializers.ModelSerializer):
     
    class Meta:
        model = Cards
        fields = '__all__'

class AdminCompanyJunctionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminCompanyProductJunctionModel
        fields = '__all__'
        read_only_fields = ('company_junction_id', 'created_at', 'updated_at')

class GetAdminCompanyJunctionSerializer(serializers.ModelSerializer):
    bank_product_category_id = AdminBankProductCategoryForNestedSerializer()
    company_id = GetAdminCompanySerializer(read_only=True)
    class Meta:
        model = AdminCompanyProductJunctionModel
        fields = '__all__'
        


class AdminSalaryRangeMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminSalaryRangeMasterModel
        fields = '__all__'
        

class GetAdminSalaryRangeMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminSalaryRangeMasterModel
        fields = '__all__'
        


class AdminSalaryIncomeNormsSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminSalaryIncomeNormsModel
        fields = '__all__'
        read_only_fields = ('salary_income_norms_id', 'created_at', 'updated_at')

    def validate(self, data):
        bank_product = data.get('bank_product')
        if bank_product:
            product_type = bank_product.product.product_type
            if product_type == 'Business Loan':
                if data.get('min_net_profit') is None:
                    raise serializers.ValidationError({"min_net_profit": "This field is required for business loan."})
            elif product_type == 'Personal Loan':
                if data.get('min_salary_norm') is None:
                    raise serializers.ValidationError({"min_salary_norm": "This field is required for personal loans."})
                
            else:
                employment_type = data.get('employment')
                if employment_type == 'salaried' and data.get('min_salary') is None:
                    raise serializers.ValidationError({f"min_salary_norm": "This field is required for this product type {product_type} and employment type {employment_type}."})
                elif employment_type == 'self_employee' and data.get('min_net_profit') is None:
                    raise serializers.ValidationError({f"min_net_profit": "This field is required for this product type {product_type} and employment type {employment_type}."})

        return data

class GetAdminSalaryIncomeNormsSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminSalaryIncomeNormsModel
        fields = '__all__'
        depth = 1

class GetDistrictSerializer(serializers.ModelSerializer):
    class Meta:
        model = District
        fields = ['district_id', 'district_name']

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = '__all__'

class ActivityLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityLog
        fields = '__all__'

class GetLocationForWorkInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = District
        fields = ['district_id','district_name']

class GetLocationSerilaizer(serializers.ModelSerializer):
    class Meta:
        model=District
        fields=['district_name']

class CibilEnquiryLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = CibilEnquiryLogModel
        fields = '__all__'

class CibilWithdrawalRequestSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=1000, required=True, help_text="Reason for withdrawal request.")

    def validate_reason(self, value):
        if not value.strip():
            raise serializers.ValidationError("Reason cannot be empty.")
        return value
    
class CustomerDetailsForCibilWithdrawalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['customer_id', 'customer_name', 'phone_number', 'email','gender']


class CibilWithdrawalRequestListSerializer(serializers.ModelSerializer):
    customer = CustomerDetailsForCibilWithdrawalSerializer(read_only=True)
    class Meta:
        model = CibilWithdrawalRequest
        fields = '__all__'


class CibilWithdrawalRequestUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=['accepted', 'rejected'], required=True)
    rejection_reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)

    def validate(self, data):
        if data['status'] == 'rejected' and not data.get('rejection_reason'):
            raise serializers.ValidationError("rejection_reason is required when status is 'rejected'.")
        return data
    
class CibilWithdrawalLogSerializer(serializers.ModelSerializer):
    withdrawal_request = serializers.PrimaryKeyRelatedField(
        queryset=CibilWithdrawalRequest.objects.all(),
        required=True
    )
    performed_by = serializers.PrimaryKeyRelatedField(
        queryset=AdminPersonalInfo.objects.all(),
        required=False,
        allow_null=True
    )
    performed_by_role = serializers.PrimaryKeyRelatedField(
        queryset=Role.objects.all(),
        required=False,
        allow_null=True
    )

    class Meta:
        model = CibilWithdrawalLog
        fields = ['withdrawal_request', 'action', 'details', 'performed_by', 'performed_by_role']

    def validate(self, data):
        # Ensure withdrawal_request is not None due to NOT NULL constraint
        if not data.get('withdrawal_request'):
            raise serializers.ValidationError({"withdrawal_request": "This field is required."})
        return data

    

class FullPostalInfoSerializer(serializers.Serializer):
    pincode = serializers.CharField()
    state_code = serializers.CharField()
    state = serializers.CharField()
    circle = serializers.CharField()
    region = serializers.CharField()
    division = serializers.CharField()
    district = serializers.CharField()
