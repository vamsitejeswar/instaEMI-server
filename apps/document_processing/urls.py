from django.urls import path
from apps.document_processing.views.document_processing_views import (
    # Field Master Views
    DocumentFieldMasterListCreateView,
    DocumentFieldMasterDetailView,
    DocumentFieldMasterByDocTypeView,
    
    # Field Value Views
    DocumentFieldValueListCreateView,
    DocumentFieldValueDetailView,
    DocumentFieldValueOverrideView,
    DocumentFieldValueByExtractionProcessView,
    
    # Extraction Process Views
    ExtractionProcessListView,
    ExtractionProcessDetailView,
    ExtractionProcessValidationSummaryView,
    DocumentFieldComparisonView,
    # ExtractionProcessRevalidateView,
)

urlpatterns = [
    # ============= Field Master URLs =============
    path(
        'field-masters/',
        DocumentFieldMasterListCreateView.as_view(),
        name='field-master-list-create'
    ),
    path(
        'field-masters/<str:pk>/',
        DocumentFieldMasterDetailView.as_view(),
        name='field-master-detail'
    ),
    path(
        'field-masters/by-doc-type/',
        DocumentFieldMasterByDocTypeView.as_view(),
        name='field-master-by-doc-type'
    ),
    
    # ============= Field Value URLs =============
    path(
        'field-values/',
        DocumentFieldValueListCreateView.as_view(),
        name='field-value-list-create'
    ),
    path(
        'field-values/<str:pk>/',
        DocumentFieldValueDetailView.as_view(),
        name='field-value-detail'
    ),
    path(
        'field-values/<str:pk>/override/',
        DocumentFieldValueOverrideView.as_view(),
        name='field-value-override'
    ),
    path(
        'field-values/by-extraction-process/<uuid:extraction_process_id>/',
        DocumentFieldValueByExtractionProcessView.as_view(),
        name='field-value-by-extraction-process'
    ),
    
    # ============= Extraction Process URLs =============
    path(
        'extraction-processes/',
        ExtractionProcessListView.as_view(),
        name='extraction-process-list'
    ),
    path(
        'extraction-processes/<str:pk>/',
        ExtractionProcessDetailView.as_view(),
        name='extraction-process-detail'
    ),
    path(
        'extraction-processes/<str:pk>/validation-summary/',
        ExtractionProcessValidationSummaryView.as_view(),
        name='extraction-process-validation-summary'
    ),
    # path(
    #     'extraction-processes/<str:pk>/revalidate/',
    #     ExtractionProcessRevalidateView.as_view(),
    #     name='extraction-process-revalidate'
    # ),


    path('compare-document-fields/', DocumentFieldComparisonView.as_view(), name='compare-document-fields')
]