from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework import generics
from rest_framework.parsers import (MultiPartParser,JSONParser,FormParser)
from rest_framework import status
from rest_framework.response import Response
from apps.credit_manager.models.credit_manager_models import (
    CreditManagerPersonalInfo
)
from apps.credit_manager.serializers.credit_manager_serializers import (
    GetCreditManagerPersonalInfoSerializer,CreditManagerPersonalInfoSerializer
)
from apps.credit_manager.services.credit_manager_services import (
    CreditManagerPersonalInfoService
)
import logging,inspect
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

class CreditManagerPersonalInfoListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetCreditManagerPersonalInfoSerializer
    pagination_class = CustomPagination

    def get(self, request, *args, **kwargs):
        try:
            result = CreditManagerPersonalInfoService.get_all_personal_infos()
            print(result, "in view")
            if result["status"] == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            logger.info("Info message: Retrieved credit manager personal infos successfully.")
            queryset = CreditManagerPersonalInfo.objects.all()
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
            result = CreditManagerPersonalInfoService.create_personal_info(request.data)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            logger.info("Info message: Created credit manager personal info successfully.")
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error in {request.method} {request.path} Create error: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return Response({"status": "error", "message": f"Create error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CreditManagerPersonalInfoRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetCreditManagerPersonalInfoSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        credit_manager_id = self.kwargs.get("credit_manager_id")
        try:
            obj = CreditManagerPersonalInfoService.get_personal_info(credit_manager_id)
            if obj["status"] == "error":
                raise ValueError(obj["message"])
            return CreditManagerPersonalInfo.objects.get(credit_manager_id=credit_manager_id)
        except Exception as e:
            logger.error(f"Error in get_object: {str(e)} at line {inspect.currentframe().f_lineno}")
            return None

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance:
            return Response({"status": "error", "message": "Credit manager personal info not found."}, status=status.HTTP_404_NOT_FOUND)
        result = CreditManagerPersonalInfoService.get_personal_info(self.kwargs.get("credit_manager_id"))
        return Response(result)

    def update(self, request, *args, **kwargs):
        credit_manager_id = self.kwargs.get("credit_manager_id")
        if not request.data and not request.FILES:
            return Response(
                {"status": "error", "message": "Request body or files are empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        print(request.FILES, 'requested files in credit manager profile update view')
        try:
            result = CreditManagerPersonalInfoService.update_personal_info(credit_manager_id, request.data, request.FILES)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            return Response(result)
        except Exception as e:
            logger.error(f"Error in update: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response({"status": "error", "message": f"Update error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        credit_manager_id = self.kwargs.get("credit_manager_id")
        try:
            result = CreditManagerPersonalInfoService.delete_personal_info(credit_manager_id)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response({"status": "success", "message": "Deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            logger.error(f"Error in delete: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response({"status": "error", "message": f"Delete error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)