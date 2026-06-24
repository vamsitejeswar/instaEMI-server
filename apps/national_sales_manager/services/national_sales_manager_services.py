import logging,inspect
from apps.national_sales_manager.models.national_sales_manager_models import NationalSalesManagerPersonalInfo,NationalSalesManagerWorkInfo
from apps.national_sales_manager.serializers.national_sales_manager_serializer import SalesManagerPersonalInfoSerializer, GetSalesManagerPersonalInfoSerializer



from apps.admins.models.admin_models import AdminProductMasterModel
from datetime import datetime, time
from django.utils.dateparse import parse_date


from django.db.models import Count,Q,Sum
from django.db.models.functions import TruncWeek
logger = logging.getLogger(__name__)
from datetime import datetime, time

from django.utils import timezone
from django.forms.models import model_to_dict
from apps.process_associate.models.process_associate_models import ProcessAssociatePersonalInfo
from apps.bank_coordinator.models.bank_coordinator_models import BankCoordinatorPersonalInfo
from apps.credit_manager.models.credit_manager_models import CreditManagerPersonalInfo
from apps.loan_advisor.models.loan_advisor_models import LoanAdvisorPersonalInfo
from apps.executive.models.executive_models import ExecutivePersonalInfo
from apps.regional_sales_manager.models.regional_sales_manager_models import RegionalSalesManagerPersonalInfo
from apps.zonal_sales_manager.models.zonal_sales_manager_models import ZonalSalesManagerPersonalInfo
from apps.customer.models.customer_models import CustomerAppliedBanksModel



