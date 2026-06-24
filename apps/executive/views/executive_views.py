from rest_framework import generics
from rest_framework.permissions import IsAuthenticated,AllowAny
from apps.executive.serializers.executive_serializers import (
    GetExecutivePersonalInfoSerializer,ExecutiveEnteriesSerializer
)
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from apps.executive.services.executive_services import ExecutivePersonalInfoService,ExecutiveEnteriesService
from apps.executive.models.executive_models import ExecutivePersonalInfo
import logging,inspect
logger = logging.getLogger(__name__)
from rest_framework import status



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
class ExecutivePersonalInfoListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetExecutivePersonalInfoSerializer
    pagination_class = CustomPagination

    def get(self, request, *args, **kwargs):
        try:
            result = ExecutivePersonalInfoService.get_all_personal_infos()
            print(result, "in view")
            if result["status"] == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            logger.info("Info message: Retrieved executive personal infos successfully.")
            # Apply pagination
            queryset = ExecutivePersonalInfo.objects.all()
            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = self.get_serializer(page, many=True)
                return self.get_paginated_response(serializer.data)
            return Response(result)
        except Exception as e:
            logger.error(f"Error in {request.method} {request.path} List error: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return Response({"status": "error", "message": f"List error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request, *args, **kwargs):
        try:
            result = ExecutivePersonalInfoService.create_personal_info(request.data)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            logger.info("Info message: Created executive personal info successfully.")
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error in {request.method} {request.path} Create error: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return Response({"status": "error", "message": f"Create error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ExecutivePersonalInfoRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetExecutivePersonalInfoSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        executive_id = self.kwargs.get("executive_id")
        try:
            obj = ExecutivePersonalInfoService.get_personal_info(executive_id)
            if obj["status"] == "error":
                raise ValueError(obj["message"])
            return ExecutivePersonalInfo.objects.get(executive_id=executive_id)
        except Exception as e:
            logger.error(f"Error in get_object: {str(e)} at line {inspect.currentframe().f_lineno}")
            return None

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance:
            return Response({"status": "error", "message": "Executive personal info not found."}, status=status.HTTP_404_NOT_FOUND)
        result = ExecutivePersonalInfoService.get_personal_info(self.kwargs.get("executive_id"))
        return Response(result)

    def update(self, request, *args, **kwargs):
        executive_id = self.kwargs.get("executive_id")
        if not request.data and not request.FILES:
            return Response(
                {"status": "error", "message": "Request body or files are empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        print(request.FILES, 'requested files in executive profile update view')
        try:
            result = ExecutivePersonalInfoService.update_personal_info(executive_id, request.data, request.FILES)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            return Response(result)
        except Exception as e:
            logger.error(f"Error in update: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response({"status": "error", "message": f"Update error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        executive_id = self.kwargs.get("executive_id")
        try:
            result = ExecutivePersonalInfoService.delete_personal_info(executive_id)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response({"status": "success", "message": "Deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            logger.error(f"Error in delete: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response({"status": "error", "message": f"Delete error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class ExecutiveEnteriesListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ExecutiveEnteriesSerializer
    pagination_class = CustomPagination
    search_fields = ['first_name', 'last_name', 'email', 'mobile_number', 'role']
    ordering_fields = ['first_name', 'last_name', 'created_at', 'updated_at']
    parser_classes = [MultiPartParser, FormParser]  # 👈 handles file + form data

    def get_permissions(self):
        if self.request.method == 'GET':
            return [IsAuthenticated()]
        elif self.request.method == 'POST':
            return [AllowAny()]
        return super().get_permissions()

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        from_date = self.request.query_params.get('from_date')
        end_date = self.request.query_params.get('end_date')
        days = self.request.query_params.get('days')

        return ExecutiveEnteriesService.get_all_entries(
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
        print('📩 Received POST request...')
        result = ExecutiveEnteriesService.create_entry(request.data)

        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)



class ExecutiveEnteriesRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [AllowAny]
    serializer_class = ExecutiveEnteriesSerializer
    lookup_url_kwarg = "executive_application_id"

    def get_object(self):
        executive_application_id = self.kwargs.get(self.lookup_url_kwarg)
        return ExecutiveEnteriesService.get_entry_by_id(executive_application_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        executive_application_id = self.kwargs.get(self.lookup_url_kwarg)
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = ExecutiveEnteriesService.update_entry(executive_application_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        executive_application_id = self.kwargs.get(self.lookup_url_kwarg)
        result = ExecutiveEnteriesService.delete_entry(executive_application_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)







