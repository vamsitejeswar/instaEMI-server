from django.urls import path
from apps.admins.views.admin_views import (
    AdminFinancialInstitutionListCreateAPIView,
    AdminFinancialInstitutionRetrieveUpdateDestroyAPIView,
    AdminPersonalInfoListCreateAPIView,
    AdminPersonalInfoRetrieveUpdateDestroyAPIView,
    AdminLoanAmountRangeListCreateAPIView,
    AdminLoanAmountRangeRetrieveUpdateDestroyAPIView,
    AdminSalaryRangeListCreateAPIView,
    AdminSalaryRangeRetrieveUpdateDestroyAPIView,
    AdminPayoutSlabsJunctionListCreateAPIView,
    AdminPayoutSlabsJunctionRetrieveUpdateDestroyAPIView,
    AdminMultiplierJunctionListCreateAPIView,
    AdminMultiplierJunctionRetrieveUpdateDestroyAPIView,
    AdminFOIRJunctionListCreateAPIView,
    AdminFOIRJunctionRetrieveUpdateDestroyAPIView,
    AdminAgeRequirementListCreateAPIView,
    AdminAgeRequirementRetrieveUpdateDestroyAPIView,
    AdminCategoryMasterListCreateAPIView,
    AdminCategoryMasterRetrieveUpdateDestroyAPIView,
    AdminPayoutSlabsListCreateAPIView,
    AdminPayoutSlabsRetrieveUpdateDestroyAPIView,
    AdminBankProductCategoryListCreateAPIView,
    AdminBankProductCategoryRetrieveUpdateDestroyAPIView,
    AdminMultiplierListCreateAPIView,
    AdminMultiplierRetrieveUpdateDestroyAPIView,
    AdminFOIRListCreateAPIView,
    AdminFOIRRetrieveUpdateDestroyAPIView,
    AdminProductListCreateAPIView, AdminProductRetrieveUpdateDestroyAPIView,
    AdminBankProductListCreateAPIView, AdminBankProductRetrieveUpdateDestroyAPIView,
    AdminCompanyListCreateAPIView, AdminCompanyRetrieveUpdateDestroyAPIView,
    AdminExperienceListCreateAPIView, AdminExperienceRetrieveUpdateDestroyAPIView,
    AdminExperienceJunctionListCreateAPIView, AdminExperienceJunctionRetrieveUpdateDestroyAPIView, 
    AdminTenureListCreateAPIView, AdminTenureRetrieveUpdateDestroyAPIView,
    AdminTenureJunctionListCreateAPIView, AdminTenureJunctionRetrieveUpdateDestroyAPIView,
    AdminCIBILScoreRequirementListCreateAPIView, AdminCIBILScoreRequirementRetrieveUpdateDestroyAPIView,
    AdminCIBILScoreRequirementJunctionListCreateAPIView, AdminCIBILScoreRequirementJunctionRetrieveUpdateDestroyAPIView,
    AdminRateOfInterestListCreateAPIView, AdminRateOfInterestRetrieveUpdateDestroyAPIView,
    AdminRateOfInterestJunctionListCreateAPIView, AdminRateOfInterestJunctionRetrieveUpdateDestroyAPIView,
    AdminAmountBasedROIListCreateAPIView, AdminAmountBasedROIRetrieveUpdateDestroyAPIView,
    AdminAmountBasedROIJunctionListCreateAPIView, AdminAmountBasedROIJunctionRetrieveUpdateDestroyAPIView,
    AdminBalanceTransferROIListCreateAPIView, AdminBalanceTransferROIRetrieveUpdateDestroyAPIView,
    AdminCompanyNameListAPIView,AdminProductListAPIView,
    AdminCreditCardListAPIView,
    AdminAllValuesListCreateAPIview,
    AdminCreditCardListCreateAPIView,
    AdminCreditCardRetrieveUpdateDestroyAPIView,
    AdminProductForCustomerListAPIView,
    ReportingManagerListAPIView,
    EmployeeListAPIView,
    EmployeeRetrieveUpdateDestroyAPIView,
    AdminCompanyJunctionListCreateAPIView,
    AdminCompanyJunctionRetrieveUpdateDestroyAPIView,
    AdminDashboardCountsAPIView,
    AdminSalaryRangeMasterListCreateAPIView,
    AdminSalaryRangeMasterRetrieveUpdateDestroyAPIView,
    AdminSalaryIncomeNormsListCreateAPIView,
    AdminSalaryIncomeNormsRetrieveUpdateDestroyAPIView,
    DistrictListAPIView,
    RoleListCreateAPIView,
    RoleRetrieveUpdateDestroyAPIView,
    ActivityLogListAPIView,
    EmailCheckAPIView,
    ProductsRelatedToRoleListAPIView,
    CibilEnquiryLogListAPIView,
    CibilWithdrawalRequestListCreateAPIView,
    CibilWithdrawalRequestUpdateAPIView,
    GetDistrictRegionByPincodeView,
    GetPincodesByDistrictListView
)