class SalesManagerPersonalInfoService:
    @staticmethod
    def get_personal_info(sales_manager_id):
        try:
            instance = NationalSalesManagerPersonalInfo.objects.get(national_sales_manager_id=sales_manager_id)
            try:
                serializer = GetSalesManagerPersonalInfoSerializer(instance)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                
                return {"status": "error", "message": serializer.errors}
        except NationalSalesManagerPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Sales manager not found"}
        except Exception as e:
            logger.error(f"Error getting sales manager info: {str(e)}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def update_personal_info(sales_manager_id, data, files=None):
        try:
            instance = NationalSalesManagerPersonalInfo.objects.get(national_sales_manager_id=sales_manager_id)
            
            if files and 'profile_photo_url' in files:
                instance.save_uploaded_photo(files['profile_photo_url'])
                
            serializer = SalesManagerPersonalInfoSerializer(instance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": serializer.data}
            return {"status": "error", "message": serializer.errors}
        except NationalSalesManagerPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Sales manager not found"}
        except Exception as e:
            logger.error(f"Error updating sales manager info: {str(e)}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_personal_info(sales_manager_id):
        try:
            instance = NationalSalesManagerPersonalInfo.objects.get(national_sales_manager_id=sales_manager_id)
            instance.delete()
            return {"status": "success", "message": "Sales manager deleted successfully"}
        except NationalSalesManagerPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Sales manager not found"}
        except Exception as e:
            logger.error(f"Error deleting sales manager: {str(e)}")
            return {"status": "error", "message": str(e)}



class SalesManagerDashboardCountService:
    """
    Service class to calculate total, weekly, product volume, product performance,
    and financial aggregates for a given Sales Manager within a date range.
    """

    APPROVED_STATUSES = [
        CustomerAppliedBanksModel.ApplicationStatus.APPROVED,
        CustomerAppliedBanksModel.ApplicationStatus.DISBURSED,
    ]

    # -------------------- Helpers --------------------

    @staticmethod
    def _parse_date(date_str: str, is_end: bool = False) -> datetime:
        if not date_str:
            return None
        parsed_date = parse_date(date_str)
        if not parsed_date:
            raise ValueError(f"Invalid date format: {date_str}. Use YYYY-MM-DD.")
        dt = datetime.combine(parsed_date, time.max if is_end else time.min)
        return timezone.make_aware(dt, timezone=timezone.get_current_timezone())

    @staticmethod
    def _get_sales_manager_locations(sales_manager_id: str, location_id: str = None) -> list:
        query = NationalSalesManagerWorkInfo.objects.filter(sales_manager_id=sales_manager_id)
        if location_id:
            query = query.filter(location_id=location_id)
        return list(query.values_list("location__location_name", flat=True).distinct())

    @staticmethod
    def _get_filtered_query(sales_manager_id, location_id, product_id):
        base_query = CustomerAppliedBanksModel.objects.all()

        if sales_manager_id:
            location_names = SalesManagerDashboardCountService._get_sales_manager_locations(
                sales_manager_id, location_id
            )
            if location_names:
                base_query = base_query.filter(application__residence_city__in=location_names)

        if product_id:
            base_query = base_query.filter(bank_product__product_id=product_id)

        return base_query

    @staticmethod
    def _get_total_counts(queryset):
        total_counts = queryset.values("application_status").annotate(count=Count("application_status"))
        response = {"new_enquiry": 0, "in_progress": 0, "approved": 0, "reject": 0}

        for item in total_counts:
            status, count = item["application_status"], item["count"]
            if status == CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY:
                response["new_enquiry"] = count
            elif status in SalesManagerDashboardCountService.APPROVED_STATUSES:
                response["approved"] += count
            elif status == CustomerAppliedBanksModel.ApplicationStatus.REJECT:
                response["reject"] = count
            else:
                response["in_progress"] += count

        return response

    @staticmethod
    def _get_financial_data(queryset):
        """
        New financial calculation:
        - new_enquiry = applied_amount for NEW_ENQUIRY
        - approved = applied_amount for APPROVED
        - disbursed = applied_amount for DISBURSED
        - in_progress = applied_amount for all other statuses
        """

        amounts = queryset.aggregate(
            new_enquiry=Sum(
                "applied_amount",
                filter=Q(application_status=CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY),
            ),
            approved=Sum(
                "applied_amount",
                filter=Q(application_status=CustomerAppliedBanksModel.ApplicationStatus.APPROVED),
            ),
            disbursed=Sum(
                "applied_amount",
                filter=Q(application_status=CustomerAppliedBanksModel.ApplicationStatus.DISBURSED),
            ),
            in_progress=Sum(
                "applied_amount",
                filter=~Q(
                    application_status__in=[
                        CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY,
                        CustomerAppliedBanksModel.ApplicationStatus.APPROVED,
                        CustomerAppliedBanksModel.ApplicationStatus.DISBURSED,
                        CustomerAppliedBanksModel.ApplicationStatus.REJECT,
                    ]
                ),
            ),
        )

        return {
            "total_new_enquiry_amount": amounts["new_enquiry"] or 0,
            "total_approved_amount": amounts["approved"] or 0,
            "total_disbursed_amount": amounts["disbursed"] or 0,
            "total_in_progress_amount": amounts["in_progress"] or 0,
        }

    @staticmethod
    def _get_weekly_report(queryset):
        weekly_counts = (
            queryset.annotate(week_start=TruncWeek("created_at"))
            .values("week_start", "application_status")
            .annotate(count=Count("application_status"))
            .order_by("week_start")
        )

        weekly_report = {}
        total_counts_per_week = {}

        for item in weekly_counts:
            week_start = item["week_start"].strftime("%Y-%m-%d")
            total_counts_per_week[week_start] = total_counts_per_week.get(week_start, 0) + item["count"]

        for item in weekly_counts:
            week_start = item["week_start"].strftime("%Y-%m-%d")
            status, count = item["application_status"], item["count"]

            if week_start not in weekly_report:
                weekly_report[week_start] = {
                    "new_enquiry": {"count": 0, "percentage": 0.0},
                    "in_progress": {"count": 0, "percentage": 0.0},
                    "approved": {"count": 0, "percentage": 0.0},
                    "reject": {"count": 0, "percentage": 0.0},
                }

            total_week_count = total_counts_per_week.get(week_start, 1)
            percentage = (count / total_week_count) * 100

            if status == CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY:
                weekly_report[week_start]["new_enquiry"] = {"count": count, "percentage": round(percentage, 2)}
            elif status in SalesManagerDashboardCountService.APPROVED_STATUSES:
                weekly_report[week_start]["approved"]["count"] += count
                weekly_report[week_start]["approved"]["percentage"] = round(
                    (weekly_report[week_start]["approved"]["count"] / total_week_count) * 100, 2
                )
            elif status == CustomerAppliedBanksModel.ApplicationStatus.REJECT:
                weekly_report[week_start]["reject"] = {"count": count, "percentage": round(percentage, 2)}
            else:
                weekly_report[week_start]["in_progress"]["count"] += count
                weekly_report[week_start]["in_progress"]["percentage"] = round(
                    (weekly_report[week_start]["in_progress"]["count"] / total_week_count) * 100, 2
                )

        return weekly_report

    @staticmethod
    def _get_product_volume(queryset):
        product_counts = queryset.values("bank_product__product_id").annotate(
            count=Count("bank_product__product_id")
        )
        product_volume = {}
        total_applications = queryset.count() or 1

        for item in product_counts:
            pid, count = item["bank_product__product_id"], item["count"]
            percentage = (count / total_applications) * 100
            try:
                product_name = AdminProductMasterModel.objects.get(product_id=pid).product_name
            except AdminProductMasterModel.DoesNotExist:
                product_name = f"Product {pid}"

            product_volume[pid] = {
                "product_name": product_name,
                "count": count,
                "percentage": round(percentage, 2),
            }

        return product_volume

    @staticmethod
    def _get_product_performance(base_query, current_query, current_start_dt):
        previous_query = base_query.filter(created_at__lt=current_start_dt)

        current_dict = {
            item["bank_product__product_id"]: item["count"]
            for item in current_query.values("bank_product__product_id").annotate(count=Count("bank_product__product_id"))
        }
        previous_dict = {
            item["bank_product__product_id"]: item["count"]
            for item in previous_query.values("bank_product__product_id").annotate(count=Count("bank_product__product_id"))
        }

        product_ids = set(current_dict.keys()) | set(previous_dict.keys())
        product_performance = {}

        for pid in product_ids:
            current_count, previous_count = current_dict.get(pid, 0), previous_dict.get(pid, 0)
            if current_count == 0 and previous_count == 0:
                growth_percentage = 0.0
            elif previous_count == 0:
                growth_percentage = 100.0 if current_count > 0 else 0.0
            else:
                growth_percentage = min(((current_count - previous_count) / previous_count * 100), 100.0)

            try:
                product_name = AdminProductMasterModel.objects.get(product_id=pid).product_name
            except AdminProductMasterModel.DoesNotExist:
                product_name = f"Product {pid}"

            product_performance[pid] = {
                "product_name": product_name,
                "current_count": current_count,
                "previous_count": previous_count,
                "growth_percentage": round(growth_percentage, 2),
            }

        return product_performance

    # -------------------- Main Service --------------------

    @staticmethod
    def get_application_status_counts(start_date=None, end_date=None, product_id=None, sales_manager_id=None, location_id=None):
        try:
            # Base query with filters
            base_query = SalesManagerDashboardCountService._get_filtered_query(sales_manager_id, location_id, product_id)

            # Date range (default = today)
            today = timezone.now().date()
            if not start_date and not end_date:
                start_date, end_date = today.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")

            current_start_dt = SalesManagerDashboardCountService._parse_date(start_date)
            current_end_dt = SalesManagerDashboardCountService._parse_date(end_date, is_end=True)

            current_query = base_query.filter(created_at__gte=current_start_dt, created_at__lte=current_end_dt)

            # Build response
            return {
                "status": "success",
                "data": {
                    "total_counts": SalesManagerDashboardCountService._get_total_counts(current_query),
                    "financial_data": SalesManagerDashboardCountService._get_financial_data(current_query),
                    "weekly_report": SalesManagerDashboardCountService._get_weekly_report(current_query),
                    "product_volume": SalesManagerDashboardCountService._get_product_volume(current_query),
                    "product_performance": SalesManagerDashboardCountService._get_product_performance(
                        base_query, current_query, current_start_dt
                    ),
                },
            }

        except ValueError as ve:
            return {"status": "error", "message": str(ve)}
        except Exception as e:
            return {"status": "error", "message": f"Unexpected error: {str(e)}"}



class NationalSalesManagerReportingEmployeesService:
    @staticmethod
    def _serialize_instance(obj):
        """
        Convert any model instance to dict, handling all FileField/ImageField dynamically.
        """
        data = model_to_dict(obj)
        for field in obj._meta.get_fields():
            if field.get_internal_type() in ['FileField', 'ImageField']:
                value = getattr(obj, field.name)
                data[field.name] = value.url if value else None
        return data

    @staticmethod
    def get_all_reporting_employees(national_manager_id):
        """
        Returns a list of all Zonal -> Regional -> Employees under this National Sales Manager
        Structure:
        [
            {
                "zonal_manager": {...},
                "regional_managers": [
                    {
                        "regional_manager": {...},
                        "team": {
                            "bank_coordinators": [...],
                            "credit_manager": [...],
                            "loan_advisor": [...],
                            "executive": [...],
                            "process_associate": [...]
                        }
                    }
                ]
            }
        ]
        """
        all_data = []

        zonal_managers = ZonalSalesManagerPersonalInfo.objects.filter(
            reporting_manager_id=national_manager_id
        )

        for zonal_manager in zonal_managers:
            zm_dict = NationalSalesManagerReportingEmployeesService._serialize_instance(zonal_manager)

            regional_managers = RegionalSalesManagerPersonalInfo.objects.filter(
                reporting_manager_id=zonal_manager.zonal_sales_manager_id
            )

            regional_data_list = []
            for regional_manager in regional_managers:
                rm_dict = NationalSalesManagerReportingEmployeesService._serialize_instance(regional_manager)

                # Team under this Regional Manager
                roles = {
                    "bank_coordinators": BankCoordinatorPersonalInfo,
                    "credit_manager": CreditManagerPersonalInfo,
                    "loan_advisor": LoanAdvisorPersonalInfo,
                    "executive": ExecutivePersonalInfo,
                    "process_associate": ProcessAssociatePersonalInfo,
                }

                team_data = {}
                for role_name, model in roles.items():
                    queryset = model.objects.filter(reporting_manager_id=regional_manager.regional_sales_manager_id)
                    team_data[role_name] = [
                        NationalSalesManagerReportingEmployeesService._serialize_instance(emp)
                        for emp in queryset
                    ]

                regional_data_list.append({
                    "regional_manager": rm_dict,
                    "team": team_data
                })

            all_data.append({
                "zonal_manager": zm_dict,
                "regional_managers": regional_data_list
            })

        return all_data