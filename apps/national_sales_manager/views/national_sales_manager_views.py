from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
import logging
import inspect
# from apps.admins.views.admin_views import CustomPagination
from apps.national_sales_manager.services.national_sales_manager_services import SalesManagerPersonalInfoService,SalesManagerDashboardCountService,NationalSalesManagerReportingEmployeesService
from apps.national_sales_manager.serializers.national_sales_manager_serializer import GetSalesManagerPersonalInfoSerializer
from apps.customer.serializers.customer_serializer import CustomerAppliedBanksSerializer
logger= logging.getLogger(__name__)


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
class SalesManagerPersonalInfoRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetSalesManagerPersonalInfoSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        sales_manager_id = self.kwargs.get("sales_manager_id")
        try:
            obj = SalesManagerPersonalInfoService.get_personal_info(sales_manager_id)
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
        sales_manager_id = self.kwargs.get("sales_manager_id")
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            result = SalesManagerPersonalInfoService.update_personal_info(
                sales_manager_id, 
                request.data, 
                request.FILES
            )
            return Response(result)
        except Exception as e:
            logger.error(f"Error in update: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response(
                {"status": "error", "message": f"Update error: {str(e)}"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def destroy(self, request, *args, **kwargs):
        sales_manager_id = self.kwargs.get("sales_manager_id")
        try:
            result = SalesManagerPersonalInfoService.delete_personal_info(sales_manager_id)
            if result.get("status") == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response(
                {"status": "success", "message": "Deleted successfully."}, 
                status=status.HTTP_204_NO_CONTENT
            )
        except Exception as e:
            logger.error(f"Error in delete: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response(
                {"status": "error", "message": f"Delete error: {str(e)}"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            

        
        


class SalesManagerDashboardCountView(generics.ListCreateAPIView):
    def get(self, request):
        # Extract date parameters from query
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        sales_manager_id = request.query_params.get('sales_manager_id')
        product_id = request.query_params.get('product_id')
        print(product_id, "in sales manager dashboard view")
    
        
        result = SalesManagerDashboardCountService.get_application_status_counts(start_date, end_date,sales_manager_id=sales_manager_id)
        
        if result['status'] == 'success':
            return Response({
                'status': 'success',
                'data': result['data']
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'status': 'error',
                'message': result['message']
            }, status=status.HTTP_400_BAD_REQUEST if 'date' in result['message'].lower() else status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class NationalManagerEmployeesAPIView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def get_queryset(self):
        national_manager_id = self.kwargs['national_manager_id']
        all_data = NationalSalesManagerReportingEmployeesService.get_all_reporting_employees(national_manager_id)
        return all_data

    def list(self, request, *args, **kwargs):
        """
        Paginate the nested structure
        """
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(page)
        return Response(queryset, status=status.HTTP_200_OK)