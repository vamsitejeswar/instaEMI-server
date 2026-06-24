from multiprocessing.spawn import import_main_path
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response
import logging

from apps.cibil_integration.serializers.cibil_integration_serializers import (
    CustomerCibilAssetsSerializer,
    
    GetCustomerCibilCheckHistorySerializer,
    GetCustomerCibilCheckHistoryWithAssetsSerializer
)
from apps.cibil_integration.services.cibil_integration_services import (
    CustomerCibilAssetsByMobileService,
    
    CibilIntegrationService,
    CustomerCibilAssetsService,
    CustomerCibilCheckHistoryService,
)
from apps.authentication.services.authentication_service import (
    OTPService
)
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, AllowAny
from apps.cibil_integration.utils import GetIpAddressesUtility

logger = logging.getLogger(__name__)


class CustomPagination(PageNumberPagination):
    page_size = 6  # default page size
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
    


class CustomerCibilAssetsByMobileAPIView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = CustomerCibilAssetsSerializer

    def post(self, request, *args, **kwargs):
        mobile_number = request.data.get("phone_number")
        pan = request.data.get("pan")
        email = request.data.get("email")

        print(f"DEBUG: Received request with phone_number: {mobile_number}, pan: {pan}, email: {email}")

        if not (mobile_number or pan or email):
            print(f"DEBUG: At least one of phone number, PAN, or email is required in request")
            return Response(
                {"status": "error", "message": "At least one of phone number, PAN, or email is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Delegate business logic to service
        result = CustomerCibilAssetsByMobileService.fetch_customer_assets(
            mobile_number=mobile_number, pan=pan, email=email
        )

        # Handle service response
        if result["status"] == "success":
            response_data = {
                "status": "success",
                "message": result.get("message"),
                "client_key": result.get("client_key"),
                "score": result.get("score"),
                "next_token_level": result.get("next_token_level"),
                "submitted_fields": result.get("submitted_fields"),
                "remaining_fields": result.get("remaining_fields"),
            }
            print(f"DEBUG: Success response: {response_data}")
            if "report_url" in result:
                response_data["report_url"] = result.get("report_url")
            if "cibil_report_data" in result:
                response_data['cibil_report_data'] = result.get('cibil_report_data')
            print(f"DEBUG: Final success response: {response_data}")
            return Response(response_data, status=result["code"])
            
        else:
            response_data = {
                "status": result.get("status", "error"),
                "message": result.get("message"),
                "next_token_level": result.get("next_token_level"),
                "submitted_fields": result.get("submitted_fields"),
                "remaining_fields": result.get("remaining_fields"),
            }
            print(f"DEBUG: Error response: {response_data}")
            return Response(response_data, status=result["code"])
        


        

class CibilCheckAPIView(generics.GenericAPIView):
    permission_classes = [AllowAny]

    # def post(self, request, *args, **kwargs):
    #     try:
    #         data = request.data.copy()
    #         logger.debug(f"Received data in CibilCheckAPIView: {data}")
    #         purpose = data.get('purpose', 'credit_score')
    #         process_without_token = data.get('process_with_out_token_level')

    #         # Call appropriate CIBIL service based on purpose
    #         if purpose == 'credit_score':
    #             process_without_token = data.get('process_with_out_token_level')
    #             result = CibilIntegrationService.process_credit_score_fulfill_offer(data,process_without_token)
    #         else:
    #             result = CibilIntegrationService.process_fulfill_offer(data)

    #         logger.debug(f"CIBIL service response: {result}")
    #         return Response(result)

    #     except Exception as e:
    #         logger.error(f"Unhandled exception in CibilCheckAPIView: {str(e)}", exc_info=True)
    #         response_data = {
    #             "status": "error",
    #             "message": f"Internal server error: {str(e)}"
    #         }
    #         return Response(response_data)

    def post(self, request, *args, **kwargs):
        try:
            data = request.data.copy()
            logger.debug(f"Received data in CibilCheckAPIView: {data}")

            # ✅ Extract client IPs here
            client_public_ip, proxy_ips = GetIpAddressesUtility.get_client_ips(request)

            # Attach IPs to data and pass to service
            data['client_public_ip'] = client_public_ip
            data['proxy_ips'] = proxy_ips

            purpose = data.get('purpose', 'credit_score')
            process_without_token = data.get('process_with_out_token_level')

            # Call appropriate CIBIL service
            if purpose == 'credit_score':
                result = CibilIntegrationService.process_credit_score_fulfill_offer(data, process_without_token)
            else:
                result = CibilIntegrationService.process_fulfill_offer(data)

            logger.debug(f"CIBIL service response: {result}")
            return Response(result)

        except Exception as e:
            logger.error(f"Unhandled exception in CibilCheckAPIView: {str(e)}", exc_info=True)
            response_data = {
                "status": "error",
                "message": f"Internal server error: {str(e)}"
            }
            return Response(response_data)



class CustomerCibilAssetsListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = CustomerCibilAssetsSerializer
    pagination_class = CustomPagination
    search_fields = [
        'mobile_number',
        'customer_cibil_check_history__first_name',
        'customer_cibil_check_history__last_name',
        'customer_cibil_check_history__email',
        'customer_cibil_check_history__pan'
    ]
    ordering_fields = ['created_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')
        return CustomerCibilAssetsService.get_all_cibil_assets(
            search=search, ordering=ordering,
            from_date=from_date, end_date=end_date, days=days
        )

    def list(self, request, *args, **kwargs):
        try:
            queryset = self.get_queryset()
            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = self.get_serializer(page, many=True)
                return self.get_paginated_response(serializer.data)
            serializer = self.get_serializer(queryset, many=True)
            return Response({"status": "success", "data": serializer.data})
        except Exception as e:
            print(f"❌ Error listing CIBIL assets: {e}")
            return Response({"status": "error", "message": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def create(self, request, *args, **kwargs):
        try:
            result = CustomerCibilAssetsService.create_cibil_assets(request.data)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            print(f"❌ Error creating CIBIL assets: {e}")
            return Response({"status": "error", "message": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CustomerCibilAssetsRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [AllowAny]
    serializer_class = CustomerCibilAssetsSerializer
    lookup_url_kwarg = "customer_cibil_assets_id"

    def get_object(self):
        cibil_assets_id = self.kwargs.get(self.lookup_url_kwarg)
        return CustomerCibilAssetsService.get_cibil_assets_by_id(cibil_assets_id)
    
    def retrieve(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            if instance["status"] == "error":
                return Response(instance, status=status.HTTP_404_NOT_FOUND)
            return Response(instance)
        except Exception as e:
            print(f"❌ Error retrieving CIBIL assets: {e}")
            return Response({"status": "error", "message": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def update(self, request, *args, **kwargs):
        try:
            cibil_assets_id = self.kwargs.get(self.lookup_url_kwarg)
            print(request, 'request object in view ')
            print(request.data, 'data in view ')
            if not request.data:
                return Response(
                    {"status": "error", "message": "Request body is empty or invalid."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            result = CustomerCibilAssetsService.update_cibil_assets(cibil_assets_id, request.data)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            return Response(result)
        except Exception as e:
            print(f"❌ Error updating CIBIL assets: {e}")
            return Response({"status": "error", "message": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        try:
            cibil_assets_id = self.kwargs.get(self.lookup_url_kwarg)
            result = CustomerCibilAssetsService.delete_cibil_assets(cibil_assets_id)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response(result, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            print(f"❌ Error deleting CIBIL assets: {e}")
            return Response({"status": "error", "message": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)




class ResendOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        """
        Handle CIBIL OTP resend requests by delegating to ResendOTPService.
        """
        logger.debug(f"Received resend OTP request data: {dict(request.data)}")
        result = CibilIntegrationService.resend_otp(request.data)
        status_code = status.HTTP_200_OK if result.get("status") == "success" else status.HTTP_400_BAD_REQUEST
        if result.get("status") == "error" and "Internal server error" in result.get("message", ""):
            status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return Response({k: v for k, v in result.items() if k != "status"}, status=status_code)


class CustomerCibilCheckHistoryListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetCustomerCibilCheckHistorySerializer
    pagination_class = CustomPagination
    search_fields = ['first_name', 'last_name', 'mobile_number', 'email', 'pan']
    ordering_fields = ['created_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        customers_with_out_application = self.request.query_params.get('customers_with_out_application')
        customer_is_null = self.request.query_params.get('customer_is_null')
        print(customers_with_out_application,'customer with out appplication flag')
        days = self.request.query_params.get('days')

        return CustomerCibilCheckHistoryService.get_all_histories(
            search=search,
            ordering=ordering,
            from_date=from_date,
            end_date=end_date,
            days=days,
            customers_with_out_application=customers_with_out_application,
            customer_is_null = customer_is_null
        )

    def list(self, request, *args, **kwargs):
        try:
            queryset = self.get_queryset()
            if not queryset.exists():
                logger.info("No CustomerCibilCheckHistory records found")
                response_data = {
                    "status": "success",
                    "message": "No records found",
                    "data": []
                }
                print(f"Sending response to frontend (no records): {response_data}")
                return Response(response_data, status=status.HTTP_200_OK)

            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = self.get_serializer(page, many=True)
                # 🔹 FIX: Remove the nested data key here
                paginated_response = self.get_paginated_response(serializer.data)
                paginated_data = paginated_response.data

                # Rebuild response with data flattened
                response_data = {
                    "total": paginated_data.get("total"),
                    "page": paginated_data.get("page"),
                    "limit": paginated_data.get("limit"),
                    "totalPages": paginated_data.get("totalPages"),
                    "data": serializer.data
                }
                print(f"Sending paginated response to frontend: {response_data}")
                return Response(response_data, status=status.HTTP_200_OK)

            else:
                serializer = self.get_serializer(queryset, many=True)
                response_data = {
                    "status": "success",
                    "message": "Records retrieved successfully",
                    "data": serializer.data
                }
                print(f"Sending non-paginated response to frontend: {response_data}")
                return Response(response_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error in CustomerCibilCheckHistoryListAPIView.list: {str(e)}", exc_info=True)
            response_data = {
                "status": "error",
                "message": f"Failed to retrieve records: {str(e)}",
                "data": []
            }
            print(f"Sending response to frontend (list error): {response_data}")
            return Response(response_data, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def create(self, request, *args, **kwargs):
        try:
            result = CustomerCibilCheckHistoryService.create_history(request.data)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error in CustomerCibilCheckHistoryListAPIView.create: {str(e)}", exc_info=True)
            response_data = {
                "status": "error",
                "message": f"Failed to create record: {str(e)}"
            }
            return Response(response_data, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CustomerCibilCheckHistoryRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]  
    serializer_class = GetCustomerCibilCheckHistoryWithAssetsSerializer
    lookup_url_kwarg = "history_id"

    def get_object(self):
        history_id = self.kwargs.get(self.lookup_url_kwarg)
        return CustomerCibilCheckHistoryService.get_history_by_id(history_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        history_id = self.kwargs.get(self.lookup_url_kwarg)
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = CustomerCibilCheckHistoryService.update_history(history_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        history_id = self.kwargs.get(self.lookup_url_kwarg)
        result = CustomerCibilCheckHistoryService.delete_history(history_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)





class CibilOTPVerifyView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            logger.debug(
                "CIBIL OTP request: %s",
                dict(request.data, otp='[REDACTED]')
            )
            data = request.data.copy()
            result = CibilIntegrationService.verify_otp(data)

            logger.debug("CIBIL OTP verification response: %s", result)
            return Response(result)

        except Exception as e:
            logger.error(
                "Error in CibilVerifyOTPView: %s", str(e), exc_info=True
            )
            return Response(
                {"status": "error", "message": f"Internal server error: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )









    