from django.urls import path,include
from apps.authentication.views.authentication_views import (
    AuthViewSet,LogoutAPIView,SendLoginOTPView,ResendCustomOTPView,CustomOTPVerifyView,
    ForgotPasswordRequestListCreateAPIView,ForgetTokenVerificationAPIView,UpdateForgetPasswordAPIView

)
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register(r"", AuthViewSet, basename="auth")
urlpatterns=[
    path("", include(router.urls)),
    path('resend-custom-otp/', ResendCustomOTPView.as_view(), name='resend_custom_otp'),
    path("logout/", LogoutAPIView.as_view(), name="logout"),
    path('send-login-otp/', SendLoginOTPView.as_view(), name='send-login-otp'),
    path("verify-custom-otp/",CustomOTPVerifyView.as_view(),name="custom-verify-otp"),

    # forget password related apis
    path('forget-password/email-send/',ForgotPasswordRequestListCreateAPIView.as_view(),name='send-email-forget-password'),
    path('forget-password/token/verification/', ForgetTokenVerificationAPIView.as_view(), name='forget-token-verification'),
    path('update-forget-password/<str:request_id>/',UpdateForgetPasswordAPIView.as_view(),name='update-user-password')
]