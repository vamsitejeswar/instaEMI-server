from django.urls import path
from apps.cibil_integration.views.cibil_integration_views import (
    CustomerCibilAssetsByMobileAPIView,
    CibilCheckAPIView,
    ResendOTPView,  
    CustomerCibilCheckHistoryListCreateAPIView,
    CustomerCibilCheckHistoryRetrieveUpdateDestroyAPIView,
    CustomerCibilAssetsListCreateAPIView,
    CustomerCibilAssetsRetrieveUpdateDestroyAPIView,
    # GetCibilAssetByClientKeyView,
    CibilOTPVerifyView,
    # VerifyCibilScoreOTPView, 
)
urlpatterns = [
    path('cibil-assets-mobile/', CustomerCibilAssetsByMobileAPIView.as_view(), name='cibil-assets-by-mobile'),
    path('cibil-check/', CibilCheckAPIView.as_view(), name='cibil-check'),
    path('resend-otp/', ResendOTPView.as_view(), name='resend-otp'),
    path('cibil-check-histories/', CustomerCibilCheckHistoryListCreateAPIView.as_view(), name='complete-cibil-check'),
    path('cibil-check-histories/<str:history_id>/', CustomerCibilCheckHistoryRetrieveUpdateDestroyAPIView.as_view(), name='cibil-check-retrieve-update-destroy'),
    path('cibil-assets/',CustomerCibilAssetsListCreateAPIView.as_view(),name='cibil-assets-list-create' ),
    path('cibil-assets/<str:customer_cibil_assets_id>/',CustomerCibilAssetsRetrieveUpdateDestroyAPIView.as_view(), name='cibil-assets-retrieve-update-destroy' ),
    # path('assets/<str:client_key>/', GetCibilAssetByClientKeyView.as_view(), name='get-cibil-asset-by-client-key'),
    
    path('verify-otp/', CibilOTPVerifyView.as_view(), name='verify_otp'),
    # path('verify-cibil-score-otp/', VerifyCibilScoreOTPView.as_view(), name='verify_cibil_score_otp'),


    
]
