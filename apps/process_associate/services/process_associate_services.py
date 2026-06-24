
import inspect


import logging
from apps.process_associate.models.process_associate_models import ProcessAssociatePersonalInfo,ProcessAssociateWorkInfo
from apps.customer.models.customer_models import ApplicationStatusHistoryModel

from apps.process_associate.serializers.process_associate_serializers import (
    
    ProcessAssociatePersonalInfoSerializer,GetProcessAssociatePersonalInfoSerializer,
)
from apps.customer.models.customer_models import (
    CustomerAppliedBanksModel 
)


logger=logging.getLogger('process_associate')
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Count
from apps.admins.serializers.admin_serializers import GetLocationSerilaizer
from datetime import datetime, timedelta
from django.utils.dateparse import parse_date
from django.utils import timezone





        
class ProcessAssociatePersonalInfoService:
    @staticmethod
    def get_all_personal_infos():
        try:
            personal_infos = ProcessAssociatePersonalInfo.objects.all()
            try:
                serializer = GetProcessAssociatePersonalInfoSerializer(personal_infos, many=True)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except Exception as e:
            return {"status": "error", "message": "Error fetching personal infos"}

    @staticmethod
    def get_personal_info(associate_id):
        try:
            personal_info = ProcessAssociatePersonalInfo.objects.get(associate_id=associate_id)
            try:
                serializer = GetProcessAssociatePersonalInfoSerializer(personal_info)
                return {"status": "success", "data": serializer.data}
            except Exception as e:
                logger.error(
                    f"❌ Serialization error: {e} at line {inspect.currentframe().f_lineno}",
                    exc_info=True
                )
                return {"status": "error", "message": serializer.errors}
        except ProcessAssociatePersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Personal info not found"}
        except Exception as e:
            return {"status": "error", "message": "Error fetching personal info"}

    @staticmethod
    def create_personal_info(data):
        try:
            serializer = ProcessAssociatePersonalInfoSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetProcessAssociatePersonalInfoSerializer(serializer.instance).data}
            return {"status": "error", "message": serializer.errors}
        except Exception as e:
            return {"status": "error", "message": "Error creating personal info"}

    @staticmethod
    def update_personal_info(associate_id, data, files=None):
        try:
            associate_info = ProcessAssociatePersonalInfo.objects.get(associate_id=associate_id)
            print(data.copy(),'data in service')
            serializer_data = data.copy()
            if files and 'profile_photo_url' in files:
                serializer_data['profile_photo_url'] = files['profile_photo_url']
            serializer = ProcessAssociatePersonalInfoSerializer(associate_info, data=serializer_data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return {"status": "success", "data": GetProcessAssociatePersonalInfoSerializer(associate_info).data}
            else:
                return {"status": "error", "errors": serializer.errors}
        except ObjectDoesNotExist:
            return {"status": "error", "message": "Object not found"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_personal_info(associate_id):
        try:
            personal_info = ProcessAssociatePersonalInfo.objects.get(associate_id=associate_id)
            personal_info.delete()
            return {"status": "success", "message": "Personal info deleted successfully"}
        except ProcessAssociatePersonalInfo.DoesNotExist:
            return {"status": "error", "message": "Personal info not found"}
        except Exception as e:
            return {"status": "error", "message": "Error deleting personal info"}
        



class ProcessAssociateDashboardCountService:
    @staticmethod
    def return_empty_data():
       return  {
                    'ready_for_login': 0,
                    'in_progress': 0,
                    'approved': 0,
                    'reject': 0,
                    'personal_loan_value':0,
                    'home_loan_value':0,
                    'car_loan_value':0,
                    'business_loan_value':0,
                    'mortgage_loan_value':0,
                    'credit_card_value':0,
                    'education_loan_value':0,
                    'locations':[],
                    'financial_institutions':[]        
                    
                }
        
    @staticmethod
    def get_application_status_counts(associate_id=None, start_date=None, end_date=None, financial_institution_id=None, location_name=None):
        try:
        
            response_data = {}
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

            # Step 1: Validate associate_id and get assigned locations and financial institutions
            if not associate_id:
                logger.error("No associate_id provided")
                response_data = ProcessAssociateDashboardCountService.return_empty_data()
                return {'status': 'success', 'data': response_data}

            try:
                personal_info = ProcessAssociatePersonalInfo.objects.get(associate_id=associate_id)
                print(f"Associate personal info found: {personal_info}")

                work_info_qs = ProcessAssociateWorkInfo.objects.filter(
                    associate_id=personal_info
                ).select_related('location', 'financial_institution')

                # Get all assigned locations and financial institutions
                assigned_locations = []
                assigned_fin_insts = []
                
                for wi in work_info_qs:
                    if wi.location:
                        assigned_locations.append(wi.location.district_name.strip())
                    if wi.financial_institution:
                        assigned_fin_insts.append({
                            'id': str(wi.financial_institution.financial_institution_id),
                            'name': wi.financial_institution.bank_name
                        })

                assigned_location_names = list(set(assigned_locations))
                assigned_location_names=[loc.title() for loc in assigned_location_names]
                unique_fin_insts = {fi['id']: fi for fi in assigned_fin_insts}
                assigned_fin_insts = list(unique_fin_insts.values())
                assigned_fin_ids = [fi['id'] for fi in assigned_fin_insts]
                
                print(f"Assigned locations: {assigned_location_names}")
                print(f"Assigned financial institutions: {assigned_fin_insts}")
                
                if not assigned_location_names or not assigned_fin_ids:
                    logger.warning("No assigned locations or financial institutions found for associate")
                    response_data = ProcessAssociateDashboardCountService.return_empty_data()
                    response_data['locations'] = assigned_location_names
                    response_data['financial_institutions'] = assigned_fin_insts
                    return {'status': 'success', 'data': response_data}

            except ProcessAssociatePersonalInfo.DoesNotExist:
                logger.error(f"Associate with ID {associate_id} does not exist")
                response_data = ProcessAssociateDashboardCountService.return_empty_data()
                return {'status': 'success', 'data': response_data}

            # Step 2: Query for READY_FOR_LOGIN status directly from CustomerAppliedBanksModel
         
            ready_for_login_query = CustomerAppliedBanksModel.objects.filter(
                application_status=CustomerAppliedBanksModel.ApplicationStatus.READY_FOR_LOGIN,
                application__residence_city__in=assigned_location_names,
                bank_product__financial_institution__financial_institution_id__in=assigned_fin_ids
            )
            
            # Step 3: Query ApplicationStatusHistoryModel for other statuses
            
            history_query = ApplicationStatusHistoryModel.objects.filter(modified_by=associate_id)
            history_count = history_query.count()
            print(f"Found {history_count} history records for associate_id: {associate_id}")

            applied_loan_ids = history_query.values('applied_loan_id').distinct()
            applied_loan_ids_list = [item['applied_loan_id'] for item in applied_loan_ids if item['applied_loan_id'] is not None]
            print(f"Distinct applied_loan_ids: {applied_loan_ids_list}")

            # Step 4: Query CustomerAppliedBanksModel for other statuses, filtered by assigned locations and FIs
            if applied_loan_ids_list:
                main_query = CustomerAppliedBanksModel.objects.filter(
                    applied_loan_id__in=applied_loan_ids_list,
                    application__residence_city__in=assigned_location_names,
                    bank_product__financial_institution__financial_institution_id__in=assigned_fin_ids
                )
            else:
                main_query = CustomerAppliedBanksModel.objects.none()
            print(f"Found {main_query.count()} records in CustomerAppliedBanksModel before additional filters")

            # Step 5: Apply filters (location, financial institution, dates)
            combined_query = main_query
            if location_name:
                try:
                    loc_name = location_name.strip()
                    print(f"Applying location_name filter: {loc_name}")
                    combined_query = combined_query.filter(application__residence_city__iexact=loc_name)
                    ready_for_login_query = ready_for_login_query.filter(application__residence_city__iexact=loc_name)
                    print(f"Records after location_name filter: main={combined_query.count()}, ready_for_login={ready_for_login_query.count()}")
                except Exception as e:
                    logger.error(f"Error parsing location_name: {str(e)}")
                    return {'status': 'error', 'message': 'Invalid location_name format.'}

            if financial_institution_id:
                try:
                    fi_id = financial_institution_id
                    print(f"Applying financial_institution_id filter: {fi_id}")
                    combined_query = combined_query.filter(bank_product__financial_institution__financial_institution_id=fi_id)
                    ready_for_login_query = ready_for_login_query.filter(bank_product__financial_institution__financial_institution_id=fi_id)
                    print(f"Records after financial_institution_id filter: main={combined_query.count()}, ready_for_login={ready_for_login_query.count()}")
                except Exception as e:
                    logger.error(f"Error parsing financial_institution_id: {str(e)}")
                    return {'status': 'error', 'message': 'Invalid financial_institution_id format.'}

            if start_date:
                try:
                    start_date_obj = parse_date(start_date)
                    if not start_date_obj:
                        return {'status': 'error', 'message': 'Invalid start_date format. Use YYYY-MM-DD.'}
                    start_dt = datetime.combine(start_date_obj, datetime.min.time())
                    print(f"Applying start_date filter: {start_dt}")
                    combined_query = combined_query.filter(updated_at__gte=start_dt)
                    ready_for_login_query = ready_for_login_query.filter(updated_at__gte=start_dt)
                    print(f"Records after start_date filter: main={combined_query.count()}, ready_for_login={ready_for_login_query.count()}")
                except (ValueError, TypeError) as e:
                    logger.error(f"Error parsing start_date: {str(e)}")
                    return {'status': 'error', 'message': 'Invalid start_date format. Use YYYY-MM-DD.'}

            if end_date:
                try:
                    end_date_obj = parse_date(end_date)
                    if not end_date_obj:
                        return {'status': 'error', 'message': 'Invalid end_date format. Use YYYY-MM-DD.'}
                    end_dt = datetime.combine(end_date_obj, datetime.max.time())
                    print(f"Applying end_date filter: {end_dt}")
                    combined_query = combined_query.filter(updated_at__lte=end_dt)
                    ready_for_login_query = ready_for_login_query.filter(updated_at__lte=end_dt)
                    print(f"Records after end_date filter: main={combined_query.count()}, ready_for_login={ready_for_login_query.count()}")
                except (ValueError, TypeError) as e:
                    logger.error(f"Error parsing end_date: {str(e)}")
                    return {'status': 'error', 'message': 'Invalid end_date format. Use YYYY-MM-DD.'}

            # Step 6: Aggregate counts
            response_data = ProcessAssociateDashboardCountService.return_empty_data()
            response_data['locations'] = assigned_location_names
            response_data['financial_institutions'] = assigned_fin_insts
            response_data['in_progress'] = 0
            response_data['approved'] = 0

            # Process loan amounts for combined_query
            for i in combined_query:
                product_name = i.bank_product.product.product_name
                applied_amount = i.applied_amount or 0
                if product_name == 'Personal Loan':
                    response_data['personal_loan_value'] += applied_amount
                elif product_name == 'Home Loan':
                    response_data['home_loan_value'] += applied_amount
                elif product_name == 'Mortgage Loan':
                    response_data['mortgage_loan_value'] += applied_amount
                elif product_name == 'Education Loan':
                    response_data['education_loan_value'] += applied_amount
                elif product_name == 'Car Loan':
                    response_data['car_loan_value'] += applied_amount
                elif product_name == 'Business Loan':
                    response_data['business_loan_value'] += applied_amount
                else:
                    response_data['credit_card_value'] += applied_amount

            # Process loan amounts for ready_for_login_query
            for i in ready_for_login_query:
                product_name = i.bank_product.product.product_name
                applied_amount = i.applied_amount or 0
                if product_name == 'Personal Loan':
                    response_data['personal_loan_value'] += applied_amount
                elif product_name == 'Home Loan':
                    response_data['home_loan_value'] += applied_amount
                elif product_name == 'Mortgage Loan':
                    response_data['mortgage_loan_value'] += applied_amount
                elif product_name == 'Education Loan':
                    response_data['education_loan_value'] += applied_amount
                elif product_name == 'Car Loan':
                    response_data['car_loan_value'] += applied_amount
                elif product_name == 'Business Loan':
                    response_data['business_loan_value'] += applied_amount
                else:
                    response_data['credit_card_value'] += applied_amount

            # Aggregate status counts
            main_counts = combined_query.values('application_status').annotate(count=Count('application_status'))
            ready_for_login_count = ready_for_login_query.count()
            print(f"Aggregated main counts: {list(main_counts)}")
            print(f"READY_FOR_LOGIN count: {ready_for_login_count}")

            response_data['ready_for_login'] = ready_for_login_count

            for item in main_counts:
                status_value = item['application_status']
                count = item['count']
                print(f"Processing status: {status_value}, count: {count}")
                if status_value in in_progress_statuses:
                    response_data['in_progress'] += count
                elif status_value in approved_statuses:
                    response_data['approved'] += count
                elif status_value == CustomerAppliedBanksModel.ApplicationStatus.REJECT:
                    response_data['reject'] = count

            print(f"Final response data: {response_data}")
            return {'status': 'success', 'data': response_data}
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            return {'status': 'error', 'message': str(e)}
            
        
    # Step 5: Apply filters based on financial_institution_id parameter
                # if financial_institution_id and financial_institution_id != 'all':
                #     # Filter by specific financial institution AND its associated locations
                #     print(f"Filtering by specific financial institution: {financial_institution_id}")
                    
                #     # Get locations associated with this specific financial institution for this associate
                #     specific_fi_locations = []
                #     for wi in work_info_qs:
                #         if (wi.financial_institution and 
                #             str(wi.financial_institution.financial_institution_id) == financial_institution_id and
                #             wi.location):
                #             specific_fi_locations.append(wi.location.location_name.strip())
                    
                #     specific_fi_locations = list(set(specific_fi_locations))
                #     print(f"Locations for financial institution {financial_institution_id}: {specific_fi_locations}")
                    
                #     if specific_fi_locations:
                #         query = query.filter(
                #             bank_product__financial_institution__financial_institution_id=financial_institution_id,
                #             application__residence_city__in=specific_fi_locations
                #         )
                #     else:
                #         # If no specific locations found, just filter by financial institution
                #         query = query.filter(
                #             bank_product__financial_institution__financial_institution_id=financial_institution_id
                #         )
                    
                #     print(f"Records after specific financial institution filter: {query.count()}")
                
                # else:
                #     # Default: Filter by ALL assigned locations AND ALL assigned financial institutions
                #     print("Applying default filter: ALL assigned locations AND financial institutions")
                #     query = query.filter(
                #         application__residence_city__in=assigned_location_names,
                #         bank_product__financial_institution__financial_institution_id__in=assigned_fin_inst_ids
                #     )
                #     print(f"Records after default filter: {query.count()}")