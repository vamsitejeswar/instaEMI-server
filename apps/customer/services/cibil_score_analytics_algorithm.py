import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import math
import warnings
import traceback
import json
from typing import Dict, Any, List, Tuple, Union
warnings.filterwarnings('ignore')
from sklearn.metrics import roc_auc_score, roc_curve

from datetime import datetime, date
from dateutil.relativedelta import relativedelta

# Replace Enums with dictionaries
RISK_TIERS = {
    "VHR": "Very High Risk",
    "HR": "High Risk",
    "MR": "Medium Risk",
    "LR": "Low Risk",
    "VLR": "Very Low Risk"
}

DPD_BUCKETS = {
    "CURRENT": "Current",
    "DPD_1_30": "1-30",
    "DPD_31_60": "31-60",
    "DPD_61_90": "61-90",
    "DPD_90_PLUS": "90+"
}

STRESS_SCENARIOS = {
    "RATE_RISE_25BPS": "Rate Rise 25bps",
    "RATE_RISE_50BPS": "Rate Rise 50bps", 
    "INCOME_SHOCK_20": "Income Shock -20%"
}

ACCOUNT_TYPES = {
    # CREDIT CARDS
    "CREDIT_CARD": "CREDIT_CARD",
    "CC": "CREDIT_CARD",
    "CREDIT": "CREDIT_CARD",
    "CARD": "CREDIT_CARD",
   
    # PERSONAL LOANS
    "PERSONAL_LOAN": "PERSONAL_LOAN",
    "PL": "PERSONAL_LOAN",
    "PERSONAL": "PERSONAL_LOAN",
    "UNSECURED_LOAN": "PERSONAL_LOAN",
   
    # AUTO LOANS
    "AUTO_LOAN": "AUTO_LOAN",
    "AL": "AUTO_LOAN",
    "AUTO": "AUTO_LOAN",
    "CAR_LOAN": "AUTO_LOAN",
    "VEHICLE_LOAN": "AUTO_LOAN",
   
    # HOME LOANS
    "HOME_LOAN": "HOME_LOAN",
    "HL": "HOME_LOAN",
    "HOME": "HOME_LOAN",
    "MORTGAGE": "HOME_LOAN",
    "HOUSING_LOAN": "HOME_LOAN",
    "PROPERTY_LOAN": "HOME_LOAN",
   
    # BUSINESS LOANS
    "BUSINESS_LOAN": "BUSINESS_LOAN",
    "BL": "BUSINESS_LOAN",
    "BUSINESS": "BUSINESS_LOAN",
    "COMMERCIAL_LOAN": "BUSINESS_LOAN",
   
    # EDUCATION LOANS
    "EDUCATION_LOAN": "EDUCATION_LOAN",
    "EL": "EDUCATION_LOAN",
    "EDUCATION": "EDUCATION_LOAN",
    "STUDENT_LOAN": "EDUCATION_LOAN",
   
    # CONSUMER LOANS
    "CONSUMER_LOAN": "CONSUMER_LOAN",
    "CL": "CONSUMER_LOAN",
    "CONSUMER": "CONSUMER_LOAN",
    "CONSUMER_DURABLE_LOAN": "CONSUMER_LOAN",
   
    # LOAN AGAINST PROPERTY
    "LAP": "LOAN_AGAINST_PROPERTY",
    "LOAN_AGAINST_PROPERTY": "LOAN_AGAINST_PROPERTY",
    "LAP_LOAN": "LOAN_AGAINST_PROPERTY",
   
    # LOAN AGAINST SECURITIES
    "LAS": "LOAN_AGAINST_SECURITIES",
    "LOAN_AGAINST_SECURITIES": "LOAN_AGAINST_SECURITIES",
    "SECURITY_LOAN": "LOAN_AGAINST_SECURITIES",
   
    # GOLD LOAN
    "GOLD_LOAN": "GOLD_LOAN",
    "GL": "GOLD_LOAN",
    "LOAN_AGAINST_GOLD": "GOLD_LOAN",
   
    # OVERDRAFT
    "OVERDRAFT": "OVERDRAFT",
    "OD": "OVERDRAFT",
    "CASH_CREDIT": "OVERDRAFT",
    "CC_OD": "OVERDRAFT",

    # REVOLVING CREDIT LINES  ✅ ADD THESE
    "REVOLVING_CREDIT": "REVOLVING_CREDIT",
    "LOC": "REVOLVING_CREDIT",

   
    # OTHERS
    "OTHER": "OTHER",
    "MISC": "OTHER",
    "MISCELLANEOUS": "OTHER",
    "UNKNOWN": "OTHER"
}

