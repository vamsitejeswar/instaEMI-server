# from rest_framework import generics
# from django.conf import settings
# from azure.storage.blob import BlobServiceClient
# from rest_framework_simplejwt.authentication import JWTAuthentication
# import os
# from rest_framework.permissions import AllowAny
# from rest_framework.views import APIView
# from apps.common_apis.services.common_services import (
#    LocationService
# )

# from apps.authentication.serializers.authentication_serializer import CustomUserSerializer
# from rest_framework.parsers import MultiPartParser, FormParser

# from rest_framework import generics, filters
# from django_filters.rest_framework import DjangoFilterBackend
# from rest_framework.pagination import PageNumberPagination
# from rest_framework.response import Response
# from rest_framework import status
# from rest_framework.permissions import IsAuthenticated
# from apps.common_apis.serializers.common_serializers import (
    

#     LocationSerializer,
    
    
    
    
# )
# from apps.common_apis.models.common_models import (
#     LocationModel
# )

# from django.apps import apps
# from django.core.files.storage import default_storage
# from django.core.files.base import ContentFile
# from django.utils import timezone

# import logging

# logger = logging.getLogger(__name__)

# class CustomPagination(PageNumberPagination):
#     page_size = 10  # default page size
#     page_size_query_param = "limit"  # query param for custom page size
#     max_page_size = 100

#     def get_paginated_response(self, data):
#         return Response(
#             {
#                 "total": self.page.paginator.count,
#                 "page": self.page.number,
#                 "limit": self.get_page_size(self.request),
#                 "totalPages": self.page.paginator.num_pages,
#                 "data": data,
#             }
#         )







    




  



    











