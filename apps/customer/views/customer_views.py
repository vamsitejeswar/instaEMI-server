
from ast import Is
from rest_framework import generics, status

from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, AllowAny

from apps import customer
from apps.customer.serializers.customer_serializer import (
   
    
    CustomerAppliedBanksSerializer,GetCustomerProfileSerializer,
    ApplicationDocumentsSerializer,CustomerDocumentSerializer,CustomerApplicationsSerializerUpdate,
    CustomerApplicationsSerializer,
    GetCustomerAppliedBanksForApplicationsListSerializer,
    ApplicationStatusHistorySerializer,
    ContactUsSerializer,
    GetCustomerApplicationsSerializer,
    GetCustomerApplicationDetailsSerializer,
    CustomerDocumentThroughLoanAdvisorSerializer,
    DocumentProcessingTrackingStatusSerializer
    
)




from rest_framework.parsers import MultiPartParser, FormParser

from apps.customer.services.customer_services import (
    ApplicationStatusHistoryService,
    

    CustomerDocumentService,

    CustomerAppliedBanksService,
    CustomerApplicationsService,
    CustomerDetailsService,
    CustomerProfileService,
    CompareLoanService,
    ApplicationDocumentsService,
    GetCustomerCibilAssetsService,
    CustomerApplicationListService,
    ContactUsService,
    CustomerProfileMatchingOffers,
    CustomerDashboardCountService,
    ExtractionDataComparisonService,
    DocumentProcessingCallbackService,
    CustomerDocumentThroughLoanAdvisorService,
    DocumentProcessingTrackingService,
    SalariedBankStatementAnalysisService,
    CibilAnalysisService,
    GuestMatchingOffersService


) 


from apps.authentication.serializers.authentication_serializer import CustomUserSerializer
from rest_framework.exceptions import APIException


from apps.customer.utils import CustomUserService,DocumentStatusCallbackUtility
import logging,inspect,traceback
from rest_framework.permissions import IsAuthenticated, AllowAny
from apps.cibil_integration.serializers.cibil_integration_serializers import (
    CustomerCibilAssetsSerializer,
)
import uuid
logger = logging.getLogger('customer')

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


# class CustomerDocumentListCreateAPIView(generics.ListCreateAPIView):
#     permission_classes = [AllowAny]
#     serializer_class = CustomerDocumentSerializer
#     search_fields = ['customer_document_type', 'status']
#     ordering_fields = ['created_at', 'updated_at']

#     def get_queryset(self):
#         search = self.request.query_params.get('search')
#         ordering = self.request.query_params.get('ordering')
#         return CustomerDocumentService.get_all_documents(
#             search=search, ordering=ordering
#         )

#     def list(self, request, *args, **kwargs):
#         page = int(request.query_params.get("page", 1))
#         limit = request.query_params.get("limit", None)
#         queryset = self.get_queryset()

#         if not limit:
#             serializer = self.get_serializer(queryset, many=True)
#             return Response({"status": "success", "data": serializer.data})

#         limit = int(limit)
#         offset = (page - 1) * limit
#         total = queryset.count()
#         paginated_queryset = queryset[offset:offset + limit]
#         serializer = self.get_serializer(paginated_queryset, many=True)

#         return Response({
#             "total": total,
#             "page": page,
#             "limit": limit,
#             "totalPages": (total + limit - 1) // limit,
#             "data": serializer.data
#         })

#     def create(self, request, *args, **kwargs):
#         print(request.data, 'request data in create document view')
#         application_id = self.kwargs.get("application_id")
#         if not application_id:
#             return Response(
#                 {"status": "error", "message": "application_id is required in URL"},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         print(f"Application ID in view: {application_id}")
#         print(f"FILES received: {request.FILES}")
#         print(f"DATA received: {request.data}")

#         try:
#             result = CustomerDocumentService.create_documents(
#                 application_id, 
#                 request.FILES
#             )
#         except Exception as e:
#             error_trace = traceback.format_exc()
#             print(f"Unhandled error in view: {str(e)}\n{error_trace}")
#             return Response(
#                 {"status": "error", "message": str(e), "trace": error_trace},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )

#         if result.get("status") == "error":
#             return Response(result, status=status.HTTP_400_BAD_REQUEST)

#         return Response(result, status=status.HTTP_201_CREATED)



# class CustomerDocumentListCreateAPIView(generics.ListCreateAPIView):
#     permission_classes = [AllowAny]
#     serializer_class = CustomerDocumentSerializer
#     # filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
#     search_fields = ['customer_document_type', 'status']
#     ordering_fields = ['created_at', 'updated_at']

#     def get_queryset(self):
#         search = self.request.query_params.get('search')
#         ordering = self.request.query_params.get('ordering')
#         return CustomerDocumentService.get_all_documents(
#             search=search, ordering=ordering
#         )

#     def list(self, request, *args, **kwargs):
#         page = int(request.query_params.get("page", 1))
#         limit = request.query_params.get("limit", None)
#         queryset = self.get_queryset()

#         if not limit:
#             serializer = self.get_serializer(queryset, many=True)
#             return Response({"status": "success", "data": serializer.data})

#         limit = int(limit)
#         offset = (page - 1) * limit
#         total = queryset.count()
#         paginated_queryset = queryset[offset:offset + limit]
#         serializer = self.get_serializer(paginated_queryset, many=True)

