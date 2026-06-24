import traceback
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

from apps.customer.models.customer_models import (
    CustomerDocument, 
    ApplicationDocuments,
)
from apps.customer.serializers.customer_serializer import (
    CustomerDocumentSerializer,
    
)
# from apps.document_processing.serializers.document_processing_serializers import (
#     ApplicationDocumentsDetailSerializer,
# )
from apps.customer.services.customer_services import CustomerDocumentService
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.document_processing.models.document_processing_models import (
    DocumentFieldMasterModel,
    DocumentFieldValueModel
)
from apps.customer.models.customer_models import DocumentDataExtractionProcess
from apps.document_processing.serializers.document_processing_serializers import (
    DocumentFieldMasterSerializer,
    DocumentFieldValueSerializer,
    ExtractionProcessDetailSerializer
)
from apps.document_processing.validators import DocumentValidationService
# from apps.document_processing.tasks import validate_extracted_fields
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from apps.document_processing.services.document_processing_services import DocumentDataExtractionProcessService,DocumentFieldValueService,compare_document_fields

import logging , inspect
logger = logging.getLogger('__name__')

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



# class ApplicationDocumentsListAPIView(generics.ListAPIView):
#     """Get all documents for a specific application with extraction status"""
#     permission_classes = [AllowAny]
#     serializer_class = ApplicationDocumentsDetailSerializer

#     def get_queryset(self):
#         application_id = self.kwargs.get('application_id')
#         return ApplicationDocuments.objects.filter(
#             application_id=application_id
#         ).select_related(
#             'document',
#             'customer',
#             'application'
#         ).prefetch_related(
#             'extraction_processes'
#         ).order_by('-created_at')

#     def list(self, request, *args, **kwargs):
#         queryset = self.get_queryset()
#         serializer = self.get_serializer(queryset, many=True)
#         return Response({
#             "status": "success",
#             "data": serializer.data,
#             "count": queryset.count()
#         })



# testing views

class DocumentFieldMasterListCreateView(generics.ListCreateAPIView):
    """List all field masters or create a new one"""
    queryset = DocumentFieldMasterModel.objects.all()
    serializer_class = DocumentFieldMasterSerializer
    permission_classes = [IsAuthenticated]


class DocumentFieldMasterDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a field master"""
    queryset = DocumentFieldMasterModel.objects.all()
    serializer_class = DocumentFieldMasterSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'pk'


class DocumentFieldMasterByDocTypeView(generics.ListAPIView):
    """Get all fields for a specific doc_type"""
    serializer_class = DocumentFieldMasterSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        doc_type = self.request.query_params.get('doc_type')
        if not doc_type:
            return DocumentFieldMasterModel.objects.none()
        return DocumentFieldMasterModel.objects.filter(
            doc_type=doc_type
        ).order_by('order_weight')
    
    def list(self, request, *args, **kwargs):
        doc_type = request.query_params.get('doc_type')
        if not doc_type:
            return Response(
                {'error': 'doc_type parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        return super().list(request, *args, **kwargs)


# ============= Document Field Value Views =============

# class DocumentFieldValueListCreateView(generics.ListCreateAPIView):
#     """List all field values or create a new one"""
#     queryset = DocumentFieldValueModel.objects.all()
#     serializer_class = DocumentFieldValueSerializer
#     permission_classes = [IsAuthenticated]


class DocumentFieldValueListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DocumentFieldValueSerializer
    # pagination_class = CustomPagination
    
    ordering_fields = ['created_at', 'updated_at', 'confidence', 'validator_score']
    ordering = ['-created_at']

    def get_queryset(self):
        search = self.request.query_params.get("search")
        ordering = self.request.query_params.get("ordering")
        start_date = self.request.query_params.get("start_date")
        end_date = self.request.query_params.get("end_date")
        customer_id = self.request.query_params.get("customer_id")
        doc_type = self.request.query_params.get("doc_type")
        application_doc_id = self.request.query_params.get("application_doc_id")
        extraction_process_id = self.request.query_params.get("extraction_process_id")
        days = self.request.query_params.get("days")

        return DocumentFieldValueService.get_all_field_values(
            search=search,
            ordering=ordering,
            start_date=start_date,
            end_date=end_date,
            customer_id=customer_id,
            doc_type=doc_type,
            application_doc_id=application_doc_id,
            extraction_process_id=extraction_process_id,
            days=days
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
            logger.error(f"❌ Error listing field values: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return Response(
                {"status": "error", "message": "Error fetching field values."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def create(self, request, *args, **kwargs):
        data = request.data
        if not data or not isinstance(data, dict):
            return Response(
                {"status": "error", "message": "Request body must be a non-empty JSON object."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = DocumentFieldValueService.create_field_value(data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)

        return Response(result, status=status.HTTP_201_CREATED)


class DocumentFieldValueDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a field value"""
    queryset = DocumentFieldValueModel.objects.all()
    serializer_class = DocumentFieldValueSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'pk'


