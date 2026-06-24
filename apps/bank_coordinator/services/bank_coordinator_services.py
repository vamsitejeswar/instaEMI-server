
import inspect
from venv import logger

from django.db.models import Count
from datetime import datetime
from django.utils.dateparse import parse_date
from apps.admins.models.admin_models import AdminFinancialInstitutionModel
from apps.bank_coordinator.models.bank_coordinator_models import (
    BankCoordinatorPersonalInfo,
    BankCoordinatorWorkInfo
)

from apps.customer.models.customer_models import (
    ApplicationStatusHistoryModel,
    CustomerAppliedBanksModel
)
from django.conf import settings




from apps.bank_coordinator.serializers.bank_coordinator_serializer import (
    BankCoordinatorPersonalInfoSerializer, GetBankCoordinatorPersonalInfoSerializer,
)


from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Count, Sum  # Ensure Sum is imported

class BankCoordinatorDashboardCountService:
    @staticmethod
    def get_application_status_counts(coordinator_id=None, start_date=None, end_date=None):
        try:
            in_progress_statuses = [
                CustomerAppliedBanksModel.ApplicationStatus.DOCUMENTS_PENDING_FOR_LOGIN,
                CustomerAppliedBanksModel.ApplicationStatus.DOCUMENTS_PENDING_FROM_BANK,
                CustomerAppliedBanksModel.ApplicationStatus.VERIFICATION_IN_PROGRESS,
                CustomerAppliedBanksModel.ApplicationStatus.AGREEMENT,
                CustomerAppliedBanksModel.ApplicationStatus.FILE_LOGGED_IN_BANK,
            ]

            approved_statuses = [
                CustomerAppliedBanksModel.ApplicationStatus.APPROVED,
                CustomerAppliedBanksModel.ApplicationStatus.DISBURSED,
            ]
            # applications=CustomerApplicationsModel.objects.get(coordinator_id)
            # print('212',applications)
            # Step 1: Query ApplicationStatusHistoryModel for coordinator
            print(f"Querying ApplicationStatusHistoryModel for coordinator_id: {coordinator_id}")
            history_query = ApplicationStatusHistoryModel.objects.filter(modified_by=coordinator_id)
            history_count = history_query.count()
            print(f"Found {history_count} history records for coordinator_id: {coordinator_id}")

            # Step 2: Get distinct applied_loan_ids
            applied_loan_ids = history_query.values('applied_loan_id').distinct()
            applied_loan_ids_list = [item['applied_loan_id'] for item in applied_loan_ids if item['applied_loan_id'] is not None]
            print(f"Distinct applied_loan_ids: {applied_loan_ids_list}")

            if not applied_loan_ids_list:
                logger.warning("No applied_loan_ids found in ApplicationStatusHistoryModel")
                response_data = {
                    'new_enquiry': 0,
                    'new_enquiry_amount': 0,
                    'in_progress': 0,
                    'in_progress_amount': 0,
                    'approved': 0,
                    'approved_amount': 0,
                    'reject': 0,
                    'reject_amount': 0,
                    'overall_total_amount': 0,
                    'assigned_banks': []
                }
                return {
                    'status': 'success',
                    'data': response_data
                }

            # Step 3: Query CustomerAppliedBanksModel
            print(f"Querying CustomerAppliedBanksModel with applied_loan_ids: {applied_loan_ids_list}")
            query = CustomerAppliedBanksModel.objects.filter(applied_loan_id__in=applied_loan_ids_list)
            
            initial_count = query.count()
            print(f"Found {initial_count} records in CustomerAppliedBanksModel before additional filters")

            # Step 4: Apply coordinator's assigned locations and financial institutions
            try:
                if not coordinator_id:
                    raise BankCoordinatorPersonalInfo.DoesNotExist
                coordinator = BankCoordinatorPersonalInfo.objects.get(coordinator_id=coordinator_id)
                print(f"Coordinator found: {coordinator}")
                work_info_qs = BankCoordinatorWorkInfo.objects.filter(coordinator_id=coordinator).select_related('location', 'financial_institution')

                assigned_location_names = [
                    wi.location.district_name for wi in work_info_qs if wi.location is not None
                ]
                assigned_fin_inst_ids = [
                    wi.financial_institution.financial_institution_id for wi in work_info_qs if wi.financial_institution is not None
                ]
                print(f"Assigned locations: {assigned_location_names}")
                print(f"Assigned financial institutions: {assigned_fin_inst_ids}")

                # Fetch financial institution details (ID, name, and logo) for assigned banks
                assigned_banks = []
                if assigned_fin_inst_ids:
                    financial_institutions = AdminFinancialInstitutionModel.objects.filter(
                        financial_institution_id__in=assigned_fin_inst_ids,
                        status='active'  # Only include active financial institutions
                    ).values('financial_institution_id', 'bank_name', 'logo')
                    assigned_banks = [
                        {
                            'id': fi['financial_institution_id'],
                            'name': fi['bank_name'],
                            'logo': f"{settings.MEDIA_URL}{fi['logo']}" if fi['logo'] else None
                        }
                        for fi in financial_institutions
                    ]
                    print(f"Assigned banks: {assigned_banks}")

                if not assigned_location_names and not assigned_fin_inst_ids:
                    logger.warning("No assigned locations or financial institutions found for coordinator")
                    response_data = {
                        'new_enquiry': 0,
                        'new_enquiry_amount': 0,
                        'in_progress': 0,
                        'in_progress_amount': 0,
                        'approved': 0,
                        'approved_amount': 0,
                        'reject': 0,
                        'reject_amount': 0,
                        'overall_total_amount': 0,
                        'assigned_banks': []
                    }
                    return {
                        'status': 'success',
                        'data': response_data
                    }

                # if assigned_location_names:
                #     print(f"Filtering by residence_city: {query}")
                #     query = query.filter(application__residence_city__in=assigned_location_names)
                #     print(f"Records after location filter: {query}")

                if assigned_fin_inst_ids:
                    print(f"Filtering by financial_institution_ids: {assigned_fin_inst_ids}")
                    query = query.filter(
                        bank_product__financial_institution__financial_institution_id__in=assigned_fin_inst_ids
                    )
                    print(f"Records after financial institution filter: {query.count()}")

                query = query.distinct()
                print(f"Records after distinct: {query.count()}")
            except BankCoordinatorPersonalInfo.DoesNotExist:
                logger.error(f"Coordinator with ID {coordinator_id} does not exist")
                response_data = {
                    'new_enquiry': 0,
                    'new_enquiry_amount': 0,
                    'in_progress': 0,
                    'in_progress_amount': 0,
                    'approved': 0,
                    'approved_amount': 0,
                    'reject': 0,
                    'reject_amount': 0,
                    'overall_total_amount': 0,
                    'assigned_banks': []
                }
                return {
                    'status': 'success',
                    'data': response_data
                }

            # Step 5: Apply date filters
            if start_date:
                try:
                    start_date_obj = parse_date(start_date)
                    if not start_date_obj:
                        logger.error("Invalid start_date format")
                        return {'status': 'error', 'message': 'Invalid start_date format. Use YYYY-MM-DD.'}
                    start_dt = datetime.combine(start_date_obj, datetime.min.time())
                    print(f"Applying start_date filter: {start_dt}")
                    query = query.filter(updated_at__gte=start_dt)
                    print(f"Records after start_date filter: {query.count()}")
                except (ValueError, TypeError) as e:
                    logger.error(f"Error parsing start_date: {str(e)}")
                    return {'status': 'error', 'message': 'Invalid start_date format. Use YYYY-MM-DD.'}

            if end_date:
                try:
                    end_date_obj = parse_date(end_date)
                    if not end_date_obj:
                        logger.error("Invalid end_date format")
                        return {'status': 'error', 'message': 'Invalid end_date format. Use YYYY-MM-DD.'}
                    end_dt = datetime.combine(end_date_obj, datetime.max.time())
                    print(f"Applying end_date filter: {end_dt}")
                    query = query.filter(updated_at__lte=end_dt)
                    print(f"Records after end_date filter: {query.count()}")
                except (ValueError, TypeError) as e:
                    logger.error(f"Error parsing end_date: {str(e)}")
                    return {'status': 'error', 'message': 'Invalid end_date format. Use YYYY-MM-DD.'}

            # Step 6: Aggregate counts and sums
            counts_with_sums = query.values('application_status').annotate(
                count=Count('application_status'),
                total_amount=Sum('applied_amount')
            )
            print(f"Aggregated counts and sums: {list(counts_with_sums)}")

            # Compute overall total
            overall_total = query.aggregate(total_amount=Sum('applied_amount'))['total_amount'] or 0

            response_data = {
                'new_enquiry': 0,
                'new_enquiry_amount': 0,
                'in_progress': 0,
                'in_progress_amount': 0,
                'approved': 0,
                'approved_amount': 0,
                'reject': 0,
                'reject_amount': 0,
                'overall_total_amount': overall_total,
                'assigned_banks': assigned_banks
            }

            for item in counts_with_sums:
                status_value = item['application_status']
                count = item['count']
                amount = item['total_amount'] or 0
                print(f"Processing status: {status_value}, count: {count}, amount: {amount}")
                if status_value == CustomerAppliedBanksModel.ApplicationStatus.NEW_ENQUIRY:
                    response_data['new_enquiry'] = count
                    response_data['new_enquiry_amount'] = amount
                elif status_value in in_progress_statuses:
                    response_data['in_progress'] += count
                    response_data['in_progress_amount'] += amount
                elif status_value in approved_statuses:
                    response_data['approved'] += count
                    response_data['approved_amount'] += amount
                elif status_value == CustomerAppliedBanksModel.ApplicationStatus.REJECT:
                    response_data['reject'] = count
                    response_data['reject_amount'] = amount

            # print(f"Final response data: {response_data}")
            return {'status': 'success', 'data': response_data}
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return {'status': 'error', 'message': str(e)}



