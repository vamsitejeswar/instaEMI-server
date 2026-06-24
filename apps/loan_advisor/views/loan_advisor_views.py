from django.shortcuts import render
from rest_framework.response import Response
from rest_framework import status, generics
from rest_framework.pagination import PageNumberPagination
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated,AllowAny
from apps.loan_advisor.serializers.loan_advisor_serializers import (
    GetLoanAdvisorPersonalInfoSerializer,
    
    
)
from apps.loan_advisor.services.loan_advisor_services import (
    LoanAdvisorPersonalInfoService,
    LoanAdvisorDashboardCountService,
    LoanAdvisorCustomerApplicationswithoutcustomeridService,
)
from rest_framework.parsers import MultiPartParser, FormParser,JSONParser
# from apps.authentication.views.authentication_views import CustomJWTAuthentication
import inspect
import logging
logger=logging.getLogger('loan_advisor')

# Custom Pagination Class
class CustomPagination(PageNumberPagination):
    page_size = 10  # Default items per page
    page_size_query_param = 'limit'  # Query param for custom page size
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response({
            "status": "success",
            "data": data,
            "count": self.page.paginator.count,
            "total_pages": self.page.paginator.num_pages,
            "current_page": self.page.number,
            "limit": self.get_page_size(self.request)
        })
    
# Create your views here.
class LoanAdvisorPersonalInfoListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetLoanAdvisorPersonalInfoSerializer

    def get(self, request, *args, **kwargs):
        try:
            result = LoanAdvisorPersonalInfoService.get_all_personal_infos()
            if result["status"] == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response(result)
        except Exception as e:
            return Response({"status": "error", "message": f"List error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request, *args, **kwargs):
        try:
            result = LoanAdvisorPersonalInfoService.create_personal_info(request.data)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"status": "error", "message": f"Create error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class LoanAdvisorPersonalInfoRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetLoanAdvisorPersonalInfoSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        loan_advisor_id = self.kwargs.get("loan_advisor_id")
        try:
            obj = LoanAdvisorPersonalInfoService.get_personal_info(loan_advisor_id)
            if obj["status"] == "error":
                raise ValueError(obj["message"])
            return obj
        except Exception as e:
            return None

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance:
            return Response({"status": "error", "message": "Object not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        loan_advisor_id = self.kwargs.get("loan_advisor_id")
        if not request.data and not request.FILES:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            result = LoanAdvisorPersonalInfoService.update_personal_info(loan_advisor_id, request.data, request.FILES)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            return Response(result)
        except Exception as e:
            return Response({"status": "error", "message": f"Update error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        loan_advisor_id = self.kwargs.get("loan_advisor_id")
        try:
            result = LoanAdvisorPersonalInfoService.delete_personal_info(loan_advisor_id)
            if result.get("status") == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response({"status": "success", "message": "Deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            return Response({"status": "error", "message": f"Delete error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class LoanAdvisorDashboardCountView(generics.ListAPIView):
    # authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        print("\n" + "="*80)
        print("DEBUG: WHERE IS request.user COMING FROM?")
        print(f"  request.user: {request.user}")
        print(f"  request.user.is_authenticated: {request.user.is_authenticated}")
        print(f"  request.auth: {request.auth}")  # JWT token object
        print(f"  request.successful_authenticator: {request.successful_authenticator}")
        print(f"  Session data: {dict(request.session)}")
        print(f"  Session key: {request.session.session_key}")
        print(f"  Session _auth_user_id: {request.session.get('_auth_user_id')}")
        print(f"  Session _auth_user_backend: {request.session.get('_auth_user_backend')}")
        print("="*80 + "\n")
        loan_advisor_id = self.kwargs.get("loan_advisor_id")
        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")

        try:
            result = LoanAdvisorDashboardCountService.get_dashboard_counts(
                loan_advisor_id=loan_advisor_id,
                start_date=start_date,
                end_date=end_date
            )
            return Response({"status": "success", "data": result["data"]}, status=200)
        except ValueError as ve:
            return Response({"status": "error", "message": str(ve)}, status=400)
        except Exception as e:
            return Response(
                {"status": "error", "message": f"Unexpected error: {str(e)}"},
                status=500
            )



