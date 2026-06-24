from django.urls import path
from apps.customer.views.customer_views import(



    ApplicationStatusHistoryListView,
    CustomerApplicationsRetrieveUpdateDestroyAPIView,
    CustomerDocumentListCreateAPIView,
    CustomerDocumentRetrieveUpdateDestroyAPIView,

    CustomerApplicationListAPIView,

    CustomerAppliedBanksListCreateAPIView,


    # CustomerApplicationsListAPIView,
    CustomerProfileRetrieveUpdateDestroyAPIView,
    CustomerDetailsListCreateAPIView,
    CustomerProfileListCreateAPIView,
    CustomerAppliedBanksRetrieveUpdateDestroyAPIView,
    CompareLoanListView,
    ApplicationDocumentStatusUpdateAPIView,
    GetCibilAssetByCustomerIdView,
    CustomerApplicationsListCreateAPIView,
    CustomerApplicationsRetrieveUpdateDestroyAPIView,
    ApplicationStatusHistoryListView,
    CustomerProfileMatchingOffersView,
    UserDetailsByPhoneRetrieveAPIView,
    ContactUsListCreateAPIView,
    ContactUsRetrieveUpdateDestroyAPIView,

    CustomerDashboardCountView,
    ApplicationAndExtractionDataComparisonView,
    
    DocumentProcessingCallbackAPIView,
    CustomerDocumentThroughLoanAdvisorListCreateAPIView,
    # CustomerDocumentBankStatementProcessingCallbackAPIView,
    SalariedBankStatementAnalysisAPIView,
    DocumentProcessingTrackingStatusRetrieveAPIView,
    CibilAnalysisAPIView,
    GuestMatchingOffersListApiView
)


urlpatterns = [

    # customer application and cibile related urls 


    # customer document related urls
    path("customer-documents/",CustomerDocumentListCreateAPIView.as_view(),name="customer-document-list-create"),
    path("customer-documents/<str:application_id>/",CustomerDocumentListCreateAPIView.as_view(),name="customer-document-list-create"),
    path("customer-documents/<str:customer_document_id>/update/",CustomerDocumentRetrieveUpdateDestroyAPIView.as_view(),name="customer-document-detail"),
    
    
    # application document status update api
    path("application-documents/<str:customer_document_id>/status/", ApplicationDocumentStatusUpdateAPIView.as_view(), name="application-document-status-update"),

    
    
    # compare loans filtering api
    path("landing-page-matching-offers/<str:customer_id>/", CompareLoanListView.as_view(), name="compared-loans"),
   
   # matching offers with out application and customer
    path('guest-matching-offers/', GuestMatchingOffersListApiView.as_view(), name='guest-matching-offers'),



    path('customer-applied-banks/<str:customer_id>/', CustomerAppliedBanksListCreateAPIView.as_view(), name='customer-applied-banks-list-create'),
    # path('customer-applied-banks/', CustomerAppliedBanksListCreateAPIView.as_view(), name='customer-applied-banks-list-create'),
    path("applied-banks/<str:applied_loan_id>/", CustomerAppliedBanksRetrieveUpdateDestroyAPIView.as_view(), name="applied-banks-rud"),
    
    # path("applications/<str:customer_id>/",CustomerApplicationsListAPIView.as_view(),name="customer-applications-list"),
    path('customer-profile/', CustomerProfileListCreateAPIView.as_view(), name='customer-list-create'),
    path('customer-profile/<str:customer_id>/', CustomerProfileRetrieveUpdateDestroyAPIView.as_view(), name='customer-retrieve-update-destroy'),


    path('all-details-of-customer/<str:application_id>/',CustomerDetailsListCreateAPIView.as_view(),name='customer-details'),

    # customer cibil assets related urls
    path('assets-data/<str:customer_id>/', GetCibilAssetByCustomerIdView.as_view(), name='get-cibil-asset-by-customer-id'),

    # customer applications from common_apis
    path("customer-applications/", CustomerApplicationsListCreateAPIView.as_view(), name="customer-applications-list-create"),
    path("customer-applications/<uuid:application_id>/", CustomerApplicationsRetrieveUpdateDestroyAPIView.as_view(), name="customer-applications-detail"),

    path('applications-list/',CustomerApplicationListAPIView.as_view(),name = 'applications-list'),

    path('application-status-history/<str:application_id>/',ApplicationStatusHistoryListView.as_view(),name = 'application-status-history'),

    path('user-details-by-phone/', UserDetailsByPhoneRetrieveAPIView.as_view(), name='user-by-phone'),

    path('contact-us/',ContactUsListCreateAPIView.as_view(),name='contact-us-list-create'),
    path('update-contact-us/<str:contact_id>/',ContactUsRetrieveUpdateDestroyAPIView.as_view(),name='contact-us-detail'),

    # customer profile matching offers url
    path('profile-matching-offers/<str:customer_id>/',CustomerProfileMatchingOffersView.as_view(),name='customer-profile-matching-offers'),

    path('dashboard/<str:customer_id>/', CustomerDashboardCountView.as_view(), name='customer-dashboard'),

    # application data and extraction data comparision url
    path('application/document-extracted-data/comparision/<str:application_id>/',ApplicationAndExtractionDataComparisonView.as_view(),name='application-extraction-data-comparison'),


    

    # call back url for document processing status update
    path('document-processing-callback/', DocumentProcessingCallbackAPIView.as_view(), name='document-processing-callback'),

    # new 
    path('customer-documents-through-loan-advisor/', CustomerDocumentThroughLoanAdvisorListCreateAPIView.as_view(), name='upload_documents_to_process'),

    path("document-processing-status/<str:document_id>/",DocumentProcessingTrackingStatusRetrieveAPIView.as_view(),name="tracking_status"),

    # path('bankstatement-processing-callback/', CustomerDocumentBankStatementProcessingCallbackAPIView.as_view(), name='bankstatement_processing_callback'),

    path('analyze-bank-statment-transactions/<str:document_id>/', SalariedBankStatementAnalysisAPIView.as_view(), name='analyze_bank_statement_transactions'),

    path('analyze-cibil-report/<str:document_id>/',CibilAnalysisAPIView.as_view(),name='analyze_cibil_report')
]


    