class BankCoordinatorPersonalInfoService:
    @staticmethod
    def get_all_personal_infos():
        try:
            personal_infos = BankCoordinatorPersonalInfo.objects.all()
            serializer = GetBankCoordinatorPersonalInfoSerializer(personal_infos, many=True, context={'request': None})
            return {"status": "success", "data": serializer.data}
        except Exception as e:
            print(f"[ERROR] Fetching personal infos: {e}")
            logger.error(f"[ERROR] fetching personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error fetching personal infos"}

    @staticmethod
    def get_personal_info(coordinator_id):
        try:
            personal_info = BankCoordinatorPersonalInfo.objects.get(coordinator_id=coordinator_id)
            
            try:
              
                serializer = GetBankCoordinatorPersonalInfoSerializer(personal_info, context={'request': None})
               
                return {"status": "success", "data": serializer.data}
            except Exception as e:
              
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except BankCoordinatorPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Personal info not found"}
        except Exception as e:
            print(f"[ERROR] Fetching personal info: {e}")
            logger.error(f"[ERROR] fetching personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error fetching personal info"}

    @staticmethod
    def create_personal_info(data):
        try:
            serializer = BankCoordinatorPersonalInfoSerializer(data=data, context={'request': None})
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetBankCoordinatorPersonalInfoSerializer(serializer.instance, context={'request': None}).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            print(f"[ERROR] Creating personal info: {e}")
            logger.error(f"[ERROR] creating personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error creating personal info"}

    @staticmethod
    def update_personal_info(coordinator_id, data, files=None):
        try:
            coordinator_info = BankCoordinatorPersonalInfo.objects.get(coordinator_id=coordinator_id)

            # Prepare serializer with context including request.FILES
            context = {'request': data.get('request')} if data.get('request') else {}
            serializer = BankCoordinatorPersonalInfoSerializer(
                coordinator_info,
                data=data,
                partial=True,
                context=context
            )

            if serializer.is_valid():
                serializer.save()
                # Serialize response with GetBankCoordinatorPersonalInfoSerializer
                response_serializer = GetBankCoordinatorPersonalInfoSerializer(coordinator_info, context=context)
                return {
                    "status": "success",
                    "data": response_serializer.data
                }
            else:
                return {"status": "error", "errors": serializer.errors}

        except ObjectDoesNotExist:
            return {"status": "error", "message": "Object not found"}
        except Exception as e:
            print(f"[ERROR] Updating personal info: {e}")
            logger.error(
                f"[ERROR] updating personal info: {str(e)} at line {inspect.currentframe().f_lineno}",
                exc_info=True
            )
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_personal_info(coordinator_id):
        try:
            personal_info = BankCoordinatorPersonalInfo.objects.get(coordinator_id=coordinator_id)
            personal_info.delete()
            return {"status": "success", "message": "Personal info deleted successfully"}
        except BankCoordinatorPersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Personal info not found"}
        except Exception as e:
            print(f"[ERROR] Deleting personal info: {e}")
            logger.error(f"[ERROR] Deleting personal info: {str(e)} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return {"status": "error", "message": "Error deleting personal info"}