class DocumentFieldValueOverrideView(APIView):
    """Override a field value manually"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        field_value = get_object_or_404(DocumentFieldValueModel, pk=pk)
        
        new_value = request.data.get('final_value')
        comment = request.data.get('override_comment', '')
        
        if not new_value:
            return Response(
                {'error': 'final_value is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        field_value.final_value = new_value
        field_value.is_override = True
        field_value.override_by = request.user.role if hasattr(request.user, 'role') else None
        field_value.override_comment = comment
        field_value.save()
        
        serializer = DocumentFieldValueSerializer(field_value)
        return Response(serializer.data)


class DocumentFieldValueByExtractionProcessView(generics.ListAPIView):
    """Get all field values for a specific extraction process"""
    serializer_class = DocumentFieldValueSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        extraction_process_id = self.kwargs.get('extraction_process_id')
        return DocumentFieldValueModel.objects.filter(
            extraction_process_id=extraction_process_id
        ).select_related('master_field')


# ============= Extraction Process Views =============

# class ExtractionProcessListView(generics.ListAPIView):
#     """List all extraction processes"""
#     queryset = DocumentDataExtractionProcess.objects.all()
#     serializer_class = ExtractionProcessDetailSerializer
#     permission_classes = [IsAuthenticated]


class ExtractionProcessListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ExtractionProcessDetailSerializer
    pagination_class = CustomPagination
    
    ordering_fields = ['created_at', 'updated_at', 'processing_started_at', 'processing_completed_at']
    ordering = ['-created_at']

    def get_queryset(self):
        search = self.request.query_params.get("search")
        ordering = self.request.query_params.get("ordering")
        status_param = self.request.query_params.get("status")
        start_date = self.request.query_params.get("start_date")
        end_date = self.request.query_params.get("end_date")
        customer_id = self.request.query_params.get("customer_id")
        document_id = self.request.query_params.get("document_id")
        doc_type = self.request.query_params.get("doc_type")
        days = self.request.query_params.get("days")

        return DocumentDataExtractionProcessService.get_all_extraction_processes(
            search=search,
            ordering=ordering,
            status=status_param,
            start_date=start_date,
            end_date=end_date,
            customer_id=customer_id,
            document_id=document_id,
            doc_type=doc_type,
            days=days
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
            logger.error(f"❌ Error listing extraction processes: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return Response(
                {"status": "error", "message": "Error fetching extraction processes."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ExtractionProcessDetailView(generics.RetrieveAPIView):
    """Retrieve a single extraction process with validation data"""
    queryset = DocumentDataExtractionProcess.objects.all()
    serializer_class = ExtractionProcessDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'pk'


class ExtractionProcessValidationSummaryView(APIView):
    """Get validation summary for an extraction process"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        extraction_process = get_object_or_404(DocumentDataExtractionProcess, pk=pk)
        summary = DocumentValidationService.get_validation_summary(extraction_process)
        return Response(summary)


# class ExtractionProcessRevalidateView(APIView):
#     """Trigger re-validation for an extraction process"""
#     permission_classes = [IsAuthenticated]
    
#     def post(self, request, pk):
#         extraction_process = get_object_or_404(DocumentDataExtractionProcess, pk=pk)
        
#         if extraction_process.processing_status != 'completed':
#             return Response(
#                 {'error': 'Extraction must be completed before validation'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )
        
#         # Trigger validation task
#         task = validate_extracted_fields.delay(str(extraction_process.extracted_data_id))
        
#         return Response({
#             'message': 'Validation task queued',
#             'task_id': task.id,
#             'extraction_process_id': str(extraction_process.extracted_data_id)
#         })


class DocumentFieldComparisonView(APIView):
    """
    API view to compare fields between payslip and bank statement documents.
    """
    def get(self, request):
        customer_id = request.query_params.get('customer_id')
        if not customer_id:
            return Response({"status": "error", "message": "customer_id required"}, status=status.HTTP_400_BAD_REQUEST)
 
        result = compare_document_fields(customer_id)
        return Response({"status": result["status"], "data": result}, status=status.HTTP_200_OK if result["status"] == "success" else status.HTTP_400_BAD_REQUEST)