urlpatterns=[

    # Admin Financial Institution related urls
    path("dashboard-counts/", AdminDashboardCountsAPIView.as_view(), name="admin-dashboard-counts"),
    path("financial-institutions/", AdminFinancialInstitutionListCreateAPIView.as_view(), name="admin-financial-institution-list-create"),
    path("financial-institutions/<str:financial_institution_id>/", AdminFinancialInstitutionRetrieveUpdateDestroyAPIView.as_view(), name="admin-financial-institution-detail"),

    # Admin Loan Amount Range related urls
    path("loan-amount-range/", AdminLoanAmountRangeListCreateAPIView.as_view(), name="admin-loan-amount-range-list-create"),
    path("loan-amount-range/<str:loan_amount_range_id>/", AdminLoanAmountRangeRetrieveUpdateDestroyAPIView.as_view(), name="admin-loan-amount-range-detail"),

    # Admin Age Requirement related urls
    path('age-requirement/', AdminAgeRequirementListCreateAPIView.as_view(), name='age-requirement-list-create'),
    path('age-requirement/bank-product/<str:bank_product_id>/', AdminAgeRequirementListCreateAPIView.as_view(), name='age-requirement-list-create'),
    path('age-requirement/<str:age_requirement_id>/', AdminAgeRequirementRetrieveUpdateDestroyAPIView.as_view(), name='age-requirement-detail'),

    # Admin Category Master related urls
    path("categories/", AdminCategoryMasterListCreateAPIView.as_view(), name="admin-category-master-list-create"),
    path("categories/<str:category_id>/", AdminCategoryMasterRetrieveUpdateDestroyAPIView.as_view(), name="admin-category-master-detail"),

    # Admin Payout Slabs related urls
    path("payout-slabs/", AdminPayoutSlabsListCreateAPIView.as_view(), name="admin-payout-slabs-list-create"),
    path("payout-slabs/<str:slab_id>/", AdminPayoutSlabsRetrieveUpdateDestroyAPIView.as_view(), name="admin-payout-slabs-detail"),

    # Admin Bank Product Category related urls
    path("bank-product-categories/", AdminBankProductCategoryListCreateAPIView.as_view(), name="admin-bank-product-category-list-create"),
    path("bank-product-categories/bank-product/<str:bank_product_id>/", AdminBankProductCategoryListCreateAPIView.as_view(), name="admin-bank-product-category-list-create"),
    path("bank-product-categories/<str:bank_product_category_id>/", AdminBankProductCategoryRetrieveUpdateDestroyAPIView.as_view(), name="admin-bank-product-category-detail"),

    # Admin Multiplier Master Model related urls
    path("multipliers/", AdminMultiplierListCreateAPIView.as_view(), name="admin-multiplier-list-create"),
    path("multipliers/<str:multiplier_id>/", AdminMultiplierRetrieveUpdateDestroyAPIView.as_view(), name="admin-multiplier-detail"),

    # Admin FOIR Master Model related urls
    path("foirs/", AdminFOIRListCreateAPIView.as_view(), name="admin-foir-list-create"),
    path("foirs/<str:foir_id>/", AdminFOIRRetrieveUpdateDestroyAPIView.as_view(), name="admin-foir-detail"),

    # Admin Product Master Model related urls
    path("products/", AdminProductListCreateAPIView.as_view(), name="admin_product_list_create"),

    path("products-getting/", AdminProductListAPIView.as_view(), name="admin_product_list"),
    path("customer-products-getting/<str:customer_id>/", AdminProductForCustomerListAPIView.as_view(), name="admin_product_list"),
    path("products/<str:product_id>/", AdminProductRetrieveUpdateDestroyAPIView.as_view(), name="admin_product_detail_update_delete"),

    # Admin Bank Product related urls
    path('bank-products/', AdminBankProductListCreateAPIView.as_view(), name='admin-bank-product-list-create'),
    path('bank-products/products/<str:bank_id>/', AdminBankProductListCreateAPIView.as_view(), name='admin-bank-product-list-create'),
    path('bank-products/banks/<str:product_id>/', AdminBankProductListCreateAPIView.as_view(), name='admin-bank-product-list-create'),
    path('bank-products/<str:bank_product_id>/', AdminBankProductRetrieveUpdateDestroyAPIView.as_view(), name='admin-bank-product-detail'),
    

    # Admin Company Master Model related urls
    path('companies/', AdminCompanyListCreateAPIView.as_view(), name='admin-company-list-create'),
    path('companies/<str:company_id>/', AdminCompanyRetrieveUpdateDestroyAPIView.as_view(), name='admin-company-detail'),
    path('companies-master-getting/', AdminCompanyNameListAPIView.as_view(), name='admin-company-list-create'),
    

    # Admin Experience Master Model related urls
    path('experiences/', AdminExperienceListCreateAPIView.as_view(), name='admin-experience-list-create'),
    path('experiences/<str:experience_id>/', AdminExperienceRetrieveUpdateDestroyAPIView.as_view(), name='admin-experience-detail'),

    # Admin Experience Junction related urls
    path('experience-junctions/', AdminExperienceJunctionListCreateAPIView.as_view(), name='admin-experience-junction-list-create'),
    path('experience-junctions/bank-product/<str:bank_product_id>/', AdminExperienceJunctionListCreateAPIView.as_view(), name='admin-experience-junction-list-create'),
    path('experience-junctions/delete/', AdminExperienceJunctionRetrieveUpdateDestroyAPIView.as_view(), name='admin-experience-junction-detail'),
    path('experience-junctions/update/', AdminExperienceJunctionRetrieveUpdateDestroyAPIView.as_view(), name='admin-experience-junction-detail'),

    # Admin Tenure Master Model related urls
    path('tenures/', AdminTenureListCreateAPIView.as_view(), name='tenure-list-create'),
    path('tenures/<str:tenure_id>/', AdminTenureRetrieveUpdateDestroyAPIView.as_view(), name='tenure-detail'),

    # Admin Tenure Junction related urls
    path('tenure-junctions/', AdminTenureJunctionListCreateAPIView.as_view(), name='tenure-junction-list-create'),
    path('tenure-junctions/bank-product/<str:bank_product_id>/', AdminTenureJunctionListCreateAPIView.as_view(), name='tenure-junction-list-create'),
    path('tenure-junctions/delete/', AdminTenureJunctionRetrieveUpdateDestroyAPIView.as_view(), name='tenure-junction-detail'),
    path('tenure-junctions/update/', AdminTenureJunctionRetrieveUpdateDestroyAPIView.as_view(), name='tenure-junction-detail'),

    # Admin CIBIL Score Requirement Master Model related urls
    path("cibil-score-requirements/",AdminCIBILScoreRequirementListCreateAPIView.as_view(),name="admin-cibil-score-requirement-list-create"),
    path("cibil-score-requirements/<str:cibil_score_requirement_id>/",AdminCIBILScoreRequirementRetrieveUpdateDestroyAPIView.as_view(),name="admin-cibil-score-requirement-detail"),

    # Admin CIBIL Score Requirement Junction related urls
    path("cibil-score-requirement-junctions/",AdminCIBILScoreRequirementJunctionListCreateAPIView.as_view(),name="admin-cibil-score-requirement-junction-list-create"),
    path("cibil-score-requirement-junctions/bank-product/<str:bank_product_id>/",AdminCIBILScoreRequirementJunctionListCreateAPIView.as_view(),name="admin-cibil-score-requirement-junction-list-create"),
    path("cibil-score-requirement-junctions/delete/",AdminCIBILScoreRequirementJunctionRetrieveUpdateDestroyAPIView.as_view(),name="admin-cibil-score-requirement-junction-detail"),
    path("cibil-score-requirement-junctions/update/",AdminCIBILScoreRequirementJunctionRetrieveUpdateDestroyAPIView.as_view(),name="admin-cibil-score-requirement-junction-detail"),


    # Admin Rate of Interest Master Model related urls
    path("rate-of-interests/",AdminRateOfInterestListCreateAPIView.as_view(),name="admin-rate-of-interest-list-create"),
    path("rate-of-interests/<str:rate_of_interest_id>/",AdminRateOfInterestRetrieveUpdateDestroyAPIView.as_view(),name="admin-rate-of-interest-detail"),

    # Admin Rate of Interest Junction related urls
    path("rate-of-interest-junctions/",AdminRateOfInterestJunctionListCreateAPIView.as_view(),name="admin-rate-of-interest-junction-list-create"),
    path("rate-of-interest-junctions/bank-product/<str:bank_product_id>/",AdminRateOfInterestJunctionListCreateAPIView.as_view(),name="admin-rate-of-interest-junction-list-create"),
    path("rate-of-interest-junctions/delete/",AdminRateOfInterestJunctionRetrieveUpdateDestroyAPIView.as_view(),name="admin-rate-of-interest-junction-detail"),
    path("rate-of-interest-junctions/update/",AdminRateOfInterestJunctionRetrieveUpdateDestroyAPIView.as_view(),name="admin-rate-of-interest-junction-detail"),

    # Admin Amount Based ROI Master Model related urls
    path("amount-based-rois/",AdminAmountBasedROIListCreateAPIView.as_view(),name="admin-amount-based-roi-list-create"),
    path("amount-based-rois/<str:amount_based_roi_id>/",AdminAmountBasedROIRetrieveUpdateDestroyAPIView.as_view(),name="admin-amount-based-roi-detail"),

    # Admin Amount Based ROI Junction related urls
    path("amount-based-roi-junctions/",AdminAmountBasedROIJunctionListCreateAPIView.as_view(),name="admin-amount-based-roi-junction-list-create"),
    path("amount-based-roi-junctions/bank-product/<str:bank_product_id>/",AdminAmountBasedROIJunctionListCreateAPIView.as_view(),name="admin-amount-based-roi-junction-list-create"),
    path("amount-based-roi-junctions/delete/",AdminAmountBasedROIJunctionRetrieveUpdateDestroyAPIView.as_view(),name="admin-amount-based-roi-junction-detail"),
    path("amount-based-roi-junctions/update/",AdminAmountBasedROIJunctionRetrieveUpdateDestroyAPIView.as_view(),name="admin-amount-based-roi-junction-detail"),

    # Admin Salary Range Master Model related urls
    path('salary-ranges/', AdminSalaryRangeListCreateAPIView.as_view(), name='salary-range-list-create'),
    path('salary-ranges/bank-product/<str:bank_product_id>/', AdminSalaryRangeListCreateAPIView.as_view(), name='salary-range-list-create'),
    path('salary-ranges/delete/', AdminSalaryRangeRetrieveUpdateDestroyAPIView.as_view(), name='salary-range-detail'),
    path('salary-ranges/update/', AdminSalaryRangeRetrieveUpdateDestroyAPIView.as_view(), name='salary-range-detail'),

    # Admin Balance Transfer ROI Junction related urls
    path('balance-transfer-rois/', AdminBalanceTransferROIListCreateAPIView.as_view(), name='balance-transfer-roi-list-create'),
    path('balance-transfer-rois/bank-product/<str:bank_product_id>/', AdminBalanceTransferROIListCreateAPIView.as_view(), name='balance-transfer-roi-list-create'),
    path('balance-transfer-rois/delete/', AdminBalanceTransferROIRetrieveUpdateDestroyAPIView.as_view(), name='balance-transfer-roi-retrieve-update-destroy'),
    path('balance-transfer-rois/update/', AdminBalanceTransferROIRetrieveUpdateDestroyAPIView.as_view(), name='balance-transfer-roi-retrieve-update-destroy'),

    # Admin Payout Slabs Junction related urls
    path("payout-slabs-junctions/", AdminPayoutSlabsJunctionListCreateAPIView.as_view(), name="admin-payout-slabs-junction-list-create"),
    path("payout-slabs-junctions/bank-product/<str:bank_product_id>/", AdminPayoutSlabsJunctionListCreateAPIView.as_view(), name="admin-payout-slabs-junction-list-create"),
    path("payout-slabs-junctions/<str:payout_slab_id>/", AdminPayoutSlabsJunctionRetrieveUpdateDestroyAPIView.as_view(), name="admin-payout-slabs-junction-detail"),

    # Admin Multiplier Junction related urls
    path("multiplier-junctions/", AdminMultiplierJunctionListCreateAPIView.as_view(), name="admin-multiplier-junction-list-create"),
    path("multiplier-junctions/bank-product/<str:bank_product_id>/", AdminMultiplierJunctionListCreateAPIView.as_view(), name="admin-multiplier-junction-list-create"),
    path("multiplier-junctions/update/", AdminMultiplierJunctionRetrieveUpdateDestroyAPIView.as_view(), name="admin-multiplier-junction-detail"),
    path("multiplier-junctions/delete/", AdminMultiplierJunctionRetrieveUpdateDestroyAPIView.as_view(), name="admin-multiplier-junction-detail"),

    # Admin FOIR Junction related urls
    path("foir-junctions/", AdminFOIRJunctionListCreateAPIView.as_view(), name="admin-foir-junction-list-create"),
    path("foir-junctions/bank-product/<str:bank_product_id>/", AdminFOIRJunctionListCreateAPIView.as_view(), name="admin-foir-junction-list-create"),
    path("foir-junctions/update/", AdminFOIRJunctionRetrieveUpdateDestroyAPIView.as_view(), name="admin-foir-junction-detail"),
    path("foir-junctions/delete/", AdminFOIRJunctionRetrieveUpdateDestroyAPIView.as_view(), name="admin-foir-junction-detail"),

    # Admin Personal Info related urls
    path('personal-infos/', AdminPersonalInfoListCreateAPIView.as_view(), name='personal-info-list-create'),
    path('personal-infos/<str:admin_id>/', AdminPersonalInfoRetrieveUpdateDestroyAPIView.as_view(), name='personal-info-detail'),
    # path('filter-products/<str:bank_id>/', AdminBankProductListCreateView.as_view(), name='filter-products-by-bank'),
    path('credit-cards/', AdminCreditCardListCreateAPIView.as_view(), name='card-list-create'),
    path('credit-cards-list/', AdminCreditCardListAPIView.as_view(), name='card-list'),
    path('credit-cards/<str:card_id>/', AdminCreditCardRetrieveUpdateDestroyAPIView.as_view(), name='card-retrieve-update-destroy'),
    path('all-values/bank-product/<str:bank_product_id>/',AdminAllValuesListCreateAPIview.as_view(),name='loan-amount-get-by-product'),

    # Reporting manager list api for employee adding 
    path('reporting-managers-list/<str:role_id>/', ReportingManagerListAPIView.as_view(), name='reporting-managers-list'),
    
    # employees list api
    path("employees-list/", EmployeeListAPIView.as_view(), name="employee-list-api"),

    # details of an employee
    path("employee-details/<str:pk>/", EmployeeRetrieveUpdateDestroyAPIView.as_view(), name="employee-retrieve-update-destroy"),

    # company junction model urls
    path('company-junctions/', AdminCompanyJunctionListCreateAPIView.as_view(), name='admin-company-junction-list-create'),
    path('company-junctions/bank-product/<str:bank_product_id>/', AdminCompanyJunctionListCreateAPIView.as_view(), name='admin-company-junction-list-create'),
    path('company-junctions/update/<str:company_junction_id>/', AdminCompanyJunctionRetrieveUpdateDestroyAPIView.as_view(), name='admin-company-junction-detail'),
    path('company-junctions/delete/<str:company_junction_id>/', AdminCompanyJunctionRetrieveUpdateDestroyAPIView.as_view(), name='admin-company-junction-detail'),


    # salary range master model urls 
    path("salary-ranges-master-data/", AdminSalaryRangeMasterListCreateAPIView.as_view(), name="salary-range-list-create"),
    path("salary-ranges-master-data/<str:salary_range_id>/", AdminSalaryRangeMasterRetrieveUpdateDestroyAPIView.as_view(), name="salary-range-detail"),

    # salary income norms urls
    path("salary-income-norms/", AdminSalaryIncomeNormsListCreateAPIView.as_view(), name="admin-salary-income-norms-list-create"),
    path("salary-income-norms/bank-product/<str:bank_product_id>/", AdminSalaryIncomeNormsListCreateAPIView.as_view(), name="admin-salary-income-norms-list-create"),
    path("salary-income-norms/update/", AdminSalaryIncomeNormsRetrieveUpdateDestroyAPIView.as_view(), name="admin-salary-income-norms-detail"),
    path("salary-income-norms/delete/", AdminSalaryIncomeNormsRetrieveUpdateDestroyAPIView.as_view(), name="admin-salary-income-norms-detail"),

    # master data apis from common apis
    path('districts/', DistrictListAPIView.as_view(), name='districts-list-api-view'),

    path("roles/", RoleListCreateAPIView.as_view(), name="role-list-create"),
    path("roles/<str:role_id>/", RoleRetrieveUpdateDestroyAPIView.as_view(), name="role-detail"), 

    path('activity-logs/',ActivityLogListAPIView.as_view(),name='activity-logs'),

    path('check-email-exist-or-not/',EmailCheckAPIView.as_view(),name = 'email-exist-or-not'),

    path('get-products/', ProductsRelatedToRoleListAPIView.as_view(), name='get-products'),

    # cibil check enquiry logs list api
    path('cibil-enquiry-logs/', CibilEnquiryLogListAPIView.as_view(), name='cibil_enquiry_log_list'),

    # cibil enquiry withdraw url
    path('customer-cibil-enquiry-withdraw/',CibilWithdrawalRequestListCreateAPIView.as_view(),name='cibil-enquiry-withdraw-list-create'),
    path('cibil-withdrawal-requests/<str:withdrawal_request_id>/update/', CibilWithdrawalRequestUpdateAPIView.as_view(), name='cibil-withdrawal-request-update'),


    path("get-district-region/<str:pincode>/", GetDistrictRegionByPincodeView.as_view(), name="get_district_region"),
    path('get-pincodes/by-district/',GetPincodesByDistrictListView.as_view(),name='get-pincodes-by-districts')
]