class CIBILRiskAnalyzer:
    """
    Comprehensive CIBIL Risk Analyzer implementing all 14 formula categories.
    Now fully JSON compatible and lightweight (no scikit-learn dependency).
    """
     
    def __init__(self, cibil_data: dict, debug: bool = True):
        self.debug = debug
        self._cibil_data = cibil_data
        self.api_results = {}
       
        # Parse accounts from JSON
        self._name = self._cibil_data.get("name"),
        self._gender = self._cibil_data.get("gender")
        self._accounts = self._parse_accounts_from_json(cibil_data.get('accounts', []))
        self._inquiries = cibil_data.get('inquiries', [])
        self._addresses = (cibil_data.get("addresses")or cibil_data.get("address_details")or [])
        self._monthly_income = cibil_data.get('monthly_income', 0)
        self._score_history = cibil_data.get('score_history', [])
        self._portfolio_data = cibil_data.get('portfolio_data', {})
        self._time_series_data = cibil_data.get('time_series_data', {})
        self._regional_data = cibil_data.get('regional_data', {})
        self._application_data = cibil_data.get('application_data', [])
        self._public_records = cibil_data.get('public_records', {})
        
        # Account categorization
        self.open_accounts = [acc for acc in self._accounts if self._get_account_attr(acc, 'status') == "ACTIVE"]
        self.closed_accounts = [acc for acc in self._accounts if self._get_account_attr(acc, 'status') == "CLOSED"]
        self.all_accounts = self._accounts
        # Financial calculations
        self.total_credit_limit = self._calculate_total_credit_limit()
        self.total_outstanding_balance = self._calculate_total_outstanding()
        self.total_outstanding = self.total_outstanding_balance
        self.unsecured_debt = self._calculate_unsecured_debt()
        # Derived properties
        self.score = cibil_data.get('cibil_score', 0)
        self.score_distribution = cibil_data.get('score_distribution', [])
        # self.dpd_frequency_rate = self.calculate_dpd_frequency_rate()
        # self.payment_consistency_score = self.calculate_payment_consistency_score()
        # New properties for extended formulas
        self.pincode_stats = self._calculate_pincode_stats()
        self.geographic_exposure = self._calculate_geographic_exposure()
        self.time_series_data = self._prepare_time_series()

    # ==================== DEPENDENCY-AWARE EXECUTION SYSTEM ====================


    def _execute_with_dependency_check(self, category: str, methods_config: List[Dict]) -> List[Dict[str, Any]]:
        """
        Execute methods with dependency checking.
        - Ensures 'category' is forwarded to _safe_execute correctly.
        - Verifies required args exist in context.
        - Prevents 'multiple values for the same argument' errors.
        """
        results: List[Dict[str, Any]] = []
        context = self._build_execution_context()

        for method_config in methods_config:
            method_name = method_config.get("name", "<unnamed>")
            method_func = method_config.get("func")
            required_args = method_config.get("required_args", [])
            optional_args = method_config.get("optional_args", {})

            # Defensive checks
            if method_func is None:
                results.append({
                    "method": method_name,
                    "category": category,
                    "status": "failed",
                    "reason": f"Method function for '{method_name}' not provided."
                })
                continue

            # -------------------------------------------------------------
            # UPDATED MISSING CHECK (expanded: treat 0 and "" as missing)
            # -------------------------------------------------------------
            missing = []
            for arg in required_args:
                val = context.get(arg)

                # Treat these as missing
                if (
                    val is None
                    or val == ""
                    or val == []
                    or val == {}
                    or val == 0
                ):
                    missing.append(arg)


            if missing:
                reason = (
                    f"'{method_name}' could not run because required input "
                    f"{', '.join(missing)} was not found or invalid in the provided data."
                )
                self._debug_log(f"[{category}] Skipping {method_name}: missing or invalid {missing}")

                results.append({
                    "method": method_name,
                    "category": category,
                    "status": "failed",
                    "reason": reason
                })
                continue
            # -------------------------------------------------------------
            # END UPDATED BLOCK
            # -------------------------------------------------------------

            # Build positional args
            args = [context[arg] for arg in required_args]

            # Build kwargs
            kwargs = {}
            for opt_name, default_val in optional_args.items():
                if opt_name in context and context.get(opt_name) is not None:
                    kwargs[opt_name] = context.get(opt_name)
                else:
                    kwargs[opt_name] = default_val

            # Remove duplicate kwargs
            for arg_name in required_args:
                if arg_name in kwargs:
                    kwargs.pop(arg_name)

            # Debug output
            self._debug_log(
                # f"[{category}] Executing {method_name} with args={required_args} "
                f"kwargs={list(kwargs.keys())}"
            )

            # Execute function safely
            try:
                exec_result = self._safe_execute(method_func, method_name, category, *args, **kwargs)
            except Exception as e:
                tb = traceback.format_exc()
                exec_result = {
                    "method": method_name,
                    "category": category,
                    "status": "failed",
                    "reason": f"Internal executor error: {str(e)}",
                    "traceback": tb
                }

            # Normalize result
            if isinstance(exec_result, dict):
                exec_result.setdefault("category", category)
                exec_result.setdefault("method", method_name)
            else:
                exec_result = {
                    "method": method_name,
                    "category": category,
                    "status": "failed",
                    "reason": f"Executor returned non-dict result for {method_name}"
                }

            results.append(exec_result)

        return results



    def _build_execution_context(self) -> Dict[str, Any]:
        """Build context with all available data for dependency checking"""
        return {
            "score": self.score,
            "score_distribution": self.score_distribution,
            "historical_scores": self._score_history,
            "open_accounts": self.open_accounts,
            "closed_accounts": self.closed_accounts,
            "all_accounts": self.all_accounts,
            "account": self.open_accounts[0] if self.open_accounts 
           else (self.all_accounts[0] if self.all_accounts else None),
            "inquiries": self._inquiries,
            "addresses": self._addresses,
            "monthly_income": self._monthly_income,
            "portfolio_data": self._portfolio_data,
            "time_series_data": self.time_series_data,
            "regional_data": self._regional_data,
            "application_data": self._application_data,
            "public_records": self._public_records,
            "pincode_stats": self.pincode_stats,
            "geographic_exposure": self.geographic_exposure,
            "total_credit_limit": self.total_credit_limit,
            "total_outstanding": self.total_outstanding,
            "unsecured_debt": self.unsecured_debt
        }

    def _safe_execute(self, func, method_name: str, category: str, *args, **kwargs) -> Dict[str, Any]:
        """Safely execute a function and capture results for API response"""
        try:
            result = func(*args, **kwargs)
            
            # Handle WoE/IV special case
            if (isinstance(result, tuple) and len(result) == 2 and 
                isinstance(result[0], dict) and isinstance(result[1], (int, float))):
                result = {
                    "woe_buckets": result[0],
                    "iv_score": result[1]
                }
            
            # Handle tuple results
            if isinstance(result, tuple):
                if len(result) == 2:
                    result = {"value_1": result[0], "value_2": result[1]}
                elif len(result) == 3:
                    result = {"value_1": result[0], "value_2": result[1], "value_3": result[2]}
            
            return {
                "method": method_name,
                "status": "success",
                "value": result,
                "description": self._get_method_description(method_name)
            }
        except Exception as e:
            return {
                "method": method_name,
                "status": "failed",
                "reason": f"{method_name} failed because: {str(e)}",
                "description": self._get_method_description(method_name)
            }

    # ==================== ANALYTICS EXECUTORS WITH DEPENDENCY CHECKING ====================

    def _execute_risk_assessment(self) -> List[Dict[str, Any]]:
        methods_config = [
            {
                "func": self.calculate_score_percentile,
                "name": "calculate_score_percentile",
                "required_args": {
                    "score": self.score,
                    "score_distribution": self.score_distribution
                }
            },
            {
                "func": self.calculate_score_stability_index,
                "name": "calculate_score_stability_index",
                "required_args": {
                    "historical_scores": self._score_history
                }
            },
            {
                "func": self.calculate_dpd_frequency_rate,
                "name": "calculate_dpd_frequency_rate",
                "required_args": {
                    "all_accounts": self.all_accounts,
                    
                }
            },
            {
                "func": self.calculate_payment_consistency_score,
                "name": "calculate_payment_consistency_score",
                "required_args": ["account"]
            },
            {
                "func": self.calculate_recovery_speed_index,
                "name": "calculate_recovery_speed_index",
                    "required_args": ["account"]
            }
        ]

        return self._execute_with_dependency_check("risk_assessment", methods_config)


    def _execute_credit_utilization(self) -> List[Dict[str, Any]]:
        """Execute all credit utilization formulas with dependency checking"""
        methods_config = [
            {
                "func": self.calculate_overall_utilization_rate,
                "name": "calculate_overall_utilization_rate",
                "required_args": ["open_accounts"]
            },
            {
                "func": self.calculate_per_account_utilization,
                "name": "calculate_per_account_utilization",
                "required_args": ["all_accounts"]
            },
            {
                "func": self.calculate_utilization_velocity,
                "name": "calculate_utilization_velocity",
                "required_args": ["all_accounts"],
                "optional_args": {"period_months": 6}
            },
            {
                "func": self.calculate_unsecured_debt_ratio,
                "name": "calculate_unsecured_debt_ratio",
                "required_args": ["unsecured_debt", "total_outstanding"]
            },
            {
                "func": self.calculate_account_opening_rate,
                "name": "calculate_account_opening_rate", 
                "required_args": ["open_accounts"]
            }
        ]
        return self._execute_with_dependency_check("credit_utilization", methods_config)

    def _execute_credit_profile(self) -> List[Dict[str, Any]]:
        """Execute all credit profile formulas with dependency checking"""
        methods_config = [
            {
                "func": self.calculate_credit_history_length,
                "name": "calculate_credit_history_length",
                "required_args": ["all_accounts"]
            },
            {
                "func": self.calculate_average_account_age,
                "name": "calculate_average_account_age",
                "required_args": ["open_accounts"]
            },
            {
                "func": self.calculate_product_diversity_score,
                "name": "calculate_product_diversity_score",
                "required_args": ["all_accounts"]
            },
            {
                "func": self.calculate_lender_concentration_index,
                "name": "calculate_lender_concentration_index",
                "required_args": ["all_accounts", "total_outstanding"]
            }
        ]
        return self._execute_with_dependency_check("credit_profile", methods_config)

    def _execute_behavioral_analytics(self) -> List[Dict[str, Any]]:
        """Execute all behavioral analytics formulas with dependency checking"""
        methods_config = [
            {
                "func": self.calculate_inquiry_to_account_conversion_rate,
                "name": "calculate_inquiry_to_account_conversion_rate",
                "required_args": ["inquiries", "open_accounts"]
            },
            {
                "func": self.calculate_prepayment_rate,
                "name": "calculate_prepayment_rate",
                "required_args": [
                    "closed_accounts",
                    "tenure_original",
                    "tenure_actual",
                    "closure_reason"
                ]
            }

        ]
        return self._execute_with_dependency_check("behavioral_analytics", methods_config)

    def _execute_early_warning(self) -> List[Dict[str, Any]]:
        """Execute all early warning formulas with dependency checking"""
        methods_config = [
            {
                "func": self.calculate_credit_stress_index,
                "name": "calculate_credit_stress_index",
                "required_args": ["open_accounts", "inquiries", "score_history", "report_date"],
                "optional_args": {}
            }
        ]
        return self._execute_with_dependency_check("early_warning", methods_config)

    def _execute_fraud_detection(self) -> List[Dict[str, Any]]:
        """Execute all fraud detection formulas with dependency checking"""
        methods_config = [
            {
                "func": self.calculate_address_stability_score,
                "name": "calculate_address_stability_score",
                "required_args": ["addresses"]
            },
            {
                "func": self.calculate_synthetic_identity_risk_score,
                "name": "calculate_synthetic_identity_risk_score",
                "required_args": ["all_accounts", "addresses", "inquiries"]
            },
            {
                "func": self.calculate_bust_out_risk_score,
                "name": "calculate_bust_out_risk_score",
                "required_args": ["open_accounts","inquiries"]
            }
        ]
        return self._execute_with_dependency_check("fraud_detection", methods_config)

    def _execute_segmentation(self) -> List[Dict[str, Any]]:
        """Execute all segmentation formulas with dependency checking"""
        methods_config = [
            {
                "func": self.assign_risk_tier,
                "name": "assign_risk_tier",
                "required_args": ["all_accounts", "score"],
                "optional_args": {"foir": 0.0, "suit_filed": False}
            },
            {
                "func": self.calculate_cross_sell_opportunity_score,
                "name": "calculate_cross_sell_opportunity_score",
                "required_args": ["all_accounts", "score", "monthly_income"]
            }
        ]
        return self._execute_with_dependency_check("segmentation", methods_config)

    def _execute_predictive_analytics(self) -> List[Dict[str, Any]]:
        """Execute all predictive analytics formulas with dependency checking"""
        methods_config = [
            {
                "func": self.predict_delinquency_probability,
                "name": "predict_delinquency_probability",
                "required_args": ["score", "open_accounts", "monthly_income"]
            },
            {
                "func": self.calculate_recommended_credit_limit,
                "name": "calculate_recommended_credit_limit",
                "required_args": ["monthly_income", "open_accounts", "score"],
                "optional_args": {"product_type": "CREDIT_CARD"}
            },
            {
                "func": self.calculate_customer_ltv,
                "name": "calculate_customer_ltv",
                "required_args": ["monthly_income", "open_accounts"],
                "optional_args": {"years": 3}
            },
            # {
            #     "func": self.calculate_roi_score,
            #     "name": "calculate_roi_score",
            #     "required_args": ["open_accounts"],
            #     "optional_args": {"apr": 0.15, "expected_loss_rate": None}
            # }
        ]
        return self._execute_with_dependency_check("predictive_analytics", methods_config)

    def _execute_stability_statistical(self) -> List[Dict[str, Any]]:
        """Execute all stability and statistical formulas with dependency checking"""
        
        methods_config = [
            # -------------------------------------------------------------
            # 9.1 PSI
            # -------------------------------------------------------------
            {
                "func": self.calculate_psi,
                "name": "calculate_psi",
                "required_args": ["portfolio_data"],
                "optional_args": {"expected_dist": None},
                "description": "Population Stability Index (PSI) measures distribution shift."
            },

            # -------------------------------------------------------------
            # 9.2 Roll Rate Matrix
            # -------------------------------------------------------------
            {
                "func": self.calculate_roll_rate_matrix,
                "name": "calculate_roll_rate_matrix",
                "required_args": ["portfolio_data"],
                "description": "Roll Rate Matrix tracks transitions between DPD buckets."
            },

            # -------------------------------------------------------------
            # 9.3 Gini Coefficient
            # -------------------------------------------------------------
            {
                "func": self.calculate_gini_coefficient,
                "name": "calculate_gini_coefficient",
                "required_args": ["portfolio_data"],
                "description": "Gini Coefficient measures model discriminatory power."
            },

            # -------------------------------------------------------------
            # 9.4 KS Statistic
            # -------------------------------------------------------------
            {
                "func": self.calculate_ks_statistic,
                "name": "calculate_ks_statistic",
                "required_args": ["portfolio_data"],
                "description": "KS Statistic identifies max separation between good/bad."
            },

            # -------------------------------------------------------------
            # 9.5 NEW → DPD Bucket Mapping
            # -------------------------------------------------------------
            {
                "func": self._execute_dpd_bucket_mapping,
                "name": "dpd_to_bucket",
                "required_args": ["portfolio_data"],
                "description": "Maps maximum DPD value to appropriate bucket category."
            },

            # -------------------------------------------------------------
            # 9.6 NEW → Vintage Analysis
            # -------------------------------------------------------------
            {
                "func": self.calculate_vintage_delinquency_rate,
                "name": "calculate_vintage_delinquency_rate",
                "required_args": ["portfolio_data"],
                "description": "Vintage Delinquency Rate for specified cohort."
            }
        ]

        return self._execute_with_dependency_check("stability_statistical", methods_config)


    def _execute_compliance_stability(self) -> List[Dict[str, Any]]:
        """Execute all compliance stability formulas with dependency checking"""
        methods_config = [
            {
                "func": self.calculate_adverse_action_rate,
                "name": "calculate_adverse_action_rate",
                "required_args": ["application_data"],
                "optional_args": {"segment_key": "product"}
            },
            {
                "func": self.calculate_csi,
                "name": "calculate_csi",
                "required_args": ["portfolio_data"],
                "optional_args": {"feature_key": "score"}
            }
        ]
        return self._execute_with_dependency_check("compliance_stability", methods_config)
    
    def _validate_account_fields(self, accounts, fields):
        missing = []
        for idx, acc in enumerate(accounts):
            for f in fields:
                if f not in acc or acc[f] is None:
                    missing.append((idx, f))
        return missing


    def _execute_income_capacity(self) -> List[Dict[str, Any]]:
        """Execute all income and capacity formulas with dependency checking"""
        methods_config = [
            {
                "func": self.calculate_foir,
                "name": "calculate_foir",
                "required_args": ["monthly_income", "open_accounts"],
                "optional_args": {"proposed_emi": 0.0}
            },
            {
                "func": self.calculate_imputed_income,
                "name": "calculate_imputed_income",
                "required_args": ["all_accounts", "sanctioned_amount", "credit_limit", "current_balance"]
            },

            {
                "func": self.calculate_dscr,
                "name": "calculate_dscr",
                "required_args": ["monthly_income", "open_accounts"]
            }
        ]
        
        # Add stress scenarios
        for scenario in ["RATE_RISE_25BPS", "RATE_RISE_50BPS", "INCOME_SHOCK_20"]:
            methods_config.append({
                "func": self.calculate_stressed_foir,
                "name": f"calculate_stressed_foir_{scenario}",
                "required_args": ["all_accounts", "monthly_income"],
                "optional_args": {"scenario": scenario}
            })
            
        return self._execute_with_dependency_check("income_capacity", methods_config)



    def _execute_geographic_analytics(self) -> List[Dict[str, Any]]:

        results = []

        # --------------------------------------------
        # 1️⃣ PINCODE STATS
        # --------------------------------------------
        if not hasattr(self, "_regional_data") or not self._regional_data:
            results.append({
                "method": "_calculate_pincode_stats",
                "status": "failed",
                "reason": "_regional_data missing",
                "category": "geographic_analytics",
            })

            # Also mark the next functions as failed/skipped
            results.append({
                "method": "_calculate_geographic_exposure",
                "status": "failed",
                "reason": "_regional_data missing",
                "category": "geographic_analytics",
            })
            results.append({
                "method": "calculate_geographic_hhi",
                "status": "skipped",
                "reason": "pincode_stats missing",
                "category": "geographic_analytics",
            })
            return results

        regional = self._regional_data.get("customers_by_pincode", {})

        # Step 1 Execution
        if not regional:
            results.append({
                "method": "_calculate_pincode_stats",
                "status": "failed",
                "reason": "customers_by_pincode empty",
                "category": "geographic_analytics",
            })

            results.append({
                "method": "_calculate_geographic_exposure",
                "status": "failed",
                "reason": "customers_by_pincode empty",
                "category": "geographic_analytics",
            })

            results.append({
                "method": "calculate_geographic_hhi",
                "status": "skipped",
                "reason": "pincode_stats empty",
                "category": "geographic_analytics",
            })
            return results

        # If valid → run pincode_stats
        pincode_stats = self._calculate_pincode_stats()
        if pincode_stats:
            results.append({
                "method": "_calculate_pincode_stats",
                "status": "success",
                "value": pincode_stats,
                "category": "geographic_analytics",
            })
        else:
            results.append({
                "method": "_calculate_pincode_stats",
                "status": "failed",
                "reason": "Could not compute pincode stats",
                "category": "geographic_analytics",
            })

        # --------------------------------------------
        # 2️⃣ GEOGRAPHIC EXPOSURE
        # --------------------------------------------
        geographic_exposure = self._calculate_geographic_exposure()

        if geographic_exposure.get("pincode"):
            results.append({
                "method": "_calculate_geographic_exposure",
                "status": "success",
                "value": geographic_exposure,
                "category": "geographic_analytics",
            })
        else:
            results.append({
                "method": "_calculate_geographic_exposure",
                "status": "failed",
                "reason": "No exposure data available",
                "category": "geographic_analytics",
            })

        # --------------------------------------------
        # 3️⃣ GEOGRAPHIC HHI
        # --------------------------------------------
        if not geographic_exposure.get("pincode"):
            results.append({
                "method": "calculate_geographic_hhi",
                "status": "skipped",
                "reason": "No exposure. Cannot compute HHI",
                "category": "geographic_analytics",
            })
        else:
            hhi_value = self._calculate_geographic_hhi(geographic_exposure)
            results.append({
                "method": "calculate_geographic_hhi",
                "status": "success",
                "value": {
                    "value_1": hhi_value[0],
                    "value_2": hhi_value[1]
                },
                "category": "geographic_analytics",
            })

        # --------------------------------------------
        # 4️⃣ PINCODE RISK SCORES
        # --------------------------------------------
        if not pincode_stats:
            results.append({
                "method": "calculate_pincode_risk_score_*",
                "status": "skipped",
                "reason": "pincode_stats empty. Cannot compute risk scores.",
                "category": "geographic_analytics",
            })
            return results

        for pin in pincode_stats.keys():
            score = self._calculate_pincode_risk_score(pincode_stats, pin)
            results.append({
                "method": f"calculate_pincode_risk_score_{pin}",
                "status": "success",
                "value": score,
                "category": "geographic_analytics",
            })

        return results



    def _execute_time_series_analytics(self) -> Dict[str, Any]:

        ts = self._prepare_time_series()
        self.time_series_data = ts

        output = {
            "utilization": [],
            "balance": [],
            "score": [],
            "seasonality": {},
            "yoy_growth": {}
        }

        # REQUIRED FIELDS per series
        REQUIRED = {
            "utilization": ["monthly_utilization"],
            "balance": ["balance_trend"],
            "score": ["score_trend", "historical_scores"]
        }

        # =====================================================
        # 1 — VALIDATE EACH SERIES BEFORE RUNNING ANY FORMULA
        # =====================================================
        for key, series in ts.items():

            # ---- missing required fields → mark failure ----
            missing = []
            for r in REQUIRED.get(key, []):
                if not self._time_series_data.get(r) and not getattr(self, r, None):
                    missing.append(r)

            if missing:
                output[key] = [
                    {
                        "method": f"calculate_sma_{key}",
                        "status": "failed",
                        "reason": f"Missing required fields: {missing}",
                        "category": "time_series_analytics"
                    },
                    {
                        "method": f"calculate_ema_{key}",
                        "status": "failed",
                        "reason": f"Missing required fields: {missing}",
                        "category": "time_series_analytics"
                    },
                    {
                        "method": f"calculate_trend_{key}",
                        "status": "failed",
                        "reason": f"Missing required fields: {missing}",
                        "category": "time_series_analytics"
                    }
                ]
                continue

            # ---- empty series → fail all 3 ----
            if not series or len(series) == 0:
                output[key] = [
                    {
                        "method": f"calculate_sma_{key}",
                        "status": "failed",
                        "reason": f"No data for series '{key}'",
                        "category": "time_series_analytics"
                    },
                    {
                        "method": f"calculate_ema_{key}",
                        "status": "failed",
                        "reason": f"No data for series '{key}'",
                        "category": "time_series_analytics"
                    },
                    {
                        "method": f"calculate_trend_{key}",
                        "status": "failed",
                        "reason": f"No data for series '{key}'",
                        "category": "time_series_analytics"
                    }
                ]
                continue

            # ---- Not enough points for SMA/EMA ----
            if len(series) < 2:
                output[key] = [
                    {
                        "method": f"calculate_sma_{key}",
                        "status": "failed",
                        "reason": "Not enough data points (need ≥ 3)",
                        "category": "time_series_analytics"
                    },
                    {
                        "method": f"calculate_ema_{key}",
                        "status": "failed",
                        "reason": "Not enough data points (need ≥ 3)",
                        "category": "time_series_analytics"
                    },
                    {
                        "method": f"calculate_trend_{key}",
                        "status": "failed",
                        "reason": "Not enough data to compute trend",
                        "category": "time_series_analytics"
                    }
                ]
                continue

            # ---- VALID CASE → RUN NORMAL ----
            output[key].append(self._safe_execute(
                self.calculate_sma,
                f"calculate_sma_{key}",
                "time_series_analytics",
                series_key=key,
                period=3
            ))

            output[key].append(self._safe_execute(
                self.calculate_ema,
                f"calculate_ema_{key}",
                "time_series_analytics",
                series_key=key,
                period=3
            ))

            output[key].append(self._safe_execute(
                self.calculate_trend,
                f"calculate_trend_{key}",
                "time_series_analytics",
                series_key=key
            ))

        # =====================================================
        # 2 — SEASONALITY
        # =====================================================
        seasonal = self._time_series_data.get("seasonal_data", [])

        if not seasonal:
            output["seasonality"] = {
                "method": "calculate_seasonal_indices",
                "status": "failed",
                "reason": "seasonal_data missing or empty",
                "category": "time_series_analytics"
            }
        else:
            monthly_map = {m: [] for m in range(1, 13)}
            for i, v in enumerate(seasonal):
                month = (i % 12) + 1
                monthly_map[month].append(v)

            output["seasonality"] = self._safe_execute(
                self.calculate_seasonal_indices,
                "calculate_seasonal_indices",
                "time_series_analytics",
                monthly_map=monthly_map
            )

        # =====================================================
        # 3 — YOY GROWTH
        # =====================================================
        score_trend = self._time_series_data.get("score_trend", [])

        if not score_trend or len(score_trend) < 13:
            output["yoy_growth"] = {
                "method": "calculate_yoy_growth",
                "status": "failed",
                "reason": "Not enough score_trend data for YoY Growth (need 13+ months)",
                "category": "time_series_analytics"
            }
        else:
            output["yoy_growth"] = self._safe_execute(
                self.calculate_yoy_growth,
                "calculate_yoy_growth",
                "time_series_analytics",
                current=score_trend[-1],
                previous=score_trend[-13]
            )

        return output



    def _execute_mathematical_modeling(self) -> List[Dict[str, Any]]:
        """
        Execute mathematical modeling formulas with dependency checking
        (converted to the same pattern as _execute_compliance_stability)
        """

        methods_config = [
            {
                "func": self.calculate_woe_iv,
                "name": "calculate_woe_iv",
                "required_args": ["portfolio_data"],
                "optional_args": {"bins": 10, "verbose": False}
            },
            {
                "func": self.calculate_custom_scorecard,
                "name": "calculate_custom_scorecard",
                "required_args": ["portfolio_data"],
                "optional_args": {
                    "base_score": 600,
                    "factor": 20 / math.log(2),
                    "verbose": False
                }
            },
            {
                "func": self.calculate_ensemble_score,
                "name": "calculate_ensemble_score",
                "required_args": ["score", "open_accounts"],
                "optional_args": {"weights": None, "verbose": False}
            },
            {
                "func": self.normalize_score,
                "name": "normalize_score_minmax",
                "required_args": ["score"],
                "optional_args": {
                    "method": "MIN_MAX",
                    "range_min": 300,
                    "range_max": 900
                }
            },
            {
                "func": self.normalize_score,
                "name": "normalize_score_zscore",
                "required_args": ["score", "zscore_mean", "zscore_std"],
                "optional_args": {
                    "method": "Z"
                }
            },
            {
                "func": self.normalize_score,
                "name": "normalize_score_range_scaling",
                "required_args": ["score"],
                "optional_args": {
                    "method": "MIN_MAX",
                    "range_min": 0,
                    "range_max": 100
                }
            }
        ]

        # --------------------------
        # Precompute Z-score stats
        # --------------------------
        pdata = self._build_execution_context().get("portfolio_data", {})

        if pdata and pdata.get("actual_scores"):
            arr = pdata["actual_scores"]
            mean = sum(arr) / len(arr)
            std = (sum((x - mean) ** 2 for x in arr) / len(arr)) ** 0.5
        else:
            mean, std = 0, 1

        # inject into self context so dependency checker can pick them up
        self.zscore_mean = mean
        self.zscore_std = std

        return self._execute_with_dependency_check("mathematical_modeling", methods_config)



    # ==================== API RESPONSE GENERATION ====================

    def generate_api_response(self) -> Dict[str, Any]:
        """Generate comprehensive API response with all analytics"""
        api_response = {
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "customer_id": self._cibil_data.get('customer_id', 'Unknown'),
            "cibil_score": self.score,
            "name":self._name,
            "gender":self._gender,
            "analytics": {}
        }
       
        # Run all analytics categories
        self._execute_all_analytics(api_response)
       
        return api_response

    def _execute_all_analytics(self, api_response: Dict[str, Any]):
        """Execute all analytics categories and store results"""
        analytics_categories = [
            ("risk_assessment", self._execute_risk_assessment),
            ("credit_utilization", self._execute_credit_utilization),
            ("credit_profile", self._execute_credit_profile),
            ("behavioral_analytics", self._execute_behavioral_analytics),
            ("early_warning", self._execute_early_warning),
            ("fraud_detection", self._execute_fraud_detection),
            ("segmentation", self._execute_segmentation),
            ("predictive_analytics", self._execute_predictive_analytics),
            ("stability_statistical", self._execute_stability_statistical),
            ("compliance_stability", self._execute_compliance_stability),
            ("income_capacity", self._execute_income_capacity),
            ("geographic_analytics", self._execute_geographic_analytics),
            ("time_series_analytics", self._execute_time_series_analytics),
            ("mathematical_modeling", self._execute_mathematical_modeling)
        ]
       
        for category_name, executor_func in analytics_categories:
            api_response["analytics"][category_name] = executor_func()

    # ==================== ALL YOUR ORIGINAL METHODS CONTINUE BELOW ====================
    # [ALL YOUR EXISTING METHODS REMAIN EXACTLY THE SAME - I'M INCLUDING THEM FOR COMPLETENESS]

    def _safe_float(self, v):
        if v in [None, "", "None", "None", "None"]:
            return 0.0
        try:
            return float(v)
        except:
            return 0.0
       
    def _safe_int(self, v):
        if v in [None, "", "None", "None", "None"]:
            return 0
        try:
            return int(float(v))
        except:
            return 0

    def _parse_accounts_from_json(self, accounts_json: list) -> list:
        """Convert JSON accounts to standardized dict format"""
        parsed_accounts = []
        for acc in accounts_json:
            parsed_account = {
                'account_number': acc.get('account_number', ''),
                'account_type': self._parse_account_type(acc.get('account_type', '')),
                'opening_date': self._parse_date(acc.get('opening_date')or acc.get('date_opened')),
                'credit_limit': self._safe_float(acc.get('credit_limit', 0)),
                'current_balance': self._safe_float(acc.get('current_balance')),
                'payment_status': acc.get('payment_status', ''),
                'lender_name': acc.get('member_name', ''),
                'last_payment_date': self._parse_date(acc.get('last_payment_date')),
                'delinquency_history': [self._parse_date(d) for d in acc.get('delinquency_history', [])],
                'high_credit': self._safe_float(acc.get('high_credit', 0)),
                'payment_history': acc.get('payment_history', []),
                'overdue_amount': self._safe_float(acc.get('overdue_amount', 0)),
                'written_off_amount': self._safe_float(acc.get('written_off_amount', 0)),
                'settled_amount': self._safe_float(acc.get('settled_amount', 0)),
                'dpd_history': [int(d) for d in acc.get('dpd_history', [])],
                'tenure_original': self._safe_int(acc.get('tenure_original', 0)),
                'tenure_actual': self._safe_int(acc.get('tenure_actual', 0)),
                'closure_reason': acc.get('closure_reason', ''),
                'status': acc.get('status', ''),
                'interest_rate': self._safe_float(acc.get('interest_rate', 0)),
                'remaining_tenure_months': self._safe_int(acc.get('remaining_tenure_months', 0)),
                'sanctioned_amount': self._safe_float(acc.get('sanctioned_amount', 0)),
                'emi_amount': self._safe_float(acc.get('emi_amount', 0)),
                'date_closed': self._parse_date(acc.get('date_closed'))
            }
            parsed_accounts.append(parsed_account)
        return parsed_accounts

    def _parse_account_type(self, raw_type: str) -> str:
        """
        Clean and normalize account types into standard categories.
        """

        if not raw_type:
            return "OTHER"

        t = raw_type.upper().replace("-", " ").replace("_", " ").strip()

        # Unsecured Loans
        unsecured_map = {
            "CREDIT CARD": "CREDIT_CARD",
            "CREDIT": "CREDIT_CARD",
            "PERSONAL LOAN": "PERSONAL_LOAN",
            "PL": "PERSONAL_LOAN",
            "CONSUMER LOAN": "CONSUMER_LOAN",
            "CONSUMER DURABLE": "CONSUMER_LOAN",
            "SALARY LOAN": "PERSONAL_LOAN",
            "EDUCATION LOAN": "EDUCATION_LOAN",
            "REVOLVING CREDIT": "REVOLVING_CREDIT",
            "OVERDRAFT": "REVOLVING_CREDIT"
        }

        # Secured Loans
        secured_map = {
            "HOME LOAN": "HOME_LOAN",
            "HL": "HOME_LOAN",
            "AUTO LOAN": "AUTO_LOAN",
            "CAR LOAN": "AUTO_LOAN",
            "VEHICLE LOAN": "AUTO_LOAN",
            "MORTGAGE": "PROPERTY_LOAN",
            "LAP": "PROPERTY_LOAN",
            "LOAN AGAINST PROPERTY": "PROPERTY_LOAN",
            "GOLD LOAN": "GOLD_LOAN",
            "BUSINESS LOAN": "BUSINESS_LOAN",
            "COMMERCIAL LOAN": "BUSINESS_LOAN",
            "MACHINERY LOAN": "BUSINESS_LOAN"
        }

        # Match unsecured
        for key, val in unsecured_map.items():
            if key in t:
                return val

        # Match secured
        for key, val in secured_map.items():
            if key in t:
                return val

        # Fallback
        return "OTHER"





    def _parse_date(self, date_str: str) -> datetime:
        """Parse date from string (multiple formats)"""
        if not date_str:
            return None
        try:
            # Try different date formats
            for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%Y-%m-%d %H:%M:%S']:
                try:
                    return datetime.strptime(str(date_str), fmt)
                except ValueError:
                    continue
            # If none work, return current date
            return datetime.now()
        except (ValueError, TypeError):
            return datetime.now()

    def _get_account_attr(self, account, attr, default=None):
        """Universal safe accessor — works for dict + object"""
        if account is None:
            return default
        # object attribute
        if hasattr(account, attr):
            val = getattr(account, attr)
            return val if val is not None else default
        # dict
        if isinstance(account, dict):
            return account.get(attr, default)
        return default

    def _get_account_type(self, account):
        """Universal account type getter"""
        # object
        if hasattr(account, "account_type"):
            return account.account_type
        # dict
        if isinstance(account, dict):
            return account.get("account_type", "OTHER")
        return "OTHER"

    def _parse_amount(self, amount_str: str) -> float:
        """Parse amount string like '₹1,23,456' to float."""
        if not amount_str or amount_str.strip() == '':
            return 0.0
        try:
            # Remove currency symbol and commas
            cleaned = str(amount_str).replace('₹', '').replace(',', '').strip()
            return float(cleaned) if cleaned else 0.0
        except (ValueError, TypeError):
            return 0.0
        
    

    # ==================== CORE CALCULATION METHODS ====================

    def _calculate_total_credit_limit(self) -> float:
        """Calculate total credit limit from all open accounts."""
        total = 0.0
        for acc in self.open_accounts:
            credit_limit = self._get_account_attr(acc, 'credit_limit', 0)
            sanctioned_amount = self._get_account_attr(acc, 'sanctioned_amount', 0)
            if credit_limit > 0:
                total += credit_limit
            else:
                total += sanctioned_amount
        return total

    def _calculate_total_outstanding(self) -> float:
        """Calculate total outstanding balance from all open accounts."""
        total = 0.0
        for acc in self.all_accounts:
            total += self._get_account_attr(acc, 'current_balance', 0)
        return total
   
    def debug_unsecured_debt_issue(self):
        """Debug why unsecured debt ratio is over 100%"""
        print(f"🔍 DEBUGGING UNSECURED DEBT ISSUE:")
        print(f"======================================")
       
        # Calculate manually to verify
        unsecured_types = ["CREDIT_CARD", "PERSONAL_LOAN"]
        manual_unsecured = 0.0
        manual_total = 0.0
       
        print(f"📊 ANALYZING {len(self.all_accounts)} ACCOUNTS:")
       
        for i, acc in enumerate(self.all_accounts):
            acc_type = self._get_account_type(acc)
            balance = self._get_account_attr(acc, 'current_balance', 0)
            status = self._get_account_attr(acc, 'status', 'UNKNOWN')
           
            manual_total += balance
           
            if acc_type in unsecured_types:
                manual_unsecured += balance
                marker = "🔴 UNSECURED"
            else:
                marker = "🔵 SECURED/OTHER"
           
            print(f" {i:2d}. {acc_type:15} {status:8} ₹{balance:9,.0f} {marker}")
       
        print(f"======================================")
        print(f"📈 CALCULATION RESULTS:")
        print(f" Manual Total Balance: ₹{manual_total:,.0f}")
        print(f" Manual Unsecured Debt: ₹{manual_unsecured:,.0f}")
        print(f" Manual Ratio: {(manual_unsecured/manual_total)*100:.2f}%")
        print(f" Current Total Balance: ₹{self.total_outstanding_balance:,.0f}")
        print(f" Current Unsecured Debt: ₹{self.unsecured_debt:,.0f}")
        print(f" Current Ratio: {(self.unsecured_debt/self.total_outstanding_balance)*100:.2f}%")
       
        # Check for discrepancy
        if manual_total != self.total_outstanding_balance:
            print(f"🚨 DISCREPANCY: Total balance mismatch!")
            print(f" Manual: ₹{manual_total:,.0f} vs Current: ₹{self.total_outstanding_balance:,.0f}")
       
        return manual_unsecured, manual_total

    def _calculate_unsecured_debt(self) -> float:
        """
        Calculate unsecured debt:
        - CREDIT_CARD
        - PERSONAL_LOAN
        - CONSUMER_LOAN
        - EDUCATION_LOAN
        - REVOLVING_CREDIT
        """

        unsecured_types = {
            "CREDIT_CARD",
            "PERSONAL_LOAN",
            "CONSUMER_LOAN",
            "EDUCATION_LOAN",
            "REVOLVING_CREDIT"
        }

        total = 0.0

        for acc in self.all_accounts:
            acc_type = self._get_account_type(acc)
            if acc_type in unsecured_types:
                total += self._get_account_attr(acc, "current_balance", 0)

        return total



    def _get_dpd_history(self, account: dict, period_months: int = 24) -> list:
        """Extract DPD history from account - MUST MATCH FIRST SERVICE EXACTLY"""
       
        dpd_history = account.get('dpd_history', [])
        # print(f"DEBUG: Using dpd_history: {dpd_history}")
       
        if not dpd_history:
            return [0] * min(period_months, 6)
       
        result = dpd_history[-period_months:] if len(dpd_history) > period_months else dpd_history
        # print(f"DEBUG: Final DPD history for calculation: {result}")
        return result

    def _validate_data(self) -> None:
        """Validate input CIBIL data."""
        if not self._accounts:
            raise ValueError("No accounts found in CIBIL data.")
        if self._monthly_income < 0:
            raise ValueError("Monthly income cannot be negative.")
       
    def calculate_dscr(self) -> float:
        """
        Formula: DSCR = Total Income / Total EMI Obligations
        Returns:
            float: Debt Service Coverage Ratio (rounded to 2 decimals)
        Data Mapping:
            income sources from self._financial_data or self._regional_data
            EMIs from self.open_accounts (current_balance or emi field)
        """
        # Check if income data exists
        total_income = 0.0
        if hasattr(self, "_financial_data") and self._financial_data:
            total_income = self._financial_data.get("monthly_income", 0.0)
        elif hasattr(self, "_regional_data") and self._regional_data:
            total_income = self._regional_data.get("avg_income", 0.0)
        else:
            print("⚠️ Warning: No income data found for DSCR. Returning 0.0.")
            return 0.0
        # Check if EMI data exists
        total_emi = 0.0
        if hasattr(self, "open_accounts") and self.open_accounts:
            for acc in self.open_accounts:
                emi = acc.get("emi", 0.0) if isinstance(acc, dict) else getattr(acc, "emi", 0.0)
                total_emi += emi
        else:
            print("⚠️ Warning: No open account data for EMI. Returning 0.0.")
            return 0.0
        if total_emi <= 0:
            print("⚠️ Warning: Total EMI is 0 or invalid. DSCR cannot be computed.")
            return 0.0
        dscr = total_income / total_emi
        print(f"✅ DSCR Calculated: Total Income ₹{total_income:,.2f} / Total EMI ₹{total_emi:,.2f} = {dscr:.2f}")
        return round(dscr, 2)

    def _debug_log(self, message: str):
        """Print debug messages only when debugging is enabled."""
        if self.debug:
            print(message, flush=True)



    # ==================== RISK ASSESSMENT FORMULAS (1) ====================

    def calculate_score_percentile(self, score: int, score_distribution: list = None) -> float:
        """
        Formula 1.1: Score Percentile = (Number of customers with score ≤ current score / Total customers) × 100
        """
        print(f"Input: Current CIBIL Score: {score}")
        print(f"Input: Score Distribution Size: {len(score_distribution) if score_distribution else 0}")
        if score_distribution is None:
            score_distribution = [np.random.randint(300, 900) for _ in range(1000)]
            self._debug_log(f"Using simulated score distribution (n={len(score_distribution)})")
        else:
            self._debug_log(f"Using provided score distribution (n={len(score_distribution)})")
        if not score_distribution:
            print("⚠️ Warning: No score distribution data available. Returning default percentile 50.0%")
            return 50.0
        scores_below = len([s for s in score_distribution if s <= score])
        percentile = (scores_below / len(score_distribution)) * 100
        return round(percentile, 2)

    def calculate_score_stability_index(self, historical_scores: list) -> float:
        """
        Formula 1.2: Score Stability Index = 1 - (CV / max_cv)
        """
        if not historical_scores:
            print("⚠️ Warning: No historical score data available. Returning stability index 1.0 (default).")
            return 1.0
        if len(historical_scores) < 2:
            print("⚠️ Warning: Insufficient historical scores (<2). Returning default stability index 1.0.")
            return 1.0
        mean_score = np.mean(historical_scores)
        std_dev = np.std(historical_scores)
        if mean_score == 0:
            print("⚠️ Warning: Mean of historical scores is 0. Returning stability index 0.0.")
            return 0.0
        cv = std_dev / mean_score
        stability = 1 - (cv / 2.0)
        return max(0, min(1, round(stability, 4)))


    def calculate_dpd_frequency_rate(self, all_accounts=None, period_months: int = 24):
            """ Supports FINAL CIBIL FORMAT: - ["Oct 2021: 0", "Sep 2021: XXX", ...]
            Follows screenshot rule: - Only numeric DPD > 0 counts - XXX ignored - Symbolic
            codes (SMA, SUB, DBT, LSS) ignored """
    
            accounts = all_accounts or self.all_accounts
            if not accounts:
                return {
                    "final_rate": "0.00%",
                    "individual_accounts": []
                }
    
            account_rates = []
            account_details = []   # store detailed results
    
            for acc in accounts:
                payment_history = acc.get("payment_history", [])
                if not payment_history:
                    continue
    
                relevant_history = payment_history[:period_months]
                numeric_values = []
    
                # Extract numeric DPD values
                for entry in relevant_history:
                    if isinstance(entry, str) and ":" in entry:
                        _, val = entry.split(":", 1)
                        val_str = val.strip().upper()
                    else:
                        val_str = str(entry).strip().upper()
    
                    if val_str in ("", "XXX", "--", "SMA", "DBT", "SUB", "LSS"):
                        continue
    
                    if val_str.isdigit():
                        numeric_values.append(int(val_str))
    
                if len(numeric_values) == 0:
                    continue
    
                months_with_dpd = sum(1 for x in numeric_values if x > 0)
                dpd_rate = months_with_dpd / len(numeric_values)
    
                account_rates.append(dpd_rate)
    
                # 🆕 Add lender, account type, account number
                account_details.append({
                    "account_number": acc.get("account_number", "Unknown"),
                    "lender_name": acc.get("lender_name")
                                    or acc.get("subscriber_name")
                                    or "Unknown",
                    "account_type": acc.get("account_type", "Unknown"),
                    "dpd_rate": round(dpd_rate * 100, 2),
                    "dpd_months": months_with_dpd,
                    "total_months": len(numeric_values)
                })
    
            if not account_rates:
                return {
                    "final_rate": "0.00%",
                    "individual_accounts": account_details
                }
    
            final_rate = sum(account_rates) / len(account_rates)
            percentage = final_rate * 100
    
            return {
                "final_rate": f"{percentage:.2f}%",
                "individual_accounts": account_details
            }
    
    def calculate_payment_consistency_score(self, account: dict) -> float:
        """
        Calculates ONE final Payment Consistency Score across ALL accounts.
        NOTE:
            - Signature kept the same because executor passes `account`
            - `account` is ignored internally
        """

        if not self.all_accounts:
            return 0.0

        combined_dpd = []

        # Combine DPD values of ALL accounts
        for acc in self.all_accounts:
            payment_history = acc.get("payment_history", [])

            for entry in payment_history:
                if isinstance(entry, str) and ":" in entry:
                    _, val = entry.split(":", 1)
                    val_str = val.strip().upper()
                else:
                    val_str = str(entry).strip().upper()

                # Skip invalid values
                if val_str in ("", "XXX", "--"):
                    continue

                if val_str.isdigit():
                    combined_dpd.append(int(val_str))

        # No valid DPD found
        if not combined_dpd:
            return 0.0

        # Take last 24 months across all accounts
        combined_dpd = combined_dpd[:24]

        # Periods
        period_1 = combined_dpd[:6]       # last 6 months
        period_2 = combined_dpd[6:12]     # 7–12 months
        period_3 = combined_dpd[12:24]    # 13–24 months

        def ontime_rate(period):
            if not period:
                return 0.0
            return sum(1 for x in period if x == 0) / len(period)

        p1 = ontime_rate(period_1)
        p2 = ontime_rate(period_2)
        p3 = ontime_rate(period_3)

        # Weights
        weights = [0.50, 0.30, 0.20]
        periods = [period_1, period_2, period_3]
        rates = [p1, p2, p3]

        available_weights = []
        available_rates = []

        for w, p, r in zip(weights, periods, rates):
            if len(p) > 0:
                available_weights.append(w)
                available_rates.append(r)

        if not available_weights:
            return 0.0

        total_weight = sum(available_weights)
        normalized_weights = [w / total_weight for w in available_weights]

        # Weighted score × 100
        score = sum(w * r for w, r in zip(normalized_weights, available_rates)) * 100

        # return round(score, 2)
        return {
            "score": round(score, 2),
            "p1": round(p1 * 100, 2),   # last 6 months %
            "p2": round(p2 * 100, 2),   # months 7–12 %
            "p3": round(p3 * 100, 2),   # months 13–24 %
        }

    def calculate_payment_consistency_score_all(self) -> dict:
        """
        Formula 1.4 (Multi-bank): Weighted on-time payment rate
        """
        if not self.open_accounts:
            print("⚠️ Warning: No open accounts found for multi-bank consistency calculation.")
            return {}
        bank_scores = {}
        for account in self.open_accounts:
            dpd_history = self._get_dpd_history(account, 24)
            if not dpd_history:
                print(f"⚠️ Warning: No DPD data for bank {self._get_account_attr(account, 'lender_name', 'Unknown')}. Skipping.")
                continue
            periods = [dpd_history[:6], dpd_history[6:12], dpd_history[12:24]]
            weights = [0.50, 0.30, 0.20]
            def ontime_rate(period: list) -> float:
                return sum(1 for dpd in period if dpd == 0) / len(period) if period else 0.0
            rates = [ontime_rate(p) for p in periods]
            available = [(w, r) for w, r in zip(weights, rates) if len(periods[weights.index(w)]) > 0]
            if not available:
                print(f"⚠️ Warning: No valid periods for {self._get_account_attr(account, 'lender_name', 'Unknown')}. Skipping.")
                continue
            total_weight = sum(w for w, _ in available)
            normalized_weights = [w / total_weight for w, _ in available]
            score = sum(w * r * 100 for w, r in zip(normalized_weights, [r for _, r in available]))
            bank_name = self._get_account_attr(account, 'lender_name', 'Unknown')
            bank_scores.setdefault(bank_name, []).append(round(score, 2))
        return {bank: round(sum(scores) / len(scores), 2) for bank, scores in bank_scores.items()}

    def calculate_recovery_speed_index(self, account: dict) -> float:
        """
        Modified to calculate Recovery Speed Index for ALL accounts
        (not just one account).
        
        Returns:
            - Average RSI across all accounts
            - 0.0 if no delinquency episodes exist in the entire portfolio
        """

        all_accounts = self.all_accounts
        if not all_accounts:
            return 0.0

        portfolio_rsi_values = []

        # Process each account individually
        for acc in all_accounts:

            payment_history = acc.get("payment_history", [])
            if not payment_history:
                continue

            dpd_history_with_dates = []

            # ---------- CASE 1: Format "Oct 2021: 30" ----------
            if isinstance(payment_history[0], str) and ":" in payment_history[0]:
                for entry in payment_history:
                    if ":" not in entry:
                        continue

                    month_str, val = entry.split(":", 1)
                    val = val.strip().upper()

                    if val in ("", "XXX", "--"):
                        continue
                    if not val.isdigit():
                        continue

                    try:
                        parsed_date = datetime.strptime(month_str.strip(), "%b %Y").date()
                    except:
                        continue

                    dpd_history_with_dates.append((parsed_date, int(val)))

            # ---------- CASE 2: Format ["0","30","0"] ----------
            elif isinstance(payment_history[0], str) and payment_history[0].isdigit():
                today = date.today()

                for i, val in enumerate(payment_history):
                    if not val.isdigit():
                        continue

                    dpd = int(val)
                    synthetic_date = today - relativedelta(months=i)
                    dpd_history_with_dates.append((synthetic_date, dpd))

                dpd_history_with_dates.sort(key=lambda x: x[0])

            # ---------- CASE 3: Format [{"month":"Oct 2021","status":"30"}] ----------
            elif isinstance(payment_history[0], dict):
                for row in payment_history:
                    val = str(row.get("status", "")).upper()
                    month_str = row.get("month", "").strip()

                    if val in ("", "XXX", "--"):
                        continue
                    if not val.isdigit():
                        continue

                    try:
                        parsed_date = datetime.strptime(month_str, "%b %Y").date()
                    except:
                        continue

                    dpd_history_with_dates.append((parsed_date, int(val)))

            # If account has no valid dpd history → skip
            if not dpd_history_with_dates:
                continue

            dpd_history_with_dates.sort(key=lambda x: x[0])

            # ---------- Apply CIBIL Formula 1.5 ----------
            episodes = []
            in_delinquency = False
            episode_start = None

            for date_val, dpd in dpd_history_with_dates:

                if dpd > 0 and not in_delinquency:
                    in_delinquency = True
                    episode_start = date_val

                elif dpd == 0 and in_delinquency:
                    recovery_days = (date_val - episode_start).days
                    if recovery_days > 0:
                        episodes.append(recovery_days)
                    in_delinquency = False

            # If this account has episodes, compute its RSI
            if episodes:
                rsi_value = sum(episodes) / len(episodes)
                portfolio_rsi_values.append(rsi_value)

        # If NO account has recovery episodes
        if not portfolio_rsi_values:
            return 0.0

        # Average RSI across all accounts
        return round(sum(portfolio_rsi_values) / len(portfolio_rsi_values), 1)



    # ==================== CREDIT UTILIZATION FORMULAS (2) ====================

    def calculate_overall_utilization_rate(self, open_accounts: list = None, verbose: bool = False) -> float:
        """
        Formula 2.1: Overall Utilization Rate =
                    Total Outstanding Balance / Total Limit
        (Modified to include: CREDIT_CARD, OVERDRAFT, REVOLVING_CREDIT)
        """

        if not open_accounts:
            print("⚠️ No open accounts available for utilization rate calculation. Returning 0.0.")
            return 0.0

        # Include these account types
        revolving_types = [
            ACCOUNT_TYPES["CREDIT_CARD"],
            ACCOUNT_TYPES["OVERDRAFT"],
            ACCOUNT_TYPES["REVOLVING_CREDIT"]
        ]

        total_balance = 0.0
        total_limit = 0.0

        for acc in open_accounts:

            # Account type
            account_type = self._get_account_attr(acc, 'account_type', None)

            # Include CC + OD + Revolving Credit
            if account_type not in revolving_types:
                continue

            # Use ONLY credit_limit (as requested)
            credit_limit = self._get_account_attr(acc, 'credit_limit', 0)

            # Skip if limit is zero or invalid
            if not credit_limit or credit_limit <= 0:
                continue

            balance = self._get_account_attr(acc, 'current_balance', 0)

            total_balance += balance
            total_limit += credit_limit

        if total_limit == 0:
            print("⚠️ Warning: No valid revolving limits found. Returning 0.0.")
            return 0.0

        utilization_rate = min(1.0, total_balance / total_limit)

        if verbose:
            print(f"Step: total_balance = {total_balance:.2f}")
            print(f"Step: total_limit = {total_limit:.2f}")
            print(f"Result: Utilization Rate = {utilization_rate:.4f}")

        return round(utilization_rate, 4)

    def calculate_per_account_utilization(self, all_accounts=None) -> list:
        """
        Per-Account Utilization for ALL credit card accounts.
        Returns a list with account_number + lender_name + utilization.
        """

        accounts = all_accounts or self.all_accounts

        if not accounts:
            print("⚠️ No accounts available. Returning empty list.")
            return []

        results = []

        for account in accounts:

            acct_type = self._get_account_type(account)

            # Only credit card accounts
            if "CREDIT" not in acct_type.upper():
                continue

            lender_name = account.get("lender_name") or account.get("account_type") or "Unknown"

            # Primary credit limit
            limit = self._get_account_attr(account, 'credit_limit', 0)

            # Fallback
            if not limit:
                limit = self._get_account_attr(account, 'sanctioned_amount', 0)

            if not limit:
                results.append({
                    "account_number": account.get("account_number"),
                    "lender_name": lender_name,
                    "status": "skipped",
                    "reason": "No credit_limit or sanctioned_amount"
                })
                continue

            # Outstanding balance
            current_balance = self._get_account_attr(account, 'current_balance', None)

            if current_balance is None:
                results.append({
                    "account_number": account.get("account_number"),
                    "lender_name": lender_name,
                    "status": "skipped",
                    "reason": "Missing current_balance"
                })
                continue

            # Utilization formula
            utilization = min(current_balance / limit, 1.0)

            results.append({
                "account_number": account.get("account_number"),
                "lender_name": lender_name,
                "status": "success",
                "utilization": round(utilization, 4),
                "limit": limit,
                "balance": current_balance
            })

        if not results:
            print("⚠️ No credit card accounts found. Returning empty list.")
            return []

        return results

    def calculate_unsecured_debt_ratio(self, unsecured_debt: float, total_outstanding: float) -> float:
        """
        Formula 2.4: Unsecured Balance / Total Balance
        """
        print(f"🔍 FINAL DEBT RATIO CHECK:")
        print(f" Total Balance (ALL accounts): ₹{total_outstanding:,.0f}")
        print(f" Unsecured Debt: ₹{unsecured_debt:,.0f}")
        if total_outstanding == 0:
            print("⚠️ Warning: Total outstanding balance is 0. Stopping calculation.")
            return 0.0
        if unsecured_debt == 0:
            print("⚠️ Warning: Unsecured debt value is missing or 0. Stopping calculation.")
            return 0.0
        ratio = unsecured_debt / total_outstanding
        if ratio > 1.0:
            print(f"🚨 CRITICAL ERROR: Ratio exceeds 1.0 ({ratio:.2%}). Forcing result to 1.0.")
            return 1.0
        result = round(ratio, 4)
        print(f"✅ CORRECT UNSECURED RATIO: {result:.2%}")
        return result

    def calculate_account_opening_rate(self, open_accounts: list = None, period_months: int = 12) -> float:
        """
        Formula 2.5: New accounts in period / (period_years)
        """
        if not open_accounts:
            print("⚠️ Warning: No open accounts found for opening rate calculation. Returning 0.0.")
            return 0.0
        cutoff = datetime.now() - timedelta(days=30 * period_months)
        recent = 0
        for acc in open_accounts:
            opening_date = self._get_account_attr(acc, 'opening_date')
            if not opening_date:
                print(f"⚠️ Missing 'opening_date' for account {self._get_account_attr(acc, 'account_number', 'Unknown')}. Skipping.")
                continue
            if opening_date >= cutoff:
                recent += 1
        if recent == 0:
            print("ℹ️ Info: No new accounts found in the given period.")
            return 0.0
        period_years = period_months / 12
        return round(recent / period_years if period_years > 0 else 0, 2)

    def calculate_utilization_velocity(self, all_accounts=None, period_months: int = 6, verbose: bool = False) -> float:
        """
        FINAL INDUSTRY-GRADE UTILIZATION VELOCITY FUNCTION
        --------------------------------------------------
        Uses the best hybrid formula for estimating previous utilization:

        PRIORITY 1 (Best & Most Accurate):
            previous_util = (high_credit / credit_limit) * 100

        PRIORITY 2 (If high_credit missing):
            previous_util = average(current_util of all OTHER credit cards)

        PRIORITY 3 (If only 1 card exists):
            previous_util = current_util   # stable behavior → velocity = 0

        Returns portfolio-level velocity (average of all credit cards).
        """

        accounts = all_accounts or self.all_accounts

        # 1️⃣ Filter credit card accounts
        credit_cards = [
            acc for acc in accounts
            if self._get_account_type(acc) == "CREDIT_CARD"
        ]

        if not credit_cards:
            if verbose:
                print("No credit card accounts → velocity = 0")
            return 0.0

        # 2️⃣ Compute current utilization per card
        card_utils = []
        for acc in credit_cards:
            limit = acc.get("credit_limit") or acc.get("sanctioned_amount") or 0
            bal = acc.get("current_balance") or 0

            if limit <= 0:
                continue

            current_util = round((bal / limit) * 100, 2)
            high_credit = acc.get("high_credit") or 0

            card_utils.append({
                "account": acc,
                "limit": limit,
                "balance": bal,
                "current_util": current_util,
                "high_credit": high_credit
            })

        if not card_utils:
            return 0.0

        velocities = []

        # 3️⃣ Calculate previous utilization using BEST HYBRID METHOD
        for item in card_utils:
            acc = item["account"]
            curr = item["current_util"]
            limit = item["limit"]
            high_credit = item["high_credit"]

            # 🟩 PRIORITY 1: High Credit Method
            if high_credit and high_credit > 0:
                previous_util = round((high_credit / limit) * 100, 2)

            else:
                # 🟧 PRIORITY 2: Portfolio Proxy
                other_utils = [u["current_util"] for u in card_utils if u is not item]

                if len(other_utils) > 0:
                    previous_util = round(sum(other_utils) / len(other_utils), 2)

                else:
                    # 🟥 PRIORITY 3: Single-card fallback
                    previous_util = curr

            # 4️⃣ Velocity = current - previous
            velocity = round(curr - previous_util, 2)
            velocities.append(velocity)

            if verbose:
                print(f"\nAccount {acc.get('account_number')}")
                print(f"  Current Util:  {curr}%")
                print(f"  Previous Util: {previous_util}%")
                print(f"  Velocity:      {velocity}\n")

        # 5️⃣ Final portfolio velocity (average of all credit cards)
        return round(sum(velocities) / len(velocities), 4)


    # ==================== CREDIT PROFILE FORMULAS (3) ====================

    def calculate_credit_history_length(self, all_accounts: list) -> tuple:
        """
        Formula 3.1: Months/Years from oldest open date
        :return: (months, years)
        """
        if not all_accounts:
            print("⚠️ No account data found for credit history length. Returning (0.0, 0.0).")
            return 0.0, 0.0
        oldest_date = None
        for acc in all_accounts:
            opening_date = self._get_account_attr(acc, 'opening_date')
            if not opening_date:
                print(f"⚠️ Missing 'opening_date' for an account. Skipping that entry.")
                continue
            if oldest_date is None or opening_date < oldest_date:
                oldest_date = opening_date
        if not oldest_date:
            print("⚠️ No valid opening dates found among all accounts. Returning (0.0, 0.0).")
            return 0.0, 0.0
        delta = datetime.now() - oldest_date
        months = delta.days / 30.44
        years = months / 12
        return {
            "credit_history_months": round(months),
            "credit_history_years": round(years, 2)
        }

    def calculate_average_account_age(self, open_accounts: list) -> float:
        """
        Formula 3.2: Avg age of active (open) accounts in months
        """
        if not open_accounts:
            print("⚠️ No open accounts found for average age calculation. Returning 0.0.")
            return 0.0
        ages = []
        current = datetime.now()
        for acc in open_accounts:
            opening_date = self._get_account_attr(acc, 'opening_date')
            if not opening_date:
                print(f"⚠️ Missing 'opening_date' for an open account. Skipping.")
                continue
            age_days = (current - opening_date).days
            ages.append(age_days / 30.44)
        if not ages:
            print("⚠️ No valid account opening dates found. Returning 0.0.")
            return 0.0
        return round(sum(ages) / len(ages))

    def calculate_product_diversity_score(self, all_accounts: list) -> float:
        """
        Formula 3.3: Shannon Diversity Index (normalized 0-1)
        """
        if not all_accounts:
            print("⚠️ No accounts available for product diversity calculation. Returning 0.0.")
            return 0.0
        types = [self._get_account_type(acc) for acc in all_accounts if self._get_account_type(acc)]
        if not types:
            print("⚠️ No valid account types found. Returning 0.0.")
            return 0.0
        type_counts = {}
        for t in types:
            type_counts[t] = type_counts.get(t, 0) + 1
        total = len(types)
        if total == 0:
            print("⚠️ No valid credit product data found. Returning 0.0.")
            return 0.0
        shannon = 0
        for count in type_counts.values():
            pi = count / total
            if pi > 0:
                shannon -= pi * np.log(pi)
        max_types = 8
        max_shannon = np.log(max_types)
        normalized = shannon / max_shannon if max_shannon > 0 else 0
        # return round(min(1.0, normalized), 4)
        percentage = normalized * 100
        return f"{percentage:.2f}%"

    def calculate_lender_concentration_index(self, all_accounts: list, total_outstanding: float) -> tuple:
        """
        Formula 3.4: HHI = Σ(share_i²) * 10000; Flag if >=2500
        """
        if not all_accounts:
            print("⚠️ No accounts available for lender concentration index. Returning (0.0, False).")
            return 0.0, False
        if total_outstanding == 0:
            print("⚠️ Total outstanding balance is 0. Cannot compute lender concentration. Returning (0.0, False).")
            return 0.0, False
        lender_exposure = {}
        for acc in all_accounts:
            lender = self._get_account_attr(acc, 'lender_name', 'Unknown')
            balance = self._get_account_attr(acc, 'current_balance', 0)
            if balance == 0:
                print(f"⚠️ Account under {lender} has no current balance. Skipping.")
                continue
            lender_exposure[lender] = lender_exposure.get(lender, 0) + balance
        if not lender_exposure:
            print("⚠️ No valid lender exposure data found. Returning (0.0, False).")
            return 0.0, False
        hhi = 0
        for exposure in lender_exposure.values():
            share = exposure / total_outstanding
            hhi += (share ** 2) * 10000
        flag = hhi >= 2500
        return round(hhi, 2), flag

    # ==================== BEHAVIORAL ANALYTICS FORMULAS (4) ====================

    def calculate_inquiry_to_account_conversion_rate(self, inquiries: list, open_accounts: list) -> float:
        """
        Formula 4.1: Matched accounts within 90 days / Total inquiries
        """

        print(f"\n=== Formula 4.1: Inquiry-to-Account Conversion Rate Calculation ===")

        if not inquiries:
            print("⚠️ No inquiries provided. Returning 0.0.")
            return 0.0
        if not open_accounts:
            print("⚠️ No open accounts provided. Returning 0.0.")
            return 0.0

        matched = 0
        matched_details = []   # <-- store match details here

        print(f"Total Inquiries: {len(inquiries)}")

        for inquiry in inquiries:

            date_field = inquiry.get("date") or inquiry.get("date_of_enquiry")
            inq_type = inquiry.get("product_type") or inquiry.get("enquiry_purpose")

            if not date_field:
                print("⚠️ Missing inquiry date field. Skipping this inquiry.")
                continue

            # convert date
            inq_date = date_field
            if not isinstance(inq_date, datetime):
                inq_date = self._parse_date(inq_date)
                if not inq_date:
                    print(f"⚠️ Could not parse inquiry date: {inquiry}")
                    continue

            # CHECK AGAINST ALL OPEN ACCOUNTS
            for acc in open_accounts:

                # FIX: opening_date must check BOTH keys
                opening_date = self._get_account_attr(acc, 'opening_date') or \
                            self._get_account_attr(acc, 'date_opened')

                if not opening_date:
                    continue

                days_diff = (opening_date - inq_date).days

                if 0 <= days_diff <= 90:
                    acc_type = self._get_account_type(acc)

                    inquiry_norm = inq_type.replace(" ", "_").lower()
                    account_norm = acc_type.replace(" ", "_").lower()

                    # strict match
                    if inquiry_norm == account_norm:

                        matched += 1

                        # Save detailed match info
                        matched_details.append({
                            "inquiry_date": inq_date.strftime("%Y-%m-%d"),
                            "inquiry_type": inq_type,
                            "account_number": acc.get("account_number", "N/A"),
                            "account_type": acc_type,
                            "opening_date": opening_date.strftime("%Y-%m-%d"),
                            "days_diff": days_diff
                        })

                        break  # count each inquiry once

        # PRINT MATCHED DETAILS
        print("\n=== Matched Inquiry → Account Details ===")
        if not matched_details:
            print("No matches found.")
        else:
            for m in matched_details:
                print(f"""
    Inquiry Date     : {m['inquiry_date']}
    Inquiry Type     : {m['inquiry_type']}
    Matched Account  : {m['account_number']}
    Account Type     : {m['account_type']}
    Opening Date     : {m['opening_date']}
    Days Difference  : {m['days_diff']} days
    -----------------------------------------
    """)

        # PRINT SUMMARY
        print(f"Matched Inquiries: {matched}/{len(inquiries)} ({matched/len(inquiries):.4f})")

        return round(matched / len(inquiries), 4)


    def calculate_prepayment_rate(self, closed_accounts: list) -> tuple:
        """
        Formula 4.2: Prepayment Rate Calculation
        Prepayment Rate = Prepaid closed loans / Total closed loans
        Avg Timing = Avg(actual_tenure / original_tenure) for prepaid loans
        """
        if not closed_accounts:
            print("⚠️ Warning: No closed accounts data available for prepayment rate calculation. Returning (0.0, 0.0).")
            return 0.0, 0.0

        # Keep same filtering as version 2
        closed_accounts = [acc for acc in closed_accounts if acc.get('status') == 'CLOSED']
        if not closed_accounts:
            print("⚠️ Warning: No accounts with 'CLOSED' status found. Returning (0.0, 0.0).")
            return 0.0, 0.0

        prepaid = []

        for acc in closed_accounts:
            if not acc:
                print("⚠️ Warning: Empty closed account record found. Skipping.")
                continue

            tenure_actual = acc.get('tenure_actual')
            tenure_original = acc.get('tenure_original')
            closure_reason = acc.get('closure_reason')

            # Maintain version 2 checks
            if tenure_original is None:
                print(f"⚠️ Missing original tenure for account {acc.get('account_number', 'Unknown')}. Skipping.")
                continue

            if tenure_actual is None:
                print(f"⚠️ Missing actual tenure for account {acc.get('account_number', 'Unknown')}. Skipping.")
                continue

            # ---------------------------------------------------
            # 🔥 Insert EXACT Version 1 logic without changing format
            # Only count as prepaid if closure_reason matches AND tenure is shorter
            # ---------------------------------------------------
            if closure_reason in ['FORECLOSURE', 'PREPAYMENT']:
                if tenure_actual < tenure_original:
                    ratio = tenure_actual / tenure_original
                    prepaid.append(ratio)
            # ---------------------------------------------------

        if len(closed_accounts) == 0:
            print("⚠️ No valid closed accounts found for prepayment calculation.")
            return 0.0, 0.0

        if not prepaid:
            print("ℹ️ Info: No prepaid accounts detected. Returning (0.0, 0.0).")
            return 0.0, 0.0

        rate = len(prepaid) / len(closed_accounts)
        avg_timing = sum(prepaid) / len(prepaid) if prepaid else 0.0

        return round(rate, 4), round(avg_timing, 4)


    # ==================== EARLY WARNING FORMULAS (5) ====================

    def calculate_credit_stress_index(self, open_accounts, inquiries, score_history, report_date):
        """
        Pure Formula 5.1 implementation.
        All validation is done BEFORE calling this function.
        This function assumes:
        - open_accounts is valid list
        - inquiries is valid list
        - score_history is valid list
        - report_date is valid
        """

        # ---------------------------
        # 1) Calculate inquiries_3m
        # ---------------------------
        ref_date = self._parse_date(report_date)
        cutoff = ref_date - timedelta(days=90)

        inquiries_3m = 0
        for item in inquiries:
            dt = self._parse_date(item.get("date_of_enquiry"))
            if dt and dt >= cutoff:
                inquiries_3m += 1

        # ---------------------------
        # 2) Calculate score_drop_6m
        # ---------------------------
        sorted_scores = sorted(
            score_history,
            key=lambda x: x.get("month") or x.get("date") or "",
            reverse=True
        )

        score_now = sorted_scores[0].get("score", 0)
        score_6m_ago = sorted_scores[6].get("score", 0) if len(sorted_scores) >= 7 else sorted_scores[-1].get("score", 0)

        diff = score_now - score_6m_ago
        score_drop_6m = diff if diff < 0 else 0

        # ---------------------------
        # 3) Calculate utilization
        # ---------------------------
        revolving = [
            ACCOUNT_TYPES["CREDIT_CARD"],
            ACCOUNT_TYPES["OVERDRAFT"],
            ACCOUNT_TYPES["REVOLVING_CREDIT"]
        ]

        total_limit = 0
        total_balance = 0

        for acc in open_accounts:
            if acc.get("account_type") in revolving:
                limit = acc.get("credit_limit") or 0
                bal = acc.get("current_balance") or 0
                if limit > 0:
                    total_limit += limit
                    total_balance += bal

        utilization = min(1.0, total_balance / total_limit) if total_limit > 0 else 0

        # ---------------------------
        # 4) Max DPD
        # ---------------------------
        max_dpd = 0

        for acc in open_accounts:
            dpd_values = []
            for ph in acc.get("payment_history", []):
                raw = str(ph).split(":")[-1].strip()
                dpd_values.append(int(raw) if raw.isdigit() else 0)

            if dpd_values:
                max_dpd = max(max_dpd, max(dpd_values))

        # ---------------------------
        # 5) Stress Components
        # ---------------------------
        s1 = min(100, (inquiries_3m / 3) * 100)
        s2 = min(100, utilization * 100)
        s3 = min(100, (max_dpd / 90) * 100)
        s4 = min(100, abs(score_drop_6m))

        # ---------------------------
        # 6) Weighted Stress (Formula 5.1)
        # ---------------------------
        weights = [0.2, 0.3, 0.4, 0.1]
        scores = [s1, s2, s3, s4]

        credit_stress_index = sum(w * s for w, s in zip(weights, scores))
        return round(credit_stress_index, 2)


    # ==================== FRAUD DETECTION FORMULAS (6) ====================

    def calculate_address_stability_score(self, addresses: list) -> float:
        """
        Formula 6.1: 100 - (Unique addresses * 10), capped 0-100
        :return: Stability score (0-100)
        """
        if not addresses:
            print("⚠️ Warning: No address data found. Returning 0.0.")
            return 0.0
        
        # Extract only the 'address' field from dictionaries
        address_strings = [
            addr.get("address") 
            for addr in addresses 
            if isinstance(addr, dict) and addr.get("address")
        ]
        
        if not address_strings:
            print("⚠️ Warning: Address list invalid. Returning 0.0.")
            return 0.0
        
        unique_count = len(set(address_strings))
        
        score = 100 - (unique_count * 10)
        return max(0, min(100, round(score)))


    def calculate_synthetic_identity_risk_score(self, all_accounts: list, addresses: list, inquiries: list) -> float:
        """
        Synthetic Identity Risk Score (Matches Version A)
        Formula: Score = (sum(flags) / total_flags) * 100
        Flags:
        1. Thin file → len(accounts) <= 2
        2. Young file → credit_history_months <= 12
        3. Multiple addresses → len(addresses) > 2
        4. Address velocity → all accounts opened within 90 days
        5. High inquiry velocity → inquiries in last 30 days >= 5
        """

        # Safety checks
        if not all_accounts:
            print("⚠️ Warning: No account data found for synthetic identity risk. Returning default 0.")
            return 0.0

        if not addresses:
            print("⚠️ Warning: No address data available for synthetic identity risk. Returning 0.")
            return 0.0

        # ---------------------------
        # Helper: Calculate credit history
        # ---------------------------
        history_data = self.calculate_credit_history_length(all_accounts)
        credit_history_months = history_data["credit_history_months"]

        # ---------------------------
        # Helper: All accounts opened within last X days
        # ---------------------------
        def _all_accounts_within_days(accts, days):
            if not accts:
                return True
            opening_dates = []
            for acc in accts:
                d = self._get_account_attr(acc, 'opening_date')
                if d:
                    opening_dates.append(d)
            if not opening_dates:
                return False
            return (max(opening_dates) - min(opening_dates)).days <= days

        # ---------------------------
        # Helper: Inquiry velocity in last X days
        # ---------------------------
        def _inquiry_velocity(inquiries_list, days):
            cutoff = datetime.now() - timedelta(days=days)
            return sum(
                1 for inquiry in inquiries_list
                if inquiry.get("date") and inquiry["date"] >= cutoff
            )

        # ---------------------------
        # Risk Factors (Exactly same as Version A)
        # ---------------------------
        thin_file = len(all_accounts) <= 2
        young_file = credit_history_months <= 12
        multiple_addresses = len(addresses) > 2
        address_velocity = _all_accounts_within_days(all_accounts, 90)
        high_inquiry_velocity = _inquiry_velocity(inquiries, 30) >= 5

        # ---------------------------
        # Final Score Calculation (Same as Version A)
        # ---------------------------
        flags = [
            thin_file,
            young_file,
            multiple_addresses,
            address_velocity,
            high_inquiry_velocity
        ]

        total_flags = len(flags)
        active_flags = sum(flags)
        score = (active_flags / total_flags) * 100 if total_flags else 0

        return round(score, 2)


    def calculate_bust_out_risk_score(self, open_accounts: list, inquiries: list) -> int:
        """
    Bust-Out Risk Score
    Source: Page 27-28 - Section "6.3 Bust-Out Risk Score"
    Formula: Bust-Out Risk Score = ∑(wi × fi)
    Variables:
      - accounts: List of account information
      - inquiries: List of inquiry information
      - utilization_history: Historical utilization rates
    Returns:
      - float: Risk score (0-100)
    """
        score = 0

        # ------------------------------------------------
        # 1️⃣ STEP 1 — Recent Account Opening Rate (0–40)
        # ------------------------------------------------
        try:
            opening_rate = self.calculate_account_opening_rate(open_accounts, period_months=3)
            score += min(40, int(opening_rate * 10))
        except:
            pass

        # ------------------------------------------------
        # 2️⃣ STEP 2 — Utilization Velocity (0–40)
        # ------------------------------------------------
        util_changes = []
        for acc in open_accounts:
            try:
                if acc.get("account_type", "").upper() == "CREDIT_CARD":
                    util_change = self.calculate_utilization_velocity(acc)
                    util_changes.append(util_change)
            except:
                continue

        if util_changes:
            avg_velocity = abs(sum(util_changes) / len(util_changes))
        else:
            avg_velocity = 0

        score += min(40, int(avg_velocity * 100 * 0.8))

        # ------------------------------------------------
        # 3️⃣ STEP 3 — High DPD (Multi-Default) (0–20)
        # ------------------------------------------------
        try:
            high_dpd_accounts = 0
            for acc in open_accounts:
                dpd_rate = self.calculate_dpd_frequency_rate([acc])
                if dpd_rate > 0.20:
                    high_dpd_accounts += 1

            if high_dpd_accounts > 2:
                score += 20
        except:
            pass

        # ------------------------------------------------
        # 4️⃣ STEP 4 — Inquiry Velocity (0–5)
        # ------------------------------------------------
        try:
            from datetime import datetime, timedelta

            cutoff = datetime.now().date() - timedelta(days=90)
            recent = 0

            for inquiry in inquiries:
                raw_date = (
                    inquiry.get("date_of_enquiry")
                    or inquiry.get("date")
                    or inquiry.get("inquiry_date")
                )
                if not raw_date:
                    continue

                try:
                    parsed_date = self._parse_date(raw_date).date()
                except:
                    continue

                if parsed_date >= cutoff:
                    recent += 1

            if recent >= 3:
                score += 5
        except:
            pass

        # ------------------------------------------------
        # 5️⃣ STEP 5 — High Utilization (0–5)
        # ------------------------------------------------
        try:
            high_util = any(
                acc.get("current_balance", 0) / max(acc.get("credit_limit", 1), 1) > 0.80
                for acc in open_accounts
                if acc.get("account_type", "").upper() == "CREDIT_CARD"
            )
            if high_util:
                score += 5
        except:
            pass

        # ------------------------------------------------
        # FINAL SCORE
        # ------------------------------------------------
        return min(100, score)





    # ==================== SEGMENTATION FORMULAS (7) ====================

    def assign_risk_tier(
        self,
        all_accounts: list,
        score: int,
        foir: float = 0.0,
        suit_filed: bool = False
    ) -> str:
        """
        Formula 7.1: Hierarchical Risk Tier Assignment (Corrected & Final Version)

        Priority Order:
        1. Very High Risk (VHR)
        2. High Risk (HR)
        3. Medium Risk (MR)
        4. Low Risk (LR)
        5. Very Low Risk (VLR)

        Factors Used:
        - Credit Score
        - Maximum DPD in all accounts
        - FOIR (Fixed Obligation to Income Ratio)
        - Utilization Rate
        - Suit Filed / Willful Default Flags
        """

        # ----------------------------------------------------------
        # A. Basic validations
        # ----------------------------------------------------------
        if not all_accounts:
            print("⚠️ Warning: No account data available. Returning 'Unknown'.")
            return "Unknown"

        if score == 0:
            print("⚠️ Missing credit score. Returning 'Unknown'.")
            return "Unknown"

        # ----------------------------------------------------------
        # B. Legal Flags → Immediate VHR
        # ----------------------------------------------------------
        try:
            # Suit filed OR account written-off flag
            has_written_off = any(
                self._get_account_attr(acc, 'written_off_amount', 0) > 0
                for acc in all_accounts
            )
            suit_filed = suit_filed or has_written_off

            # Willful default flag
            willful_defaulter = any(
                'willful' in self._get_account_attr(acc, 'closure_reason', '').lower()
                for acc in all_accounts
                if self._get_account_attr(acc, 'closure_reason')
            )

        except Exception as e:
            print(f"⚠️ Error checking suit/willful fields: {e}. Using defaults.")
            suit_filed = False
            willful_defaulter = False

        if suit_filed or willful_defaulter:
            return "VHR"

        # ----------------------------------------------------------
        # C. Max DPD Extraction
        # ----------------------------------------------------------
        try:
            max_dpd = max([max(self._get_dpd_history(acc)) for acc in all_accounts] or [0])
        except Exception as e:
            print(f"⚠️ Error computing max DPD: {e}. Defaulting to 0.")
            max_dpd = 0

        # ----------------------------------------------------------
        # D. Utilization Calculation
        # ----------------------------------------------------------
        try:
            utilization = self.calculate_overall_utilization_rate(all_accounts)
        except Exception as e:
            print(f"⚠️ Error calculating utilization: {e}. Defaulting to 0.")
            utilization = 0.0

        # ----------------------------------------------------------
        # E. Hierarchical Decision Logic (Corrected Formula)
        # ----------------------------------------------------------

        # ***** VHR (Very High Risk) *****
        if suit_filed or willful_defaulter:
            return "VHR - Very High Risk"

        if score < 600 or max_dpd > 60:
            return "VHR - Very High Risk"

        if (600 <= score < 650) or (max_dpd > 30) or (foir > 0.60):
            return "HR - High Risk"

        if (650 <= score < 700) or (utilization > 0.70) or (foir > 0.55):
            return "MR - Medium Risk"

        if (700 <= score < 750) or (utilization > 0.50) or (foir > 0.45):
            return "LR - Low Risk"

        return "VLR - Very Low Risk"

    def calculate_cross_sell_opportunity_score(self, all_accounts: list, score: int, monthly_income: float) -> tuple:
        """
        Enhanced Cross-Sell Opportunity Score  
        Combines "Cross-Sell Propensity Score" + "Opportunity Score"  
        without changing original structure or return type.

        Components used:
        S1 = Score component
        S2 = Product count component
        S3 = Inquiry activity component
        S4 = Utilization component
        Weighted Formula:
        Propensity = 0.4*S1 + 0.2*S2 + 0.2*S3 + 0.2*S4

        Opportunity Formula (original structure preserved):
        Opportunity = (MissingProducts * 20) + (EligibilityRatio * 80)

        Final Output:
        return (CombinedScore, eligible_products_list)
        """

        # ---------- SAFETY CHECKS ----------
        if not all_accounts:
            print("⚠️ Warning: No account data found for cross-sell analysis. Returning (0.0, []).")
            return 0.0, []

        if score == 0:
            print("⚠️ Missing credit score for cross-sell eligibility. Returning (0.0, []).")
            return 0.0, []

        # ---------- PRODUCT AVAILABILITY ----------
        current_types = set(self._get_account_type(acc) for acc in all_accounts)
        all_products = {"CREDIT_CARD", "PERSONAL_LOAN", "HOME_LOAN", "AUTO_LOAN", "BUSINESS_LOAN"}
        missing = all_products - current_types

        # ---------- ELIGIBILITY CALCULATIONS ----------
        eligible = []
        try:
            max_dpd_12m = max([max(self._get_dpd_history(acc, 12)) for acc in all_accounts] or [0])
            max_dpd_24m = max([max(self._get_dpd_history(acc, 24)) for acc in all_accounts] or [0])

            utilization = self.calculate_overall_utilization_rate(all_accounts)  # % as decimal
            foir_current = self.calculate_foir(monthly_income, all_accounts)[0] / 100  # convert to decimal
            inquiry_count = self.get_total_inquiries() if hasattr(self, "get_total_inquiries") else 0
        
        except Exception as e:
            print(f"⚠️ Error calculating key metrics for cross-sell eligibility: {e}")
            return 0.0, []

        # ---------- CROSS-SELL PROPENSITY COMPONENTS ----------
        S1 = min(100, score / 9)               # Score component
        S2 = min(100, len(all_accounts) * 10)  # Product count component
        S3 = 100 if inquiry_count > 0 else 0   # Inquiry activity
        S4 = 100 - (utilization * 100)         # Lower utilization = better

        # Weighted Propensity Score
        propensity_score = (
            0.4 * S1 +
            0.2 * S2 +
            0.2 * S3 +
            0.2 * S4
        )

        # ---------- PRODUCT ELIGIBILITY ----------
        for product in missing:
            try:
                if product == "CREDIT_CARD" and score > 700 and max_dpd_12m == 0 and utilization < 0.60:
                    eligible.append(product)

                elif product == "PERSONAL_LOAN" and score > 650 and max_dpd_12m <= 1 and foir_current < 0.55:
                    eligible.append(product)

                elif product in ["HOME_LOAN", "AUTO_LOAN"] and score > 650 and max_dpd_24m <= 1:
                    eligible.append(product)

                elif product == "BUSINESS_LOAN" and score > 650 and max_dpd_24m <= 1 and foir_current < 0.55:
                    eligible.append(product)

            except Exception as e:
                print(f"⚠️ Error evaluating eligibility for {product}: {e}")

        # ---------- OPPORTUNITY SCORE (STRUCTURE UNCHANGED) ----------
        missing_score = len(missing) * 20

        if missing:
            eligibility_ratio = len(eligible) / len(missing)
            eligibility_score = eligibility_ratio * 80
        else:
            eligibility_score = 0

        opportunity_score = missing_score + eligibility_score
        opportunity_score = min(100, opportunity_score)

        # ---------- FINAL COMBINED SCORE ----------
        combined_score = min(100, (propensity_score + opportunity_score) / 2)

        return round(combined_score, 2), eligible


    # ==================== PREDICTIVE MODEL FORMULAS (8) ====================

    def predict_delinquency_probability(self, score: int, open_accounts: list, monthly_income: float = None) -> float:
        """
        Formula 8.1: Delinquency Probability Prediction (Strict Version)
        Matches the original logistic regression model exactly:
        
            P = 1 / (1 + e^(-z))

        where:
            z = intercept
                + (-0.01 * score)
                + (2.5 * utilization)
                + (-0.005 * age_months)
                + (0.2 * inquiries_6m)
        """

        # -----------------------------
        # 1. SCORE
        # -----------------------------
        if score is None:
            print("⚠️ Warning: Missing CIBIL score; using default 600.")
            score_value = 600
        else:
            score_value = score

        # -----------------------------
        # 2. UTILIZATION RATE
        # -----------------------------
        try:
            utilization = self.calculate_overall_utilization_rate(open_accounts)
        except Exception as e:
            print(f"⚠️ Error calculating utilization rate: {e}")
            utilization = 0.0

        # -----------------------------
        # 3. CREDIT HISTORY (AGE IN MONTHS)
        # -----------------------------
        try:
            credit_history_months = self.calculate_credit_history_length(open_accounts)[0]
        except Exception as e:
            print(f"⚠️ Error calculating credit history length: {e}")
            credit_history_months = 0

        # -----------------------------
        # 4. RECENT INQUIRIES (LAST 6 MONTHS)
        # -----------------------------
        # your original model uses self.inquiries_last_3m
        # but Formula 8.1 requires 6 months
        inquiries_6m = getattr(self, "inquiries_last_6m", 0)

        # -----------------------------
        # COEFFICIENTS — EXACT FROM SPEC
        # -----------------------------
        intercept = -4.0
        coef_score = -0.01
        coef_util = 2.5
        coef_age = -0.005
        coef_inq = 0.2

        # -----------------------------
        # COMPUTE Z
        # -----------------------------
        z = (
            intercept +
            coef_score * score_value +
            coef_util * utilization +
            coef_age * credit_history_months +
            coef_inq * inquiries_6m
        )

        # -----------------------------
        # LOGISTIC FUNCTION
        # -----------------------------
        prob = 1 / (1 + np.exp(-z))

        return round(prob, 4)


    def calculate_recommended_credit_limit(self, monthly_income: float, open_accounts: list, score: int, product_type: str = "CREDIT_CARD") -> float:
        """
        Formula 8.2: Base * Adjustments, capped at 5x income
        """
        if monthly_income <= 0:
            print("⚠️ Warning: Missing monthly income; returning 0.0.")
            return 0.0
            
        multipliers = {'Credit Card': 4, 'Personal Loan': 40, 'Home Loan': 70}
        base = monthly_income * multipliers.get(product_type, 4)
        
        try:
            tier = self.assign_risk_tier(open_accounts, score)
        except Exception as e:
            print(f"⚠️ Error assigning risk tier: {e}")
            tier = "MR"
            
        caps = {"VLR": 1.0, "LR": 0.8, "MR": 0.6, "HR": 0.4, "VHR": 0.0}
        base *= caps.get(tier, 0.6)
        
        try:
            utilization = self.calculate_overall_utilization_rate(open_accounts)
        except Exception as e:
            print(f"⚠️ Error calculating utilization: {e}")
            utilization = 0.0
            
        f1 = 0.8 if utilization > 0.7 else 1.0
        inquiry_count = getattr(self, "inquiries_last_6m", 0)
        f2 = 0.9 if inquiry_count > 3 else 1.0
        
        try:
            max_dpd_24m = max([max(self._get_dpd_history(acc, 24)) for acc in open_accounts] or [0])
        except Exception as e:
            print(f"⚠️ Error fetching DPD history: {e}")
            max_dpd_24m = 0
            
        f3 = 1.2 if score > 800 and max_dpd_24m == 0 else 1.0
        
        adjustment = f1 * f2 * f3
        recommended = base * adjustment
        max_cap = monthly_income * 5
        final_limit = round(min(recommended, max_cap) / 1000) * 1000
        return final_limit

    def calculate_customer_ltv(self, monthly_income: float, open_accounts: list, years: int = 3) -> float:
        """
        Formula 8.3: Simplified LTV = Sum discounted net profit * retention
        """
        if monthly_income <= 0:
            print("⚠️ Warning: Missing monthly income for LTV calculation; assuming ₹50,000 default.")
            monthly_income = 50000
            
        num_acc = len(open_accounts)
        avg_balance = (
            (self.total_outstanding_balance / num_acc) if num_acc else monthly_income * 10
        )
        interest_rate = getattr(self, "avg_apr", 0.15)
        fees_annual = avg_balance * 0.01
        
        try:
            default_prob = self.predict_delinquency_probability(self.score, open_accounts, monthly_income)
        except Exception as e:
            print(f"⚠️ Error predicting delinquency probability: {e}")
            default_prob = 0.1
            
        attrition_prob = getattr(self, "attrition_rate", 0.1)
        lgd = getattr(self, "loss_given_default", 0.75)
        discount_rate = getattr(self, "discount_rate", 0.12)
        op_cost_rate = getattr(self, "operating_cost_rate", 0.02)
        
        ltv = 0.0
        for t in range(1, years + 1):
            revenue = avg_balance * interest_rate + fees_annual
            expected_loss = avg_balance * default_prob * lgd
            op_cost = avg_balance * op_cost_rate
            net_profit = revenue - (expected_loss + op_cost)
            pv = net_profit / ((1 + discount_rate) ** t)
            retention = (1 - attrition_prob) ** t
            ltv += pv * retention
            
        return round(ltv, 2)

    # def calculate_roi_score(self, open_accounts: list, apr: float = 0.15, expected_loss_rate: float = None) -> float:
    #     """Formula 8.4: ROI Score = (APR - EL) / (1 + EL)"""
    #     try:
    #         expected_loss_rate = expected_loss_rate or self.predict_delinquency_probability(self.score, open_accounts, self._monthly_income)
    #     except Exception as e:
    #         print(f"⚠️ Error calculating expected loss rate: {e}")
    #         expected_loss_rate = 0.1
    #     roi = (apr - expected_loss_rate) / (1 + expected_loss_rate)
    #     return round(roi, 4)

    # ==================== PORTFOLIO ANALYTICS FORMULAS (9) ====================
    
    def _execute_dpd_bucket_mapping(self, portfolio_data: dict):
        """Wrapper to compute max DPD and map into bucket."""
        accounts = portfolio_data.get("all_accounts", [])
        
        if not accounts:
            print("⚠️ No account data available for DPD mapping")
            return None

        sample_dpd = 0
        for acc in accounts:
            dpd_hist = acc.get("dpd_history", [0]) if isinstance(acc, dict) else getattr(acc, "dpd_history", [0])
            if dpd_hist:
                try:
                    sample_dpd = max(sample_dpd, max(dpd_hist))
                except Exception:
                    continue

        return self.dpd_to_bucket(sample_dpd)

    def calculate_psi(self, portfolio_data: dict, expected_dist=None):
        """
        Formula 9.1: PSI = Σ((actual% - expected%) * ln(actual%/expected%))
        """
        actual_scores = portfolio_data.get("actual_scores", [])
        if not actual_scores or len(actual_scores) == 0:
            print("⚠️ Warning: No actual scores provided for PSI calculation. Returning 0.0.")
            return 0.0
            
        if expected_dist is None:
            expected_dist = portfolio_data.get("expected_distribution", np.full(10, 0.1))
            
        if len(expected_dist) != 10 or abs(sum(expected_dist) - 1.0) > 0.01:
            print("⚠️ Warning: Invalid expected distribution (must have 10 bins summing to 1). Returning 0.0.")
            return 0.0
            
        epsilon = 1e-10
        expected = np.array(expected_dist) + epsilon
        actual_dist, _ = np.histogram(actual_scores, bins=np.linspace(300, 900, 11))
        actual = np.array(actual_dist / len(actual_scores)) + epsilon if actual_scores else expected
        psi = np.sum((actual - expected) * np.log(actual / expected))
        return round(psi, 4)

    def calculate_roll_rate_matrix(self, portfolio_data: dict):
        """
        Roll Rate Matrix - Tracks DPD bucket transitions.
        """
        prev_buckets = portfolio_data.get("previous_buckets", [])
        cur_buckets = portfolio_data.get("current_buckets", [])
        
        if not prev_buckets or not cur_buckets or len(prev_buckets) != len(cur_buckets):
            print("⚠️ Warning: No valid DPD transitions provided. Returning empty matrix.")
            return np.zeros((5, 5))
            
        try:
            buckets = list(DPD_BUCKETS.keys())
        except Exception:
            print("⚠️ Warning: DPD_BUCKETS not defined. Using default buckets.")
            buckets = ["CURRENT", "DPD_1_30", "DPD_31_60", "DPD_61_90", "DPD_90_PLUS"]
            
        n = len(buckets)
        counts = np.zeros((n, n))
        dpd_transitions = list(zip(prev_buckets, cur_buckets))
        
        for f, t in dpd_transitions:
            if f in buckets and t in buckets:
                i = buckets.index(f)
                j = buckets.index(t)
                counts[i, j] += 1
                
        matrix = np.zeros((n, n))
        for i in range(n):
            rs = counts[i].sum()
            matrix[i] = counts[i] / rs if rs > 0 else np.zeros(n)
        return matrix

    def calculate_gini_coefficient(self, portfolio_data: dict):
        """
        Gini Coefficient - Model performance metric.
        """
        y_true = portfolio_data.get("actual_defaults", [])
        y_pred_proba = portfolio_data.get("predicted_probabilities", [])
        
        if not y_true or not y_pred_proba:
            print("⚠️ Warning: Missing true or predicted data for Gini calculation. Returning 0.0.")
            return 0.0
            
        if len(y_true) != len(y_pred_proba):
            print("⚠️ Warning: Length mismatch in y_true and y_pred_proba. Returning 0.0.")
            return 0.0
            
        try:
            auc = roc_auc_score(y_true, y_pred_proba)
            return round(2 * auc - 1, 4)
        except Exception as e:
            print(f"❌ Error calculating Gini Coefficient: {e}")
            return 0.0
    def dpd_to_bucket(self, dpd):
        """Helper: Convert DPD days to bucket.""" 
        if dpd is None:
            print("⚠️ Warning: DPD value missing. Returning 'CURRENT'.")
            return "CURRENT"
        if dpd == 0:
            return "CURRENT"
        elif dpd <= 30:
            return "DPD_1_30"
        elif dpd <= 60:
            return "DPD_31_60"
        elif dpd <= 90:
            return "DPD_61_90"
        else:
            return "DPD_90_PLUS"
    def calculate_vintage_delinquency_rate(self, vintage_date, months_on_books, dpd_threshold=90):
        """  
        Vintage Analysis - Delinquency rate for a cohort.  
        """
        if not hasattr(self, "_vintage_cohorts") or not self._vintage_cohorts:
            print("⚠️ Warning: No vintage cohorts data found. Returning 0.0.")
            return 0.0

        if vintage_date not in self._vintage_cohorts:
            print(f"⚠️ Warning: Vintage date '{vintage_date}' not found. Returning 0.0.")
            return 0.0

        cohort = self._vintage_cohorts[vintage_date]
        if not cohort:
            print(f"⚠️ Warning: Empty cohort for vintage {vintage_date}. Returning 0.0.")
            return 0.0

        try:
            cutoff_date = datetime.strptime(vintage_date, '%Y-%m') + timedelta(days=30.44 * months_on_books)
        except Exception as e:
            print(f"⚠️ Invalid vintage date format: {e}. Returning 0.0.")
            return 0.0

        def gv(acc, fld, d):
            return acc[fld] if isinstance(acc, dict) else getattr(acc, fld, d)

        delinquent = sum(
            1 for acc in cohort
            if gv(acc, 'max_dpd_since_open', 0) >= dpd_threshold and gv(acc, 'last_update', datetime.now()) <= cutoff_date
        )
        return round(delinquent / len(cohort), 4)
    def calculate_ks_statistic(self, portfolio_data: dict):
        """
        KS Statistic - Maximum separation between good/bad.
        """
        y_true = portfolio_data.get("actual_defaults", [])
        y_pred_proba = portfolio_data.get("predicted_probabilities", [])
        
        if not y_true or not y_pred_proba:
            print("⚠️ Warning: No data available for KS statistic calculation. Returning (0.0, 0.0).")
            return 0.0, 0.0
            
        if len(y_true) != len(y_pred_proba):
            print("⚠️ Warning: y_true and y_pred_proba length mismatch. Returning (0.0, 0.0).")
            return 0.0, 0.0
            
        try:
            fpr, tpr, thresholds = roc_curve(y_true, y_pred_proba)
            ks_values = tpr - fpr
            ks = np.max(ks_values)
            idx = np.argmax(ks_values)
            return round(ks, 4), round(thresholds[idx], 4)
        except Exception as e:
            print(f"❌ KS Statistic Calculation Error: {e}")
            return 0.0, 0.0

    # ==================== REGULATORY & COMPLIANCE FORMULAS (10) ====================
    
    def calculate_adverse_action_rate(self, application_data: list, adverse_actions: list, verbose: bool = False) -> float:
        """
        Adverse Action Rate (Global)
        Matches Version 1 exactly but without using safe_divide.

        Formula:
        Adverse Action Rate = Adverse Actions / Total Applications
        """

        total_applications = len(application_data)
        if total_applications == 0:
            if verbose:
                print("⚠️ Warning: No applications found. Returning 0.0")
            return 0.0

        adverse_count = len(adverse_actions)

        # Inline safe division
        if total_applications > 0:
            rate = adverse_count / total_applications
        else:
            rate = 0.0

        if verbose:
            print(f"Step: total_applications = {total_applications}")
            print(f"Step: adverse_actions = {adverse_count}")
            print(f"Result: Adverse Action Rate = {rate:.4f}")

        return round(rate, 4)



    def calculate_csi(self, portfolio_data: dict, feature_key: str) -> float:
        """
        Characteristic Stability Index (CSI)
        Formula: CSI = Σ((Actual% - Expected%)² / Expected%)
        
        This version matches the real CSI definition.
        """
        cur = portfolio_data.get(f"actual_{feature_key}", [])
        base = portfolio_data.get(f"expected_{feature_key}", [])
        
        if not cur or not base:
            print(f"⚠️ Warning: Missing current or baseline data for '{feature_key}'. Returning 0.0.")
            return 0.0
        
        # Create histogram bins for numeric stability
        base_dist, bins = np.histogram(base, bins=10)
        cur_dist, _ = np.histogram(cur, bins=bins)
        
        # Convert to percentages
        eps = 1e-10  # avoid division by zero
        base_p = base_dist / (base_dist.sum() + eps)
        cur_p = cur_dist / (cur_dist.sum() + eps)
        
        # Compute CSI using the correct formula
        csi_terms = []
        for expected, actual in zip(base_p, cur_p):
            if expected > 0:  # avoid invalid division
                term = ((actual - expected) ** 2) / expected
                csi_terms.append(term)
        
        csi = np.sum(csi_terms)
        
        if np.isnan(csi) or np.isinf(csi):
            print(f"⚠️ Invalid CSI computed for '{feature_key}'. Returning 0.0.")
            return 0.0
        
        return round(float(csi), 6)


    # ==================== INCOME & AFFORDABILITY FORMULAS (11) ====================
   
    def calculate_existing_emis(self) -> float:
        """More realistic EMI calculation with proper income validation"""
        if not hasattr(self, "_monthly_income"):
            print("❌ ERROR: Missing _monthly_income attribute. Returning 0.")
            return 0.0

        # Validate income
        if self._monthly_income <= 0:
            print("❌ ERROR: Monthly income is missing or zero")
            if hasattr(self, "calculate_imputed_income"):
                imputed_income = self.calculate_imputed_income()
                print(f"🔄 Using imputed income: ₹{imputed_income:,.0f}")
                self._monthly_income = imputed_income
            else:
                print("⚠️ No method to impute income found. Returning 0.")
                return 0.0

        # Validate open accounts
        if not hasattr(self, "open_accounts") or not self.open_accounts:
            print("⚠️ Warning: No open accounts found. Returning 0 EMI.")
            return 0.0

        total_debt = sum(acc.get('current_balance', 0) for acc in self.open_accounts)
        if self._monthly_income < (total_debt * 0.01):
            print(f"🚨 DATA ERROR: Monthly income ₹{self._monthly_income:,.0f} is unrealistic for debt of ₹{total_debt:,.0f}")
            imputed_income = self.calculate_imputed_income()
            print(f"🔄 Using imputed income: ₹{imputed_income:,.0f}")
            self._monthly_income = max(self._monthly_income, imputed_income)

        secured_loans = ['HOME_LOAN', 'AUTO_LOAN', 'LOAN_AGAINST_PROPERTY']
        unsecured_loans = ['PERSONAL_LOAN', 'CREDIT_CARD', 'CONSUMER_LOAN']

        total_emis = 0
        for acc in self.open_accounts:
            acc_type = self._get_account_type(acc)
            balance = acc.get('current_balance', 0)

            if acc_type in secured_loans:
                total_emis += balance * 0.015
            elif acc_type in unsecured_loans:
                total_emis += balance * 0.03
            else:
                total_emis += balance * 0.02

        print(f"✅ REALISTIC EMIs: ₹{total_emis:,.0f}")
        return total_emis

    def calculate_foir(self, proposed_emi: float = 0.0, verbose: bool = False) -> tuple:
        """FIXED FOIR with income validation"""
        if not hasattr(self, "_monthly_income") or self._monthly_income <= 0:
            print("❌ ERROR: Monthly income is missing or zero. Cannot calculate FOIR.")
            return 0.0, 0.0

        if not hasattr(self, "total_outstanding"):
            print("⚠️ total_outstanding not found. Using 0 as fallback.")
            self.total_outstanding = 0

        if self._monthly_income < (self.total_outstanding * 0.001):
            print(f"🚨 DATA ERROR: Monthly income ₹{self._monthly_income:,.0f} is unrealistic for debt of ₹{self.total_outstanding:,.0f}")
            imputed_income = self.calculate_imputed_income()
            print(f"🔄 Using imputed income: ₹{imputed_income:,.0f}")
            self._monthly_income = max(self._monthly_income, imputed_income)

        existing_emis = self.calculate_existing_emis()
        if existing_emis == 0:
            print("⚠️ Warning: No existing EMIs found. FOIR may be inaccurate.")

        current_foir = (existing_emis / self._monthly_income) * 100 if self._monthly_income else 0
        proposed_foir = ((existing_emis + proposed_emi) / self._monthly_income) * 100 if self._monthly_income else 0

        current_foir = min(current_foir, 200.0)
        proposed_foir = min(proposed_foir, 200.0)

        print(f"✅ REALISTIC FOIR: {current_foir:.2f}%")
        return round(current_foir, 2), round(proposed_foir, 2)

    def debug_foir_sources(self):
        """Find all FOIR calculation sources"""
        print("\n🔍 DEBUG FOIR SOURCES:")

        existing_emis = self.calculate_existing_emis()
        if self._monthly_income <= 0:
            print("❌ ERROR: Monthly income missing for FOIR debug.")
            return 0.0

        foir1 = (existing_emis / self._monthly_income) * 100
        print(f"Method 1 (Conservative): {foir1:.2f}%")

        if hasattr(self, 'calculate_foir_old'):
            try:
                foir2 = self.calculate_foir_old()
                print(f"Method 2 (Old): {foir2:.2f}%")
            except Exception as e:
                print(f"⚠️ Error calling calculate_foir_old: {e}")

        if hasattr(self, 'run_income_analysis'):
            print("ℹ️ Income analysis module exists - check there")

        return foir1

    def get_correct_foir(self):
        """Use this method everywhere instead of individual FOIR calculations"""
        if not hasattr(self, "_monthly_income") or self._monthly_income <= 0:
            print("❌ ERROR: Missing or invalid monthly income. Returning 0 FOIR.")
            return 0.0

        existing_emis = self.calculate_existing_emis()
        current_foir = (existing_emis / self._monthly_income) * 100 if self._monthly_income else 0
        return min(current_foir, 80.0)

    def _calculate_emi(self, principal: float, annual_rate: float, tenure_months: int) -> float:
        """Helper: EMI = P * r * (1+r)^n / ((1+r)^n - 1)"""
        if tenure_months == 0 or principal <= 0:
            print("⚠️ Invalid EMI parameters (principal or tenure). Returning 0.")
            return 0.0

        monthly_rate = annual_rate / 12 / 100
        if monthly_rate == 0:
            return principal / tenure_months

        emi = (principal * monthly_rate * (1 + monthly_rate)**tenure_months) / \
            ((1 + monthly_rate)**tenure_months - 1)
        return round(emi, 2)

    def calculate_imputed_income(self, all_accounts, sanctioned_amount, credit_limit, current_balance):
        """
        Imputed Income with required args checking handled by executor.
        """

        # Manual validation on per-account fields
        required_fields = ["sanctioned_amount", "credit_limit", "current_balance"]

        # Validate inside function (since executor can't)
        for idx, acc in enumerate(all_accounts):
            for field in required_fields:
                if acc.get(field) in (None, "", {}, []):
                    print(f"⚠️ Missing {field} in account index {idx}. Skipping this account.")
                    continue

        if not all_accounts:
            print("⚠️ Warning: No accounts available for imputed income.")
            return 0.0

        def get_dynamic_multiplier(acc_type):
            acc_type = (acc_type or "").lower()
            if "auto" in acc_type: return 36
            if "credit card" in acc_type: return 4
            if "personal loan" in acc_type: return 8
            if "consumer" in acc_type: return 6
            return 10

        imputed_list = []
        weights = []

        for acc in all_accounts:
            acc_type = self._get_account_attr(acc, "account_type", "")
            multiplier = get_dynamic_multiplier(acc_type)

            # priority: required fields
            amount = (
                acc.get("sanctioned_amount") or
                acc.get("credit_limit") or
                acc.get("current_balance") or
                acc.get("high_credit")
            )

            if amount and amount > 0:
                imputed_income = amount / multiplier
                imputed_list.append(imputed_income)
                weights.append(amount)

        if not imputed_list:
            return 0.0

        weighted_income = sum(w*i for w, i in zip(weights, imputed_list)) / sum(weights)
        return round(weighted_income, 2)



    def calculate_dscr(self, fixed_expenses_ratio: float = 0.45) -> float:
        """  
        Debt Service Coverage Ratio (DSCR).  
        """
        if self._monthly_income <= 0:
            print("❌ ERROR: Monthly income not available for DSCR. Returning inf.")
            return float("inf")

        net_income = self._monthly_income * (1 - fixed_expenses_ratio)
        foir_values = self.calculate_foir()
        current_foir_percent = foir_values[0] / 100
        obligations = current_foir_percent * self._monthly_income

        if obligations <= 0:
            print("⚠️ Warning: No obligations found. DSCR infinite.")
            return float("inf")

        dscr = net_income / obligations
        return round(dscr, 4)

    def calculate_stressed_foir(self, scenario: str = "RATE_RISE_50BPS") -> float:
        """  
        EMI Stress Testing - FOIR under stress.  
        """
        if not hasattr(self, "_accounts") or not self._accounts:
            print("⚠️ Warning: No accounts available for stress testing.")
            return 0.0

        stress_bps_map = {
            "RATE_RISE_25BPS": 25,
            "RATE_RISE_50BPS": 50,
            "INCOME_SHOCK_20": 0
        }
        stress_bps = stress_bps_map.get(scenario, 50)

        if scenario == "INCOME_SHOCK_20":
            if self._monthly_income <= 0:
                print("⚠️ No income available for shock scenario.")
                return 0.0
            return round((self.calculate_foir()[0] / 0.8), 4)

        stressed_obligations = 0.0
        stress_inc = stress_bps / 10000

        for acc in self._accounts:
            acc_type = self._get_account_type(acc)
            if acc_type in ["PERSONAL_LOAN", "HOME_LOAN", "AUTO_LOAN", "EDUCATION_LOAN"]:
                principal = self._get_account_attr(acc, 'current_balance', 0)
                rate = self._get_account_attr(acc, 'interest_rate', 0) / 100
                stressed_rate = (rate + stress_inc) * 100
                tenure = self._get_account_attr(acc, 'remaining_tenure_months', 0)
                emi = self._calculate_emi(principal, stressed_rate, tenure)
                stressed_obligations += emi
            elif acc_type == "CREDIT_CARD":
                stressed_obligations += self._get_account_attr(acc, 'current_balance', 0) * 0.05

        if self._monthly_income <= 0:
            return 0.0

        return round(stressed_obligations / self._monthly_income, 4)
    # ==================== GEOGRAPHIC & DEMOGRAPHIC FORMULAS (12) ====================

    def _calculate_pincode_stats(self) -> dict:
        """Helper: Aggregate pincode totals and bads."""
        stats = {}
        if not hasattr(self, "_regional_data") or not self._regional_data:
            print("⚠️ Warning: _regional_data not found or empty. Returning empty stats.")
            return stats
            
        regional = self._regional_data.get("customers_by_pincode", {})
        if not regional:
            print("⚠️ Warning: No 'customers_by_pincode' data found. Returning empty stats.")
            return stats
            
        for pin, customers in regional.items():
            if not isinstance(customers, list) or not customers:
                print(f"⚠️ Warning: No valid customer list for pincode {pin}. Skipping.")
                continue
            total = len(customers)
            bad = sum(1 for c in customers if isinstance(c, dict) and c.get("default_status") == 1)
            stats[pin] = {"total": total, "bad": bad}
            
        if not stats:
            print("⚠️ Warning: No valid pincode statistics generated. Returning empty dict.")
        return stats

    def _calculate_pincode_risk_score(self, pincode_stats: dict, pincode: str) -> float:
        """
        Pin Code Risk Score.
        Formula: Score = 100 × (Default_Rate_pin / Max_Default_Rate)
        """
        if not pincode_stats:
            print("⚠️ Warning: pincode_stats not available. Returning 0.0.")
            return 0.0
            
        if pincode not in pincode_stats:
            print(f"⚠️ Warning: Pincode {pincode} not found in stats. Returning 0.0.")
            return 0.0
            
        stats = pincode_stats[pincode]
        if stats["total"] == 0:
            print(f"⚠️ Warning: Pincode {pincode} has total=0. Returning 0.0.")
            return 0.0
            
        try:
            default_rate = stats["bad"] / stats["total"]
            valid_rates = [
                v["bad"] / v["total"]
                for v in pincode_stats.values()
                if v["total"] > 0
            ]
            max_rate = max(valid_rates) if valid_rates else 0.0
            score = 100 * (default_rate / max_rate) if max_rate > 0 else 0.0
            return round(score, 2)
        except Exception as e:
            print(f"❌ Error calculating risk score for pincode {pincode}: {e}")
            return 0.0

    def _calculate_geographic_hhi(self, geographic_exposure: dict, level: str = "pincode") -> tuple:
        """Geographic Concentration Index (HHI)."""
        exp = geographic_exposure.get(level, {})
        if not exp:
            print(f"⚠️ Warning: No exposure data found for level '{level}'. Returning (0.0, False).")
            return 0.0, False
            
        total = sum(exp.values())
        if total == 0:
            print(f"⚠️ Warning: Total exposure = 0 for level '{level}'. Returning (0.0, False).")
            return 0.0, False
            
        try:
            hhi = sum((val / total) ** 2 * 10000 for val in exp.values())
            return round(hhi, 2), hhi >= 2500
        except Exception as e:
            print(f"❌ Error calculating geographic HHI: {e}")
            return 0.0, False

    def _calculate_geographic_exposure(self) -> dict:
        """Helper: Exposure by geography."""
        exposure = {"pincode": {}, "city": {}, "state": {}}
        if not hasattr(self, "_regional_data") or not self._regional_data:
            print("⚠️ Warning: _regional_data not found or empty. Returning empty exposure dict.")
            return exposure
            
        regional = self._regional_data.get("customers_by_pincode", {})
        if not regional:
            print("⚠️ Warning: No 'customers_by_pincode' data available. Returning empty exposure dict.")
            return exposure
            
        for pin, customers in regional.items():
            if not isinstance(customers, list) or not customers:
                print(f"⚠️ Warning: Skipping invalid or empty customer list for pincode {pin}.")
                continue
            total_income = sum(
                c.get("income", 0) for c in customers if isinstance(c, dict)
            )
            exposure["pincode"][pin] = total_income
            
        if not exposure["pincode"]:
            print("⚠️ Warning: No valid pincode income data found. Exposure dict may be incomplete.")
        return exposure

    # ==================== TIME-SERIES ANALYTICS FORMULAS (13) ====================

    def _prepare_time_series(self) -> dict:
        """Prepare validated time-series data for analytics."""

        raw = self._time_series_data or {}

        series = {
            "utilization": raw.get("monthly_utilization", []),
            "balance": raw.get("balance_trend", []),
            "score": raw.get("score_trend", self._score_history or [])
        }

        # Warn clearly
        if not raw.get("monthly_utilization"):
            print("⚠️ No 'monthly_utilization' trend data found.")

        if not raw.get("balance_trend"):
            print("⚠️ No 'balance_trend' data found. Time-series balance will fail.")

        if not raw.get("score_trend") and not self._score_history:
            print("⚠️ No 'score_trend' or score history found for time-series.")

        return series


    def calculate_sma(self, series_key: str, period: int = 3) -> float:
        """Simple Moving Average."""
        values = self.time_series_data.get(series_key, [])
        if not values:
            print(f"⚠️ Warning: No data found for SMA calculation ({series_key}). Returning 0.0.")
            return 0.0
        if len(values) < period:
            print(f"⚠️ Not enough data points ({len(values)}) for SMA({period}). Returning 0.0.")
            return 0.0
        return round(np.mean(values[-period:]), 4)

    def calculate_ema(self, series_key: str, period: int = 3) -> float:
        """Exponential Moving Average."""
        values = self.time_series_data.get(series_key, [])
        if not values:
            print(f"⚠️ Warning: No data found for EMA calculation ({series_key}). Returning 0.0.")
            return 0.0

        alpha = 2 / (period + 1)
        ema = values[0]
        for v in values[1:]:
            ema = alpha * v + (1 - alpha) * ema
        return round(ema, 4)

    def calculate_trend(self, series_key: str) -> tuple:
        """Trend Detection via Linear Regression."""
        values = self.time_series_data.get(series_key, [])
        if not values or len(values) < 2:
            print(f"⚠️ Not enough data for trend detection ({series_key}). Returning STABLE.")
            return 0.0, "STABLE"

        n = len(values)
        t = np.arange(1, n + 1)
        mean_t = np.mean(t)
        mean_v = np.mean(values)

        num = sum((t[i] - mean_t) * (values[i] - mean_v) for i in range(n))
        den_t = sum((ti - mean_t) ** 2 for ti in t)
        den_v = sum((vi - mean_v) ** 2 for vi in values)

        if den_t == 0 or den_v == 0:
            print(f"⚠️ Variance zero in trend data ({series_key}). Returning STABLE.")
            return 0.0, "STABLE"

        corr = num / ((den_t * den_v) ** 0.5)
        slope = corr * (np.std(values) / np.std(t)) if np.std(t) > 0 else 0.0
        threshold = 0.5 * np.std(values) / n

        direction = "INCREASING" if slope > threshold else "DECREASING" if slope < -threshold else "STABLE"
        return round(slope, 4), direction

    def calculate_seasonal_indices(self, monthly_map: dict) -> dict:
        """Seasonality Detection."""
        if not monthly_map:
            print("⚠️ Warning: Empty monthly data provided for seasonality detection. Returning empty dict.")
            return {}

        monthly_avgs = {m: np.mean(v) for m, v in monthly_map.items() if v}
        if not monthly_avgs:
            print("⚠️ No valid monthly averages found. Returning empty dict.")
            return {}

        all_values = [x for sub in monthly_map.values() for x in sub]
        overall_avg = np.mean(all_values) if all_values else 0.0

        if overall_avg == 0:
            print("⚠️ Overall average = 0. Cannot compute seasonal indices.")
            return {m: 100.0 for m in monthly_avgs}

        return {m: round((avg / overall_avg * 100), 2) for m, avg in monthly_avgs.items()}

    def calculate_yoy_growth(self, current: float, previous: float) -> float:
        """Year-over-Year Growth."""
        if previous == 0:
            print("⚠️ Previous value = 0. Returning 0.0 to avoid division by zero.")
            return 0.0
        return round(((current - previous) / previous) * 100, 2)
    def run_all_time_series_formulas(self):
        print("\n" + "📈" * 20)
        print("13 COMPREHENSIVE TIME-SERIES METRICS ANALYSIS")
        print("📈" * 20)

        ts = self._prepare_time_series()
        self.time_series_data = ts

        if not ts:
            print("❌ No time-series data prepared. Stopping analysis.")
            return

        # === SMA ===
        print("\n=== SMA (Simple Moving Average) ===")
        for k in ts:
            print(f"{k.upper()} SMA: {self.calculate_sma(k)}")

        # === EMA ===
        print("\n=== EMA (Exponential Moving Average) ===")
        for k in ts:
            print(f"{k.upper()} EMA: {self.calculate_ema(k)}")

        # === TREND ===
        print("\n=== TREND DETECTION ===")
        for k in ts:
            slope, direction = self.calculate_trend(k)
            print(f"{k.upper()} → Slope: {slope}, Direction: {direction}")

        # === SEASONALITY ===
        print("\n=== SEASONALITY DETECTION ===")
        monthly_map = {m: [] for m in range(1, 13)}
        if "seasonal_data" in self._time_series_data:
            for i, v in enumerate(self._time_series_data["seasonal_data"]):
                month = (i % 12) + 1
                monthly_map[month].append(v)
        else:
            print("⚠️ No 'seasonal_data' found. Using empty months.")

        indices = self.calculate_seasonal_indices(monthly_map)
        if not indices:
            print("⚠️ No seasonality indices computed.")
        else:
            for m, idx in indices.items():
                print(f"Month {m}: {idx}")

        # === YoY Growth ===
        print("\n=== YoY GROWTH ANALYSIS ===")
        if "score_trend" in self._time_series_data and len(self._time_series_data["score_trend"]) >= 13:
            curr = self._time_series_data["score_trend"][-1]
            prev = self._time_series_data["score_trend"][-13]
            yoy = self.calculate_yoy_growth(curr, prev)
            print(f"Score YoY Growth: {yoy}%")
        else:
            print("⚠️ Not enough data points for YoY Growth (requires 13 months).")

        print("\n✅ Time-series metrics analysis completed successfully.")
        print("📈" * 20)


    # ==================== ADVANCED SCORING & ML FORMULAS (14) ====================

    def calculate_woe_iv(self, portfolio_data: dict, bins: int = 10, verbose: bool = False) -> tuple:
        """
        Corrected Version 2 WoE/IV (same as version-1 logic but pure python)
        data = [(score, default_flag)]
        """
        actual_scores = portfolio_data.get("actual_scores", [])
        actual_defaults = portfolio_data.get("actual_defaults", [])
        
        if not actual_scores or not actual_defaults or len(actual_scores) != len(actual_defaults):
            print("⚠️ Warning: No input data provided for WoE/IV calculation. Returning empty result.")
            return {}, 0.0
            
        data = list(zip(actual_scores, actual_defaults))
        
        try:
            values = [v for v, _ in data]
            min_v, max_v = min(values), max(values)
            bin_width = (max_v - min_v) / bins if bins > 1 else 1
            buckets = {}
            for val, flag in data:
                bin_index = int((val - min_v) / bin_width) if bin_width > 0 else 0
                if bin_index >= bins:
                    bin_index = bins - 1
                buckets.setdefault(bin_index, []).append((val, flag))
                
            total_good = sum(1 for _, f in data if f == 0)
            total_bad = sum(1 for _, f in data if f == 1)
            
            if total_good == 0 or total_bad == 0:
                print("⚠️ Warning: No good or bad cases found. Returning IV=0.0.")
                return {}, 0.0
                
            woe_dict = {}
            iv_total = 0.0
            
            for b, arr in buckets.items():
                good = sum(1 for _, f in arr if f == 0)
                bad = sum(1 for _, f in arr if f == 1)
                dist_good = good / total_good if total_good > 0 else 0.0001
                dist_bad = bad / total_bad if total_bad > 0 else 0.0001
                dist_good = max(dist_good, 0.0001)
                dist_bad = max(dist_bad, 0.0001)
                
                try:
                    woe = math.log(dist_good / dist_bad)
                except ValueError:
                    woe = 0.0
                    
                iv = (dist_good - dist_bad) * woe
                woe_dict[b] = round(woe, 6)
                iv_total += iv
                
            return woe_dict, round(iv_total, 4)
        
        except Exception as e:
            print(f"❌ Error in WoE/IV calculation: {e}")
            return {}, 0.0

    def calculate_custom_scorecard(self, portfolio_data: dict, base_score: int = 600,
                                factor: float = 20 / math.log(2), verbose: bool = False) -> float:
        """Score = base + Σ(WoE_i * factor)"""
        woe_dict, _ = self.calculate_woe_iv(portfolio_data)
        
        if not woe_dict:
            print("⚠️ Warning: Empty WoE dictionary provided. Returning base score.")
            return float(base_score)
            
        try:
            total_points = sum(woe * factor for woe in woe_dict.values())
            score = base_score + total_points
            return round(score, 2)
        except Exception as e:
            print(f"❌ Error in Custom Scorecard calculation: {e}")
            return float(base_score)
    def normalize_score(
        self,
        raw_score: float,
        method: str = 'MIN_MAX',
        range_min: float = 300,
        range_max: float = 900,
        mean: float = None,
        std: float = None
    ):
        """
        Correct Normalization Wrapper supporting:
        
        1️⃣ MIN_MAX:
            normalized = (raw - min) / (max - min)

        2️⃣ Z-SCORE:
            z = (raw - mean) / std

        3️⃣ RANGE SCALING:
            scaled = ((raw - orig_min) / (orig_max - orig_min)) 
                    * (range_max - range_min) + range_min

        NOTE:
            raw_score must be in actual CIBIL range (300–900).
        """

        # ----------------------------------------------------
        # ✔️ Case 1 — MIN-MAX NORMALIZATION (0–1)
        # ----------------------------------------------------
        if method.upper() == 'MIN_MAX':
            orig_min = 300
            orig_max = 900

            if orig_max == orig_min:
                return 0.5  # midpoint

            normalized = (raw_score - orig_min) / (orig_max - orig_min)

            # Bound between 0–1
            normalized = max(0.0, min(1.0, normalized))

            # Scale to output range if needed
            scaled = normalized * (range_max - range_min) + range_min

            return round(scaled, 4)

        # ----------------------------------------------------
        # ✔️ Case 2 — Z-SCORE NORMALIZATION
        # ----------------------------------------------------
        if method.upper() == 'Z':

            if mean is None or std is None or std == 0:
                print("⚠️ Warning: Invalid Z-score inputs (mean/std). Returning 0.")
                return 0.0

            z = (raw_score - mean) / std
            return round(z, 4)

        # ----------------------------------------------------
        # ✔️ Case 3 — RANGE SCALING (custom min–max)
        # ----------------------------------------------------
        if method.upper() == 'RANGE':

            orig_min = 300
            orig_max = 900

            if orig_max == orig_min:
                return (range_min + range_max) / 2

            normalized = (raw_score - orig_min) / (orig_max - orig_min)

            scaled = normalized * (range_max - range_min) + range_min

            return round(scaled, 4)

        # ----------------------------------------------------
        # Fallback
        # ----------------------------------------------------
        return raw_score

    def calculate_ensemble_score(self, score: int, open_accounts: list,
                                weights: list = None, verbose: bool = False) -> dict:
        """Weighted Ensemble Score with HARD FAIL policy."""
        try:
            # Try computing all required components
            try:
                stress_index = self.calculate_credit_stress_index(
                    open_accounts,
                    self.inquiries,
                    self.score_history,
                    self.report_date
                )
            except Exception as e:
                return {
                    "status": "failed",
                    "reason": f"Stress Index failed: {e}",
                    "value": None
                }

            try:
                utilization = self.calculate_overall_utilization_rate(open_accounts) * 100
            except Exception as e:
                return {
                    "status": "failed",
                    "reason": f"Utilization calculation failed: {e}",
                    "value": None
                }

            try:
                payment_consistency = self.calculate_payment_consistency_score(open_accounts[0])
            except Exception as e:
                return {
                    "status": "failed",
                    "reason": f"Payment consistency failed: {e}",
                    "value": None
                }

            # Build input scores
            scores = [score, stress_index, utilization, payment_consistency]

            # Validate weights
            if weights is None:
                weights = [0.4, 0.2, 0.2, 0.2]

            if len(weights) != len(scores):
                return {
                    "status": "failed",
                    "reason": "Weights and scores length mismatch",
                    "value": None
                }

            # Normalize weights
            w_sum = sum(weights)
            if w_sum == 0:
                return {
                    "status": "failed",
                    "reason": "Sum of weights = 0",
                    "value": None
                }

            w = [x / w_sum for x in weights]

            # Final ensemble calc
            ensemble_score = sum(s * wgt for s, wgt in zip(scores, w))

            return {
                "status": "success",
                "value": round(ensemble_score, 4),
                "components": {
                    "score": score,
                    "stress_index": stress_index,
                    "utilization": utilization,
                    "payment_consistency": payment_consistency
                }
            }

        except Exception as e:
            return {
                "status": "failed",
                "reason": f"Unexpected error: {e}",
                "value": None
            }


    # ==================== PROPERTY FOR BACKWARD COMPATIBILITY ====================

    @property
    def data(self) -> dict:
        return self._cibil_data

    @data.setter
    def data(self, value: dict) -> None:
        self._cibil_data = value
    def _get_method_description(self, method_name: str) -> dict:
        """
        Returns formula + description for each function,
        exactly as per the detailed specification provided.
        """

        descriptions = {

            # ------------------- RISK ASSESSMENT ---------------------
            "calculate_score_percentile": {
                "formula": "Score Percentile = (Number of customers with score ≤ current score / Total customers) × 100",
                "description": "This shows where the customer's CIBIL score ranks compared to everyone else. A percentile of 75 means they score better than 75% of people. Input: Customer's CIBIL score (300-900) and a list of scores from many customers. Output: A number from 0 to 100 indicating their rank."
                },
            "calculate_score_stability_index": {
                "formula": "Normalized SSI = 1 - (σ / μ) / max_possible_cv",
                "description": "This measures how stable the customer's CIBIL score has been over time. A stable score is good for lenders. Input: List of past scores; σ is how much scores vary, μ is the average, and max variation is set to 2.0. Output: A value from 0 to 1 — 1 means perfectly stable, 0 means highly unstable."
                },
            "calculate_dpd_frequency_rate": {
                "formula": "DPD Frequency Rate = (Number of months with DPD > 0 in period / Total months in period)",
                "description": "DPD means 'Days Past Due'. This shows how often the customer was late on payments in a given period (e.g., last 24 months). Input: Monthly payment records with DPD values and the time period to check. Output: A value from 0 to 1 — 0 means never late, 1 means late every month."
                },
            "calculate_payment_consistency_score": {
                "formula": "Payment Consistency Score = Σ(wi × pi) × 100",
                "description": "This gives a score from 0 to 100 showing how consistently the customer pays on time, with more weight on recent months: last 6 months (50%), months 7-12 (30%), months 13-24 (20%). Input: On-time payment rates for each period. Output: Higher score means better consistency — 100 is perfect."
                },
            "calculate_recovery_speed_index": {
                "formula": "Average Recovery Days = Σ(Recovery days per episode) / Number of episodes",
                "description": "When a customer falls behind on payments, how quickly do they catch up? This calculates the average time to recover from late payments. Input: List of late payment episodes with start and end dates. Output: Average number of days to clear overdue amounts — lower is better."
                },

            # ------------------- CREDIT UTILIZATION ------------------
            "calculate_overall_utilization_rate": {
                "formula": "Overall Utilization Rate = Total Outstanding Balance / Total Credit Limit",
                "description": "This is the percentage of total available credit the customer is currently using across all accounts. Input: Current balance and credit limit for every account. Output: A value from 0 to 1 (0–100%) — keeping it below 30% is ideal for good credit health."
                },
            "calculate_account_utilization": {
                "formula": "Account Utilization = Current Balance / Credit Limit",
                "description": "Same as overall utilization but calculated for one specific account, like a single credit card or loan. Input: Balance and limit of that account. Output: Utilization rate for that account (0 to 1)."
                },
            "calculate_utilization_velocity": {
                "formula": "Utilization Velocity = Current Utilization Rate - Previous Utilization Rate",
                "description": "This measures how fast the customer’s credit usage is changing. A sudden increase may signal financial stress. Input: Current utilization % and utilization % from 6 months ago. Output: Change in percentage points — positive means using more credit now."
                },
            "calculate_unsecured_debt_ratio": {
                "formula": "Unsecured Debt Ratio = Unsecured Outstanding / Total Outstanding",
                "description": "This shows what portion of total debt is unsecured (like credit cards, personal loans) versus secured (like home or car loans). Input: List of accounts with type and balance. Output: Ratio from 0 to 1 — a high ratio can indicate higher risk."
                },
            "calculate_account_opening_rate": {
                "formula": "Account Opening Rate = Number of accounts opened in period / Period duration (years)",
                "description": "This calculates how many new credit accounts the customer opens per year. Too many new accounts can be a risk signal. Input: Dates when accounts were opened and the lookback period (in months). Output: Number of accounts opened per year."
                },
            "calculate_credit_history": {
                "formula": "Credit History (months) = (Current Date - Oldest Account Open Date) / 30.44 days",
                "description": "This measures how long the customer has been using credit. A longer history builds trust with lenders. Input: Opening date of the oldest active account. Output: Credit age in months and years."
                },
            "calculate_average_account_age": {
                "formula": "Average Account Age = Σ(Age of each active account) / Number of active accounts",
                "description": "This calculates the average age of all the customer’s active credit accounts. Input: Opening date and status of each account. Output: Average age in months — older accounts improve creditworthiness."
                },
            "calculate_product_diversity_score": {
                "formula": "Shannon Diversity Index = -∑(pi × ln(pi)) Normalized Score = H / ln(n)",
                "description": "This checks if the customer uses different types of credit (cards, loans, etc.). Variety is good for a healthy profile. Input: List of account types. Output: Diversity score from 0 to 1 — higher means more product variety."
                },
            "calculate_simple_diversity_score": {
                "formula": "Simple count-based diversity = unique_types / max_types",
                "description": "A simpler way to measure product variety: how many unique account types does the customer have? Input: List of account types. Output: Score from 0 to 1 based on variety."
                },
            "calculate_lender_concentration": {
                "formula": "HHI = Σ(si²) × 10000",
                "description": "This checks if the customer’s loans are all from one lender. High concentration increases risk. Input: Lender name and balance for each account. Output: HHI score and a flag if concentration is too high."
                },

            # ------------------- BEHAVIORAL ANALYTICS ------------------
            "calculate_inquiry_to_account_conversion_rate": {
                "formula": "Credit Stress Index = w1×S1 + w2×S2 + w3×S3 + w4×S4",
                "description": "This predicts financial stress by analyzing recent behavior. Input: Number of inquiries in last 3 months, current utilization, worst late payment, and CIBIL score drop in 6 months. Output: Stress score from 0 to 100 — high means potential trouble ahead."
                },
            "calculate_prepayment_rate": {
                "formula": "Prepayment Rate = Number of prepaid loans / Total closed loans Average Prepayment Timing = Average(Actual tenure / Original tenure) for prepaid loans",
                "description": "This shows how often the customer pays off loans early and how early they do it. Good for lenders but may reduce interest income. Input: Loan records with original/actual tenure and closure reason. Output: 1) % of loans paid early, 2) average timing as % of original tenure."
                },

            # ------------------- EARLY WARNING ------------------------
            "calculate_credit_stress_index": {
                "formula": "Credit Stress Index = w1×S1 + w2×S2 + w3×S3 + w4×S4",
                "description": "An early warning system that detects signs of upcoming payment problems. Input: Recent inquiries, high utilization, past late payments, and dropping CIBIL score. Output: Risk score from 0 to 100 — act early if high."
                },

            # ------------------- FRAUD DETECTION ----------------------
            "calculate_address_stability_score": {
            "formula": "Address Stability Score = 100 - (Address_Changes × 10)",
            "description": "Frequent address changes can be a fraud warning sign. Input: Number of unique addresses in the credit file. Output: Score from 0 to 100 — 100 means the same address has always been used."
            },
        "calculate_synthetic_identity_risk_score": {
            "formula": "Synthetic Identity Risk Score = ∑(wi × fi)",
            "description": "This detects fake identities created by mixing real and stolen data. Input: Account, address, and inquiry patterns. Output: Risk score from 0 to 100 — high means likely synthetic identity."
            },
        "calculate_bust_out_risk_score": {
            "formula": "Bust-Out Risk Score = ∑(wi × fi)",
            "description": "This detects 'bust-out' fraud: rapidly maxing out credit then disappearing. Input: Sudden credit spikes, many inquiries, and high utilization jumps. Output: Risk score from 0 to 100."
            },

            # ------------------- SEGMENTATION -------------------------
            "assign_risk_tier": {
                "formula": "Prime: 750+ Near Prime: 700-749 Subprime: 650-699 High Risk: <650",
                "description": "This groups customers into risk categories based on CIBIL score. Input: Customer's CIBIL score (300-900). Output: One of four tiers: Prime, Near Prime, Subprime, or High Risk."
                },
            "calculate_cross_sell_opportunity_score": {
                "formula": "Cross-Sell Score = w1×S1 + w2×S2 + w3×S3 + w4×S4",
                "description": "This identifies customers likely to buy additional products like insurance or investments. Input: Current products, recent inquiries, and CIBIL score. Output: Score from 0 to 100 — higher means better upsell opportunity."
                },

            # ------------------- PREDICTIVE ANALYTICS ----------------
            "predict_delinquency_probability": {
                "formula": "P(delinquency) = 1 / (1 + e^(-z))",
                "description": "This predicts the chance the customer will miss a payment in the next 3-6 months. Input: CIBIL score, credit usage, credit age, and recent inquiries. Output: Probability from 0 to 1 (e.g., 0.15 = 15% chance)."
                },
            "calculate_recommended_credit_limit": {
                "formula": "Recommended Limit = Income × Multiplier × Score Factor",
                "description": "This suggests a safe credit limit based on income and credit behavior. Input: Annual income, current credit limits, and CIBIL score. Output: Recommended total credit limit in rupees."
                },
            "calculate_customer_ltv": {
                "formula": "LTV = (Annual Revenue × Margin × Retention Rate) / (1 + Discount Rate - Retention Rate)",
                "description": "This estimates the total profit a customer will generate over their lifetime with the bank. Input: Income, CIBIL score, age, and years with the institution. Output: Lifetime value in rupees."
                },
            # "calculate_roi_score": {
            #     "formula": "",
            #     "description": "No formula provided in the document. This method likely calculates Return on Investment for offering credit, but details are missing."
            # },

            # ------------------- STABILITY STATISTICS -----------------
            "calculate_psi": {
                    "formula": "PSI = Σ((actual% - expected%) × ln(actual% / expected%))",
                    "description": "Population Stability Index: Measures shift between actual and expected score distributions."
                },

            "calculate_roll_rate_matrix": {
                    "formula": "Roll Rate (i→j) = Count(i→j) / Total from bucket i",
                    "description": "Tracks delinquency roll rates between DPD buckets across two periods."
                },

            "calculate_gini_coefficient": {
                    "formula": "Gini = 2 × AUC − 1",
                    "description": "Measures discriminatory power of prediction model. Higher is better."
                },

            "calculate_ks_statistic": {
                    "formula": "KS = max(TPR − FPR)",
                    "description": "Kolmogorov–Smirnov statistic: Maximum separation between good and bad populations."
                },

            "dpd_to_bucket": {
                    "formula": "Bucket = map(max(DPD history))",
                    "description": "Maps customer's highest observed DPD value into a delinquency bucket."
                },

            "calculate_vintage_delinquency_rate": {
                    "formula": "Vintage Delinquency = (# accounts ≥ threshold DPD) / Total accounts in vintage",
                    "description": "Measures delinquency performance of a lending cohort over time."
                },
            # ------------------- COMPLIANCE --------------------------
            "calculate_adverse_action_rate": {
                "formula": "Adverse Action Rate = Adverse Actions / Total Applications",
                "description": "This measures the percentage of loan applications that were rejected or restricted. Used for compliance monitoring. Input: Total applications and those with adverse actions. Output: Rate from 0 to 1."
                },
            "calculate_csi": {
                "formula": "CSI = Σ((Actual% - Expected%)² / Expected%)",
                "description": "Chi-Square Index: checks if approval or rejection patterns match expected fairness rules. Input: Expected and actual decision distributions. Output: CSI value for fairness audits."
                },

            # ------------------- INCOME CAPACITY ----------------------
            "calculate_foir": {
                "formula": "FOIR = (Total EMIs / Monthly Income) × 100",
                "description": "Fixed Obligation to Income Ratio: shows what % of income goes to EMIs. Banks usually cap this at 50%. Input: Monthly income, all current EMIs, and any new proposed EMI. Output: FOIR in % — lower is safer."
                },
            "calculate_imputed_income": {
                "formula": "Imputed Income = Total Credit Limit × Income Multiplier",
                "description": "This estimates income when salary proof is missing, using total credit limits as a proxy. Input: Total credit limits across all accounts. Output: Estimated monthly or annual income."
                },
            "calculate_dscr": {
                "formula": "Stressed FOIR = (Total EMIs at stressed rate / Monthly Income) × 100",
                "description": "This tests if the customer can still pay EMIs if interest rates rise (stress test). Input: Income, current and proposed EMIs, and a rate increase %. Output: FOIR under stress — must stay under the limit."
                },
            "calculate_emi": {
                "formula": "EMI = P × r × (1+r)^n / ((1+r)^n − 1)",
                "description": (
                    "Computes the monthly fixed installment for a loan based on principal (P), "
                    "monthly interest rate (r), and tenure in months (n). Used to estimate the EMI "
                    "from dynamic loan parameters. Output: EMI value in rupees, used in FOIR, DSCR, "
                    "and stress-test calculations."
                )
            },
            "calculate_stressed_foir": {
                "formula": (
                    "Stressed FOIR = (Total EMIs under scenario / Monthly Income under scenario) × 100"
                ),
                "description": (
                    "Base stressed FOIR engine. Depending on the scenario, either EMI increases "
                    "due to interest rate hikes or income decreases due to shocks. This method "
                    "applies scenario parameters to compute the stressed FOIR. Used for all stress "
                    "scenarios like RATE_RISE_25BPS, RATE_RISE_50BPS, and INCOME_SHOCK_20."
                )
            },

            "calculate_stressed_foir_RATE_RISE_25BPS": {
                "formula": "Stressed FOIR = (Total EMIs recalculated at +0.25% interest / Monthly Income) × 100",
                "description": (
                    "Stress test where interest rates rise by 25 basis points (0.25%). EMIs are "
                    "recomputed using the higher interest rate, and FOIR is recalculated to assess "
                    "repayment strain. Mild stress scenario often used in risk underwriting."
                )
            },

            "calculate_stressed_foir_RATE_RISE_50BPS": {
                "formula": "Stressed FOIR = (Total EMIs recalculated at +0.50% interest / Monthly Income) × 100",
                "description": (
                    "Stress test where interest rates rise by 50 basis points (0.50%). This medium-"
                    "severity scenario significantly increases EMI amounts. Used to ensure loan "
                    "repayment remains stable under moderate economic stress."
                )
            },

            "calculate_stressed_foir_INCOME_SHOCK_20": {
                "formula": "Stressed FOIR = (Total EMIs / (Monthly Income × 0.8)) × 100",
                "description": (
                    "Simulates an income shock where the customer’s income drops by 20% due to job "
                    "loss, salary reduction, or business slowdown. EMIs remain constant but income "
                    "drops, causing FOIR to rise. Indicates how vulnerable the borrower is to income "
                    "disruption."
                )
            },

            # ------------------- GEOGRAPHIC ---------------------------
            "_calculate_pincode_stats": {
                "formula": "total = count(customers), bad = count(default_status == 1)",
                "description": "Aggregates customer statistics for each pincode. Input: customer list grouped by pincode. Output: total customers and number of defaulters — used for risk scoring."
            },

            "_calculate_geographic_exposure": {
                "formula": "Exposure(pincode) = Σ(customer_income)",
                "description": "Computes financial exposure by summing total income for customers in each pincode. Helps identify high-income concentration zones."
            },

            "_calculate_geographic_hhi": {
                "formula": "HHI = Σ( (Region_Exposure / Total_Exposure)² ) × 10000",
                "description": "Herfindahl-Hirschman Index for geographic concentration. Measures how concentrated exposure is across regions. Output: HHI score — values ≥ 2500 indicate high concentration risk."
            },

            "_calculate_pincode_risk_score": {
                "formula": "Risk Score = 100 × (DefaultRate_pincode / Max_DefaultRate)",
                "description": "Default-risk score for each pincode. Compares a pincode’s default rate to the worst-performing region. Higher score means higher credit risk."
            },
            # ------------------- TIME SERIES --------------------------
            "calculate_sma": {
                "formula": "SMA(t) = (x(t) + x(t-1) + ... + x(t-n+1)) / n",
                "description": "Simple Moving Average: smooths short-term fluctuations in data. Input: time-series values and window size n. Output: averaged value."
            },
            "calculate_ema": {
                "formula": "EMA(t) = α × x(t) + (1-α) × EMA(t-1)",
                "description": "Exponential Moving Average: assigns more weight to recent values. Input: time-series data and α. Output: smoothed value."
            },
            "calculate_trend": {
                "formula": "Slope of linear regression y = mx + b",
                "description": "Trend detection: checks if a series is increasing or decreasing using linear regression slope."
            },
            "calculate_seasonal_indices": {
                "formula": "Seasonal Index = (Monthly Average / Overall Average) × 100",
                "description": "Seasonality analysis: identifies months with above-average or below-average values."
            },
            "calculate_yoy_growth": {
                "formula": "YoY% = ((Current - Previous) / Previous) × 100",
                "description": "Year-over-year growth: compares latest value with value from 12 months earlier."
            },

            # ------------------- MATHEMATICAL MODELING ----------------
            "calculate_woe_iv": {
                "formula": "WoE = ln(% Good / % Bad) IV = Σ((% Good - % Bad) × WoE)",
                "description": "Weight of Evidence and Information Value: used to rank how predictive a variable is. Input: Feature values and actual outcome (good or bad). Output: WoE per group and total IV — IV above 0.3 means strong predictor."
                },
            "calculate_custom_scorecard": {
                "formula": "Score = Intercept + Σ(Coefficient_i × Feature_i)",
                "description": "This builds a custom credit score using customer data and pre-defined rules. Input: Feature values (like score, income), coefficients, and intercept. Output: Final risk score (e.g., 300–850)."
                },
            "calculate_ensemble_score": {
                "formula": "Ensemble Score = Σ(Weight_i × Score_i)",
                "description": "This combines predictions from multiple models (like logistic regression and decision trees) into one stronger score. Input: Scores from different models and their weights. Output: Final blended score."
                },
            "normalize_score_minmax": {
                "formula": "Scaled = range_min + raw × (range_max - range_min)",
                "description": "Min–max normalization mapping raw score to a range (300–900)."
            },

            "normalize_score_zscore": {
                "formula": "Z = (raw - mean) / std",
                "description": "Standard Z-score normalization showing how far the score deviates from the mean."
            },

            "normalize_score_range_scaling": {
                "formula": "Scaled = range_min + raw × (range_max - range_min)",
                "description": "Rescales raw score into a custom user-defined range (0–100)."
            }
        }

        return descriptions.get(method_name, {"formula": "", "description": "No description available."})

    def _normalize_tuple_result(self, result):
        """
        Convert confusing tuple results to named structured values.
        """
        if isinstance(result, tuple):
            # Common patterns across your 14 categories
            if len(result) == 2:
                return {"value_1": result[0], "value_2": result[1]}
            elif len(result) == 3:
                return {"value_1": result[0], "value_2": result[1], "value_3": result[2]}
        return result