#         return Response({
#             "total": total,
#             "page": page,
#             "limit": limit,
#             "totalPages": (total + limit - 1) // limit,
#             "data": serializer.data
#         })


#     def create(self, request, *args, **kwargs):
#         print(request.data, 'request data in create document view')
#         application_id = self.kwargs.get("application_id")
#         if not application_id:
#             return Response(
#                 {"status": "error", "message": "application_id is required in URL"},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         print(f"Application ID in view: {application_id}")
#         print(f"FILES received: {request.FILES}")
#         print(f"DATA received: {request.data}")

#         try:
#             result = CustomerDocumentService.create_documents(application_id, request.FILES)
#         except Exception as e:
            
#             error_trace = traceback.format_exc()
#             print(f"Unhandled error in view: {str(e)}\n{error_trace}")
#             return Response(
#                 {"status": "error", "message": str(e), "trace": error_trace},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )

#         if result.get("status") == "error":
#             return Response(result, status=status.HTTP_400_BAD_REQUEST)

#         return Response(result, status=status.HTTP_201_CREATED)


class CustomerDocumentListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = CustomerDocumentSerializer
    search_fields = ['customer_document_type', 'status']
    ordering_fields = ['created_at', 'updated_at']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        customer_id = self.request.query_params.get('customer_id')
        return CustomerDocumentService.get_all_documents(
            search=search, ordering=ordering, customer_id = customer_id
        )

    def list(self, request, *args, **kwargs):
        page = int(request.query_params.get("page", 1))
        limit = request.query_params.get("limit", None)
        queryset = self.get_queryset()

        if not limit:
            serializer = self.get_serializer(queryset, many=True)
            return Response({"status": "success", "data": serializer.data})

        limit = int(limit)
        offset = (page - 1) * limit
        total = queryset.count()
        paginated_queryset = queryset[offset:offset + limit]
        serializer = self.get_serializer(paginated_queryset, many=True)

        return Response({
            "total": total,
            "page": page,
            "limit": limit,
            "totalPages": (total + limit - 1) // limit,
            "data": serializer.data
        })

    def create(self, request, *args, **kwargs):
        application_id = self.kwargs.get("application_id")
        if not application_id:
            return Response(
                {"status": "error", "message": "application_id is required in URL"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # ✅ No user_id/role_id needed for creation
            result = CustomerDocumentService.create_documents(
                application_id, 
                request.FILES
            )
        except Exception as e:
            logger.error(f"Error: {e}", exc_info=True)
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        if result.get("status") == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)

        return Response(result, status=status.HTTP_201_CREATED)
    
    

class CustomerDocumentRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [AllowAny]
    serializer_class = CustomerDocumentSerializer
    lookup_url_kwarg = "customer_document_id"

    def get_object(self):
        document_id = self.kwargs.get(self.lookup_url_kwarg)
        return CustomerDocumentService.get_document_by_id(document_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.get("status") == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        document_id = self.kwargs.get(self.lookup_url_kwarg)
        
        file_obj = request.FILES.get('document_file')
        status_data = request.data.get('status')  # Extract status from payload
        if not file_obj and not status_data:
            return Response(
                {"status": "error", "message": "No file or status provided"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ✅ Extract user context for audit (only for updates)
        user_id = None
        role_id = None
        
        if hasattr(request.user, 'id') and request.user.id:
            user_id = str(request.user.id)
        print(request.user,'requested user')
        print(request.data,'request data ')
        if hasattr(request.user, 'role_id'):
            role_id = request.user.role_id
        elif 'role_id' in request.data:
            role_id = request.data.get('role_id')
        
        if not user_id and 'modified_by' in request.data:
            user_id = request.data.get('modified_by')

        if not role_id and user_id :
            if isinstance(request.data.get('role_id'),list):
                role_id = request.data.get('role_id')[0]

            if isinstance(request.data.get('modified_by'),list):
                user_id = request.data.get('modified_by')[0]

        print(role_id,'role id in view')
        print(user_id,'modified by user id ')
        result = CustomerDocumentService.update_document(
            document_id=document_id, 
            file_obj=file_obj,
            status_data=status_data,  # Pass status
            user_id=user_id,
            role_id=role_id
        )
        
        if result.get("status") == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        
        return Response(result, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        document_id = self.kwargs.get(self.lookup_url_kwarg)
        result = CustomerDocumentService.delete_document(document_id)
        if result.get("status") == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)




# class CustomerDocumentRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
#     permission_classes = [AllowAny]
#     serializer_class = CustomerDocumentSerializer
#     lookup_url_kwarg = "customer_document_id"

#     def get_object(self):
#         document_id = self.kwargs.get(self.lookup_url_kwarg)
#         return CustomerDocumentService.get_document_by_id(document_id)

#     def retrieve(self, request, *args, **kwargs):
#         instance = self.get_object()
#         if instance["status"] == "error":
#             return Response(instance, status=status.HTTP_404_NOT_FOUND)
#         return Response(instance)

#     def update(self, request, *args, **kwargs):
#         document_id = self.kwargs.get(self.lookup_url_kwarg)
#         if not request.data and not request.FILES.get('document_file'):
#             return Response(
#                 {"status": "error", "message": "Request body or file is empty or invalid."},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )
#         result = CustomerDocumentService.update_document(document_id, request.data, request.FILES.get('document_file'))
#         if result["status"] == "error":
#             return Response(result, status=status.HTTP_400_BAD_REQUEST)
#         return Response(result, status=status.HTTP_200_OK)

#     def destroy(self, request, *args, **kwargs):
#         document_id = self.kwargs.get(self.lookup_url_kwarg)
#         result = CustomerDocumentService.delete_document(document_id)
#         if result["status"] == "error":
#             return Response(result, status=status.HTTP_404_NOT_FOUND)
#         return Response(result, status=status.HTTP_204_NO_CONTENT)
    

class ApplicationDocumentStatusUpdateAPIView(generics.UpdateAPIView):
    permission_classes = [AllowAny]
    serializer_class = ApplicationDocumentsSerializer
    lookup_url_kwarg = "customer_document_id"

    def update(self, request, *args, **kwargs):
        document_id = self.kwargs.get(self.lookup_url_kwarg)
        print(request.data,'request data ')
        modified_by = request.data.get('modified_by')
        role_id = request.data.get('role_id')
        
        
        status_data = request.data

        if not status_data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST
            )

        result = ApplicationDocumentsService.update_application_document_status(
            document_id=document_id,
            status_data=status_data,
            modified_by=modified_by,
            role_id = role_id
        )
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)





# class CompareLoanListView(generics.ListAPIView):
#     permission_classes = [AllowAny]
#     pagination_class = CustomPagination

#     def get_queryset(self):
#         customer_id = self.kwargs['customer_id']
#         product_id = self.request.query_params.get('product_id', None)
#         try:
#             data = CompareLoanService.get_comparison_data(customer_id, product_id=product_id)
#             return data.get('banks', [])
#         except Exception as e:
#             logger.error(f"Error in CompareLoanListView: {str(e)}")
#             return []

#     def list(self, request, *args, **kwargs):
#         customer_id = self.kwargs['customer_id']
#         product_id = self.request.query_params.get('product_id', None)
#         try:
#             data = CompareLoanService.get_comparison_data(customer_id, product_id=product_id)
#             logger.info(f"Data from service in CompareLoanListView: {data}")
#             queryset = data.get('banks', [])
#             logger.info(f"Queryset in view: {queryset}")

#             page = self.paginate_queryset(queryset)

#             response_data = {
#                 'user': data.get('user'),
#                 'user_loan_amount': data.get('user_loan_amount', 'N/A'),
#                 'banks': page if page is not None else queryset,
#                 'no_banks_message': data.get('no_banks_message'),
#                 'customer_id': data.get('customer_id'),
#                 'application_id': data.get('application_id'),
#                 'product_id': data.get('product_id')
#             }
            
#             if page is not None:
#                 return self.get_paginated_response(response_data)

#             return Response({
#                 'total': len(queryset),
#                 'page': 1,
#                 'limit': self.pagination_class.page_size,
#                 'totalPages': 1,
#                 'data': response_data
#             }, status=status.HTTP_200_OK)
            
#         except Exception as e:
#             logger.error(f"Error in CompareLoanListView: {str(e)}")
#             return Response({
#                 'total': 0,
#                 'page': 1,
#                 'limit': self.pagination_class.page_size,
#                 'totalPages': 1,
#                 'data': {
#                     'user': None,
#                     'user_loan_amount': 'N/A',
#                     'banks': [],
#                     'no_banks_message': f'Error fetching comparison data: {str(e)}',
#                     'customer_id': None,
#                     'application_id': None,
#                     'product_id': None
#                 }
#             }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CompareLoanListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    pagination_class = CustomPagination

    def list(self, request, *args, **kwargs):
        customer_id = self.kwargs['customer_id']
        product_id = self.request.query_params.get('product_id', None)
        application_id = self.request.query_params.get('application_id', None)
        
        try:
            data = CompareLoanService.get_comparison_data(customer_id, product_id=product_id, application_id=application_id)
            logger.info(f"Data from service in CompareLoanListView: {data}")

            # Include all error information in response
            response_data = {
                'user': data.get('user'),
                'user_loan_amount': data.get('user_loan_amount', 'N/A'),
                'all_offers': data.get('all_offers', []),
                'no_banks_message': data.get('no_banks_message'),
                'customer_id': data.get('customer_id'),
                'application_id': data.get('application_id'),
                'product_id': data.get('product_id'),
                'product_name':data.get('product_name'),
                'processing_errors': data.get('processing_errors', []),
                'debug_info': data.get('debug_info', {})
            }

            # Apply pagination to offers only
            offers = response_data['all_offers']
            page = self.paginate_queryset(offers)
            
            if page is not None:
                response_data['all_offers'] = page
                return self.get_paginated_response(response_data)
            else:
                return Response({
                    'total': len(offers),
                    'page': 1,
                    'limit': self.pagination_class.page_size,
                    'totalPages': 1,
                    **response_data
                }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error in CompareLoanListView: {str(e)}")
            return Response({
                'total': 0,
                'page': 1,
                'limit': getattr(self.pagination_class, 'page_size', 10),
                'totalPages': 1,
                'data': {
                    'user': None,
                    'user_loan_amount': 'N/A',
                    'all_offers': [],
                    'no_banks_message': f'Server error: {str(e)}',
                    'customer_id': customer_id,
                    'application_id': None,
                    'product_id': product_id,
                    'processing_errors': [f"View error: {str(e)}"],
                    'debug_info': {}
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        



class GuestMatchingOffersListApiView(generics.GenericAPIView):
    """
    API View for guest users to get matching loan offers using POST.
    """
    permission_classes = [AllowAny]
    pagination_class = CustomPagination

    def post(self, request, *args, **kwargs):
        try:
            product_id = request.data.get('product_id')

            if not product_id:
                return Response({
                    'success': False,
                    'error': 'product_id is required',
                    'message': 'Please provide a valid product_id'
                }, status=status.HTTP_400_BAD_REQUEST)

            logger.info(f"Guest matching offers request for product_id: {product_id}")

            # Fetch matching offers from service
            data = GuestMatchingOffersService.get_guest_matching_offers(
                product_id=product_id,
                request_data=request.data
            )

            all_offers = data.get("all_offers", [])

            response_data = {
                "success": True,
                "user": data.get("user"),
                "user_loan_amount": data.get("user_loan_amount", "N/A"),
                "all_offers": all_offers,
                "no_banks_message": data.get("no_banks_message"),
                "customer_id": data.get("customer_id"),
                "application_id": data.get("application_id"),
                "product_id": data.get("product_id"),
                "processing_errors": data.get("processing_errors", []),
                "debug_info": data.get("debug_info", {}),
                "calculated_loan_amount": data.get("calculated_loan_amount", "N/A"),
                "total_offers": len(all_offers),
                "eligible_offers": len([o for o in all_offers if o.get("eligible")])
            }

            # Apply pagination
            page = self.paginate_queryset(all_offers)
            if page is not None:
                response_data["all_offers"] = page
                response_data["pagination"] = {
                    "total": len(all_offers),
                    "page_size": self.pagination_class.page_size,
                    "current_page": request.query_params.get("page", 1),
                    "total_pages": (len(all_offers) + self.pagination_class.page_size - 1) // self.pagination_class.page_size
                }
                return self.get_paginated_response(response_data)

            # If pagination is not applied
            return Response(response_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error in GuestMatchingOffersListApiView POST: {str(e)}", exc_info=True)

            return Response({
                "success": False,
                "error": "Internal server error",
                "message": "An error occurred while processing your request",
                "data": {
                    "user": None,
                    "user_loan_amount": "N/A",
                    "all_offers": [],
                    "no_banks_message": f"Server error: {str(e)}",
                    "customer_id": None,
                    "application_id": None,
                    "product_id": request.data.get("product_id"),
                    "processing_errors": [f"View error: {str(e)}"],
                    "debug_info": {},
                    "calculated_loan_amount": "N/A"
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class CustomerAppliedBanksListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = CustomerAppliedBanksSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        """Basic queryset for general listing."""
        customer_id = self.kwargs.get('customer_id')
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        application_id = self.request.query_params.get('application_id')
        
        return CustomerAppliedBanksService.get_all_applied_banks(
            customer_id=customer_id, 
            search=search, 
            ordering=ordering, 
            application_id=application_id
        )

    def list(self, request, *args, **kwargs):
        customer_id = self.kwargs.get('customer_id')
        application_id = request.query_params.get('application_id')
        
        # If application_id provided, return detailed application structure
        if application_id:
            result = CustomerAppliedBanksService.get_single_application_applied_banks_details(
                customer_id, application_id
            )
            if result['status'] == 'error':
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response(result)
        
        # Otherwise, basic paginated list
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        customer_id = self.kwargs.get('customer_id')
        result = CustomerAppliedBanksService.create_applied_bank(customer_id, request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class CustomerAppliedBanksRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [AllowAny]
    serializer_class = CustomerAppliedBanksSerializer
    lookup_field = "applied_loan_id"

    def retrieve(self, request, *args, **kwargs):
        applied_loan_id = self.kwargs.get("applied_loan_id")
        result = CustomerAppliedBanksService.get_applied_bank(applied_loan_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_200_OK)

    def update(self, request, *args, **kwargs):
        applied_loan_id = self.kwargs.get("applied_loan_id")
        print(applied_loan_id, 'applied loan id in update applied bank view')
        print(request.data, 'request data in update applied bank view')
        user = request.data.get('modified_by')
        role = request.data.get('role')
        # pass request.user also
        result = CustomerAppliedBanksService.update_applied_bank(applied_loan_id, request.data, user,role)

        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)

        return Response(result, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        applied_loan_id = self.kwargs.get("applied_loan_id")
        result = CustomerAppliedBanksService.delete_applied_bank(applied_loan_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)


# class CustomerApplicationsListAPIView(generics.ListAPIView):
#     permission_classes = [IsAuthenticated]
#     serializer_class = GetCustomerApplicationsSerializer
#     pagination_class = CustomPagination

#     def get_queryset(self):
#         customer_id = self.kwargs.get("customer_id")
#         product_id = self.request.query_params.get('product_id')
#         try:
#             # Fetch serialized data from service
#             result = CustomerApplicationsService.get_customer_applications(customer_id, product_id)
#             if result["status"] == "success":
#                 return result["data"]
#             else:
#                 raise APIException(detail=result["message"], code=status.HTTP_400_BAD_REQUEST)
#         except APIException as e:
#             raise
#         except Exception as e:
#             raise APIException(detail=f"Failed to retrieve applications: {str(e)}", code=status.HTTP_500_INTERNAL_SERVER_ERROR)

#     def list(self, request, *args, **kwargs):
#         try:
#             queryset = self.get_queryset()
#             if queryset is None:
#                 return Response(
#                     {"detail": "No applications found."},
#                     status=status.HTTP_404_NOT_FOUND
#                 )

#             page = self.paginate_queryset(queryset)
#             if page is not None:
#                 serializer = self.get_serializer(page, many=True)
#                 return self.get_paginated_response(serializer.data)

#             serializer = self.get_serializer(queryset, many=True)
#             return Response(serializer.data)

#         except Exception as e:
#             logger.error(f"Error in CustomerApplicationsListAPIView: {e}")
#             return Response(
#                 {"detail": "An unexpected error occurred. Please try again later."},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )
    


class CustomerProfileListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetCustomerProfileSerializer

    def get(self, request, *args, **kwargs):
        try:
            result = CustomerProfileService.get_all_customer_profiles()
            if result["status"] == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            logger.info("Customer profiles fetched successfully.")
            return Response(result)
        except Exception as e:
            logger.error(f"Error in {request.method} {request.path}: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return Response({"status": "error", "message": f"List error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request, *args, **kwargs):
        try:
            result = CustomerProfileService.create_customer_profile(request.data)
            if result["status"] == "error":
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            logger.info("Customer profile created successfully.")
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error in {request.method} {request.path}: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return Response({"status": "error", "message": f"Create error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CustomerProfileRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetCustomerProfileSerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_object(self):
        customer_id = self.kwargs.get("customer_id")
        try:
            customer_instance = CustomerProfileService.get_customer_profile(customer_id)
            if not customer_instance:
                raise ValueError("Customer not found")
            return customer_instance
        except Exception as e:
            logger.error(f"Error in get_object: {str(e)} at line {inspect.currentframe().f_lineno}")
            return None

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance:
            return Response({"status": "error", "message": "Customer not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        customer_id = self.kwargs.get("customer_id")
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            result = CustomerProfileService.update_customer_profile(customer_id, request.data, request.FILES)
            return Response(result)
        except Exception as e:
            logger.error(f"Error in update: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response({"status": "error", "message": f"Update error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        customer_id = self.kwargs.get("customer_id")
        try:
            result = CustomerProfileService.delete_customer_profile(customer_id)
            if result.get("status") == "error":
                return Response(result, status=status.HTTP_404_NOT_FOUND)
            return Response({"status": "success", "message": "Customer deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            logger.error(f"Error in delete: {str(e)} at line {inspect.currentframe().f_lineno}")
            return Response({"status": "error", "message": f"Delete error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class CustomerDetailsListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination
    serializer_class = GetCustomerApplicationDetailsSerializer
    def list(self, request, *args, **kwargs):
        try:
            application_id = self.kwargs.get('application_id')
            print(application_id,'application id in view of process associate')
            if not application_id:
                return Response(
                    {"status": "error", "message": "customer_id is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            result = CustomerDetailsService.get_full_customer_details(application_id)
            serializer = self.serializer_class(result)
            # print(serializer.data,'serializer data in customer details view ')
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error in list method of CustomerDetailsListCreateAPIView at line {inspect.currentframe().f_lineno}: {e}",exc_info=True )
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class GetCibilAssetByCustomerIdView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CustomerCibilAssetsSerializer
    """
    GET: Retrieve a CIBIL asset by customer_id.
    """

    def retrieve(self, request, *args, **kwargs):
        customer_id = self.kwargs.get('customer_id')
        print(customer_id, 'customer id in view before calling to service')

        # Get query param and cast to boolean
        get_fresh_assets_param = request.query_params.get('get_fresh_assets', 'false')
        print(get_fresh_assets_param, 'get fresh assets param in view')
        get_fresh_assets = str(get_fresh_assets_param).lower() in ['true', '1', 'yes']

        result = GetCustomerCibilAssetsService.get_asset_by_customer_id(customer_id, get_fresh_assets)
        print(">>>>>>>>>>>>>><<<<<<<<<<<", result)

        if result["status"] == "success":
            return Response(result, status=status.HTTP_200_OK)

        return Response(result, status=status.HTTP_404_NOT_FOUND)
    

class CustomerApplicationsListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = GetCustomerApplicationsSerializer
    pagination_class = CustomPagination
    search_fields = ['first_name', 'last_name', 'email', 'phone_number', 'pan']
    ordering_fields = ['first_name', 'last_name', 'created_at', 'updated_at', 'application_status']

    def get_queryset(self):
        search = self.request.query_params.get('search')
        ordering = self.request.query_params.get('ordering')
        customer_id_is_null = self.request.query_params.get('customer_id_is_null')
        customer_id = self.request.query_params.get('customer_id')
        product_id = self.request.query_params.get('product_id')
        return CustomerApplicationsService.get_all_applications(
            search=search,
            ordering=ordering,
            customer_id_is_null=customer_id_is_null,
            customer_id = customer_id,
            product_id = product_id
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)

        # ✅ If pagination is applied
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        # ✅ If pagination params not present (fallback)
        serializer = self.get_serializer(queryset, many=True)
        return Response({"status": "success", "data": serializer.data})

    def create(self, request, *args, **kwargs):
        print(">>>>>>>>>>>>>>><<<<<<<<<<<<",request.data)
        result = CustomerApplicationsService.create_application(request.data)
        print(">>>>>><<<<<<<<",result)
        if result['status'] == 'error':
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)




class CustomerApplicationsRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [AllowAny]
    serializer_class = CustomerApplicationsSerializerUpdate
    lookup_url_kwarg = "application_id"

    def get_object(self):
        application_id = self.kwargs.get(self.lookup_url_kwarg)
        return CustomerApplicationsService.get_application_by_id(application_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance['status'] == 'error':
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)


    def update(self, request, *args, **kwargs):
        application_id = self.kwargs.get(self.lookup_url_kwarg)
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = CustomerApplicationsService.update_application(application_id, request.data, user=request.user)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        application_id = self.kwargs.get(self.lookup_url_kwarg)
        result = CustomerApplicationsService.delete_application(application_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)
    
class CustomerApplicationListAPIView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GetCustomerAppliedBanksForApplicationsListSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        product_id = self.request.query_params.get("product_id")
        
        status_filter = self.request.query_params.get("status")
        print(f"Status filter: {status_filter}")
        search = self.request.query_params.get("search")
        date_filter = self.request.query_params.get("date_filter")
        location = self.request.query_params.get("location")
        page = self.request.query_params.get("page", 1)
        application_id = self.request.query_params.get("application_id")
        modified_by = self.request.query_params.get("modified_by")
        
        print(f"Query params - product_id: {product_id}, status: {status_filter}, search: {search}, "
                    f"date_filter: {date_filter}, location: {location}, page: {page}, application_id: {application_id}, modified_by: {modified_by}")

        self._service_result = CustomerApplicationListService.get_filtered_applications(
            request=self.request,
            product_id=product_id,
            application_id=application_id,
            modified_by=modified_by,
            status_filter=status_filter,
            search=search,
            date_filter=date_filter,
            location=location,
            page=page
        )
        return []  # Data is handled in list()

    def list(self, request, *args, **kwargs):
        try:
            self.get_queryset()
            service_result = self._service_result

            if service_result.get('status') == 'error':
                logger.error(f"Service error: {service_result.get('message')}")
                return Response(service_result, status=status.HTTP_400_BAD_REQUEST)

            pairs = service_result.get('data', [])
            page = self.paginate_queryset(pairs)
            if page is not None:
                pagination_data = self.get_paginated_response(page).data
                response_data = {
                    'status': 'success',
                    'total': pagination_data['total'],
                    'page': pagination_data['page'],
                    'limit': pagination_data['limit'],
                    'totalPages': pagination_data['totalPages'],
                    'assigned_locations': service_result.get('assigned_locations', []),
                    'search_query': service_result.get('search_query', ''),
                    'start_date': service_result.get('start_date'),
                    'end_date': service_result.get('end_date'),
                    'records': pagination_data['data']
                }
            else:
                response_data = {
                    'status': 'success',
                    'records': pairs,
                    'total': len(pairs),
                    'page': 1,
                    'limit': len(pairs) if pairs else 10,
                    'totalPages': 1 if pairs else 0,
                    'assigned_locations': service_result.get('assigned_locations', []),
                    'search_query': service_result.get('search_query', ''),
                    'start_date': service_result.get('start_date'),
                    'end_date': service_result.get('end_date')
                }

            logger.info(f"Response data: {response_data}")
            return Response(response_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error in CustomerApplicationListAPIView.list: {str(e)}", exc_info=True)
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
          
class ApplicationStatusHistoryListView(generics.ListAPIView):
    serializer_class = ApplicationStatusHistorySerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        application_id = self.kwargs.get('application_id')
        print(f"Fetching status history for application_id: {application_id}")
        return ApplicationStatusHistoryService.get_status_history(application_id=application_id)

    def list(self, request, *args, **kwargs):
        try:
            queryset = self.get_queryset()
            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = self.get_serializer(page, many=True)
                return self.get_paginated_response(serializer.data)
            serializer = self.get_serializer(queryset, many=True)
            if serializer:
                return Response({
                    'status': 'success',
                    'data': serializer.data,
                    
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'status': 'error',
                    'message': serializer.errors
                }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(f"Error in ApplicationStatusHistoryListView: {str(e)}")
            return Response({
                'status': 'error',
                'message': str(e),
                
            }, status=status.HTTP_400_BAD_REQUEST)

class UserDetailsByPhoneRetrieveAPIView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = CustomUserSerializer

    def post(self, request, *args, **kwargs):
        print(request.data,'user details by phone api request data view')
        phone_number = request.data.get('phone_number')
        pan = request.data.get('pan')
        email = request.data.get('email')

        print(phone_number, pan, email, 'user details by phone api request data view')

        result = CustomUserService.get_user_by_phone_pan_email(phone_number, pan, email)

        return Response(result, status=status.HTTP_200_OK if result['status'] != 'error' else status.HTTP_500_INTERNAL_SERVER_ERROR)

class ContactUsListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = ContactUsSerializer
    pagination_class = CustomPagination
    
    def get_queryset(self):
        search = self.request.query_params.get("search")
        start_date = self.request.query_params.get("start_date")
        end_date = self.request.query_params.get("end_date")
        logger.info(f"Fetching ContactUs entries with search={search}, start_date={start_date}, end_date={end_date}")
        return ContactUsService.get_filtered_contacts(search=search, start_date=start_date, end_date=end_date)
    
    def post(self, request, *args, **kwargs):
        result = ContactUsService.create_contact_us(request.data)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)

class ContactUsRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ContactUsSerializer
 

    def get_object(self):
        contact_id = self.kwargs.get('contact_id')
        return ContactUsService.get_contact_by_id(contact_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance["status"] == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)
        return Response(instance)

    def update(self, request, *args, **kwargs):
        contact_id = self.kwargs.get('contact_id')
        if not request.data:
            return Response(
                {"status": "error", "message": "Request body is empty or invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = ContactUsService.update_contact_status(contact_id, request.data.get('status'))
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result)

    def destroy(self, request, *args, **kwargs):
        contact_id = self.kwargs.get(self.lookup_url_kwarg)
        result = ContactUsService.delete_contact(contact_id)
        if result["status"] == "error":
            return Response(result, status=status.HTTP_404_NOT_FOUND)
        return Response(result, status=status.HTTP_204_NO_CONTENT)

class CustomerProfileMatchingOffersView(generics.ListAPIView):
    permission_classes = [AllowAny]
    pagination_class = CustomPagination

    def get_queryset(self):
        customer_id = self.kwargs['customer_id']
        try:
            data = CustomerProfileMatchingOffers.get_offering_data(customer_id)
            return data.get('banks', [])
        except Exception as e:
            logger.error(f"Error in OfferingBanksView: {str(e)}")
            return []

    def list(self, request, *args, **kwargs):
        customer_id = self.kwargs['customer_id']
        try:
            data = CustomerProfileMatchingOffers.get_offering_data(customer_id)
            logger.info(f"Data from service in OfferingBanksView: {data}")
            queryset = data.get('banks', [])
            logger.info(f"Queryset in view: {queryset}")

            page = self.paginate_queryset(queryset)

            response_data = {
                'user': data.get('user'),
                'monthly_income': data.get('monthly_income', 'N/A'),
                'banks': page if page is not None else queryset,
                'no_banks_message': data.get('no_banks_message'),
                'customer_id': data.get('customer_id')
            }
            
            if page is not None:
                return self.get_paginated_response(response_data)

            return Response({
                'total': len(queryset),
                'page': 1,
                'limit': self.pagination_class.page_size,
                'totalPages': 1,
                'data': response_data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error in OfferingBanksView: {str(e)}")
            return Response({
                'total': 0,
                'page': 1,
                'limit': self.pagination_class.page_size,
                'totalPages': 1,
                'data': {
                    'user': None,
                    'monthly_income': 'N/A',
                    'banks': [],
                    'no_banks_message': f'Error fetching offering data: {str(e)}. Please update your salary in your profile.',
                    'customer_id': None
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        


class CustomerDashboardCountView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        customer_id = self.kwargs.get("customer_id")
        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")

        try:
            result = CustomerDashboardCountService.get_dashboard_counts(
                customer_id=customer_id,
                start_date=start_date,
                end_date=end_date
            )
            return Response({"status": "success", "data": result["data"]}, status=status.HTTP_200_OK)

        except ValueError as ve:
            # For invalid date format or parsing errors
            return Response({"status": "error", "message": str(ve)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            # Catch-all for unexpected errors
            return Response(
                {"status": "error", "message": f"Unexpected error: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ApplicationAndExtractionDataComparisonView(generics.RetrieveAPIView):

    permission_classes = [IsAuthenticated]
    lookup_field = 'application_id'

    def retrieve(self, request, *args, **kwargs):
        try:
            application_id = self.kwargs.get('application_id')
            result = ExtractionDataComparisonService.compare_application_with_extracted_data(application_id)
            status_code = status.HTTP_200_OK if result['status'] == 'success' else status.HTTP_400_BAD_REQUEST
            return Response(result, status=status_code)
        except Exception as e:
            logger.error(f"[API ERROR] Comparison failed for application {application_id}: {str(e)}")
            return Response(
                {
                    'status': 'error',
                    'message': f'Internal server error: {str(e)}',
                    'data': {}
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )






class DocumentProcessingCallbackAPIView(generics.CreateAPIView):
    """
    POST /api/customer/document-processing-callback/
    -------------------------------------------------------
    Handles callback responses from the external document
    processing application.
    
    Responsibilities:
      • Validate callback payload.
      • Update DocumentProcessingTracking status.
      • Update related CustomerDocument or AdvisorDocument.
      • Log all callback stages.
    -------------------------------------------------------
    Expected Payload Example:
    {
        "job_id": "123e4567-e89b-12d3-a456-426614174000",
        "document_id": "abcd-9999",
        "application_id": "app-123",
        "customer_id": "cust-789",
        "status": "completed",
        "callback_type": "transaction_json_completed",
        "transactions_json": [{...}, {...}],
        "error_message": null
    }
    -------------------------------------------------------
    """

    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        payload = request.data
        logger_context = "[CALLBACK_API]"

        logger.info(f"{logger_context} Received callback payload: {payload}")

        try:
            # Delegate to service layer
            result = DocumentProcessingCallbackService.handle_callback(payload)

            http_status = (
                status.HTTP_200_OK
                if result.get("status") == "success"
                else status.HTTP_400_BAD_REQUEST
            )

            logger.info(f"{logger_context} Callback processed successfully → {result}")
            return Response(result, status=http_status)

        except Exception as e:
            logger.error(f"{logger_context} Unhandled exception: {e}", exc_info=True)
            return Response(
                {
                    "status": "error",
                    "message": str(e),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        


class CustomerDocumentThroughLoanAdvisorListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CustomerDocumentThroughLoanAdvisorSerializer

    pagination_class = CustomPagination

    def get_queryset(self):
        search = self.request.query_params.get("search")
        ordering = self.request.query_params.get("ordering")
        status_param = self.request.query_params.get("status")
        document_type = self.request.query_params.get('document_type')
        mobile_number = self.request.query_params.get('phone_number')
        start_date = self.request.query_params.get("start_date")
        end_date = self.request.query_params.get("end_date")
        return CustomerDocumentThroughLoanAdvisorService.get_all_documents(
            search=search, ordering=ordering, status=status_param, document_type=document_type,mobile_number=mobile_number,
             start_date=start_date,end_date=end_date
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
            logger.error(f"Error retrieving documents: {e}", exc_info=True)
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def create(self, request, *args, **kwargs):
        print(request.data, 'request data in upload document view')
        print(request.FILES, 'request files in upload document view')
        try:
            file_obj = request.FILES.get('file')
            doc_type = request.data.get('document_type')
            uploaded_by = request.data.get('uploaded_by')
            role_id = request.data.get('role_id')
            phone_number = request.data.get('phone_number')
            company_name = request.data.get('company_name')

            if not all([file_obj, doc_type, uploaded_by, role_id, phone_number]):
                return Response(
                    {"status": "error", "message": "Missing required fields (file, document_type, uploaded_by, role_id, phone_number)"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Generate temporary UUIDs for customer/application
            customer_id = str(uuid.uuid4())
            application_id = str(uuid.uuid4())

            result = CustomerDocumentThroughLoanAdvisorService.upload_document(
                file_obj=file_obj,
                doc_type=doc_type,
                uploaded_by=uploaded_by,
                role_id=role_id,
                customer_id=customer_id,
                application_id=application_id,
                phone_number=phone_number,
                company_name = company_name
            )

            http_status = status.HTTP_202_ACCEPTED if result['status'] == 'success' else status.HTTP_400_BAD_REQUEST
            return Response(result, status=http_status)

        except Exception as e:
            logger.error(f"Error in document upload view: {e}", exc_info=True)
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            


# class CustomerDocumentBankStatementProcessingCallbackAPIView(generics.CreateAPIView):
#     permission_classes = [AllowAny]
#     def post(self, request):
#         try:
#             print(request.data, 'request data in document processing callback view')
#             result = CustomerDocumentThroughLoanAdvisorService.handle_callback(request.data)
#             return Response(result, status=status.HTTP_200_OK if result['status'] == 'success' else status.HTTP_400_BAD_REQUEST)

#         except Exception as e:
#             logger.error(f"Error handling callback: {e}", exc_info=True)
#             return Response(
#                 {"status": "error", "message": str(e)},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )


class DocumentProcessingTrackingStatusRetrieveAPIView(generics.RetrieveAPIView):
    """
    GET /api/v1/tracking-status/<str:document_id>/
    ---------------------------------------------------------
    A thin view that simply delegates logic to the service layer.
    Fetches and returns job status for a document_id.
    ---------------------------------------------------------
    """

    serializer_class = DocumentProcessingTrackingStatusSerializer

    def get_object(self):
        document_id = self.kwargs.get("document_id")
        logger.info(f"[TRACKING_API] Fetching status for document_id={document_id}")
        return DocumentProcessingTrackingService.get_tracking_status(document_id)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()

        if instance.get("status") == "error":
            return Response(instance, status=status.HTTP_404_NOT_FOUND)

        serializer = self.get_serializer(instance)
        return Response(serializer.data, status=status.HTTP_200_OK)





class SalariedBankStatementAnalysisAPIView(generics.RetrieveAPIView):
    """
    GET /api/v1/analyze-bank-statement/<document_id>/
    -------------------------------------------------
    Triggers salaried bank statement analysis once
    transaction JSON is available from backend.
    """
    permission_classes = [IsAuthenticated]
    lookup_field = "document_id"

    def retrieve(self, request, *args, **kwargs):
        document_id = kwargs.get("document_id")
        logger.info(f"[SALARIED_ANALYSIS_API] Request received for document_id={document_id}")

        result = SalariedBankStatementAnalysisService.analyze_document(document_id)
        return Response(
            result,
            status=status.HTTP_200_OK if result["status"] == "success" else status.HTTP_400_BAD_REQUEST
        )
    


class CibilAnalysisAPIView(generics.RetrieveAPIView):
    """
    GET /api/v1/analyze-cibil-report/<document_id>/
    """
    permission_classes = [IsAuthenticated]
    lookup_field = "document_id"

    def retrieve(self, request, *args, **kwargs):
        document_id = kwargs.get("document_id")
        logger.info(f"[CIBIL_ANALYSIS_API] Request received for document_id={document_id}")

        result = CibilAnalysisService.analyze_cibil_report(document_id)

        status_code = (
            status.HTTP_200_OK
            if result["status"] in ["success", "info"]
            else status.HTTP_400_BAD_REQUEST
        )

        return Response(result, status=status_code)
        
        