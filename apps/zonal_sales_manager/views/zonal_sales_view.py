
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
import logging
import inspect
from apps.zonal_sales_manager.services.zonal_sales_manager_services import ZonalSalesManagerPersonalInfoService,ZonalSalesManagerReportingEmployeesService
from rest_framework.pagination import PageNumberPagination
from apps.zonal_sales_manager.serializers.zonal_sales_serializer import (
    GetZonalSalesManagerPersonalInfoSerializer,

)
logger = logging.getLogger(__name__)




class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "limit"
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

class ZonalSalesManagerPersonalInfoRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetZonalSalesManagerPersonalInfoSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        zonal_sales_manager_id = self.kwargs.get("zonal_sales_manager_id")
        try:
            obj = ZonalSalesManagerPersonalInfoService.get_personal_info(
                zonal_sales_manager_id
            )
            if not obj:
                raise ValueError("Object not found")
            return obj
        except Exception as e:
            logger.error(f"Error in get_object: {str(e)} at line {inspect.currentframe().f_lineno}")
            return None

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance:
            return Response(
                {"status": "error", "message": "Object not found."}, 
                status=status.HTTP_404_NOT_FOUND
            )
        return Response(instance)

    def update(self, request, *args, **kwargs):
        zonal_sales_manager_id = self.kwargs.get("zonal_sales_manager_id")
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            result = ZonalSalesManagerPersonalInfoService.update_personal_info(
                zonal_sales_manager_id, 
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
        zonal_sales_manager_id = self.kwargs.get("zonal_sales_manager_id")
        try:
            result = ZonalSalesManagerPersonalInfoService.delete_personal_info(
                zonal_sales_manager_id
            )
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
        


class ZonalManagerEmployeesAPIView(generics.ListAPIView):
    """
    Lists all regional managers under a zonal sales manager,
    along with their teams grouped by roles — with pagination.
    """
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def get_queryset(self):
        zonal_manager_id = self.kwargs['zonal_manager_id']
        # Call the static service method
        data = ZonalSalesManagerReportingEmployeesService.get_all_reporting_employees(zonal_manager_id)
        return data

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        # Apply pagination
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(page)

        return Response(queryset, status=status.HTTP_200_OK)