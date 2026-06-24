import inspect
import logging
from rest_framework import generics, status,filters
from rest_framework.response import Response
from rest_framework import status, generics
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from apps.admins import serializers
from apps.admins.views.admin_views import CustomPagination,LargeResultSetPagination
from apps.process_associate.serializers.process_associate_serializers import GetProcessAssociatePersonalInfoSerializer
from apps.process_associate.services.process_associate_services import ProcessAssociatePersonalInfoService,ProcessAssociateDashboardCountService
from django.forms.models import model_to_dict
from apps.customer.serializers.customer_serializer import (
    GetCustomerApplicationDetailsSerializer,
    
)

from rest_framework.parsers import MultiPartParser, FormParser,JSONParser
from rest_framework.pagination import PageNumberPagination


# Configure logger for this module
logger = logging.getLogger('process_associate')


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



class ProcessAssociatePersonalInfoListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetProcessAssociatePersonalInfoSerializer

    def get(self, request, *args, **kwargs):
        try:
            result = ProcessAssociatePersonalInfoService.get_all_personal_infos()
            if result["status"] == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response(result)
        except Exception as e:
            return Response({"status": "error", "message": f"List error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request, *args, **kwargs):
        try:
            result = ProcessAssociatePersonalInfoService.create_personal_info(request.data)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"status": "error", "message": f"Create error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ProcessAssociatePersonalInfoRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetProcessAssociatePersonalInfoSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        associate_id = self.kwargs.get("associate_id")
        try:
            obj = ProcessAssociatePersonalInfoService.get_personal_info(associate_id)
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
        associate_id = self.kwargs.get("associate_id")
        if not request.data and not request.FILES:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        print(request.FILES,'requested files in associate view ')
        try:
            result = ProcessAssociatePersonalInfoService.update_personal_info(associate_id, request.data, request.FILES)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            return Response(result)
        except Exception as e:
            return Response({"status": "error", "message": f"Update error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        associate_id = self.kwargs.get("associate_id")
        try:
            result = ProcessAssociatePersonalInfoService.delete_personal_info(associate_id)
            if result.get("status") == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response({"status": "success", "message": "Deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            return Response({"status": "error", "message": f"Delete error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        


class ProcessAssociateDashboardCountView(generics.ListCreateAPIView):
    def get(self, request, *args, **kwargs):
        # Extract date parameters from query
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        associate_id = request.query_params.get('process_associate_id')
        financial_institution_id = request.query_params.get('bank')
        location_name= request.query_params.get('location')
        
        if not associate_id:
            return Response({
                'status': 'error',
                'message': 'process_associate_id is required in URL'
            }, status=status.HTTP_400_BAD_REQUEST)

        result = ProcessAssociateDashboardCountService.get_application_status_counts(associate_id, start_date, end_date, financial_institution_id,location_name)
        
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
        