# ==================== SAMPLE DATA CREATION ====================
def create_sample_cibil_json() -> dict:
    return {
  "accounts": [
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2023-11-29",
      "high_credit": 502863,
      "member_name": "KOTAK PRIME",
      "account_type": "Auto Loan Personal",
      "credit_limit": None,
      "account_number": "CF22678404",
      "amount_overdue": None,
      "current_balance": 461143,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2023-11-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-04-05",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2023-11-28",
      "high_credit": 305579,
      "member_name": "KOTAK BANK",
      "account_type": "Credit Card",
      "credit_limit": 455000,
      "account_number": "9406783000737736",
      "amount_overdue": None,
      "current_balance": 223011,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2023-11-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-04-26",
      "actual_payment_amount": 98000,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2023-10-12",
      "high_credit": 305518,
      "member_name": "KOTAK BANK",
      "account_type": "Credit Card",
      "credit_limit": 413000,
      "account_number": "9406746000279686",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2023-10-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-03-23",
      "actual_payment_amount": 147000,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2023-09-25",
      "high_credit": 43045,
      "member_name": "HDFC BANK",
      "account_type": "Credit Card",
      "credit_limit": 74000,
      "account_number": "0001010610000495079",
      "amount_overdue": None,
      "current_balance": 43045,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2023-10-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-04-02",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2023-03-09",
      "high_credit": 139442,
      "member_name": "AMEX",
      "account_type": "Credit Card",
      "credit_limit": 240000,
      "account_number": "37300902088",
      "amount_overdue": None,
      "current_balance": 40823,
      "payment_history": [
        "May 2024: 0",
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-05-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2023-04-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-04-26",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-05-08",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": 10167,
      "date_closed": None,
      "date_opened": "2022-06-20",
      "high_credit": 244000,
      "member_name": "NDXP",
      "account_type": "Consumer Loan",
      "credit_limit": None,
      "account_number": "CL00938129",
      "amount_overdue": None,
      "current_balance": 27752,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": 24,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2022-06-01",
      "type_of_collateral": "No Collateral",
      "value_of_collateral": None,
      "date_of_last_payment": "2024-04-09",
      "actual_payment_amount": 213500,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": 1,
      "date_closed": None,
      "date_opened": "2022-02-06",
      "high_credit": None,
      "member_name": "INNOFIN",
      "account_type": "Personal Loan",
      "credit_limit": None,
      "account_number": "POSTPE25536823",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2022-03-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2022-03-05",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2022-01-15",
      "high_credit": 197700,
      "member_name": "PAYUFINAN",
      "account_type": "Personal Loan",
      "credit_limit": None,
      "account_number": "LPPLUS9017496",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2023-09-01",
      "rate_of_interest": 36,
      "repayment_tenure": 1,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2022-01-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2023-09-03",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2023-09-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2022-01-13",
      "high_credit": 3000,
      "member_name": "IDFC FIRST BANK",
      "account_type": "Personal Loan",
      "credit_limit": None,
      "account_number": "OLA-62009276",
      "amount_overdue": None,
      "current_balance": 221,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": 36,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2022-02-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-03-01",
      "actual_payment_amount": 6040,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2021-12-19",
      "high_credit": 500000,
      "member_name": "IDFC FIRST BANK",
      "account_type": "Personal Loan",
      "credit_limit": None,
      "account_number": "CRED-59783602",
      "amount_overdue": None,
      "current_balance": 142868,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": 60,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2021-12-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-04-07",
      "actual_payment_amount": 1,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2021-09-26",
      "high_credit": 57500,
      "member_name": "QUADFIN",
      "account_type": "Consumer Loan",
      "credit_limit": None,
      "account_number": "SL466303",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2021-10-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2022-11-10",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2021-07-08",
      "high_credit": None,
      "member_name": "IDFC FIRST BANK",
      "account_type": "Business Loan – General",
      "credit_limit": None,
      "account_number": "MMT-45954843",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": 24,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2021-07-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2021-07-08",
      "actual_payment_amount": 1,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Joint",
      "cash_limit": None,
      "emi_amount": 11899,
      "date_closed": None,
      "date_opened": "2021-06-30",
      "high_credit": 347000,
      "member_name": "AXIS BANK",
      "account_type": "Used Car Loan",
      "credit_limit": None,
      "account_number": "UCR000806262023",
      "amount_overdue": None,
      "current_balance": 30130,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: XXX",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": 37,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2021-09-01",
      "type_of_collateral": "Property",
      "value_of_collateral": 347000,
      "date_of_last_payment": "2024-04-10",
      "actual_payment_amount": 11899,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2021-03-25",
      "high_credit": 699456,
      "member_name": "KOTAK PRIME",
      "account_type": "Auto Loan Personal",
      "credit_limit": None,
      "account_number": "CF18974970",
      "amount_overdue": None,
      "current_balance": 299926,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2021-05-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-04-06",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": 49100,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2021-02-23",
      "high_credit": 258561,
      "member_name": "SCB",
      "account_type": "Credit Card",
      "credit_limit": 245500,
      "account_number": "3800000004394410",
      "amount_overdue": None,
      "current_balance": 200001,
      "payment_history": [
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-03-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2021-04-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-03-14",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-03-31",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": 63000,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2020-11-21",
      "high_credit": 226091,
      "member_name": "RBL BANK",
      "account_type": "Credit Card",
      "credit_limit": 225000,
      "account_number": "0007476600023262824",
      "amount_overdue": None,
      "current_balance": 144999,
      "payment_history": [
        "May 2024: 0",
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0"
      ],
      "payment_end_date": "2024-05-01",
      "rate_of_interest": 45,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2023-06-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-05-06",
      "actual_payment_amount": 201030,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-05-16",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2020-09-22",
      "high_credit": 74000,
      "member_name": "AMEX",
      "account_type": "Credit Card",
      "credit_limit": 100000,
      "account_number": "37229215368",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2021-05-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-03-10",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-20",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": 10700,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2017-10-24",
      "high_credit": 106943,
      "member_name": "SBI CARD",
      "account_type": "Credit Card",
      "credit_limit": 107000,
      "account_number": "5170962847264268852",
      "amount_overdue": None,
      "current_balance": 90000,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2021-05-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-02-13",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-15",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2017-10-21",
      "high_credit": 444796,
      "member_name": "KOTAK BANK",
      "account_type": "Credit Card",
      "credit_limit": 149000,
      "account_number": "9406100001949329",
      "amount_overdue": None,
      "current_balance": 112453,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2021-05-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-04-26",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": 14400,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2017-08-21",
      "high_credit": 79187,
      "member_name": "HSBC",
      "account_type": "Credit Card",
      "credit_limit": 72000,
      "account_number": "4862698908793409",
      "amount_overdue": None,
      "current_balance": 67304,
      "payment_history": [
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-03-01",
      "rate_of_interest": 41.9,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2021-04-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-01-07",
      "actual_payment_amount": 61150,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-03-31",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2016-12-14",
      "high_credit": 53552,
      "member_name": "HDFC BANK",
      "account_type": "Credit Card",
      "credit_limit": None,
      "account_number": "0001015320004125632",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-02-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2021-03-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-02-01",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-02-29",
      "written_off_amount_principal": None
    },
    {
      "status": "ACTIVE",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": None,
      "date_opened": "2016-12-14",
      "high_credit": 53552,
      "member_name": "HDFC BANK",
      "account_type": "Credit Card",
      "credit_limit": None,
      "account_number": "0001016240016012033",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2024-03-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2024-02-01",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": 1,
      "date_closed": "2022-11-29",
      "date_opened": "2022-02-15",
      "high_credit": 20000,
      "member_name": "HINDON",
      "account_type": "Personal Loan",
      "credit_limit": None,
      "account_number": "BP_COC_24751286",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Nov 2022: 0",
        "Oct 2022: XXX",
        "Sep 2022: XXX",
        "Aug 2022: XXX",
        "Jul 2022: XXX",
        "Jun 2022: XXX",
        "May 2022: 0",
        "Apr 2022: XXX",
        "Mar 2022: 0"
      ],
      "payment_end_date": "2022-11-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2022-03-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2022-11-29",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2022-11-30",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2022-12-16",
      "date_opened": "2022-02-15",
      "high_credit": None,
      "member_name": "SBMBKINDIA",
      "account_type": "Credit Card",
      "credit_limit": None,
      "account_number": "R000579496",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: XXX"
      ],
      "payment_end_date": "2022-12-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2022-08-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": None,
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2022-12-31",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2022-11-20",
      "date_opened": "2021-12-04",
      "high_credit": 125000,
      "member_name": "DHANI LOANS",
      "account_type": "Personal Loan",
      "credit_limit": None,
      "account_number": "CL16164022",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: XXX",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: XXX",
        "Mar 2023: XXX",
        "Feb 2023: XXX",
        "Jan 2023: XXX",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: XXX",
        "Sep 2022: XXX",
        "Aug 2022: 177"
      ],
      "payment_end_date": "2024-03-01",
      "rate_of_interest": None,
      "repayment_tenure": 3,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2021-12-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2022-02-09",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-03-31",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2023-03-31",
      "date_opened": "2021-07-25",
      "high_credit": 25000,
      "member_name": "ADITYA BIRLA F L",
      "account_type": "Short Term Personal Loan",
      "credit_limit": None,
      "account_number": "PYTMPPABFL576047061297",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Apr 2024: 0",
        "Mar 2024: 0",
        "Feb 2024: 0",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: XXX",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2021-07-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2022-10-10",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": 18881,
      "date_closed": "2023-01-13",
      "date_opened": "2020-11-23",
      "high_credit": 614500,
      "member_name": "HDFC BANK",
      "account_type": "Auto Loan Personal",
      "credit_limit": None,
      "account_number": "114225874",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0",
        "Dec 2021: 0",
        "Nov 2021: 0",
        "Oct 2021: 0",
        "Sep 2021: 0",
        "Aug 2021: 0",
        "Jul 2021: 0",
        "Jun 2021: 0",
        "May 2021: 0",
        "Apr 2021: 0",
        "Mar 2021: 0",
        "Feb 2021: 0",
        "Jan 2021: 0"
      ],
      "payment_end_date": "2023-01-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2020-11-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2023-01-13",
      "actual_payment_amount": 18881,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2023-01-31",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2024-01-23",
      "date_opened": "2020-09-25",
      "high_credit": None,
      "member_name": "IDFC FIRST BANK",
      "account_type": "Personal Loan",
      "credit_limit": None,
      "account_number": "FLIPKART-34626672",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-01-01",
      "rate_of_interest": None,
      "repayment_tenure": 48,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2021-02-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2022-11-08",
      "actual_payment_amount": 28093,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-01-31",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2021-10-11",
      "date_opened": "2020-04-09",
      "high_credit": 112000,
      "member_name": "ICICI BANK",
      "account_type": "Personal Loan",
      "credit_limit": None,
      "account_number": "LPHYD00041660051",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Oct 2021: 0",
        "Sep 2021: 0",
        "Aug 2021: 0",
        "Jul 2021: 0",
        "Jun 2021: 0",
        "May 2021: 0",
        "Apr 2021: 0",
        "Mar 2021: 0",
        "Feb 2021: 0",
        "Jan 2021: 0",
        "Dec 2020: 0",
        "Nov 2020: 0",
        "Oct 2020: 0",
        "Sep 2020: 0",
        "Aug 2020: 0",
        "Jul 2020: 0",
        "Jun 2020: 0",
        "May 2020: 0",
        "Apr 2020: 0"
      ],
      "payment_end_date": "2021-10-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2020-04-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2021-10-05",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2021-10-31",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2021-01-31",
      "date_opened": "2019-11-20",
      "high_credit": 100000,
      "member_name": "HDFC BANK",
      "account_type": "Credit Card",
      "credit_limit": None,
      "account_number": "0001019020008543857",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Apr 2021: 0",
        "Mar 2021: 0",
        "Feb 2021: XXX",
        "Jan 2021: 0",
        "Dec 2020: 0",
        "Nov 2020: 0",
        "Oct 2020: 0",
        "Sep 2020: 0",
        "Aug 2020: 0",
        "Jul 2020: 0",
        "Jun 2020: 0",
        "May 2020: 0",
        "Apr 2020: 0",
        "Mar 2020: 0",
        "Feb 2020: 0",
        "Jan 2020: 0",
        "Dec 2019: 0",
        "Nov 2019: 0"
      ],
      "payment_end_date": "2021-04-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2019-11-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2020-12-02",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2021-04-30",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2019-12-20",
      "date_opened": "2019-07-16",
      "high_credit": 202,
      "member_name": "INDUSIND BANK",
      "account_type": "Credit Card",
      "credit_limit": None,
      "account_number": "4412859853777004",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Jan 2020: 0",
        "Dec 2019: 0",
        "Nov 2019: 0",
        "Oct 2019: XXX",
        "Sep 2019: XXX",
        "Aug 2019: XXX",
        "Jul 2019: 0"
      ],
      "payment_end_date": "2020-01-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2019-07-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2019-12-07",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2020-01-01",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": 1000,
      "emi_amount": None,
      "date_closed": "2024-01-14",
      "date_opened": "2019-04-26",
      "high_credit": 185328,
      "member_name": "SBI CARD",
      "account_type": "Credit Card",
      "credit_limit": 100000,
      "account_number": "9032091040300990917",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Mar 2024: 0",
        "Feb 2024: XXX",
        "Jan 2024: 0",
        "Dec 2023: 0",
        "Nov 2023: 0",
        "Oct 2023: 0",
        "Sep 2023: 0",
        "Aug 2023: 0",
        "Jul 2023: 0",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: XXX",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 0",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: XXX",
        "Jan 2022: 0"
      ],
      "payment_end_date": "2024-03-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2021-04-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2023-11-25",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2024-03-01",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2019-07-01",
      "date_opened": "2018-04-05",
      "high_credit": 7342,
      "member_name": "HDFC BANK",
      "account_type": "Credit Card",
      "credit_limit": None,
      "account_number": "0001019020004422361",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Oct 2019: 0",
        "Sep 2019: 0",
        "Aug 2019: 0",
        "Jul 2019: 0",
        "Jun 2019: 0",
        "May 2019: 0",
        "Apr 2019: 0",
        "Mar 2019: 0",
        "Feb 2019: 0",
        "Jan 2019: 0",
        "Dec 2018: 0",
        "Nov 2018: 0",
        "Oct 2018: 0",
        "Sep 2018: 0",
        "Aug 2018: 0",
        "Jul 2018: 0",
        "Jun 2018: 0",
        "May 2018: 0",
        "Apr 2018: 0"
      ],
      "payment_end_date": "2019-10-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": None,
      "settlement_amount": None,
      "payment_start_date": "2018-04-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2019-05-02",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2019-10-31",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2021-01-24",
      "date_opened": "2017-10-21",
      "high_credit": 100692,
      "member_name": "KOTAK BANK",
      "account_type": "Credit Card",
      "credit_limit": 260000,
      "account_number": "4147671604235444",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Jan 2021: 0",
        "Dec 2020: XXX",
        "Nov 2020: XXX",
        "Oct 2020: XXX",
        "Sep 2020: XXX",
        "Aug 2020: XXX",
        "Jul 2020: XXX",
        "Jun 2020: XXX",
        "May 2020: XXX",
        "Apr 2020: XXX",
        "Mar 2020: XXX",
        "Feb 2020: XXX",
        "Jan 2020: 0",
        "Dec 2019: 0",
        "Nov 2019: 0",
        "Oct 2019: 0",
        "Sep 2019: 0",
        "Aug 2019: 0",
        "Jul 2019: 0",
        "Jun 2019: 0",
        "May 2019: 0",
        "Apr 2019: 0",
        "Mar 2019: 0",
        "Feb 2019: 0",
        "Jan 2019: 0"
      ],
      "payment_end_date": "2021-01-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2019-01-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2019-10-23",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2021-01-24",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2019-12-30",
      "date_opened": "2017-10-21",
      "high_credit": 100692,
      "member_name": "KOTAK BANK",
      "account_type": "Credit Card",
      "credit_limit": 200000,
      "account_number": "4166464306228990",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Dec 2019: 0",
        "Nov 2019: XXX",
        "Oct 2019: XXX",
        "Sep 2019: XXX",
        "Aug 2019: XXX",
        "Jul 2019: XXX",
        "Jun 2019: 0",
        "May 2019: 0",
        "Apr 2019: 0",
        "Mar 2019: 0",
        "Feb 2019: 0",
        "Jan 2019: 0",
        "Dec 2018: 0",
        "Nov 2018: 0",
        "Oct 2018: 0",
        "Sep 2018: 0",
        "Aug 2018: 0",
        "Jul 2018: 0",
        "Jun 2018: 0",
        "May 2018: 0",
        "Apr 2018: 0",
        "Mar 2018: 0",
        "Feb 2018: 0",
        "Jan 2018: 0",
        "Dec 2017: 0",
        "Nov 2017: 0",
        "Oct 2017: 0"
      ],
      "payment_end_date": "2019-12-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2017-10-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2018-12-28",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2019-12-31",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": None,
      "emi_amount": None,
      "date_closed": "2021-10-21",
      "date_opened": "2017-10-21",
      "high_credit": 207291,
      "member_name": "KOTAK BANK",
      "account_type": "Credit Card",
      "credit_limit": 260000,
      "account_number": "9406151000448987",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Oct 2021: 0",
        "Sep 2021: XXX",
        "Aug 2021: XXX",
        "Jul 2021: XXX",
        "Jun 2021: XXX",
        "May 2021: XXX",
        "Apr 2021: XXX",
        "Mar 2021: XXX",
        "Feb 2021: 0",
        "Jan 2021: 0",
        "Dec 2020: 0",
        "Nov 2020: 0",
        "Oct 2020: 0",
        "Sep 2020: 0",
        "Aug 2020: 0",
        "Jul 2020: 0",
        "Jun 2020: 0",
        "May 2020: 0",
        "Apr 2020: 0",
        "Mar 2020: 0",
        "Feb 2020: 0",
        "Jan 2020: 0"
      ],
      "payment_end_date": "2021-10-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2019-10-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2021-01-02",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2021-10-31",
      "written_off_amount_principal": None
    },
    {
      "status": "CLOSED",
      "ownership": "Individual",
      "cash_limit": 15590,
      "emi_amount": None,
      "date_closed": "2023-08-05",
      "date_opened": "2020-11-21",
      "high_credit": 224383,
      "member_name": "RBL BANK",
      "account_type": "Credit Card",
      "credit_limit": 225000,
      "account_number": "0007476880000053954",
      "amount_overdue": None,
      "current_balance": None,
      "payment_history": [
        "Aug 2023: XXX",
        "Jul 2023: XXX",
        "Jun 2023: 0",
        "May 2023: 0",
        "Apr 2023: 0",
        "Mar 2023: 0",
        "Feb 2023: 0",
        "Jan 2023: 0",
        "Dec 2022: 0",
        "Nov 2022: 11",
        "Oct 2022: 0",
        "Sep 2022: 0",
        "Aug 2022: 0",
        "Jul 2022: 0",
        "Jun 2022: 0",
        "May 2022: 0",
        "Apr 2022: 0",
        "Mar 2022: 0",
        "Feb 2022: 0",
        "Jan 2022: 0",
        "Dec 2021: 0",
        "Nov 2021: 0",
        "Oct 2021: 0",
        "Sep 2021: 0",
        "Aug 2021: 0",
        "Jul 2021: 0",
        "Jun 2021: 0",
        "May 2021: 0",
        "Apr 2021: 0",
        "Mar 2021: 0",
        "Feb 2021: 0",
        "Jan 2021: 0",
        "Dec 2020: 0",
        "Nov 2020: 0"
      ],
      "payment_end_date": "2023-08-01",
      "rate_of_interest": None,
      "repayment_tenure": None,
      "payment_frequency": "Monthly",
      "settlement_amount": None,
      "payment_start_date": "2020-11-01",
      "type_of_collateral": None,
      "value_of_collateral": None,
      "date_of_last_payment": "2023-05-06",
      "actual_payment_amount": None,
      "credit_facility_status": None,
      "written_off_amount_total": None,
      "suit_filed_willful_default": None,
      "date_reported_and_certified": "2023-11-30",
      "written_off_amount_principal": None
    }
  ],
  "addresses": [],
  "inquiries": [
    {
      "member_name": "AXIS BANK",
      "date_of_enquiry": "2023-12-19",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "KOTAK BANK",
      "date_of_enquiry": "2023-12-13",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "DBS",
      "date_of_enquiry": "2023-11-17",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "KOTAK PRIME",
      "date_of_enquiry": "2023-11-08",
      "enquiry_purpose": "Auto Loan Personal"
    },
    {
      "member_name": "ICICI BANK",
      "date_of_enquiry": "2023-10-11",
      "enquiry_purpose": "Personal Loan"
    },
    {
      "member_name": "RBL BANK",
      "date_of_enquiry": "2023-10-10",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "NAVI",
      "date_of_enquiry": "2023-10-10",
      "enquiry_purpose": "Personal Loan"
    },
    {
      "member_name": "HDFC BANK",
      "date_of_enquiry": "2023-09-04",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "KOTAK BANK",
      "date_of_enquiry": "2023-08-17",
      "enquiry_purpose": "Personal Loan"
    },
    {
      "member_name": "AXIS BANK",
      "date_of_enquiry": "2023-07-02",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "HDFC BANK",
      "date_of_enquiry": "2023-06-02",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "HSBC",
      "date_of_enquiry": "2023-03-15",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "AXIS BANK",
      "date_of_enquiry": "2023-03-09",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "NAHAR",
      "date_of_enquiry": "2022-09-14",
      "enquiry_purpose": "Consumer Loan"
    },
    {
      "member_name": "BAJAJ FIN LTD",
      "date_of_enquiry": "2022-09-05",
      "enquiry_purpose": "Personal Loan"
    },
    {
      "member_name": "INDUSIND BANK",
      "date_of_enquiry": "2022-08-09",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "NDXP",
      "date_of_enquiry": "2022-06-19",
      "enquiry_purpose": "Other"
    },
    {
      "member_name": "SBMBKINDIA",
      "date_of_enquiry": "2022-05-26",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "KOTAK PRIME",
      "date_of_enquiry": "2022-02-16",
      "enquiry_purpose": "Auto Loan Personal"
    },
    {
      "member_name": "INDUSIND BANK",
      "date_of_enquiry": "2022-01-28",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "KOTAK PRIME",
      "date_of_enquiry": "2022-01-21",
      "enquiry_purpose": "Auto Loan Personal"
    },
    {
      "member_name": "IDFC FIRST BANK",
      "date_of_enquiry": "2021-12-19",
      "enquiry_purpose": "Personal Loan"
    },
    {
      "member_name": "IDFC FIRST BANK",
      "date_of_enquiry": "2021-10-21",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "BAJAJ FIN LTD",
      "date_of_enquiry": "2021-10-18",
      "enquiry_purpose": "Other"
    },
    {
      "member_name": "BOB FINANCIAL",
      "date_of_enquiry": "2021-10-16",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "BAJAJ FIN LTD",
      "date_of_enquiry": "2021-09-19",
      "enquiry_purpose": "Consumer Loan"
    },
    {
      "member_name": "NDXP",
      "date_of_enquiry": "2021-08-23",
      "enquiry_purpose": "Other"
    },
    {
      "member_name": "IDFC FIRST BANK",
      "date_of_enquiry": "2021-07-08",
      "enquiry_purpose": "Consumer Loan"
    },
    {
      "member_name": "KOTAK BANK",
      "date_of_enquiry": "2021-07-06",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "AXIS BANK",
      "date_of_enquiry": "2021-06-22",
      "enquiry_purpose": "Auto Loan Personal"
    },
    {
      "member_name": "RBL BANK",
      "date_of_enquiry": "2021-06-12",
      "enquiry_purpose": "Credit Card"
    },
    {
      "member_name": "HDFC BANK",
      "date_of_enquiry": "2021-06-11",
      "enquiry_purpose": "Credit Card"
    }
  ],
  "cibil_score": 748,
  "customer_id": "USER_a2924608-1ea3-4438-ad64-d79dce2193d4",
  "report_date": "2024-05-24",
  "customer_age": 0,
  "regional_data": {},
  "score_history": [],
  "monthly_income": 0,
  "portfolio_data": {},
  "public_records": {},
  "total_accounts": 0,
  "active_accounts": 0,
  "address_details": [
    {
      "city": "Telangana",
      "address": "HNO LIG 446 THIRD FLOOR KPHB 7TH PHASE MEDCHAL MALKAJGIRI",
      "pincode": "500072",
      "category": "Not Categorized",
      "date_reported": "2024-04-20",
      "residence_code": "-"
    },
    {
      "city": "Andhra Pradesh",
      "address": "H NO LIG 446, THIRD FLOOR KPHB KPHB 7TH PHASE BACK SIDE OF ANUKURA HOSP HYDERABAD",
      "pincode": "500072",
      "category": "Residence Address",
      "date_reported": "2024-03-17",
      "residence_code": "Rented"
    },
    {
      "city": "Telangana",
      "address": "LIG 446 THIRD FLOOR 446 K P H B PHASE 7, KUKATPALLY, HYDERABAD, TELANGANA 500085, HYDERABAD",
      "pincode": "500085",
      "category": "Residence Address",
      "date_reported": "2024-01-31",
      "residence_code": "Owned"
    },
    {
      "city": "Telangana",
      "address": "APOLLO POWER SYSTEMS B NO 10 APEX MIND SPACE SNO 64 APIIC SOFTWARE LAYOUT MADHAPUR HYDERABAD",
      "pincode": "500081",
      "category": "Residence Address",
      "date_reported": "2024-01-31",
      "residence_code": "-"
    }
  ],
  "closed_accounts": 0,
  "contact_details": {
    "telephone_number": "919494390965",
    "telephone_extension": "-",
    "telephone_number_type": "Mobile Phone"
  },
  "employment_type": "",
  "application_data": [],
  "personal_details": {
    "name": "BALA GOPALA KRISHNA BALA GOPALA KRISHNA",
    "gender": "Male",
    "date_of_birth": "1996-07-18"
  },
  "time_series_data": {},
  "employment_details": {
    "account_type": "Credit Card",
    "date_reported": "2024-01-31"
  },
  "score_distribution": [],
  "previous_utilization": 0,
  "identification_details": {
    "id_number": "BUHPG0284J",
    "identification_type": "Income Tax ID Number (PAN)"
  },
  "relationship_length_years": 0
}


# ==================== DEMO RUNNER ====================
# if __name__ == "__main__":
#     # Create sample data
#     sample_data = create_sample_cibil_json()
    
#     # Initialize analyzer
#     analyzer = CIBILRiskAnalyzer(sample_data, debug=True)
    
#     # Generate comprehensive API response
#     api_response = analyzer.generate_api_response()
#     # api_response = analyzer._execute_segmentation()
    
#     # Print results
#     print(json.dumps(api_response, indent=2, default=str))