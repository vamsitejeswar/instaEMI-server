
import inspect
import logging
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework import status, generics
from rest_framework.permissions import IsAuthenticated


from apps.bank_coordinator.serializers.bank_coordinator_serializer import BankCoordinatorPersonalInfoSerializer
from apps.bank_coordinator.services.bank_coordinator_services import (
    
    BankCoordinatorPersonalInfoService,
    
    BankCoordinatorDashboardCountService,
)

from rest_framework.parsers import MultiPartParser, FormParser, JSONParser





# Configure logger for this module
logger = logging.getLogger('bank_coordinator')

class BankCoordinatorPersonalInfoListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BankCoordinatorPersonalInfoSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request, *args, **kwargs):
        try:
            result = BankCoordinatorPersonalInfoService.get_all_personal_infos()
            if result["status"] == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            logger.info("Info message: Successfully retrieved coordinator personal info list.")
            return Response(result)
        except Exception as e:
            logger.error(f"Error in {request.method} {request.path} List error: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return Response({"status": "error", "message": f"List error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request, *args, **kwargs):
        try:
            result = BankCoordinatorPersonalInfoService.create_personal_info(request.data)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            logger.info("Info message: Successfully created coordinator personal info.")
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error in {request.method} {request.path} Create error: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return Response({"status": "error", "message": f"Create error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class BankCoordinatorPersonalInfoRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BankCoordinatorPersonalInfoSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        coordinator_id = self.kwargs.get("coordinator_id")
        try:
            obj = BankCoordinatorPersonalInfoService.get_personal_info(coordinator_id)
            if obj["status"] == "error":
                raise ValueError("Object not found")
            return obj
        except Exception as e:
            logger.error(f"Error in get_object: {str(e)} at line {inspect.currentframe().f_lineno}")
            return None

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance or instance["status"] == "error":
            return Response({"status": "error", "message": "Object not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        coordinator_id = self.kwargs.get("coordinator_id")
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            # Pass request to service to ensure context is available for file handling
            data = request.data.copy()
            data['request'] = request  # Add request to data for serializer context
            result = BankCoordinatorPersonalInfoService.update_personal_info(coordinator_id, data, request.FILES)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            return Response(result)
        except Exception as e:
            logger.error(f"Error in update: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response({"status": "error", "message": f"Update error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        coordinator_id = self.kwargs.get("coordinator_id")
        try:
            result = BankCoordinatorPersonalInfoService.delete_personal_info(coordinator_id)
            if result.get("status") == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response({"status": "success", "message": "Deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            logger.error(f"Error in delete: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response({"status": "error", "message": f"Delete error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class BankCoordinatorDashboardCountView(generics.ListAPIView):
    def get(self, request, *args, **kwargs):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        coordinator_id = self.kwargs.get('coordinator_id')

        if not coordinator_id:
            return Response({
                'status': 'error',
                'message': 'coordinator_id is required in URL'
            }, status=status.HTTP_400_BAD_REQUEST)

        result = BankCoordinatorDashboardCountService.get_application_status_counts(coordinator_id, start_date, end_date)

        if result['status'] == 'success':
            return Response({'status': 'success', 'data': result['data']}, status=status.HTTP_200_OK)
        else:
            message = result.get('message', '')
            code = status.HTTP_400_BAD_REQUEST if 'date' in message.lower() else status.HTTP_500_INTERNAL_SERVER_ERROR
            return Response({'status': 'error', 'message': message}, status=code)

