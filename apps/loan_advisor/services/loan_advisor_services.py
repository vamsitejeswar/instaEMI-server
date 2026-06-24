from apps.loan_advisor.models.loan_advisor_models import LoanAdvisorPersonalInfo, LoanAdvisorWorkInfo
from apps.loan_advisor.serializers.loan_advisor_serializers import (
    GetLoanAdvisorPersonalInfoSerializer,
    LoanAdvisorPersonalInfoSerializer,
    
    
)


from django.db.models import Count, Q, Sum
from datetime import datetime
from django.utils.dateparse import parse_date
from django.utils import timezone
from apps.customer.models.customer_models import (
    ApplicationDocuments,
    CustomerApplicationsModel,
    ApplicationStatusHistoryModel,
    CustomerAppliedBanksModel
)
from django.core.exceptions import ObjectDoesNotExist
import logging,inspect
from django.utils import timezone
from datetime import timedelta
logger = logging.getLogger(__name__)


class LoanAdvisorPersonalInfoService:
    @staticmethod
    def get_all_personal_infos():
        try:
            personal_infos = LoanAdvisorPersonalInfo.objects.all()
            serializer = GetLoanAdvisorPersonalInfoSerializer(personal_infos, many=True)
            return {"status": "success", "data": serializer.data}
        except Exception as e:
            return {"status": "error", "message": "Error fetching personal infos"}

    @staticmethod
    def get_personal_info(loan_advisor_id):
        try:
            personal_info = LoanAdvisorPersonalInfo.objects.get(loan_advisor_id=loan_advisor_id)
            try:
                serializer = GetLoanAdvisorPersonalInfoSerializer(personal_info)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except LoanAdvisorPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Personal info not found"}
        except Exception as e:
            return {"status": "error", "message": "Error fetching personal info"}

    @staticmethod
    def create_personal_info(data):
        try:
            serializer = LoanAdvisorPersonalInfoSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetLoanAdvisorPersonalInfoSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            return {"status": "error", "message": "Error creating personal info"}

    @staticmethod
    def update_personal_info(loan_advisor_id, data, files=None):
        try:
            advisor_info = LoanAdvisorPersonalInfo.objects.get(loan_advisor_id=loan_advisor_id)
            serializer_data = data.copy()
            if files and 'profile_photo_url' in files:
                serializer_data['profile_photo_url'] = files['profile_photo_url']
            serializer = LoanAdvisorPersonalInfoSerializer(advisor_info, data=serializer_data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetLoanAdvisorPersonalInfoSerializer(advisor_info).data}
            else:
                return {"status": "error", "errors": serializer.errors}
        except ObjectDoesNotExist:
            return {"status": "error", "message": "Object not found"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_personal_info(loan_advisor_id):
        try:
            personal_info = LoanAdvisorPersonalInfo.objects.get(loan_advisor_id=loan_advisor_id)
            personal_info.delete()
            return {"status": "success", "message": "Personal info deleted successfully"}
        except LoanAdvisorPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Personal info not found"}
        except Exception as e:
            return {"status": "error", "message": "Error deleting personal info"}




    

class LoanAdvisorDashboardCountService:
    """Service to calculate dashboard analytics for Loan Advisor"""

    @staticmethod
    def get_dashboard_counts(loan_advisor_id, start_date=None, end_date=None):
        today = timezone.now().date()

        # --- Helper Functions ---
        def _filter_by_date(queryset, start_date, end_date):
            if start_date:
                start_dt = datetime.combine(parse_date(start_date), datetime.min.time())
                queryset = queryset.filter(updated_at__gte=start_dt)
            else:
                queryset = queryset.filter(updated_at__date=today)  # default today

            if end_date:
                end_dt = datetime.combine(parse_date(end_date), datetime.max.time())
                queryset = queryset.filter(updated_at__lte=end_dt)
            return queryset

        def _get_new_enquiries():
            qs = CustomerAppliedBanksModel.objects.filter(
                application_status=CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY
            )
            qs = _filter_by_date(qs, start_date, end_date)
            return qs.count()

        def _get_applications_handled_by_advisor():
            """Applications where this advisor first modified"""
            first_mods = (
                ApplicationStatusHistoryModel.objects.filter(modified_by=loan_advisor_id)
                .order_by("applied_loan_id", "changed_at")
                .distinct("applied_loan_id")
                .values_list("applied_loan_id", flat=True)
            )
            return CustomerAppliedBanksModel.objects.filter(applied_loan_id__in=first_mods)

        def _get_status_counts(applications):
            counts = {"in_progress": 0, "approved": 0, "disbursed": 0, "reject": 0}

            latest_statuses = (
                ApplicationStatusHistoryModel.objects.filter(applied_loan__in=applications)
                .order_by("applied_loan_id", "-changed_at")
                .distinct("applied_loan_id")
                .values("applied_loan_id", "new_status")
            )

            for s in latest_statuses:
                status = s["new_status"]
                if status == CustomerAppliedBanksModel.ApplicationStatus.APPROVED:
                    counts["approved"] += 1
                elif status == CustomerAppliedBanksModel.ApplicationStatus.DISBURSED:
                    counts["disbursed"] += 1
                elif status == CustomerAppliedBanksModel.ApplicationStatus.REJECT:
                    counts["reject"] += 1
                else:
                    counts["in_progress"] += 1
            return counts

        def _get_documents_status_counts(applications):
            app_ids = applications.values_list("application_id", flat=True)
            docs = ApplicationDocuments.objects.filter(application_id__in=app_ids)

            return {
                "documents_pending": docs.filter(status=ApplicationDocuments.StatusChoices.PENDING).count(),
                "documents_rejected": docs.filter(status=ApplicationDocuments.StatusChoices.REJECTED).count(),
            }

        def _get_total_processed_amount(applications):
            return applications.aggregate(total=Sum("applied_amount"))["total"] or 0

        # --- Main Logic ---
        response = {
            "new_enquiry_today": _get_new_enquiries(),
            "counts": {},
            "documents": {},
            "total_processed_amount": 0,
        }

        applications = _get_applications_handled_by_advisor()
        applications = _filter_by_date(applications, start_date, end_date)
        print(applications,'applications in loan advisor services')
        response['total_applications_handled'] = len(applications)
        response["counts"] = _get_status_counts(applications)
        response["documents"] = _get_documents_status_counts(applications)
        response["total_processed_amount"] = _get_total_processed_amount(applications)

        return {"status": "success", "data": response}

# Service class for CustomerApplicationsModel for WITHOUT CUSTOMER_ID logic
class LoanAdvisorCustomerApplicationswithoutcustomeridService:
    @staticmethod
    def get_customer_applications_without_customer_id(search=None, from_date=None, end_date=None, days=None):
        try:
            # Base queryset: applications where customer_id is null and is_active is True
            queryset = CustomerApplicationsModel.objects.filter(
                Q(customer_id__isnull=True) & Q(is_active=True)
            ).select_related('product_id', 'property_location')

            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__lte=end_date)

            # Apply search filtering if provided
            if search:
                queryset = queryset.filter(
                    Q(first_name__icontains=search) |
                    Q(last_name__icontains=search) |
                    Q(pan__icontains=search)
                )

            return queryset
        except Exception as e:
            logger.error(
                f"❌ Error fetching customer applications: {e} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return CustomerApplicationsModel.objects.none()
        

