from rest_framework import generics, status,filters
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, AllowAny
from django_filters.rest_framework import DjangoFilterBackend,OrderingFilter
import logging
import inspect
from apps import customer
from apps.admins.permissions import IsAdminUser
from apps.admins.models.admin_models import AdminCompanyModel
from rest_framework.parsers import MultiPartParser, FormParser,JSONParser
from apps.admins.permissions import IsAdminUser
from apps.admins.services.admin_services import (
    AdminFinancialInstitutionService,
    AdminSalaryRangeService,

    AdminAgeRequirementService,
    AdminBankProductCategoryService, 
    AdminFOIRService, 
    AdminCategoryMasterService, 
    AdminMultiplierService,
    AdminPayoutSlabsService,
    AdminProductService,AdminBankProductService,
    AdminCompanyService,AdminExperienceService,
    AdminExperienceJunctionService,AdminTenureService,
    AdminTenureJunctionService,
    AdminLoanAmountRangeService,
    AdminCIBILScoreRequirementService,
    AdminCIBILScoreRequirementJunctionService,
    AdminRateOfInterestService,
    AdminRateOfInterestJunctionService,
    AdminAmountBasedROIService,
    AdminAmountBasedROIJunctionService,
    BalanceTransferROIService,
    AdminPayoutSlabsJunctionService,
    AdminMultiplierJunctionService,
    AdminFOIRJunctionService,
    AdminPersonalInfoService,
    ReportingManagerDetailsService,
    AllValuesRangeService,
    CardService,
    EmployeeDetailsService,
    EmployeeWorkLocationService,
    EmployeeService,
    AdminDashboardService,
    AdminCompanyJunctionService,
    AdminSalaryRangeMasterService,
    AdminSalaryIncomeNormsService,
    DistrictService,
    RoleService,ActivityLogService,
    EmailCheckService,
    GetProductsRoleService,
    CibilEnquiryLogService,
    CibilWithdrawService,
    PostalInfoService
    
)
from apps.admins.serializers.admin_serializers import (
    AdminFinancialInstitutionSerializer,
    GetAdminPersonalInfoSerializer,
    GetAdminAgeRequirementSerializer,
    GetAdminBankProductCategorySerializer, 
    AdminFOIRSerializer, 
    GetAdminSalaries,
    AdminCategoryMasterSerializer, 
    AdminMultiplierSerializer,
    AdminPayoutSlabsSerializer,
    GetAdminProductSerializer,GetAdminBankProductSerializer,
    GetAdminCompanySerializer, GetAdminExperienceSerializer,
    GetAdminExperienceJunctionSerializer, GetTenureSerializer,
    GetTenureJunctionSerializer,
    GetAdminLoanAmountRangeSerializer,
    AdminCIBILScoreRequirementJunctionSerializer,
    AdminCIBILScoreRequirementSerializer,
    AdminRateOfInterestSerializer,
    AdminRateOfInterestJunctionSerializer,
    AdminAmountBasedROISerializer,
    AdminAmountBasedROIJunctionSerializer,
    AdminBalanceTransferROIJunctionSerializer,
    AdminSalaryRangeJunctionSerializer,
    GetAdminPayoutSlabsJunctionSerializer,
   AdminCompanyNameSerializer,
    GetAdminMultiplierJunctionSearilizer,
    
    AdminProductNameSerializer,
    GetAdminSalaryRangeJunctionSerializer,
    GetAdminCIBILScoreRequirementJunctionSerializer,
    GetAdminAmountBasedROIJunctionSerializer,
    GetAdminRateOfInterestJunctionSerializer,
    GetAdminBalanceTransferROIJunctionSerializer,
    GetAdminFoirJunctionSerailizer,
    
    GetCreditCardSerializer,
    GetAdminCompanyJunctionSerializer,
    GetAdminSalaryRangeMasterSerializer,
    GetAdminSalaryIncomeNormsSerializer,
    GetDistrictSerializer,
    RoleSerializer,
    ActivityLogSerializer,
    CibilEnquiryLogSerializer,
    CibilWithdrawalRequestSerializer,
    CibilWithdrawalRequestListSerializer,
    FullPostalInfoSerializer


)
from apps.customer.models.customer_models import Customer
from apps.customer.permissions import IsCustomer
from rest_framework.exceptions import ParseError
from apps.authentication.models.user_model import Customuser
logger=logging.getLogger('admin')

class LargeResultSetPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 500

    
    # def get_paginated_response(self, data):
    #     return Response(
    #         {
    #             "total": self.page.paginator.count,
    #             "page": self.page.number,
    #             "limit": self.get_page_size(self.request),
    #             "totalPages": self.page.paginator.num_pages,
    #             "data": data,
    #         }
    #     )
    
    
    
class CustomPagination(PageNumberPagination):
    page_size = 10  # default page size
    page_size_query_param = "limit"  # query param for custom page size
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response(
            {
                "total": self.page.paginator.count,
                "page": self.page.number,
                "limit": self.get_page_size(self.request),
                "totalPages": self.page.paginator.num_pages,
                "data": data,
            }
        )


class AdminFinancialInstitutionListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = AdminFinancialInstitutionSerializer
    search_fields = ["bank_name", "short_name", "dsa_code"]
    ordering_fields = ["bank_name", "created_at", "updated_at"]
    pagination_class = CustomPagination

    def get_queryset(self):
        search = self.request.query_params.get("search")
        ordering = self.request.query_params.get("ordering")
        status_param = self.request.query_params.get("status")
        return AdminFinancialInstitutionService.get_all_institutions(
            search=search, ordering=ordering, status=status_param
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        try:
            data = request.data
        except ParseError:
            return Response(
                {"status": "error", "message": "Invalid JSON format."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not data or not isinstance(data, dict):
            return Response(
                {"status": "error", "message": "Request body must be a non-empty JSON object."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = AdminFinancialInstitutionService.create_institution(data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)

        return Response(result, status=status.HTTP_201_CREATED)


class AdminFinancialInstitutionRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = AdminFinancialInstitutionSerializer
    lookup_url_kwarg = "financial_institution_id"

    def get_object(self):
        institution_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminFinancialInstitutionService.get_institution_by_id(institution_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):

        try:
            data = request.data
        except ParseError:
            return Response(
                {"status": "error", "message": "Invalid JSON format."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not data or not isinstance(data, dict):
            return Response(
                {"status": "error", "message": "Request body must be a non-empty JSON object."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        institution_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminFinancialInstitutionService.update_institution(institution_id, data)

        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)

        return Response(result)

    def destroy(self, request, *args, **kwargs):
        institution_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminFinancialInstitutionService.delete_institution(institution_id)

        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)

        return Response(result, status=status.HTTP_204_NO_CONTENT)
    

class AdminLoanAmountRangeListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminLoanAmountRangeSerializer
    pagination_class = CustomPagination
    search_fields = ["min_loan_amount","max_loan_amount"]
    ordering_fields =["min_loan_amount",'created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        status_param = self.request.query_params.get('status')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminLoanAmountRangeService.get_all_loanAmountRange(
            search=search, ordering=ordering, status=status_param,
            from_date=from_date, end_date=end_date, days=days
        )
    
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})
    def create(self, request,*args, **kwargs):
        result = AdminLoanAmountRangeService.create_LoanAmountRange(request.data)
        if result['status']== 'error':
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)
    
class AdminLoanAmountRangeRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminLoanAmountRangeSerializer
    lookup_url_kwarg = "loan_amount_range_id"

    def get_object(self):
        loan_amount_range_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminLoanAmountRangeService.get_loanAmountRange_by_id(loan_amount_range_id)
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance['status'] == 'error':
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)
    
    def update(self,request,*args,**kwargs):
        loan_amount_range_id = self.kwargs.get(self.lookup_url_kwarg)
        print(request,'request object in view ')
        print(request.data,'data in view ')
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminLoanAmountRangeService.update_loanAmountRange(loan_amount_range_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)
    def destroy(self, request, *args, **kwargs):
        loan_amount_range_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminLoanAmountRangeService.delete_loanAmountRange(loan_amount_range_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)

    



# age
class AdminAgeRequirementListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminAgeRequirementSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        ordering = self.request.query_params.get('ordering')
        bank_product_id = self.kwargs.get('bank_product_id')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminAgeRequirementService.get_all_age_requirements(
             ordering=ordering , bank_product_id=bank_product_id,
             from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = AdminAgeRequirementService.create_age_requirement(request.data,bank_product_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminAgeRequirementRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminAgeRequirementSerializer
    lookup_url_kwarg = "age_requirement_id"

    def get_object(self):
        age_requirement_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminAgeRequirementService.get_age_requirement_by_id(age_requirement_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        age_requirement_id = self.kwargs.get(self.lookup_url_kwarg)
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = AdminAgeRequirementService.update_age_requirement(age_requirement_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        age_requirement_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminAgeRequirementService.delete_age_requirement(age_requirement_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    
#category 
class AdminCategoryMasterListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminCategoryMasterSerializer
    # pagination_class = CustomPagination
    search_fields = ['category_name']
    ordering_fields = ['category_name', 'created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminCategoryMasterService.get_all_categories(
            search=search, ordering=ordering,
            from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminCategoryMasterService.create_category(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminCategoryMasterRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminCategoryMasterSerializer
    lookup_url_kwarg = "category_id"

    def get_object(self):
        category_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminCategoryMasterService.get_category_by_id(category_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        category_id = self.kwargs.get(self.lookup_url_kwarg)
        print(request, 'request object in view ')
        print(request.data, 'data in view ')
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminCategoryMasterService.update_category(category_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        category_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminCategoryMasterService.delete_category(category_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    


#payout 
class AdminPayoutSlabsListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminPayoutSlabsSerializer
    pagination_class = CustomPagination
    search_fields = ['bank_product__financial_institution__bank_name', 'bank_product__product__product_name']
    ordering_fields = ['created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminPayoutSlabsService.get_all_slabs(
            search=search, ordering=ordering,
            from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminPayoutSlabsService.create_slab(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminPayoutSlabsRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminPayoutSlabsSerializer
    lookup_url_kwarg = "slab_id"

    def get_object(self):
        slab_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminPayoutSlabsService.get_slab_by_id(slab_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        slab_id = self.kwargs.get(self.lookup_url_kwarg)
        print(request, 'request object in view ')
        print(request.data, 'data in view ')
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminPayoutSlabsService.update_slab(slab_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        slab_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminPayoutSlabsService.delete_slab(slab_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    

#BankProduct
class AdminBankProductCategoryListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminBankProductCategorySerializer
    pagination_class = CustomPagination
    search_fields = [
        'category__category_name',
        'bank_product__financial_institution__short_name',
        'bank_product__product__product_name'
    ]
    ordering_fields = ['created_at', 'updated_at', 'category__category_name']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        bank_product_id = self.kwargs.get('bank_product_id')
        financial_institute_id = self.request.query_params.get('financial_institute_id')
        print(bank_product_id,'bank product id in bank product category list create view')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminBankProductCategoryService.get_all_bank_product_categories(
            search=search, ordering=ordering, bank_product_id=bank_product_id,
            from_date=from_date, end_date=end_date, days=days, financial_institute_id=financial_institute_id
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        print(serializer.data,'serializer data in bank product category list create view')
        
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in the URL."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminBankProductCategoryService.create_bank_product_category(request.data, bank_product_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminBankProductCategoryRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminBankProductCategorySerializer
    lookup_url_kwarg = "bank_product_category_id"

    def get_object(self):
        bank_product_category_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminBankProductCategoryService.get_bank_product_category_by_id(bank_product_category_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        bank_product_category_id = self.kwargs.get(self.lookup_url_kwarg)
        print(request, 'request object in view ')
        print(request.data, 'data in view ')
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminBankProductCategoryService.update_bank_product_category(bank_product_category_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        bank_product_category_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminBankProductCategoryService.delete_bank_product_category(bank_product_category_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    

#Multipler 
class AdminMultiplierListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminMultiplierSerializer
    pagination_class = CustomPagination
    search_fields = ['bank_product__financial_institution__bank_name', 'bank_product__product__product_name']
    ordering_fields = ['created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminMultiplierService.get_all_multipliers(
            search=search, ordering=ordering,
            from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminMultiplierService.create_multiplier(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminMultiplierRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminMultiplierSerializer
    lookup_url_kwarg = "multiplier_id"

    def get_object(self):
        multiplier_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminMultiplierService.get_multiplier_by_id(multiplier_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        multiplier_id = self.kwargs.get(self.lookup_url_kwarg)
        print(request, 'request object in view ')
        print(request.data, 'data in view ')
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminMultiplierService.update_multiplier(multiplier_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        multiplier_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminMultiplierService.delete_multiplier(multiplier_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    


#Foir 
class AdminFOIRListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminFOIRSerializer
    pagination_class = CustomPagination
    search_fields = ['bank_product__financial_institution__bank_name']
    ordering_fields = ['created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminFOIRService.get_all_foirs(
            search=search, ordering=ordering,
            from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminFOIRService.create_foir(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminFOIRRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminFOIRSerializer
    lookup_url_kwarg = "foir_id"

    def get_object(self):
        foir_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminFOIRService.get_foir_by_id(foir_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        foir_id = self.kwargs.get(self.lookup_url_kwarg)
        print(request, 'request object in view ')
        print(request.data, 'data in view ')
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminFOIRService.update_foir(foir_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        foir_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminFOIRService.delete_foir(foir_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    
class AdminProductListCreateAPIView(generics.ListCreateAPIView):
 
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminProductSerializer
    pagination_class = CustomPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['product_name', 'product_type']
    ordering_fields = ['created_at', 'product_name']

    def get_queryset(self):
        return AdminProductService.get_all_products(
            search_query=self.request.query_params.get("search"),
            ordering=self.request.query_params.get("ordering"),
            from_date=self.request.query_params.get("from_date"),
            end_date=self.request.query_params.get("end_date"),
            days=self.request.query_params.get("days"),
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminProductService.create_product(request.data)
        status_code = status.HTTP_201_CREATED if result["status"] == "success" else status.HTTP_400_BAD_REQUEST
        return Response(result, status=status_code)

class AdminProductListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = AdminProductNameSerializer
    def get_queryset(self):
        return AdminProductService.get_all_product_names()
    

class AdminProductForCustomerListAPIView(generics.ListAPIView):
    permission_classes = [IsCustomer]
    serializer_class = AdminProductNameSerializer
    def get_queryset(self , *args, **kwargs):
        customer_id = self.kwargs.get('customer_id')

        
        
        return AdminProductService.get_all_product_names_for_customer(customer_id)

class AdminProductRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminProductSerializer
    lookup_field = 'product_id'

    # def get_object(self):
    #     return AdminProductMasterModel.objects.get(product_id=self.kwargs['product_id'])

    def retrieve(self, request, *args, **kwargs):
        result = AdminProductService.get_product(kwargs['product_id'])
        status_code = status.HTTP_200_OK if result["status"] == "success" else status.HTTP_404_NOT_FOUND
        return Response(result, status=status_code)

    def update(self, request, *args, **kwargs):
        result = AdminProductService.update_product(kwargs['product_id'], request.data)
        status_code = status.HTTP_200_OK if result["status"] == "success" else status.HTTP_400_BAD_REQUEST
        return Response(result, status=status_code)

    def destroy(self, request, *args, **kwargs):
        result = AdminProductService.delete_product(kwargs['product_id'])
        status_code = status.HTTP_200_OK if result["status"] == "success" else status.HTTP_404_NOT_FOUND
        return Response(result, status=status_code)




class AdminBankProductListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = [
        "product__product_name",
        "financial_institution__bank_name",
    ]
    ordering_fields = ["created_at", "product__product_name"]
    serializer_class = GetAdminBankProductSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        print(self.kwargs,'kwargs in view')
        product_id=self.kwargs.get("product_id")
        print(product_id,'product id in view')
        return AdminBankProductService.get_all_bank_products(
            search_query_param=self.request.query_params.get("search"),
            ordering_param=self.request.query_params.get("ordering"),
            from_date=self.request.query_params.get("from_date"),
            end_date=self.request.query_params.get("end_date"),
            days=self.request.query_params.get("days"),
            bank_id= self.kwargs.get("bank_id"),
            product_id=self.kwargs.get("product_id"),
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminBankProductService.create_bank_product(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)



class AdminBankProductRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminBankProductSerializer

    def get_object(self):
        bank_product_id = self.kwargs.get("bank_product_id")
        return AdminBankProductService.get_bank_product(bank_product_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get("bank_product_id")
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminBankProductService.update_bank_product(bank_product_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get("bank_product_id")
        result = AdminBankProductService.delete_bank_product(bank_product_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    



class AdminCompanyListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = [
        "company_name",
        "cin",
        "company_type",
    ]
    ordering_fields = ["created_at", "company_name"]
    serializer_class = GetAdminCompanySerializer
    pagination_class = LargeResultSetPagination

    def get_queryset(self):
        return AdminCompanyService.get_all_companies(
            search_query_param=self.request.query_params.get("search"),
            ordering_param=self.request.query_params.get("ordering"),
            from_date=self.request.query_params.get("from_date"),
            end_date=self.request.query_params.get("end_date"),
            days=self.request.query_params.get("days"),
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminCompanyService.create_company(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)


class AdminCompanyNameListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = AdminCompanyNameSerializer
    pagination_class = LargeResultSetPagination

    def get_queryset(self):
        try:
            search = self.request.query_params.get("search")
            
            return AdminCompanyService.get_company_names(search)

        except Exception as e:
            logger.exception("❌ Error in AdminCompanyNameListAPIView.get_queryset")
            raise

class AdminCompanyRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminCompanySerializer

    def get_object(self):
        company_id = self.kwargs.get("company_id")
        return AdminCompanyService.get_company(company_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        company_id = self.kwargs.get("company_id")
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminCompanyService.update_company(company_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        company_id = self.kwargs.get("company_id")
        result = AdminCompanyService.delete_company(company_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)


class AdminExperienceListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = [
        "bank_product__financial_institution__bank_name",
        "bank_product__product__product_name",
    ]
    ordering_fields = ["created_at"]
    serializer_class = GetAdminExperienceSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminExperienceService.get_all_experiences(
            search_query_param=self.request.query_params.get("search"),
            ordering_param=self.request.query_params.get("ordering"),
            from_date=from_date,
            end_date=end_date,
            days=days,
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminExperienceService.create_experience(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)


class AdminExperienceRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminExperienceSerializer

    def get_object(self):
        experience_id = self.kwargs.get("experience_id")
        return AdminExperienceService.get_experience(experience_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        experience_id = self.kwargs.get("experience_id")
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminExperienceService.update_experience(experience_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        experience_id = self.kwargs.get("experience_id")
        result = AdminExperienceService.delete_experience(experience_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    
class AdminExperienceJunctionListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminExperienceJunctionSerializer
    pagination_class = CustomPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['experience_id', 'bank_product_category_id']
    ordering_fields = ['created_at', 'min_experience_months']

    def get_queryset(self):
        bank_product_id = self.request.query_params.get('bank_product_id')
        if not bank_product_id:
           bank_product_id = self.kwargs.get('bank_product_id')
        print(bank_product_id,'bank product id in experience junction list create view')
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        experience_range= self.request.query_params.get('experience_range')
        return AdminExperienceJunctionService.get_all_junctions(
            search=search,
            ordering=ordering,
            bank_product_id=bank_product_id,
            from_date=from_date,
            end_date=end_date,
            days=days,
            experience_range=experience_range
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        print(request.data,'request data in exeprience junction view ')
        result = AdminExperienceJunctionService.create_junctions(request.data, bank_product_id)
        print(result, 'result in view')
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)
class AdminExperienceJunctionRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminExperienceJunctionSerializer

    def get_object(self):
        experience_junction_id = self.kwargs.get("experience_junction_id")
        return AdminExperienceJunctionService.get_junction_by_id(experience_junction_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):

        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminExperienceJunctionService.update_junctions(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        junction_ids = request.query_params.get("junction_ids")
        if not junction_ids:
            return Response(
                {"status": "error", "message": "No junction IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        # Split comma-separated junction_ids
        junction_ids = junction_ids.split(',') if ',' in junction_ids else [junction_ids]
        result = AdminExperienceJunctionService.delete_junction(junction_ids)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)


class AdminTenureListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = [
        "bank_product__financial_institution__bank_name",
        "bank_product__product__product_name",
    ]
    ordering_fields = ["created_at"]
    serializer_class = GetTenureSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminTenureService.get_all_tenures(
            search_query_param=self.request.query_params.get("search"),
            ordering_param=self.request.query_params.get("ordering"),
            from_date=from_date,
            end_date=end_date,
            days=days,
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminTenureService.create_tenure(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminTenureRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetTenureSerializer
    lookup_url_kwarg = "tenure_id"

    def get_object(self):
        tenure_id = self.kwargs.get("tenure_id")
        return AdminTenureService.get_tenure(tenure_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        tenure_id = self.kwargs.get("tenure_id")
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminTenureService.update_tenure(tenure_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        tenure_id = self.kwargs.get("tenure_id")
        result = AdminTenureService.delete_tenure(tenure_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    
    
class AdminTenureJunctionListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = [
        "tenure_id",
        "bank_product_category_id",
    ]
    ordering_fields = ["created_at", "min_tenures"]
    serializer_class = GetTenureJunctionSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        bank_product_id = self.kwargs.get("bank_product_id")
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        tenure_ranges = self.request.query_params.get('tenure_ranges')
        min_salaries = self.request.query_params.get('min_salaries')
        return AdminTenureJunctionService.get_all_tenure_junctions(
            search_query_param=self.request.query_params.get("search"),
            ordering_param=self.request.query_params.get("ordering"),
            from_date=from_date,
            end_date=end_date,
            days=days,
            bank_product_id=bank_product_id,
            tenure_ranges=tenure_ranges,min_salaries=min_salaries
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = AdminTenureJunctionService.create_tenure_junctions(request.data, bank_product_id)
        
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminTenureJunctionRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetTenureJunctionSerializer

    def get_object(self):
        tenure_junction_id = self.kwargs.get("tenure_junction_id")
        return AdminTenureJunctionService.get_tenure_junction(tenure_junction_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        # tenure_junction_id = self.kwargs.get("tenure_junction_id")
        # if not tenure_junction_id:
        #     tenure_junction_id = self.kwargs.get("tenure_id")
        #     print(tenure_junction_id,'tenure_junction_id')
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminTenureJunctionService.update_tenure_junction(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)
    

    def destroy(self, request, *args, **kwargs):
        junction_ids = request.query_params.get("junction_ids")
        if not junction_ids:
            return Response(
                {"status": "error", "message": "No junction IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        junction_ids = junction_ids.split(',') if ',' in junction_ids else [junction_ids]
        result = AdminTenureJunctionService.delete_tenure_junction(junction_ids)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)

class AdminCIBILScoreRequirementListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminCIBILScoreRequirementSerializer
    pagination_class = CustomPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['bank_product__financial_institution__bank_name', 'bank_product__product__product_name']
    ordering_fields = ['created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminCIBILScoreRequirementService.get_all_requirements(
            search=search, ordering=ordering,
            from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminCIBILScoreRequirementService.create_requirement(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminCIBILScoreRequirementRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminCIBILScoreRequirementSerializer
    lookup_url_kwarg = "cibil_score_requirement_id"

    def get_object(self):
        requirement_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminCIBILScoreRequirementService.get_requirement_by_id(requirement_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        requirement_id = self.kwargs.get(self.lookup_url_kwarg)
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminCIBILScoreRequirementService.update_requirement(requirement_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        requirement_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminCIBILScoreRequirementService.delete_requirement(requirement_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)

class AdminCIBILScoreRequirementJunctionListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminCIBILScoreRequirementJunctionSerializer
    pagination_class = CustomPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['bank_product_category__category__category_name']
    ordering_fields = ['min_cibil_score', 'created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        bank_product_id = self.request.query_params.get('bank_product_id')
        if not bank_product_id:
            bank_product_id = self.kwargs.get("bank_product_id")

        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        cibil_range = self.request.query_params.get('cibil-range')
        age_limit = self.request.query_params.get('age-limit')
        return AdminCIBILScoreRequirementJunctionService.get_all_junctions(
            search=search, ordering=ordering, bank_product_id=bank_product_id,
            from_date=from_date, end_date=end_date, days=days,cibil_range=cibil_range, age_limit=age_limit
        )


    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in query parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = AdminCIBILScoreRequirementJunctionService.create_junctions(request.data, bank_product_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)



class AdminCIBILScoreRequirementJunctionRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminCIBILScoreRequirementJunctionSerializer
    lookup_url_kwarg = "cibil_score_requirement_junction_id"

    def get_object(self):
        junction_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminCIBILScoreRequirementJunctionService.get_junction_by_id(junction_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        print('in side the update method',request.data)

        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminCIBILScoreRequirementJunctionService.update_junctions(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        junction_ids = request.query_params.get("junction_ids")
        if not junction_ids:
            return Response(
                {"status": "error", "message": "No junction IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        # Split comma-separated junction_ids
        junction_ids = junction_ids.split(',') if ',' in junction_ids else [junction_ids]
        result = AdminCIBILScoreRequirementJunctionService.delete_junction(junction_ids)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)


class AdminRateOfInterestListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminRateOfInterestSerializer
    pagination_class = CustomPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['bank_product__financial_institution__bank_name', 'bank_product__product__product_name']
    ordering_fields = ['created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminRateOfInterestService.get_all_rates(
            search=search, ordering=ordering,
            from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminRateOfInterestService.create_rate(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminRateOfInterestRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminRateOfInterestSerializer
    lookup_url_kwarg = "rate_of_interest_id"

    def get_object(self):
        rate_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminRateOfInterestService.get_rate_by_id(rate_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        rate_id = self.kwargs.get(self.lookup_url_kwarg)
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminRateOfInterestService.update_rate(rate_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        rate_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminRateOfInterestService.delete_rate(rate_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)

class AdminRateOfInterestJunctionListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminRateOfInterestJunctionSerializer
    pagination_class = CustomPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['bank_product_category__category__category_name']
    ordering_fields = ['rate_of_interest', 'created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        bank_product_id = self.kwargs.get('bank_product_id')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        loan_amount_range = self.request.query_params.get('loan_amount_range')
        salary_range = self.request.query_params.get('salary_range')
        cibil_score = self.request.query_params.get('cibil_score')
        rate_of_interest = self.request.query_params.get('rate_of_interest')
        processing_fee = self.request.query_params.get('processing_fee')
        return AdminRateOfInterestJunctionService.get_all_junctions(
            search=search, ordering=ordering, bank_product_id=bank_product_id,
            from_date=from_date, end_date=end_date, days=days,loan_amount_range=loan_amount_range,salary_range=salary_range,cibil_score=cibil_score,rate_of_interest=rate_of_interest,
            processing_fee=processing_fee
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        print(not request.data)
        if not request.data:
            return Response(
                {"status": "error", "message": "request body is required for create"},
                status=status.HTTP_400_BAD_REQUEST
            )
        print(request.data,'request data in roi ')
        result = AdminRateOfInterestJunctionService.create_rate_of_interest_junctions(request.data, bank_product_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminRateOfInterestJunctionRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminRateOfInterestJunctionSerializer
    lookup_url_kwarg = "rate_of_interest_junction_id"

    def get_object(self):
        junction_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminRateOfInterestJunctionService.get_junction_by_id(junction_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
       
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminRateOfInterestJunctionService.update_rate_of_interest_junctions(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)


    def destroy(self, request, *args, **kwargs):
        junction_ids = request.query_params.get("junction_ids")
        if not junction_ids:
            return Response(
                {"status": "error", "message": "No junction IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        junction_ids = junction_ids.split(',') if ',' in junction_ids else [junction_ids]
        result = AdminRateOfInterestJunctionService.delete_junction(junction_ids)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)



class AdminAmountBasedROIListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminAmountBasedROISerializer
    pagination_class = CustomPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['bank_product__financial_institution__bank_name', 'bank_product__product__product_name']
    ordering_fields = ['created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminAmountBasedROIService.get_all_rois(
            search=search, ordering=ordering,
            from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminAmountBasedROIService.create_roi(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminAmountBasedROIRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminAmountBasedROISerializer
    lookup_url_kwarg = "amount_based_roi_id"

    def get_object(self):
        roi_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminAmountBasedROIService.get_roi_by_id(roi_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        roi_id = self.kwargs.get(self.lookup_url_kwarg)
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminAmountBasedROIService.update_roi(roi_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        roi_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminAmountBasedROIService.delete_roi(roi_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)

class AdminAmountBasedROIJunctionListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminAmountBasedROIJunctionSerializer
    pagination_class = CustomPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['bank_product_category__category__category_name']
    ordering_fields = ['rate_of_interest', 'created_at', 'updated_at']

    def get_queryset(self):
 

        bank_product_id = self.kwargs.get('bank_product_id')
        
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        loan_amount_range = self.request.query_params.get('loan_amount_range')
        cibil_range = self.request.query_params.get('cibil_range')
        rate_of_interest = self.request.query_params.get('rate_of_interest')

        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')

        
        
        return AdminAmountBasedROIJunctionService.get_all_junctions(
            search=search, ordering=ordering , bank_product_id=bank_product_id,
            from_date=from_date, end_date=end_date, days=days,
            cibil_range=cibil_range,rate_of_interest=rate_of_interest,loan_amount_range=loan_amount_range,
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
 
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = AdminAmountBasedROIJunctionService.create_amount_based_roi_junctions(request.data, bank_product_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminAmountBasedROIJunctionRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminAmountBasedROIJunctionSerializer
    lookup_url_kwarg = "amount_based_roi_junction_id"

    def get_object(self):
        junction_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminAmountBasedROIJunctionService.get_junction_by_id(junction_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminAmountBasedROIJunctionService.update_amount_based_roi_junctions(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        junction_ids = request.query_params.get("junction_ids")
        if not junction_ids:
            return Response(
                {"status": "error", "message": "No junction IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        junction_ids = junction_ids.split(',') if ',' in junction_ids else [junction_ids]
        result = AdminAmountBasedROIJunctionService.delete_junction(junction_ids)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    

# salary range
class AdminSalaryRangeListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminSalaryRangeJunctionSerializer
    pagination_class = CustomPagination
    search_fields = ['min_salary', 'max_salary', 'bank_product__product__product_name']
    ordering_fields = ['min_salary', 'max_salary', 'created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        bank_product_id = self.kwargs.get('bank_product_id')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        salary_range = self.request.query_params.get('salary_range')
        return AdminSalaryRangeService.get_all_salary_ranges(search=search, ordering=ordering, bank_product_id=bank_product_id,
            from_date=from_date, end_date=end_date, days=days,salary_range=salary_range
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        print(bank_product_id, 'bank_product_id in view')
        result = AdminSalaryRangeService.create_salary_range_junction(request.data,bank_product_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminSalaryRangeRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminSalaryRangeJunctionSerializer
    lookup_url_kwarg = "salary_range_junction_id"

    def get_object(self):
        salary_range_junction_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminSalaryRangeService.get_salary_range_by_id(salary_range_junction_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):

        if not request.data:
            print("No data provided in request")
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminSalaryRangeService.update_salary_range_junction(request.data)
        if result["status"] == "error":
            print(f"Update failed: {result['message']}")
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        junction_ids = request.query_params.get("junction_ids")
        if not junction_ids:
            return Response(
                {"status": "error", "message": "No junction IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        # Split comma-separated junction_ids
        junction_ids = junction_ids.split(',') if ',' in junction_ids else [junction_ids]
        result = AdminSalaryRangeService.delete_salary_range_junction(junction_ids)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    

class AdminBalanceTransferROIListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminBalanceTransferROIJunctionSerializer
    pagination_class = CustomPagination
    search_fields = ['rate_of_interest', 'processing_fee_value', 'loan_amount_range', 'balance_transfer_roi__bank_product__product__product_name']
    ordering_fields = ['rate_of_interest', 'processing_fee_value', 'created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        bank_product_id = self.kwargs.get('bank_product_id')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        loan_amount_range = self.request.query_params.get('loan_amount_range')
        processing_fee_type = self.request.query_params.get('processing_fee_type')
        processing_fee_value = self.request.query_params.get('processing_fee_value')
        minimum_emis_completed = self.request.query_params.get('minimum_emis_completed')
        rate_of_interest = self.request.query_params.get('rate_of_interest')
        return BalanceTransferROIService.get_all_balance_transfer_rois(search=search, ordering=ordering, bank_product_id=bank_product_id,
            from_date=from_date, end_date=end_date, days=days,loan_amount_range=loan_amount_range,
            processing_fee_type=processing_fee_type,processing_fee_value=processing_fee_value,minimum_emis_completed=minimum_emis_completed,rate_of_interest=rate_of_interest
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = BalanceTransferROIService.create_balance_transfer_roi_junction(request.data, bank_product_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminBalanceTransferROIRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = AdminBalanceTransferROIJunctionSerializer
    lookup_url_kwarg = "balance_transfer_roi_junction_id"

    def get_object(self):
        balance_transfer_roi_junction_id = self.kwargs.get(self.lookup_url_kwarg)
        print(f"Retrieving balance transfer ROI for ID: {balance_transfer_roi_junction_id}")
        return BalanceTransferROIService.get_balance_transfer_roi_by_id(balance_transfer_roi_junction_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = BalanceTransferROIService.update_balance_transfer_roi_junction(request.data)
        if result["status"] == "error":
     
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)


    def destroy(self, request, *args, **kwargs):
        junction_ids = request.query_params.get("junction_ids")
        if not junction_ids:
            return Response(
                {"status": "error", "message": "No junction IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        junction_ids = junction_ids.split(',') if ',' in junction_ids else [junction_ids]
        result = BalanceTransferROIService.delete_balance_transfer_roi_junction(junction_ids)
        if result["status"] == "error":
      
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)

class AdminPayoutSlabsJunctionListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminPayoutSlabsJunctionSerializer
    pagination_class = CustomPagination
    search_fields = [
        'slab__bank_product__financial_institution__bank_name',
        'slab__bank_product__product__product_name',
        'min_amount',
        'max_amount',
        'payout_percentage'
    ]
    ordering_fields = ['min_amount', 'max_amount', 'payout_percentage', 'created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        bank_product_id = self.kwargs.get('bank_product_id')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminPayoutSlabsJunctionService.get_all_payout_slabs_junctions(
            search=search, ordering=ordering, bank_product_id=bank_product_id,
            from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = AdminPayoutSlabsJunctionService.create_payout_slab_junction(request.data, bank_product_id)
        if result["status"] == "error":
            
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)
    
class AdminPayoutSlabsJunctionRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminPayoutSlabsJunctionSerializer
    lookup_url_kwarg = "payout_slab_id"

    def get_object(self):
        payout_slab_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminPayoutSlabsJunctionService.get_payout_slab_junction_by_id(payout_slab_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":

            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        payout_slab_id = self.kwargs.get(self.lookup_url_kwarg)
        print(request, 'request object in view ')
        print(request.data, 'data in view ')
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminPayoutSlabsJunctionService.update_payout_slab_junction(payout_slab_id, request.data)
        if result["status"] == "error":
            
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        payout_slab_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminPayoutSlabsJunctionService.delete_payout_slab_junction(payout_slab_id)
        if result["status"] == "error":
           
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    
#Multiplier JUNCTION
class AdminMultiplierJunctionListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminMultiplierJunctionSearilizer
    pagination_class = CustomPagination
    search_fields = [
        'multiplier__bank_product__financial_institution__bank_name',
        'multiplier__bank_product__product__product_name',
        'salary_range_min',
        'salary_range_max',
        'multiplier_values',
        'salary_range'
    ]
    ordering_fields = ['salary_range_min', 'salary_range_max', 'multiplier_values', 'created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        bank_product_id = self.kwargs.get('bank_product_id')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        salary_range = self.request.query_params.get('loan_amount_range')
        multiplier_values = self.request.query_params.get('multiplier_values')
        return AdminMultiplierJunctionService.get_all_multiplier_junctions(
            search=search, ordering=ordering , bank_product_id=bank_product_id,
            from_date=from_date, end_date=end_date, days=days,salary_range=salary_range,multiplier_values=multiplier_values
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not request.data:
            return Response(
                {"status": "error", "message": "request body may not empty ."},
                status=status.HTTP_400_BAD_REQUEST
            )
    
        result = AdminMultiplierJunctionService.create_multiplier_junctions(request.data, bank_product_id)
        if result["status"] == "error":
         
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminMultiplierJunctionRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminMultiplierJunctionSearilizer
    lookup_url_kwarg = "multiplier_junction_id"

    def get_object(self):
        multiplier_junction_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminMultiplierJunctionService.get_multiplier_junction_by_id(multiplier_junction_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
       
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminMultiplierJunctionService.update_multiplier_junction(request.data)
        if result["status"] == "error":
           
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        junction_ids = request.query_params.get("junction_ids")
        if not junction_ids:
            return Response(
                {"status": "error", "message": "No junction IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        # Split comma-separated junction_ids
        junction_ids = junction_ids.split(',') if ',' in junction_ids else [junction_ids]
        result = AdminMultiplierJunctionService.delete_multiplier_junction(junction_ids)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    


#foir junction

class AdminFOIRJunctionListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminFoirJunctionSerailizer
    pagination_class = CustomPagination
    search_fields = [
        'foir__bank_product__financial_institution__bank_name',
        'foir__bank_product__product__product_name',
        'salary_range_min',
        'salary_range_max',
        'foir_percentages'
    ]
    ordering_fields = ['salary_range_min', 'salary_range_max', 'foir_percentages', 'created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        bank_product_id = self.kwargs.get('bank_product_id')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        salary_range = self.request.query_params.get('salary_ranges')
        foir_percentage = self.request.query_params.get('foir_percentages')
        days = self.request.query_params.get('days')
        return AdminFOIRJunctionService.get_all_foir_junctions(
            search=search, ordering=ordering , bank_product_id=bank_product_id,
            from_date=from_date, end_date=end_date, days=days,salary_range=salary_range,foir_percentages=foir_percentage
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = AdminFOIRJunctionService.create_foir_junction(request.data, bank_product_id)
        if result["status"] == "error":
           
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminFOIRJunctionRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminFoirJunctionSerailizer
    lookup_url_kwarg = "foir_junction_id"

    def get_object(self):
        foir_junction_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminFOIRJunctionService.get_foir_junction_by_id(foir_junction_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
       
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminFOIRJunctionService.update_foir_junction(request.data)
        if result["status"] == "error":
           
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        foir_junction_ids = request.query_params.get("junction_ids")
        if not foir_junction_ids:
            return Response(
                {"status": "error", "message": "No junction IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        foir_junction_ids = foir_junction_ids.split(',') if ',' in foir_junction_ids else [foir_junction_ids]
       
        result = AdminFOIRJunctionService.delete_foir_junction(foir_junction_ids)
        if result["status"] == "error":
          
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    

class AdminPersonalInfoListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminPersonalInfoSerializer

    def get(self, request, *args, **kwargs):
        try:
            result = AdminPersonalInfoService.get_all_personal_infos()
            print(result,"in view")
            if result["status"] == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            logger.info("Info message: User login successful.")
            return Response(result)
        except Exception as e:
            logger.error(f"Error in {request.method} {request.path} Update error: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return Response({"status": "error", "message": f"List error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request, *args, **kwargs):
        try:
            result = AdminPersonalInfoService.create_personal_info(request.data)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            logger.info("Info message: User login successful.")
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error in {request.method} {request.path} Update error: {str(e)} at line {inspect.currentframe().f_lineno}",exc_info=True)
            return Response({"status": "error", "message": f"Create error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class AdminPersonalInfoRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetAdminPersonalInfoSerializer
    parser_classes = [MultiPartParser, FormParser,JSONParser]

    def get_object(self):
        admin_id = self.kwargs.get("admin_id")
        try:
            obj = AdminPersonalInfoService.get_personal_info(admin_id)
            if not obj:
                raise ValueError("Object not found")
            return obj
        except Exception as e:
            logger.error(f"Error in get_object: {str(e)} at line {inspect.currentframe().f_lineno}")
            return None

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance:
            return Response({"status": "error", "message": "Object not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        admin_id = self.kwargs.get("admin_id")
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        print(request.FILES,'requested files in admin profile update view ')
        try:
            result = AdminPersonalInfoService.update_personal_info(admin_id, request.data, request.FILES)
            # if result.get("status") == "error":
            #     return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response(result)
        except Exception as e:
            logger.error(f"Error in update: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response({"status": "error", "message": f"Update error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        admin_id = self.kwargs.get("admin_id")
        try:
            result = AdminPersonalInfoService.delete_personal_info(admin_id)
            if result.get("status") == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response({"status": "success", "message": "Deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            logger.error(f"Error in delete: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response({"status": "error", "message": f"Delete error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class AdminAllValuesListCreateAPIview(generics.ListCreateAPIView):
 
    permission_classes = [AllowAny]

    def list(self, request, *args, **kwargs):
      
        bank_product_id = self.kwargs.get('bank_product_id')
        print(f"Received GET request for bank_product_id: {bank_product_id}")

        if not bank_product_id:
            return Response({"status": "error", "message": "Missing bank_product_id"}, status=400)

        result = AllValuesRangeService.get_salary_range_by_product(bank_product_id)

        if result["status"] == "error":
            return Response({"status": "error", "message": result["message"]}, status=404)

    

        return Response({
            "status": "success",
            "data": result
        }, status=200)
    


class AdminCreditCardListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    filter_backends = [
        DjangoFilterBackend,
        
        OrderingFilter,
    ]
    search_fields = [
        "card_name",
        "card_type",
        "bank_product__product__product_name",
        "bank_product__financial_institution__bank_name",
    ]
    ordering_fields = ["created_at", "card_name", "card_type"]
    serializer_class = GetCreditCardSerializer
    # Assuming a custom pagination class exists (e.g., CustomPagination)
    pagination_class = CustomPagination  # Adjust import if needed

    def get_queryset(self):
       
        return CardService.get_all_cards(
            search_query_param=self.request.query_params.get("search"),
            ordering_param=self.request.query_params.get("ordering"),
            from_date=self.request.query_params.get("from_date"),
            end_date=self.request.query_params.get("end_date"),
            days=self.request.query_params.get("days"),
            bank_product_id=self.request.query_params.get("bank_product_id")
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = CardService.Create_Creditcard(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)


class AdminCreditCardRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated,IsAdminUser]
    serializer_class = GetCreditCardSerializer

    def get_object(self):
        card_id = self.kwargs.get("card_id")
        return CardService.get_card(card_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        card_id = self.kwargs.get("card_id")
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = CardService.update_card(card_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        card_id = self.kwargs.get("card_id")
        result = CardService.delete_card(card_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    
class AdminCreditCardListAPIView(generics.ListCreateAPIView):
    permission_classes = [AllowAny]
    filter_backends = [
        DjangoFilterBackend,
        
        OrderingFilter,
    ]
    search_fields = [
        "card_name",
        "card_type",
        "bank_product__product__product_name",
        "bank_product__financial_institution__bank_name",
    ]
    ordering_fields = ["created_at", "card_name", "card_type"]
    serializer_class = GetCreditCardSerializer
    # Assuming a custom pagination class exists (e.g., CustomPagination)
    pagination_class = CustomPagination  # Adjust import if needed

    def get_queryset(self):
       
        return CardService.get_all_cards(
            search_query_param=self.request.query_params.get("search"),
            ordering_param=self.request.query_params.get("ordering"),
            from_date=self.request.query_params.get("from_date"),
            end_date=self.request.query_params.get("end_date"),
            days=self.request.query_params.get("days"),
            bank_product_id=self.request.query_params.get("bank_product_id")
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

class ReportingManagerListAPIView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, role_id, format=None):
        """
        API endpoint to fetch reporting managers based on role_id (Role model PK)
        """
        try:
            if not role_id:
                logger.error("role_id not provided")
                return Response({"status": "failure", "message": "role_id is required"}, status=status.HTTP_400_BAD_REQUEST)

            managers = ReportingManagerDetailsService.get_reporting_managers_by_role_id(role_id)
            return Response({"status": "success", "data": managers}, status=status.HTTP_200_OK)

        except ValueError as ve:
            logger.error(f"ValueError: {str(ve)}")
            return Response({"status": "failure", "message": str(ve)}, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.error(f"Exception in ReportingManagerListAPIView: {str(e)}")
            return Response({"status": "failure", "message": "Error fetching reporting managers"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        




class EmployeeListAPIView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request, *args, **kwargs):
        try:
            role_filter = request.query_params.get("role")  # e.g., 'loan_advisor'
            search_filter = request.query_params.get("search")  # search string
            page = int(request.query_params.get("page", 1))
            limit = int(request.query_params.get("limit", 10))
            print(search_filter, 'search filter in view of list of employees in admin')

            # Delegate to EmployeeService for filtering and pagination
            paginated_result = EmployeeService.list_employees(
                role=role_filter,
                search=search_filter,
                page=page,
                limit=limit
            )

            return Response(paginated_result, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Error fetching employees: %s", str(e), exc_info=True)
            return Response(
                {"status": "failure", "message": "Error fetching employees"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )





class EmployeeRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    → Retrieve personal-info + work-info
    PUT    → Update personal-info + work-info
    DELETE → Delete personal-info + work-info
    """

    permission_classes = [IsAuthenticated, IsAdminUser]

    def retrieve(self, request, *args, **kwargs):
        personal_info_id = kwargs.get("pk")
        print(personal_info_id,'personal info id in view ')
        logger.debug("Retrieve called with id=%s by user=%s", personal_info_id, request.user)

        try:
            result = EmployeeService.get_employee_by_id(personal_info_id)
            if not result:
                return Response({"status": "failure", "message": "No record found"}, status=status.HTTP_404_NOT_FOUND)
            return Response({"status": "success", "data": result}, status=status.HTTP_200_OK)
        except Exception as exc:
            logger.error("Error retrieving id=%s: %s", personal_info_id, exc, exc_info=True)
            return Response({"status": "failure", "message": "Error fetching work location"},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def update(self, request, *args, **kwargs):
        personal_info_id = kwargs.get("pk")
        logger.debug("Update called with id=%s body=%s", personal_info_id, request.data)

        result = EmployeeService.update_employee(personal_info_id, request.data)

        if not result["success"]:
            return Response(
                {"status": "failure", "message": "Update failed", "errors": result.get("errors", [])},
                status=status.HTTP_400_BAD_REQUEST
            )

        updated_data = EmployeeService.get_employee_by_id(personal_info_id)
        return Response(
            {"status": "success", "data": updated_data},
            status=status.HTTP_200_OK
        )

    def destroy(self, request, *args, **kwargs):
        personal_info_id = kwargs.get("pk")
        print(request.data,'request body in view of delete')
        working_ids = request.data.get("work_info")  # expecting a list of working_ids in request

        logger.debug("Delete called with personal_info_id=%s, working_ids=%s", personal_info_id, working_ids)

        success = EmployeeService.delete_employee_info(personal_info_id, working_ids=working_ids)

        if not success:
            return Response(
                {"status": "failure", "message": "Delete failed or no matching records found"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        if working_ids:
            message = f"Deleted specified work_info records: {working_ids}"
        else:
            message = "Deleted personal_info and all related work_info"

        return Response(
            {"status": "success", "message": message}, 
            status=status.HTTP_200_OK
        )


class AdminCompanyJunctionListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = GetAdminCompanyJunctionSerializer
    pagination_class = CustomPagination
    search_fields = [
        'company_id__company_name',
        'bank_product_id__financial_institution__bank_name',
        'bank_product_id__product__product_name',
        'bank_product_category_id__category__category_name',
    ]
    ordering_fields = ['created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        financial_institution_id = self.request.query_params.get('financial_institution_id')
        category_id = self.request.query_params.get('category_id')
        bank_product_id = self.kwargs.get('bank_product_id')
        return AdminCompanyJunctionService.get_all_company_junctions(
            search=search,
            ordering=ordering,
            bank_product_id=bank_product_id,
            financial_institution_id=financial_institution_id,
            category_id=category_id,
            from_date=from_date,
            end_date=end_date,
            days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        company_id = self.kwargs.get('company_id')
        if not company_id:
            return Response(
                {"status": "error", "message": "company_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not request.data:
            return Response(
                {"status": "error", "message": "request body may not empty ."},
                status=status.HTTP_400_BAD_REQUEST
            )
    
        result = AdminCompanyJunctionService.create_company_junctions(request.data, company_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminCompanyJunctionRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = GetAdminCompanyJunctionSerializer
    lookup_url_kwarg = "company_junction_id"

    def get_object(self):
        company_junction_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminCompanyJunctionService.get_company_junction_by_id(company_junction_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        company_junction_id = self.kwargs.get(self.lookup_url_kwarg)
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminCompanyJunctionService.update_company_junction(company_junction_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        company_junction_id = self.kwargs.get(self.lookup_url_kwarg)
        if not company_junction_id:
            return Response(
                {"status": "error", "message": "No company junction ID provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = AdminCompanyJunctionService.delete_company_junction(company_junction_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    

class AdminSalaryRangeMasterListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = GetAdminSalaryRangeMasterSerializer
    pagination_class = CustomPagination
    search_fields = ['min_salary_amount', 'max_salary_amount']
    ordering_fields = ['created_at', 'min_salary_amount']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return AdminSalaryRangeMasterService.get_all_salary_ranges(
            search=search, ordering=ordering,
            from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = AdminSalaryRangeMasterService.create_salary_range(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminSalaryRangeMasterRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = GetAdminSalaryRangeMasterSerializer
    lookup_url_kwarg = "salary_range_id"

    def get_object(self):
        salary_range_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminSalaryRangeMasterService.get_salary_range_by_id(salary_range_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        salary_range_id = self.kwargs.get(self.lookup_url_kwarg)
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = AdminSalaryRangeMasterService.update_salary_range(salary_range_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        salary_range_id = self.kwargs.get(self.lookup_url_kwarg)
        result = AdminSalaryRangeMasterService.delete_salary_range(salary_range_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    

class AdminSalaryIncomeNormsListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = GetAdminSalaryIncomeNormsSerializer
    pagination_class = CustomPagination
    search_fields = [
        'bank_product__financial_institution__bank_name',
        'bank_product__product__product_name',
        'bank_product_category__category__category_name',
        'min_salary_norm',
        'min_net_profit',
        'min_turn_over',
        'min_vintage_years'
    ]
    ordering_fields = ['min_salary_norm', 'min_net_profit', 'created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        bank_product_id = self.request.query_params.get('bank_product_id')
        min_salary_norm = self.request.query_params.get('min_salary_norms')
        gst_required = self.request.query_params.get('gst_required')
        
        return AdminSalaryIncomeNormsService.get_all_salary_income_norms(
            search=search, ordering=ordering, from_date=from_date, end_date=end_date,
            days=days, bank_product_id=bank_product_id, min_salary_norm=min_salary_norm,
            gst_required=gst_required
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        bank_product_id = self.kwargs.get('bank_product_id')
        if not bank_product_id:
            return Response(
                {"status": "error", "message": "bank_product_id is required in url parameters."},
                status=status.HTTP_400_BAD_REQUEST
            )
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body may not be empty."},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = AdminSalaryIncomeNormsService.create_salary_income_norms(request.data, bank_product_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class AdminSalaryIncomeNormsRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = GetAdminSalaryIncomeNormsSerializer
    lookup_url_kwarg = "salary_income_norms_id"

    def get_object(self):
        salary_income_norms_id = self.kwargs.get(self.lookup_url_kwarg)
        return AdminSalaryIncomeNormsService.get_salary_income_norms_by_id(salary_income_norms_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = AdminSalaryIncomeNormsService.update_salary_income_norms(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        salary_income_norms_ids = request.query_params.get("junction_ids")
        if not salary_income_norms_ids:
            return Response(
                {"status": "error", "message": "No junction IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        salary_income_norms_ids = salary_income_norms_ids.split(',') if ',' in salary_income_norms_ids else [salary_income_norms_ids]
        result = AdminSalaryIncomeNormsService.delete_salary_income_norms(salary_income_norms_ids)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)

class AdminDashboardCountsAPIView(generics.ListCreateAPIView):
    """
    GET  → returns dashboard counts (with optional start_date, end_date filter)
    POST → (optional) you can implement if needed
    """

    def list(self, request, *args, **kwargs):
        try:
            start_date = request.query_params.get('start_date')
            end_date = request.query_params.get('end_date')

            result = AdminDashboardService.get_dashboard_counts(start_date, end_date)

            

            return Response(result, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                f"Error in {request.method} {request.path} Dashboard counts error: {str(e)} "
                f"at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return Response(
                {"status": "error", "message": f"Dashboard counts error: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def create(self, request, *args, **kwargs):
        """
        Optional: Handle POST requests if you want to insert something.
        For now, just return 405 if not implemented.
        """
        return Response(
            {"status": "error", "message": "POST not allowed"},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )


class DistrictListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = GetDistrictSerializer
    
    


    def get_queryset(self):
        search = self.request.query_params.get('search')

        return DistrictService.get_all_districts_for_dropdown(
            search=search,

        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})


class RoleListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RoleSerializer
    search_fields = ['role']
    ordering_fields = ['role', 'created_at', 'updated_at']
    pagination_class = CustomPagination

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return RoleService.get_all_roles(
            search=search,
            ordering=ordering,
            from_date=from_date,
            end_date=end_date,
            days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        result = RoleService.create_role(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class RoleRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RoleSerializer
    lookup_url_kwarg = "role_id"

    def get_object(self):
        role_id = self.kwargs.get(self.lookup_url_kwarg)
        return RoleService.get_role_by_id(role_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        role_id = self.kwargs.get(self.lookup_url_kwarg)
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = RoleService.update_role(role_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        role_id = self.kwargs.get(self.lookup_url_kwarg)
        result = RoleService.delete_role(role_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    

class ActivityLogListAPIView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ActivityLogSerializer
    pagination_class = CustomPagination
    search_fields = ['message', 'app_name', 'source', 'level']
    ordering_fields = ['timestamp', 'created_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        level = self.request.query_params.get('level')

        return ActivityLogService.get_all_logs(
            search=search,
            level=level,
            ordering=ordering,
            from_date=from_date,
            end_date=end_date,
            days=days
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})
    

class EmailCheckAPIView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        try:
            print(request.data,'email check api request data view')
            email = request.data.get('email')
            if not email:
                logger.error("No email provided in request")
                return Response(
                    {
                        "status": "error",
                        "message": "Email is required"
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check if email exists in Customuser model
            result = EmailCheckService.check_email_exists(email)
            if result["exists"]:
                return Response(
                    {
                        "status": "success",
                        "message": f"The email {email} is already in our database with the role: {result['role']}",
                        "email": email
                    },
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {
                        "status": "success",
                        "message": f"The email {email} is not found in our database",
                        "email": email
                    },
                    status=status.HTTP_200_OK
                )

        except Exception as e:
            logger.error(f"Error in EmailCheckAPIView: {str(e)}", exc_info=True)
            return Response(
                {
                    "status": "error",
                    "message": f"Internal server error: {str(e)}"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
class ProductsRelatedToRoleListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def get(self, request, *args, **kwargs):
        role = request.query_params.get('role_id')
        personal_id = request.query_params.get('personal_id')
        if not role:
            return Response(
                {"status": "error", "message": "Role parameter is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        if not personal_id:
            return Response(
                {"status": "error", "message": "personal_id parameter is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        result = GetProductsRoleService.get_products_by_role(role,personal_id)
        # if result["status"] == "error":
        #     return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)


class CibilEnquiryLogListAPIView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = CibilEnquiryLogSerializer
    ordering_fields = ["enquiry_start_time", "enquiry_end_time", "created_at"]
    pagination_class = CustomPagination

    def get_queryset(self):
        customer_id = self.request.query_params.get("customer_id")
        phone_number = self.request.query_params.get("phone_number")
        client_public_ip = self.request.query_params.get("client_public_ip")
        otp_verification_status = self.request.query_params.get("otp_verification_status")
        from_date = self.request.query_params.get("from_date")
        end_date = self.request.query_params.get("end_date")
        days = self.request.query_params.get("days")
        ordering = self.request.query_params.get("ordering")
        return CibilEnquiryLogService.get_all_logs(
            customer_id=customer_id,
            phone_number=phone_number,
            client_public_ip=client_public_ip,
            otp_verification_status=otp_verification_status,
            from_date=from_date,
            end_date=end_date,
            days=days,
            ordering=ordering
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})


class CibilWithdrawalRequestListCreateAPIView(generics.ListCreateAPIView):
    """
    API to list and create CIBIL withdrawal requests for admin interface.
    Supports search, ordering, and pagination for listing.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = CibilWithdrawalRequestListSerializer
    search_fields = ["customer__customer_name", "customer__email", "reason"]
    ordering_fields = ["requested_at", "processed_at", "status"]
    pagination_class = None  # Set to CustomPagination if you have one

    def get_queryset(self):
        search = self.request.query_params.get("search")
        ordering = self.request.query_params.get("ordering")
        status = self.request.query_params.get("status")
        return CibilWithdrawService.get_all_requests(
            search=search,
            ordering=ordering,
            status=status
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response({
            "status": "success",
            "message": "Withdrawal requests retrieved successfully.",
            "requests": serializer.data
        })

    def create(self, request, *args, **kwargs):
        print(request.query_params,'request query params in cibil withdrawal request create api')
        customer_id = self.request.query_params.get('customer_id')
        serializer = CibilWithdrawalRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {"status": "error", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        response_data = CibilWithdrawService.create_withdrawal_request(
            customer_id=customer_id,
            reason=serializer.validated_data['reason']
        )
        return Response(
            response_data['data'],
            status=response_data['status']
        )
    


class CibilWithdrawalRequestUpdateAPIView(generics.UpdateAPIView):
    """
    API to update the status of a CIBIL withdrawal request.
    """
    permission_classes = [IsAuthenticated, IsAdminUser]

    def update(self, request, *args, **kwargs):
        withdrawal_request_id = self.kwargs.get('withdrawal_request_id')
        response_data = CibilWithdrawService.update_request_status(
            withdrawal_request_id=withdrawal_request_id,
            request_status=request.data.get('status'),  # Changed from 'status' to 'request_status'
            rejection_reason=request.data.get('rejection_reason'),
            performed_by=request.data.get('performed_by'),
            performed_by_role=request.data.get('performed_by_role')
        )
        return Response(
            response_data['data'],
            status=response_data['status']
        )


class GetDistrictRegionByPincodeView(generics.RetrieveAPIView):
    """
    GET /api/admins/get-district-region/<pincode>/
    -----------------------------------------------
    Returns:
        {
            "pincode": "522019",
            "state_code": "28",
            "state": "ANDHRA PRADESH",
            "circle": "VIJAYAWADA CIRCLE",
            "region": "VIJAYAWADA REGION",
            "division": "GUNTUR DIVISION",
            "district": "GUNTUR"
        }
    """

    serializer_class = FullPostalInfoSerializer
    lookup_field = "pincode"
    permission_classes = [AllowAny]

    def retrieve(self, request, *args, **kwargs):
        pincode = self.kwargs.get("pincode")
        postal_info = PostalInfoService.get_postal_hierarchy_by_pincode(pincode)

        if not postal_info:
            return Response(
                {"error": "No data found for the given pincode"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = self.get_serializer(postal_info)
        return Response(serializer.data, status=status.HTTP_200_OK)





class GetPincodesByDistrictListView(generics.ListAPIView):
    permission_classes = [IsAdminUser]

    def list(self, request, *args, **kwargs):
        district_ids_param = request.GET.get("district_ids")

        if not district_ids_param:
            return Response(
                {"status": "error", "message": "Please provide district_ids in query params."},
                status=status.HTTP_400_BAD_REQUEST
            )

        print(district_ids_param,'district id param in view')
        # Pass raw string to service
        data = PostalInfoService.get_pincodes_by_district_ids(district_ids_param)

        return Response(
            {"status": "success", "data": data},
            status=status.HTTP_200_OK
        )

