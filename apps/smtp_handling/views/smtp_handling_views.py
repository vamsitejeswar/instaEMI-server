
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from apps.admins.permissions import IsAdminUser
from apps.smtp_handling.serializers.smtp_handling_serializers import WelcomeEmailErrorLogSerializer
from apps.smtp_handling.services.smtp_handling_serices import WelcomEmailErrorLogService
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ParseError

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

class WelcomeEmailListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = WelcomeEmailErrorLogSerializer
    search_fields = ["sender_email", "recipient_email", "mobile_number"]
    ordering_fields = ["sender_email", "created_at", "updated_at"]  # Assuming you might add updated_at later if needed
    pagination_class = CustomPagination

    def get_queryset(self):
        search = self.request.query_params.get("search")
        ordering = self.request.query_params.get("ordering")
        status_param = self.request.query_params.get("status")
        from_date = self.request.query_params.get("from_date")
        end_date = self.request.query_params.get("end_date")
        days = self.request.query_params.get("days")
        return WelcomEmailErrorLogService.get_all_logs(
            search=search, ordering=ordering, status=status_param,
            from_date=from_date, end_date=end_date, days=days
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
        try:
            data = request.data
        except ParseError:
            return Response(
                {"status": "error", "message": "Invalid JSON format."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not data or not isinstance(data, dict):
            return Response(
                {"status": "error", "message": "Request body must be a non-empty JSON object."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = WelcomEmailErrorLogService.create_log(data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)

        return Response(result, status=status.HTTP_201_CREATED)

