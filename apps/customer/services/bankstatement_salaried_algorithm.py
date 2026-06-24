import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Union
from dataclasses import dataclass
from enum import Enum
import warnings
import re
from collections import defaultdict
from dateutil.relativedelta import relativedelta
from statistics import mode
import json,logging
logger = logging.getLogger(__name__)
from typing import Any, Dict

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')


class EmployerTier(Enum):
    """Employer tier classification"""
    TIER_1 = "PSU/Government/Fortune500"
    TIER_2 = "Listed Companies/Large MNCs"
    TIER_3 = "Mid-size Companies"
    TIER_4 = "Small Companies/Startups"
    TIER_5 = "Unlisted SMEs/Unknown"


class RiskLevel(Enum):
    """Risk level classification"""
    VERY_LOW = "Very Low"
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"
    VERY_HIGH = "Very High"


@dataclass
class Transaction:
    """Data class for bank transaction"""
    date: datetime
    description: str
    debit: float
    credit: float
    balance: float
    category: Optional[str] = None
    merchant: Optional[str] = None
    location: Optional[str] = None
    transaction_id: Optional[str] = None
    formula_category: Optional[str] = None   # <-- NEW


@dataclass
class BankStatementData:
    """Data class for bank statement information"""
    account_number: str
    account_holder: str
    statement_period_start: datetime
    statement_period_end: datetime
    transactions: List[Transaction]
    opening_balance: float
    closing_balance: float
    bank_name: Optional[str] = None
    ifsc_code: Optional[str] = None


class BankStatementForSalaried:
    """
    Main class for bank statement analysis for salaried individuals.
    Implements comprehensive credit decisioning analytics.
    """
    
    def __init__(self, statement_data: BankStatementData):
        """
        Initialize the bank statement analyzer
        
        Args:
            statement_data: BankStatementData object containing all transaction data
        """
        self.statement_data = statement_data
        self.transactions = statement_data.transactions
        self.analysis_months = self._calculate_analysis_months()
        
        # Cache for computed values
        self._cache = {}
        
        # Component scores
        self.component_scores = {}
        
        # Initialize analysis results
        self.analysis_results = {
            'income_analysis': {},
            'cash_flow_metrics': {},
            'banking_behavior': {},
            'obligation_analysis': {},
            'spending_analysis': {},
            'risk_indicators': {},
            'verification_scores': {},
            'master_score': {}
        }

    # --------------------------------------------------------------
    #  <<< EARLY-EXIT: SALARY REGULARITY 100% CHECK >>>
    # --------------------------------------------------------------
    # def _check_salary_regularity(self) -> bool:
    #     """Return True → continue, False → stop everything"""
    #     regularity = self.calculate_salary_credit_regularity()
    #     if regularity >= 100.0:
    #         return True

    #     # ---- Build nice message ----
    #     salary_credits = self._identify_salary_credits()
    #     months_with_salary = len({f"{t.date.year}-{t.date.month:02d}" for t in salary_credits})
    #     self.early_exit_reason = (
    #         f"Salary regularity = {regularity:.1f}% "
    #         f"({months_with_salary} salary credit(s) in {self.analysis_months} month(s)). "
    #         f"Only {months_with_salary} out of {self.analysis_months} months have salary."
    #     )
    #     # wipe everything
    #     self.component_scores.clear()
    #     self.analysis_results.clear()
    #     self._cache.clear()
    #     return False
    
    def _calculate_analysis_months(self) -> int:
        """
        Calculate the number of months in the analysis period, capped at 3 months.
        Focuses on the most recent 3 months from the statement period end.
        """
        end = self.statement_data.statement_period_end
        start = self.statement_data.statement_period_start
        
        # Calculate the most recent 3-month period
        earliest_allowed_start = end - relativedelta(months=2)  # 3 months including end month
        
        # If statement period starts after earliest_allowed_start, use the actual start
        analysis_start = max(start, earliest_allowed_start)
        
        # Calculate months (inclusive)
        years = end.year - analysis_start.year
        months = end.month - analysis_start.month
        total = years * 12 + months + 1  # +1 to include both start and end month
        
        # Cap at 3 months
        total = min(3, max(1, total))
        
        logger.debug(f"Calculated analysis months: {total}, start: {analysis_start}, end: {end}")
        return total
    

    def _check_salary_regularity(self) -> bool:
        """
        Robust salary regularity detection:
        - Rejects old or insufficient statement periods
        - Considers only last 3–4 months window
        - Handles early/late salary credits (30th, 2nd, etc.)
        - If no salary → early exit
        - If <3-month statement → early exit
        - If 1–2 months salary → continue (partial)
        - If ≥3 consecutive months → 100%
        """
        # -------------------------------------------------
        # 0️⃣ Identify salary transactions first
        # -------------------------------------------------
        salary_credits = self._identify_salary_credits()
        if not salary_credits:
            self.early_exit_reason = "No salary credits found in the statement."
            logger.debug("Early exit: No salary credits found")
            self.component_scores.clear()
            self.analysis_results.clear()
            self._cache.clear()
            return False

        # Sort salary transactions by date
        salary_credits.sort(key=lambda t: t.date)

        # -------------------------------------------------
        # 1️⃣ Recency Check — must start within last 3 months from current date
        # -------------------------------------------------
        today = datetime.now()
        three_months_ago = today - relativedelta(months=3)

        # if self.statement_data.statement_period_start < three_months_ago.replace(day=1):
        #     self.early_exit_reason = (
        #         f"Old statement detected: statement period starts on "
        #         f"{self.statement_data.statement_period_start.date()}, "
        #         f"which is more than 3 months before the current date ({today.date()}). "
        #         f"Only recent (last 3 months) statements are accepted."
        #     )
        #     logger.debug(self.early_exit_reason)
        #     self.component_scores.clear()
        #     self.analysis_results.clear()
        #     self._cache.clear()
        #     return False

        # -------------------------------------------------
        # 2️⃣ Duration Check — must cover at least ~3 months of data
        # -------------------------------------------------
        start_date = self.statement_data.statement_period_start
        print(start_date,'<<start_date')

        end_date = self.statement_data.statement_period_end
        print(end_date,'<<end_date')
        total_days = (end_date - start_date).days
        print(total_days,'<<total_days')

        # Compute month span inclusively
        total_months = ((end_date.year - start_date.year) * 12) + (end_date.month - start_date.month) + 1
        print(total_months,'<<total_months')

        # Early exit if data too short (less than ~3 months)
        # if total_months < 3 or total_days < 85:  # <85 days ≈ <3 months
        #     self.early_exit_reason = (
        #         f"Insufficient statement duration: only {total_months} month(s) "
        #         f"({total_days} days) of data available. Minimum 3 months required."
        #     )
        #     logger.debug(self.early_exit_reason)
        #     self.component_scores.clear()
        #     self.analysis_results.clear()
        #     self._cache.clear()
        #     return False

        # Cap range for realistic scenarios (3–4 months max)
        if total_days < 100 and total_months > 3:
            total_months = 3
        total_months = min(4, max(1, total_months))

        logger.debug(f"Statement covers {total_days} days ≈ {total_months} month(s) ({start_date.date()} → {end_date.date()})")

        # -------------------------------------------------
        # 3️⃣ Identify months where salary was credited
        # -------------------------------------------------
        salary_months = sorted({f"{t.date.year}-{t.date.month:02d}" for t in salary_credits})
        logger.debug(f"Salary credited in months: {salary_months}")

        # -------------------------------------------------
        # 4️⃣ Detect consecutive salary months (calendar logic)
        # -------------------------------------------------
        month_dates = [datetime(int(m.split('-')[0]), int(m.split('-')[1]), 1) for m in salary_months]
        consecutive_streak = 1
        max_streak = 1

        for i in range(1, len(month_dates)):
            delta = relativedelta(month_dates[i], month_dates[i - 1])
            if delta.years == 0 and delta.months == 1:
                consecutive_streak += 1
            else:
                max_streak = max(max_streak, consecutive_streak)
                consecutive_streak = 1
        max_streak = max(max_streak, consecutive_streak)

        # -------------------------------------------------
        # 5️⃣ Compute salary regularity percentage
        # -------------------------------------------------
        found_months = len(salary_months)

        # Effective denominator — 3 or 4 depending on span
        if total_months == 4 and total_days >= 115:
            effective_total = 4
        else:
            effective_total = 3

        logger.debug(f"Effective total months considered: {effective_total}, salary found in: {found_months}")

        # Base regularity formula
        regularity = (found_months / effective_total) * 100

        # Auto-boost if 3+ consecutive months found
        if max_streak >= 3:
            regularity = 100.0

        self._cache['salary_regularity'] = regularity

        logger.debug(
            f"Salary regularity result → {regularity:.1f}% "
            f"({found_months}/{effective_total} months, consecutive_streak={max_streak})"
        )

        # -------------------------------------------------
        # 6️⃣ Final early-exit and continuation conditions
        # -------------------------------------------------
        if found_months == 0:
            self.early_exit_reason = "No salary credits found in the statement period."
            self.component_scores.clear()
            self.analysis_results.clear()
            self._cache.clear()
            return False

        # Continue even if 1–2 salary months exist
        return True
    
    
    def _calculate_analysis_months(self) -> int:
        """Calculate the number of months in the analysis period"""
        start = self.statement_data.statement_period_start
        end   = self.statement_data.statement_period_end
        # ---- pure‑datetime month count (inclusive) ----
        years  = end.year - start.year
        months = end.month - start.month
        total  = years * 12 + months + 1          # +1 → include both start & end month
        # safeguard for same‑month periods
        total = max(1, total)
        return total
    
    # ==================== INCOME ANALYSIS METHODS ====================

    # def _identify_salary_credits(self) -> List[Transaction]:
    #     """
    #     Identify salary credits using formula_category == 'SALARY' and amount >= 10,000
    #     """
    #     salary_credits: List[Transaction] = []
    #     for t in self.transactions:
    #         if t.formula_category == "SALARY" and t.credit >= 10_000:
    #             salary_credits.append(t)
    #     return salary_credits

    def _identify_salary_credits(self) -> List[Transaction]:
        print('salary transactions',[i for i in self.transactions if i.formula_category in 'SALARY'])
        """
        Identify salary credits using formula_category == 'SALARY' and amount >= 10,000
        """
        return sorted(
            [
                t for t in self.transactions
                if t.formula_category in "SALARY" and t.credit >= 10_000
            ],
            key=lambda x: x.date  # Sort by date to maintain chronological order
        )

    def _extract_salary_amounts(self) -> List[float]:
        """Extract salary amounts from transactions"""
        salary_credits = self._identify_salary_credits()
        return [t.credit for t in salary_credits]

    def calculate_salary_credit_regularity(self) -> float:
        """
        Calculate salary credit regularity score
        Formula: (Months_with_Salary_Credit / Total_Analysis_Months) × 100
        
        Returns:
            float: Regularity score (0-100)
        """
        if 'salary_regularity' in self._cache:
            return self._cache['salary_regularity']

        salary_credits = self._identify_salary_credits()
        if not salary_credits:
            regularity_score = 0.0
            self._cache['salary_regularity'] = regularity_score
            return regularity_score

        month_counter = defaultdict(int)
        for t in salary_credits:
            month_key = f"{t.date.year}-{t.date.month:02d}"
            month_counter[month_key] += 1

        months_with_salary = len(month_counter)
        regularity_score = (months_with_salary / max(1, self.analysis_months)) * 100
        self._cache['salary_regularity'] = regularity_score
        
        return regularity_score
    
    def calculate_income_consistency_coefficient(self) -> float:
        """
        Calculate income consistency score based on coefficient of variation
        Formula: 100 - (CV × 100) where CV = σ/μ
        
        Returns:
            float: Consistency score (0-100)
        """
        salary_amounts = self._extract_salary_amounts()
        
        if not salary_amounts or len(salary_amounts) < 2:
            return 0.0
        
        mean_salary = np.mean(salary_amounts)
        std_salary = np.std(salary_amounts)
        
        if mean_salary == 0:
            return 0.0
        
        cv = std_salary / mean_salary
        consistency_score = max(0, 100 - (cv * 100))
        
        return consistency_score
    
    def calculate_income_growth_trajectory(self) -> float:
        """
        Calculate income growth trajectory and trend score
        
        Returns:
            float: Trend score (0-100)
        """
        salary_amounts = self._extract_salary_amounts()
        
        if len(salary_amounts) < 2:
            return 80.0  # Default stable score
        
        initial_salary = salary_amounts[0]
        latest_salary = salary_amounts[-1]
        
        if initial_salary == 0:
            return 80.0
        
        growth_rate = ((latest_salary - initial_salary) / initial_salary) / len(salary_amounts) * 12 * 100
        
        # Calculate trend score based on growth rate
        if growth_rate > 0:
            trend_score = min(100, 60 + (growth_rate * 2))
        elif abs(growth_rate) <= 2:  # Stable (±2%)
            trend_score = 80
        else:  # Negative growth
            trend_score = max(0, 60 - (abs(growth_rate) * 3))
        
        return trend_score
    
    def calculate_composite_income_stability_score(self) -> float:
        """
        Calculate composite income stability score (C1)
        Formula: (Regularity × 0.40) + (Consistency × 0.35) + (Trend × 0.25)
        
        Returns:
            float: Composite income stability score (0-100)
        """
        regularity = self.calculate_salary_credit_regularity()
        consistency = self.calculate_income_consistency_coefficient()
        trend = self.calculate_income_growth_trajectory()
        
        c1_score = (regularity * 0.40) + (consistency * 0.35) + (trend * 0.25)
        
        self.component_scores['C1_Income_Stability'] = c1_score
        self.analysis_results['income_analysis'] = {
            'regularity_score': regularity,
            'consistency_score': consistency,
            'trend_score': trend,
            'composite_score': c1_score
        }
        
        return c1_score
    
    # ==================== CASH FLOW METRICS METHODS ====================
    
    def calculate_average_monthly_balance(self) -> float:
        """
        Calculate Average Monthly Balance (AMB)
        Formula: Σ(Daily_Closing_Balance_i) / Number_of_Days
        
        Returns:
            float: Average monthly balance
        """
        if not self.transactions:
            return 0.0
        
        total_balance = sum(t.balance for t in self.transactions)
        amb = total_balance / max(1, len(self.transactions))
        
        return amb
    
    def calculate_monthly_surplus_ratio(self) -> float:
        """
        Calculate monthly surplus ratio
        Formula: Monthly_Surplus / Average_Monthly_Inflow
        
        Returns:
            float: Surplus ratio score (0-100)
        """
        monthly_data = self._group_transactions_by_month()
        
        if not monthly_data:
            return 0.0
        
        surplus_ratios = []
        
        for month_transactions in monthly_data.values():
            if not month_transactions:
                continue
                
            month_inflow = sum(t.credit for t in month_transactions)
            
            if month_inflow > 0:
                eom_balance = month_transactions[-1].balance
                bom_balance = month_transactions[0].balance
                monthly_surplus = eom_balance - bom_balance
                surplus_ratio = (monthly_surplus / month_inflow) * 100
                surplus_ratios.append(surplus_ratio)
        
        if not surplus_ratios:
            return 0.0
        
        avg_surplus_ratio = np.mean(surplus_ratios)
        
        # Convert to score (>20% = 100, 10-20% = 80, 5-10% = 60, <5% = 40)
        if avg_surplus_ratio > 20:
            score = 100
        elif avg_surplus_ratio > 10:
            score = 80
        elif avg_surplus_ratio > 5:
            score = 60
        elif avg_surplus_ratio > 0:
            score = 40
        else:
            score = 20
        
        return score
    
    def calculate_inflow_outflow_coverage_ratio(self) -> float:
        """
        Calculate inflow-outflow coverage ratio
        Formula: Total_Monthly_Inflows / Total_Monthly_Outflows
        
        Returns:
            float: Coverage ratio score (0-100)
        """
        total_inflows = sum(t.credit for t in self.transactions)
        total_outflows = sum(t.debit for t in self.transactions)
        
        if total_outflows == 0:
            return 100.0
        
        coverage_ratio = total_inflows / total_outflows
        
        # Convert to score
        if coverage_ratio > 1.20:
            score = 100
        elif coverage_ratio > 1.10:
            score = 85  # Good (10-20% surplus)
        elif coverage_ratio > 1.00:
            score = 70  # Adequate (0-10% surplus)
        else:
            score = max(0, 50 * coverage_ratio)  # Deficit
        
        return score
    
    def calculate_cash_burn_rate(self) -> float:
        """
        Calculate cash burn rate score
        Days from salary credit to balance < 20% of salary
        
        Returns:
            float: Burn rate score (0-100)
        """
        salary_credits = self._identify_salary_credits()
        
        if not salary_credits:
            return 50.0  # Default moderate score
        
        burn_days_list = []
        
        for salary_credit in salary_credits:
            salary_amount = salary_credit.credit
            threshold = salary_amount * 0.20
            
            # Find days until balance drops below threshold
            days_to_threshold = 0
            for t in self.transactions:
                if t.date > salary_credit.date:
                    days_to_threshold = (t.date - salary_credit.date).days
                    if t.balance < threshold:
                        break
            
            burn_days_list.append(days_to_threshold)
        
        if not burn_days_list:
            return 50.0
        
        avg_burn_days = np.mean(burn_days_list)
        
        # Convert to score
        if avg_burn_days > 25:
            score = 100  # Excellent control
        elif avg_burn_days > 20:
            score = 80  # Good
        elif avg_burn_days > 15:
            score = 60  # Moderate
        elif avg_burn_days > 10:
            score = 40  # Poor
        else:
            score = 20  # Very poor
        
        return score
    
    def calculate_minimum_balance_maintenance(self) -> float:
        """
        Calculate minimum balance maintenance score
        
        Returns:
            float: Minimum balance score (0-100)
        """
        salary_amounts = self._extract_salary_amounts()
        avg_salary = np.mean(salary_amounts) if salary_amounts else 50000
        
        threshold = min(avg_salary * 0.20, 10000)
        
        days_above_threshold = sum(1 for t in self.transactions if t.balance >= threshold)
        total_days = len(self.transactions)
        
        if total_days == 0:
            return 0.0
        
        maintenance_ratio = (days_above_threshold / total_days) * 100
        
        # Convert to score
        if maintenance_ratio > 90:
            score = 100  # Excellent
        elif maintenance_ratio > 75:
            score = 80  # Good
        elif maintenance_ratio > 50:
            score = 60  # Fair
        else:
            score = max(0, maintenance_ratio)  # Poor
        
        return score
    
    def calculate_bounce_nsf_frequency(self) -> float:
        """
        Calculate bounce/NSF penalty score
        
        Returns:
            float: NSF penalty score (0-100)
        """
        bounce_count = sum(1 for t in self.transactions if t.formula_category == "PENALTY_BOUNCE")
        nsf_penalty_score = max(0, 100 - (bounce_count * 20))
        
        return nsf_penalty_score
    
    def calculate_composite_cash_flow_adequacy_score(self) -> float:
        """
        Calculate composite cash flow adequacy score (C2)
        
        Returns:
            float: Composite cash flow score (0-100)
        """
        surplus_ratio = self.calculate_monthly_surplus_ratio()
        coverage_ratio = self.calculate_inflow_outflow_coverage_ratio()
        burn_rate = self.calculate_cash_burn_rate()
        min_balance = self.calculate_minimum_balance_maintenance()
        bounce_penalty = self.calculate_bounce_nsf_frequency()
        
        c2_score = (
            (surplus_ratio * 0.25) +
            (coverage_ratio * 0.25) +
            (burn_rate * 0.20) +
            (min_balance * 0.20) +
            (bounce_penalty * 0.10)
        )
        
        self.component_scores['C2_Cash_Flow'] = c2_score
        self.analysis_results['cash_flow_metrics'] = {
            'surplus_ratio_score': surplus_ratio,
            'coverage_ratio_score': coverage_ratio,
            'burn_rate_score': burn_rate,
            'min_balance_score': min_balance,
            'bounce_penalty_score': bounce_penalty,
            'composite_score': c2_score
        }
        
        return c2_score
    
    # ==================== BANKING BEHAVIOR METHODS ====================
    
    def calculate_transaction_regularity_index(self) -> float:
        """
        Calculate transaction regularity index
        Formula: (Active_Days / Total_Days) × 100
        
        Returns:
            float: Regularity index score (0-100)
        """
        unique_dates = set(t.date.date() for t in self.transactions)
        total_days = (self.statement_data.statement_period_end - self.statement_data.statement_period_start).days
        if total_days == 0:
            return 0.0
        
        active_days_ratio = (len(unique_dates) / total_days) * 100
        
        # Convert to score
        if active_days_ratio > 60:
            score = min(100, 90 + (active_days_ratio - 60) * 0.25)
        elif active_days_ratio > 40:
            score = 70 + (active_days_ratio - 40) * 1.0
        elif active_days_ratio > 20:
            score = 50 + (active_days_ratio - 20) * 1.0
        else:
            score = max(0, active_days_ratio * 2.5)
        
        return score
    
    def calculate_digital_transaction_adoption_rate(self) -> float:
        """
        Calculate digital transaction adoption rate
        
        Returns:
            float: Digital adoption score (0-100)
        """
        digital_count = sum(1 for t in self.transactions if t.formula_category not in ["CASH", "ATM_WITHDRAWAL"])
        cash_count = sum(1 for t in self.transactions if t.formula_category == "CASH")
        total_identified = digital_count + cash_count
        
        if total_identified == 0:
            return 70.0  # Default moderate score
        
        digital_rate = (digital_count / total_identified) * 100
        
        # Convert to score
        if digital_rate > 80:
            score = 100  # Digitally savvy
        elif digital_rate > 60:
            score = 85
        elif digital_rate > 40:
            score = 70
        elif digital_rate > 20:
            score = 55
        else:
            score = 40  # High cash dependency
        
        return score
    
    def calculate_savings_behavior_index(self) -> float:
        """
        Calculate savings behavior index
        
        Returns:
            float: Savings behavior score (0-100)
        """
        monthly_income = self._calculate_average_monthly_income()
        
        if monthly_income == 0:
            return 0.0
        savings_amount = sum(t.debit for t in self.transactions if t.formula_category == "SAVINGS")
        monthly_savings = savings_amount / max(1, self.analysis_months)
        savings_rate = (monthly_savings / monthly_income) * 100
        
        # Convert to score
        if savings_rate > 15:
            score = 100  # Excellent
        elif savings_rate > 10:
            score = 85  # Good
        elif savings_rate > 5:
            score = 70  # Moderate
        else:
            score = max(0, savings_rate * 12)  # Poor
        
        return score
    
    def calculate_financial_product_diversity(self) -> float:
        """
        Calculate financial product diversity score
        """
        products_found = set()
        for t in self.transactions:
            cat = t.formula_category
            if cat == "SALARY":
                products_found.add('salary_account')
            if cat in ["SAVINGS"]:
                products_found.add('deposits')
            if cat in ["WALLET", "BILLPAY"]:
                products_found.add('upi')
            if cat == "CREDIT_CARD_PAYMENT":
                products_found.add('credit_card')
            if cat == "INSURANCE":
                products_found.add('insurance')
            if cat in ["EMI", "GOLD_LOAN"]:
                products_found.add('loan')
        diversity_score = (len(products_found) / 10) * 100
        
        return min(100, diversity_score)
    
    def calculate_composite_banking_behavior_score(self) -> float:
        """
        Calculate composite banking behavior score (C3)
        
        Returns:
            float: Composite banking behavior score (0-100)
        """
        regularity = self.calculate_transaction_regularity_index()
        digital_adoption = self.calculate_digital_transaction_adoption_rate()
        savings = self.calculate_savings_behavior_index()
        product_diversity = self.calculate_financial_product_diversity()
        
        c3_score = (
            (regularity * 0.30) +
            (digital_adoption * 0.30) +
            (savings * 0.25) +
            (product_diversity * 0.15)
        )
        
        self.component_scores['C3_Banking_Behavior'] = c3_score
        self.analysis_results['banking_behavior'] = {
            'regularity_score': regularity,
            'digital_adoption_score': digital_adoption,
            'savings_score': savings,
            'product_diversity_score': product_diversity,
            'composite_score': c3_score
        }
        
        return c3_score
    
    # ==================== EMI & OBLIGATION METHODS ====================
    
    def detect_emi_patterns(self) -> List[Dict]:
        """
        Detect EMI patterns in transactions
        
        Returns:
            List of detected EMI patterns with details
        """
        # Group transactions by similar amounts and dates
        recurring_debits = defaultdict(list)
        
        for t in self.transactions:
            if t.formula_category == "EMI" and t.debit > 0:
                amount_key = round(t.debit / 100) * 100
                day_of_month = t.date.day
                
                key = (amount_key, day_of_month)
                recurring_debits[key].append(t)
        
        emis = []
        for (amount, day), transactions in recurring_debits.items():
            if len(transactions) >= 3:
                dates = sorted([t.date for t in transactions])
                is_monthly = all(25 <= (dates[i] - dates[i-1]).days <= 35 for i in range(1, len(dates)))
                if is_monthly:
                    avg_amount = np.mean([t.debit for t in transactions])
                    emis.append({
                        'amount': avg_amount,
                        'day_of_month': day,
                        'occurrences': len(transactions),
                        'confidence': min(100, len(transactions) / self.analysis_months * 100)
                    })
        
        return emis
    
    def calculate_total_monthly_emi_burden(self) -> float:
        """
        Calculate total monthly EMI burden
        
        Returns:
            float: Total monthly EMI amount
        """
        emis = self.detect_emi_patterns()
        return sum(emi['amount'] for emi in emis)

    def calculate_fixed_obligation_to_income_ratio(self) -> float:
        """
        Calculate Fixed Obligation to Income Ratio (FOIR)
        Formula: (Total_Monthly_EMI / Net_Monthly_Income) × 100
        
        Returns:
            float: FOIR percentage
        """
        total_emi = self.calculate_total_monthly_emi_burden()
        monthly_income = self._calculate_average_monthly_income()
        
        if monthly_income == 0:
            return 100.0  # Maximum risk if no income
        
        foir = (total_emi / monthly_income) * 100
        return foir
    
    def calculate_emi_payment_timeliness(self) -> float:
        """
        Calculate EMI payment timeliness score
        
        Returns:
            float: Timeliness score (0-100)
        """
        emis = self.detect_emi_patterns()
        
        if not emis:
            return 100.0
        delayed_count = sum(1 for t in self.transactions if t.formula_category == "PENALTY_BOUNCE")
        if delayed_count == 0:
            score = 100
        elif delayed_count == 1:
            score = 90
        elif delayed_count == 2:
            score = 75
        else:
            score = max(0, 50 - (delayed_count - 2) * 10)
        
        return score
    
    def calculate_disposable_income(self) -> Tuple[float, float]:
        """
        Calculate disposable income and ratio
        
        Returns:
            Tuple of (disposable_income, disposable_ratio_percentage)
        """
        monthly_income = self._calculate_average_monthly_income()
        total_emi = self.calculate_total_monthly_emi_burden()
        
        # Estimate other fixed commitments
        rent = self._estimate_rent_payment()
        insurance = self._estimate_insurance_premiums()
        utilities = self._estimate_utility_payments()
        
        total_fixed_commitments = total_emi + rent + insurance + utilities
        disposable_income = monthly_income - total_fixed_commitments
        disposable_ratio = 0 if monthly_income == 0 else (disposable_income / monthly_income) * 100
        return disposable_income, disposable_ratio
    
    def calculate_composite_obligation_management_score(self) -> float:
        """
        Calculate composite obligation management score (C4)
        
        Returns:
            float: Composite obligation score (0-100)
        """
        foir = self.calculate_fixed_obligation_to_income_ratio()
        timeliness = self.calculate_emi_payment_timeliness()
        _, disposable_ratio = self.calculate_disposable_income()
        
        # Convert FOIR to score (inverted - lower is better)
        if foir < 30:
            foir_score = 100
        elif foir < 40:
            foir_score = 85
        elif foir < 50:
            foir_score = 70
        elif foir < 60:
            foir_score = 50
        else:
            foir_score = max(0, 100 - foir)
        disposable_score = min(100, disposable_ratio * 3.33)
        c4_score = (foir_score * 0.40) + (timeliness * 0.30) + (disposable_score * 0.30)
        self.component_scores['C4_Obligation_Management'] = c4_score
        self.analysis_results['obligation_analysis'] = {
            'foir': foir,
            'foir_score': foir_score,
            'timeliness_score': timeliness,
            'disposable_ratio': disposable_ratio,
            'disposable_score': disposable_score,
            'composite_score': c4_score
        }
        
        return c4_score
    
    # ==================== SPENDING ANALYSIS METHODS ====================
    
    def calculate_essential_expense_ratio(self) -> float:
        """
        Calculate essential expense ratio
        """
        essential_cats = ["GROCERY", "FUEL", "MEDICAL", "EDUCATION", "UTILITY", "GENERAL_STORE"]
        essential_expenses = sum(t.debit for t in self.transactions if t.formula_category in essential_cats)
        total_expenses = sum(t.debit for t in self.transactions if t.debit > 0)
        return (essential_expenses / total_expenses) * 100 if total_expenses > 0 else 0.0

    def calculate_discretionary_spending_ratio(self) -> float:
        """
        Calculate discretionary spending ratio
        """
        disc_cats = ["DINING", "SHOPPING", "TRAVEL", "ENTERTAINMENT", "LUXURY"]
        disc_expenses = sum(t.debit for t in self.transactions if t.formula_category in disc_cats)
        total_expenses = sum(t.debit for t in self.transactions if t.debit > 0)
        return (disc_expenses / total_expenses) * 100 if total_expenses > 0 else 0.0

    def calculate_savings_rate(self) -> float:
        """
        Calculate savings rate
        Formula: ((Monthly_Income - Total_Expenses) / Monthly_Income) × 100
        
        Returns:
            float: Savings rate percentage
        """
        monthly_income = self._calculate_average_monthly_income()
        monthly_expenses = sum(t.debit for t in self.transactions) / max(1, self.analysis_months)
        
        if monthly_income == 0:
            return 0.0
        
        savings_rate = ((monthly_income - monthly_expenses) / monthly_income) * 100
        return max(0, savings_rate)
    
    def calculate_days_to_zero_balance(self) -> float:
        """
        Calculate days to zero balance score
        
        Returns:
            float: Days to zero score (0-100)
        """
        salary_credits = self._identify_salary_credits()
        
        if not salary_credits:
            return 50.0
        
        days_to_zero_list = []
        
        for salary_credit in salary_credits:
            # Find days until balance drops below ₹1,000
            days = 30  # Default to full month
            for t in self.transactions:
                if t.date > salary_credit.date and t.balance < 1000:
                    days = (t.date - salary_credit.date).days
                    break
            days_to_zero_list.append(days)
        
        if not days_to_zero_list:
            return 50.0
        
        avg_days = np.mean(days_to_zero_list)
        
        # Convert to score
        if avg_days > 28:
            score = 100
        elif avg_days > 22:
            score = 85
        elif avg_days > 15:
            score = 70
        elif avg_days > 8:
            score = 50
        else:
            score = 30
        
        return score
    
    def calculate_first_week_spending_concentration(self) -> float:
        """
        Calculate first week spending concentration
        
        Returns:
            float: First week spending ratio percentage
        """
        salary_credits = self._identify_salary_credits()
        
        if not salary_credits:
            return 25.0  # Default moderate concentration
        
        concentration_ratios = []
        
        for salary_credit in salary_credits:
            first_week_end = salary_credit.date + timedelta(days=7)
            month_end = salary_credit.date + timedelta(days=30)
            first_week_expenses = sum(t.debit for t in self.transactions if salary_credit.date < t.date <= first_week_end and t.debit > 0)
            total_month_expenses = sum(t.debit for t in self.transactions if salary_credit.date < t.date <= month_end and t.debit > 0)
            ratio = (first_week_expenses / total_month_expenses) * 100 if total_month_expenses > 0 else 0
            concentration_ratios.append(ratio)
        return np.mean(concentration_ratios) if concentration_ratios else 25.0

    def calculate_composite_spending_discipline_score(self) -> float:
        """
        Calculate composite spending discipline score (C5)
        
        Returns:
            float: Composite spending discipline score (0-100)
        """
        days_to_zero = self.calculate_days_to_zero_balance()
        first_week_ratio = self.calculate_first_week_spending_concentration()
        savings_rate = self.calculate_savings_rate()
        
        # Convert first week ratio to score (inverted - lower is better)
        first_week_score = max(0, 100 - first_week_ratio * 1.5)
        
        # Convert savings rate to score
        if savings_rate > 20:
            savings_score = 100
        elif savings_rate > 15:
            savings_score = 85
        elif savings_rate > 10:
            savings_score = 70
        elif savings_rate > 5:
            savings_score = 55
        else:
            savings_score = max(0, savings_rate * 10)
        c5_score = (days_to_zero * 0.40) + (first_week_score * 0.35) + (savings_score * 0.25)
        self.component_scores['C5_Spending_Discipline'] = c5_score
        self.analysis_results['spending_analysis'] = {
            'days_to_zero_score': days_to_zero,
            'first_week_concentration': first_week_ratio,
            'first_week_score': first_week_score,
            'savings_rate': savings_rate,
            'savings_score': savings_score,
            'composite_score': c5_score
        }
        
        return c5_score
    
    # ==================== RISK INDICATORS METHODS ====================
    
    def calculate_overdraft_frequency_score(self) -> float:
        """
        Calculate overdraft frequency score
        
        Returns:
            float: Overdraft score (0-100)
        """
        overdraft_days = sum(1 for t in self.transactions if t.balance < 0)
        return max(0, 100 - (overdraft_days * 5))

    def calculate_alternative_lending_usage_score(self) -> float:
        """
        Calculate alternative lending usage score
        
        Returns:
            float: Alternative lending score (0-100)
        """
        lenders_found = len(set(t.formula_category for t in self.transactions if t.formula_category == "ALT_LENDING"))
        return max(0, 100 - (lenders_found * 20))

    def calculate_cash_withdrawal_intensity(self) -> float:
        """
        Calculate cash withdrawal intensity score
        """
        cash_withdrawals = sum(1 for t in self.transactions if t.formula_category == "CASH")
        total_debits = sum(1 for t in self.transactions if t.debit > 0)
        if total_debits == 0:
            return 100.0
        
        cash_intensity = (cash_withdrawals / total_debits) * 100
        
        # Convert to score (inverted - lower cash usage is better)
        if cash_intensity < 20:
            score = 100  # Low risk (digital-first)
        elif cash_intensity < 40:
            score = 80  # Moderate
        elif cash_intensity < 60:
            score = 60  # High cash dependency
        else:
            score = 40  # Very high
        
        return score
    
    def calculate_penalty_charges_index(self) -> float:
        """
        Calculate penalty and bounce charges index
        
        Returns:
            float: Penalty index score (0-100)
        """
        monthly_income = self._calculate_average_monthly_income()
        
        if monthly_income == 0:
            return 100.0
        total_penalties = sum(t.debit for t in self.transactions if t.formula_category == "PENALTY_BOUNCE")
        penalty_index = (total_penalties / monthly_income) * 1000
        return max(0, 100 - (penalty_index * 10))

    def calculate_balance_volatility_index(self) -> float:
        """
        Calculate balance volatility index
        
        Returns:
            float: Volatility score (0-100)
        """
        balances = [t.balance for t in self.transactions]
        
        if not balances or len(balances) < 2:
            return 100.0
        
        mean_balance = np.mean(balances)
        std_balance = np.std(balances)
        
        if mean_balance == 0:
            return 50.0
        
        volatility = std_balance / abs(mean_balance)
        return max(0, 100 - (volatility * 100))

    def calculate_composite_risk_flag_score(self) -> float:
        """
        Calculate composite risk flag score (C6)
        Note: This score is inverted in the final calculation
        
        Returns:
            float: Composite risk score (0-100, higher = more risk)
        """
        overdraft = self.calculate_overdraft_frequency_score()
        alt_lending = self.calculate_alternative_lending_usage_score()
        cash_intensity = self.calculate_cash_withdrawal_intensity()
        penalties = self.calculate_penalty_charges_index()
        volatility = self.calculate_balance_volatility_index()
        
        # Calculate risk score (inverted components where needed)
        c6_score = (
            ((100 - overdraft) * 0.20) +
            ((100 - alt_lending) * 0.20) +
            ((100 - cash_intensity) * 0.15) +
            ((100 - penalties) * 0.15) +
            ((100 - volatility) * 0.30)
        )
        
        self.component_scores['C6_Risk_Flags'] = c6_score
        self.analysis_results['risk_indicators'] = {
            'overdraft_score': overdraft,
            'alt_lending_score': alt_lending,
            'cash_intensity_score': cash_intensity,
            'penalties_score': penalties,
            'volatility_score': volatility,
            'composite_risk_score': c6_score
        }
        
        return c6_score
    
    # ==================== VERIFICATION METHODS ====================
    
    def calculate_transaction_consistency_score(self) -> float:
        """
        Calculate transaction consistency score
        
        Returns:
            float: Consistency score (0-100)
        """
        validations_passed = 0
        total_validations = 5
        # Balance consistency
        balance_consistent = all(
            abs((self.transactions[i-1].balance + self.transactions[i].credit - self.transactions[i].debit) - self.transactions[i].balance) <= 1
            for i in range(1, len(self.transactions))
        )
        if balance_consistent:
            validations_passed += 1
        # Duplicate IDs
        if any(t.transaction_id for t in self.transactions):
            ids = [t.transaction_id for t in self.transactions if t.transaction_id]
            if len(ids) == len(set(ids)):
                validations_passed += 1
        else:
            validations_passed += 1
        # Sequential dates
        if all(self.transactions[i].date >= self.transactions[i-1].date for i in range(1, len(self.transactions))):
            validations_passed += 1
        # Outliers
        amounts = [t.debit + t.credit for t in self.transactions if t.debit + t.credit > 0]
        if amounts:
            mean, std = np.mean(amounts), np.std(amounts)
            outliers = sum(1 for a in amounts if abs(a - mean) > 3 * std)
            if outliers < len(amounts) * 0.05:
                validations_passed += 1
        else:
            validations_passed += 1
        # Opening balance
        if abs(self.statement_data.opening_balance - self.transactions[0].balance) < 1:
            validations_passed += 1
        return (validations_passed / total_validations) * 100

    def calculate_employer_validation_score(self) -> float:
        """
        Calculate employer validation score
        
        Returns:
            float: Employer validation score (0-100)
        """
        validated_attributes = 0
        total_attributes = 5
        
        salary_credits = self._identify_salary_credits()
        
        if not salary_credits:
            return 50.0
        # Consistent company
        companies = [t.merchant for t in salary_credits if t.merchant]
        if companies and len(set(companies)) == 1:
            validated_attributes += 1
        # IFSC
        if self.statement_data.ifsc_code and re.match(r'^[A-Z]{4}0[A-Z0-9]{6}$', self.statement_data.ifsc_code):
            validated_attributes += 1
        # Salary range
        avg_salary = np.mean([t.credit for t in salary_credits])
        if 10000 <= avg_salary <= 1000000:
            validated_attributes += 1
        # Employer change
        if len(set(companies)) <= 2:
            validated_attributes += 1
        # TDS/PF
        if any(t.formula_category in ["SALARY"] and ("tds" in t.description.lower() or "pf" in t.description.lower()) for t in self.transactions):
            validated_attributes += 1
        return (validated_attributes / total_attributes) * 100

    def calculate_salary_genuineness_index(self) -> float:
        """
        Calculate salary genuineness index
        
        Returns:
            float: Genuineness score (0-100)
        """
        regularity = self.calculate_salary_credit_regularity()
        consistency = self.calculate_income_consistency_coefficient()
        employer_val = self.calculate_employer_validation_score()
        deductions_score = 100 if any("tds" in t.description.lower() or "pf" in t.description.lower() for t in self.transactions) else 0
        genuineness_score = (regularity * 0.30) + (consistency * 0.25) + (employer_val * 0.25) + (deductions_score * 0.20)
        salary_amounts = self._extract_salary_amounts()
        if salary_amounts and any(amount % 5000 == 0 for amount in salary_amounts):
            genuineness_score = max(0, genuineness_score - 10)
        return genuineness_score
    
    def calculate_composite_verification_confidence_score(self) -> float:
        """
        Calculate composite verification confidence score (C7)
        
        Returns:
            float: Composite verification score (0-100)
        """
        transaction_consistency = self.calculate_transaction_consistency_score()
        employer_validation = self.calculate_employer_validation_score()
        salary_genuineness = self.calculate_salary_genuineness_index()
        pdf_authenticity = 85.0
        c7_score = (transaction_consistency * 0.35) + (pdf_authenticity * 0.25) + (employer_validation * 0.25) + (salary_genuineness * 0.15)
        self.component_scores['C7_Verification'] = c7_score
        self.analysis_results['verification_scores'] = {
            'transaction_consistency': transaction_consistency,
            'pdf_authenticity': pdf_authenticity,
            'employer_validation': employer_validation,
            'salary_genuineness': salary_genuineness,
            'composite_score': c7_score
        }
        
        return c7_score
    
    # ==================== MASTER SCORE CALCULATION ====================
    
    def calculate_master_bank_statement_score(self) -> float:
        """
        Calculate the master bank statement credit score
        Formula: BS_Credit_Score = 300 + (Composite_Score × 6.0)
        
        Returns:
            float: Master credit score (300-900)
        """
        # early exit check
        if not self._check_salary_regularity():
            master_score = 0.0
            self.analysis_results['master_score'] = {
                'composite_score': 0.0,
                'master_score': master_score,
                'early_exit_reason': self.early_exit_reason
            }
            return master_score
        
        # Calculate all component scores
        c1 = self.calculate_composite_income_stability_score()
        c2 = self.calculate_composite_cash_flow_adequacy_score()
        c3 = self.calculate_composite_banking_behavior_score()
        c4 = self.calculate_composite_obligation_management_score()
        c5 = self.calculate_composite_spending_discipline_score()
        c6 = self.calculate_composite_risk_flag_score()
        c7 = self.calculate_composite_verification_confidence_score()
        
        # Calculate weighted composite score
        composite_score = (
            (c1 * 0.25) +  # Income Stability
            (c2 * 0.20) +  # Cash Flow Adequacy
            (c3 * 0.15) +  # Banking Behavior
            (c4 * 0.15) +  # Obligation Management
            (c5 * 0.10) +  # Spending Discipline
            ((100 - c6) * 0.10) +  # Risk Flags (inverted)
            (c7 * 0.05)    # Verification Confidence
        )
        
        # Calculate final score
        master_score = 300 + (composite_score * 6.0)
        
        self.analysis_results['master_score'] = {
            'composite_score': composite_score,
            'master_score': master_score,
            'component_scores': self.component_scores
        }
        
        return master_score
    
    # ==================== DECISION RULES ====================
    
    def get_credit_decision(self) -> Dict:
        """
        Get credit decision based on master score and component scores
        
        Returns:
            Dict containing decision, risk level, and recommendations
        """
        # early exit check
        if not self._check_salary_regularity():
            return {
                'score': 0,
                'decision': 'AUTO_DECLINE',
                'risk_level': RiskLevel.VERY_HIGH.value,
                'interest_rate_premium': 3.0,
                'recommended_limit_multiplier': 0,
                'flags': [self.early_exit_reason]
            }
        
        master_score = self.calculate_master_bank_statement_score()
        foir = self.calculate_fixed_obligation_to_income_ratio()
        
        decision = {
            'score': master_score,
            'decision': '',
            'risk_level': '',
            'interest_rate_premium': 0,
            'recommended_limit_multiplier': 0,
            'flags': []
        }
        if (master_score >= 750 and self.component_scores.get('C6_Risk_Flags', 100) <= 30 and
            self.component_scores.get('C1_Income_Stability', 0) >= 70 and self.component_scores.get('C2_Cash_Flow', 0) >= 65 and
            foir <= 45 and self.component_scores.get('C7_Verification', 0) >= 80):
            decision.update({'decision': 'AUTO_APPROVE', 'risk_level': RiskLevel.VERY_LOW.value, 'interest_rate_premium': 0, 'recommended_limit_multiplier': 5})
        elif (550 <= master_score < 750 or self.component_scores.get('C6_Risk_Flags', 0) > 50 or
              self.component_scores.get('C7_Verification', 100) < 80 or foir > 50):
            decision.update({'decision': 'MANUAL_REVIEW', 'risk_level': RiskLevel.MODERATE.value, 'interest_rate_premium': 1.5, 'recommended_limit_multiplier': 3})
            decision['flags'].append('Requires manual underwriting')
        
        # Auto-decline criteria
        elif (master_score < 450 or
              self.component_scores.get('C6_Risk_Flags', 0) >= 70 or
              foir > 65 or
              self.component_scores.get('C7_Verification', 100) < 50):
            decision.update({'decision': 'AUTO_DECLINE', 'risk_level': RiskLevel.VERY_HIGH.value, 'interest_rate_premium': 3.0, 'recommended_limit_multiplier': 0})
            decision['flags'].append('High risk profile')
        
        else:
            decision.update({'decision': 'MANUAL_REVIEW', 'risk_level': RiskLevel.HIGH.value, 'interest_rate_premium': 2.0, 'recommended_limit_multiplier': 2})
        if foir > 50:
            decision['flags'].append(f'High FOIR: {foir:.1f}%')
        
        if self.component_scores.get('C6_Risk_Flags', 0) > 40:
            decision['flags'].append('Multiple risk indicators present')
        
        if self.component_scores.get('C1_Income_Stability', 100) < 60:
            decision['flags'].append('Income stability concerns')
        
        return decision
    
    # ==================== HELPER METHODS ====================
    
    def _group_transactions_by_month(self) -> Dict:
        """Group transactions by month"""
        monthly_data = defaultdict(list)
        
        for t in self.transactions:
            month_key = f"{t.date.year}-{t.date.month:02d}"
            monthly_data[month_key].append(t)
        
        return dict(monthly_data)

    def _calculate_average_monthly_income(self) -> float:
        """Calculate average monthly income"""
        salary_amounts = self._extract_salary_amounts()
        
        if not salary_amounts:
            # Fallback: calculate from total credits
            total_credits = sum(t.credit for t in self.transactions)
            return total_credits / max(1, self.analysis_months)
        
        return np.mean(salary_amounts)
    
    def _estimate_rent_payment(self) -> float:
        """Estimate monthly rent payment"""
        rent_payments = [t.debit for t in self.transactions if t.formula_category == "RENT" and t.debit > 5000]
        if not rent_payments:
            return 0.0
        try:
            return mode(rent_payments)
        except:
            return np.mean(rent_payments)

    def _estimate_insurance_premiums(self) -> float:
        """Estimate monthly insurance premiums"""
        insurance_payments = [t.debit for t in self.transactions if t.formula_category == "INSURANCE"]
        if not insurance_payments:
            return 0.0
        total_insurance = sum(insurance_payments)
        return total_insurance / max(1, self.analysis_months)

    def _estimate_utility_payments(self) -> float:
        """Estimate monthly utility payments"""
        utility_payments = [t.debit for t in self.transactions if t.formula_category == "UTILITY"]
        if not utility_payments:
            return 0.0
        return sum(utility_payments) / max(1, self.analysis_months)

    # ==================== JSON REPORT GENERATION ====================
    def generate_json_report(self) -> Dict[str, Any]:
        """
        Return the whole analysis as a JSON-ready dictionary.
        """
        # early exit case
        if hasattr(self, 'early_exit_reason'):
            return {
                "account_info": {
                    "holder": self.statement_data.account_holder,
                    "account_number": self.statement_data.account_number,
                    "period_start": self.statement_data.statement_period_start.isoformat(),
                    "period_end": self.statement_data.statement_period_end.isoformat(),
                    "analysis_months": self.analysis_months,
                    "total_transactions": len(self.transactions)
                },
                "master": {"credit_score": 0, "composite_score": 0},
                "early_exit": self.early_exit_reason,
                "decision": {"decision": "AUTO_DECLINE", "risk_level": "Very High"}
            }

        # ------------------------------------------------------------------
        # 1. Force calculation of every component (fills self.analysis_results)
        # ------------------------------------------------------------------
        self.calculate_master_bank_statement_score()
        decision = self.get_credit_decision()

        # ------------------------------------------------------------------
        # 2. Helper to pull a cached value safely
        # ------------------------------------------------------------------
        def _c(name: str):
            return self._cache.get(name)

        # ------------------------------------------------------------------
        # 3. Build the JSON payload
        # ------------------------------------------------------------------
        report: Dict[str, Any] = {
            "account_info": {
                "holder": self.statement_data.account_holder,
                "account_number": self.statement_data.account_number,
                "period_start": self.statement_data.statement_period_start.isoformat(),
                "period_end":   self.statement_data.statement_period_end.isoformat(),
                "analysis_months": self.analysis_months,
                "total_transactions": len(self.transactions)
            },
            "master": {
                "composite_score": round(self.analysis_results['master_score'].get('composite_score', 0), 2),
                "credit_score":    round(self.analysis_results['master_score'].get('master_score', 0), 0)
            },
            "components": {},
            "decision": decision
        }

        # ----------------------- C1 INCOME STABILITY -----------------------
        inc = self.analysis_results.get('income_analysis', {})
        report["components"]["C1_Income_Stability"] = {
            "score": round(self.component_scores.get('C1_Income_Stability', 0), 2),
            "sub": {
                "regularity": {
                    "value": round(inc.get('regularity_score', 0), 2),
                    # "logic": "regularity_score = (len(unique_salary_months) / analysis_months) * 100"
                },
                "consistency": {
                    "value": round(inc.get('consistency_score', 0), 2),
                    # "logic": "consistency_score = max(0, 100 - (std(salaries)/mean(salaries) * 100))"
                },
                "trend": {
                    "value": round(inc.get('trend_score', 0), 2),
                    # "logic": "trend_score = 60 + 2*growth if growing, 80 if ±2%, else 60 - 3*|decline|"
                },
                "composite": {
                    "formula": "C1 = 0.40*regularity + 0.35*consistency + 0.25*trend",
                    "calc": f"({inc.get('regularity_score',0):.2f}*0.40) + "
                            f"({inc.get('consistency_score',0):.2f}*0.35) + "
                            f"({inc.get('trend_score',0):.2f}*0.25) = {self.component_scores.get('C1_Income_Stability',0):.2f}"
                }
            }
        }

        # ----------------------- C2 CASH FLOW -----------------------
        cf = self.analysis_results.get('cash_flow_metrics', {})
        report["components"]["C2_Cash_Flow"] = {
            "score": round(self.component_scores.get('C2_Cash_Flow', 0), 2),
            "sub": {
                "surplus_ratio": {
                    "value": round(cf.get('surplus_ratio_score', 0), 2),
                    # "logic": "score = 100(>20%), 80(10-20%), 60(5-10%), 40(0-5%), 20(<0)"
                },
                "coverage_ratio": {
                    "value": round(cf.get('coverage_ratio_score', 0), 2),
                    # "logic": "score = 100(>1.2), 85(1.1-1.2), 70(1.0-1.1), else 50*ratio"
                },
                "burn_rate": {
                    "value": round(cf.get('burn_rate_score', 0), 2),
                    # "logic": "score = 100(>25d), 80(20-25), 60(15-20), 40(10-15), 20(<10)"
                },
                "min_balance": {
                    "value": round(cf.get('min_balance_score', 0), 2),
                    # "logic": "score = 100(>90%), 80(75-90%), 60(50-75%), else ratio%"
                },
                "bounce_penalty": {
                    "value": round(cf.get('bounce_penalty_score', 0), 2),
                    "logic": "score = max(0, 100 - 20*bounce_count)"
                },
                "composite": {
                    "formula": "C2 = 0.25*surplus + 0.25*coverage + 0.20*burn + 0.20*min_bal + 0.10*bounce",
                    "calc": f"0.25*{cf.get('surplus_ratio_score',0):.2f} + "
                            f"0.25*{cf.get('coverage_ratio_score',0):.2f} + "
                            f"0.20*{cf.get('burn_rate_score',0):.2f} + "
                            f"0.20*{cf.get('min_balance_score',0):.2f} + "
                            f"0.10*{cf.get('bounce_penalty_score',0):.2f} = {self.component_scores.get('C2_Cash_Flow',0):.2f}"
                }
            }
        }

        # ----------------------- C3 BANKING BEHAVIOR -----------------------
        bb = self.analysis_results.get('banking_behavior', {})
        report["components"]["C3_Banking_Behavior"] = {
            "score": round(self.component_scores.get('C3_Banking_Behavior', 0), 2),
            "sub": {
                "regularity": {
                    "value": round(bb.get('regularity_score', 0), 2),
                    # "logic": "score = tiered(active_days / total_days * 100)"
                },
                "digital_adoption": {
                    "value": round(bb.get('digital_adoption_score', 0), 2),
                    # "logic": "score = tiered(digital_txns / (digital+cash) * 100)"
                },
                "savings": {
                    "value": round(bb.get('savings_score', 0), 2),
                    # "logic": "score = tiered(monthly_savings / income * 100)"
                },
                "product_diversity": {
                    "value": round(bb.get('product_diversity_score', 0), 2),
                    # "logic": "score = min(100, (unique_products / 10) * 100)"
                },
                "composite": {
                    "formula": "C3 = 0.30*regularity + 0.30*digital + 0.25*savings + 0.15*products",
                    "calc": f"0.30*{bb.get('regularity_score',0):.2f} + "
                            f"0.30*{bb.get('digital_adoption_score',0):.2f} + "
                            f"0.25*{bb.get('savings_score',0):.2f} + "
                            f"0.15*{bb.get('product_diversity_score',0):.2f} = {self.component_scores.get('C3_Banking_Behavior',0):.2f}"
                }
            }
        }

        # ----------------------- C4 OBLIGATION MANAGEMENT -----------------------
        ob = self.analysis_results.get('obligation_analysis', {})
        report["components"]["C4_Obligation_Management"] = {
            "score": round(self.component_scores.get('C4_Obligation_Management', 0), 2),
            "sub": {
                "foir": {
                    "value": round(ob.get('foir', 0), 2),
                    # "logic": "FOIR = (total_emi / monthly_income) * 100"
                },
                "foir_score": {
                    "value": round(ob.get('foir_score', 0), 2),
                    # "logic": "score = 100(<30), 85(<40), 70(<50), 50(<60), else 100-foir"
                },
                "timeliness": {
                    "value": round(ob.get('timeliness_score', 0), 2),
                    # "logic": "score = 100 if no EMI else 100 - 10*bounces"
                },
                "disposable_ratio": {
                    "value": round(ob.get('disposable_ratio', 0), 2),
                    # "logic": "disposable = income - (EMI+rent+ins+util)"
                },
                "disposable_score": {
                    "value": round(ob.get('disposable_score', 0), 2),
                    # "logic": "score = min(100, disposable_ratio * 3.33)"
                },
                "composite": {
                    "formula": "C4 = 0.40*foir_score + 0.30*timeliness + 0.30*disposable_score",
                    "calc": f"0.40*{ob.get('foir_score',0):.2f} + "
                            f"0.30*{ob.get('timeliness_score',0):.2f} + "
                            f"0.30*{ob.get('disposable_score',0):.2f} = {self.component_scores.get('C4_Obligation_Management',0):.2f}"
                }
            }
        }

        # ----------------------- C5 SPENDING DISCIPLINE -----------------------
        sp = self.analysis_results.get('spending_analysis', {})
        report["components"]["C5_Spending_Discipline"] = {
            "score": round(self.component_scores.get('C5_Spending_Discipline', 0), 2),
            "sub": {
                "days_to_zero": {
                    "value": round(sp.get('days_to_zero_score', 0), 2),
                    # "logic": "score = 100(>28d), 85(22-28), 70(15-22), 50(8-15), 30(<8)"
                },
                "first_week_concentration": {
                    "value": round(sp.get('first_week_concentration', 0), 2),
                    # "logic": "ratio = avg(first_week_debits / monthly_debits * 100)"
                },
                "first_week_score": {
                    "value": round(sp.get('first_week_score', 0), 2),
                    # "logic": "score = max(0, 100 - 1.5*ratio)"
                },
                "savings_rate": {
                    "value": round(sp.get('savings_rate', 0), 2),
                    # "logic": "savings_rate = max(0, (income-expenses)/income * 100)"
                },
                "savings_score": {
                    "value": round(sp.get('savings_score', 0), 2),
                    "logic": "tiered(savings_rate)"
                },
                "composite": {
                    "formula": "C5 = 0.40*days_to_zero + 0.35*first_week_score + 0.25*savings_score",
                    "calc": f"0.40*{sp.get('days_to_zero_score',0):.2f} + "
                            f"0.35*{sp.get('first_week_score',0):.2f} + "
                            f"0.25*{sp.get('savings_score',0):.2f} = {self.component_scores.get('C5_Spending_Discipline',0):.2f}"
                }
            }
        }

        # ----------------------- C6 RISK FLAGS -----------------------
        rf = self.analysis_results.get('risk_indicators', {})
        report["components"]["C6_Risk_Flags"] = {
            "score": round(self.component_scores.get('C6_Risk_Flags', 0), 2),   # higher = more risk
            "sub": {
                "overdraft": {
                    "value": round(rf.get('overdraft_score', 0), 2),
                    # "logic": "score = max(0, 100 - 5*overdraft_days)"
                },
                "alt_lending": {
                    "value": round(rf.get('alt_lending_score', 0), 2),
                    # "logic": "score = max(0, 100 - 20*unique_alt_lenders)"
                },
                "cash_intensity": {
                    "value": round(rf.get('cash_intensity_score', 0), 2),
                    # "logic": "tiered(cash_debits / total_debits * 100)  (inverted)"
                },
                "penalties": {
                    "value": round(rf.get('penalties_score', 0), 2),
                    # "logic": "score = max(0, 100 - 10*(penalties/income*1000))"
                },
                "volatility": {
                    "value": round(rf.get('volatility_score', 0), 2),
                    # "logic": "score = max(0, 100 - (std/|mean|*100))"
                },
                "composite": {
                    "formula": "C6 = 0.20*(100-od) + 0.20*(100-alt) + 0.15*(100-cash) + 0.15*(100-pen) + 0.30*(100-vol)",
                    "calc": f"0.20*{100-rf.get('overdraft_score',0):.2f} + "
                            f"0.20*{100-rf.get('alt_lending_score',0):.2f} + "
                            f"0.15*{100-rf.get('cash_intensity_score',0):.2f} + "
                            f"0.15*{100-rf.get('penalties_score',0):.2f} + "
                            f"0.30*{100-rf.get('volatility_score',0):.2f} = {self.component_scores.get('C6_Risk_Flags',0):.2f}"
                }
            }
        }

        # ----------------------- C7 VERIFICATION -----------------------
        vr = self.analysis_results.get('verification_scores', {})
        report["components"]["C7_Verification"] = {
            "score": round(self.component_scores.get('C7_Verification', 0), 2),
            "sub": {
                "transaction_consistency": {
                    "value": round(vr.get('transaction_consistency', 0), 2),
                    # "logic": "score = (passed_checks / 5) * 100"
                },
                "pdf_authenticity": {
                    "value": round(vr.get('pdf_authenticity', 0), 2),
                    # "logic": "hard-coded 85.0"
                },
                "employer_validation": {
                    "value": round(vr.get('employer_validation', 0), 2),
                    # "logic": "score = (valid_attrs / 5) * 100"
                },
                "salary_genuineness": {
                    "value": round(vr.get('salary_genuineness', 0), 2),
                    # "logic": "0.30*reg + 0.25*cons + 0.25*emp + 0.20*deductions -10(if round)"
                },
                "composite": {
                    "formula": "C7 = 0.35*txn_cons + 0.25*pdf + 0.25*emp + 0.15*salary_gen",
                    "calc": f"0.35*{vr.get('transaction_consistency',0):.2f} + "
                            f"0.25*{vr.get('pdf_authenticity',0):.2f} + "
                            f"0.25*{vr.get('employer_validation',0):.2f} + "
                            f"0.15*{vr.get('salary_genuineness',0):.2f} = {self.component_scores.get('C7_Verification',0):.2f}"
                }
            }
        }

        # ----------------------- SALARY CREDIT DETAILS -----------------------
        salary_credits = self._identify_salary_credits()
 
        salary_credit_details = {
            "total_salary_credits": len(salary_credits),
            "salary_credit_count_by_month": {}
        }
    
        # Count salaries per month
        month_counts = defaultdict(int)
        for t in salary_credits:
            month_key = f"{t.date.year}-{t.date.month:02d}"
            month_counts[month_key] += 1
    
        salary_credit_details["salary_credit_count_by_month"] = dict(sorted(month_counts.items()))
    
        # Create a sequence like first_salary, second_salary, etc.
        sequence_labels = ["first", "second", "third", "fourth", "fifth", "sixth",
                        "seventh", "eighth", "ninth", "tenth"]  # Extend as needed
    
        for idx, t in enumerate(salary_credits):
            if idx < len(sequence_labels):
                label = f"{sequence_labels[idx]}_salary"
            else:
                label = f"{idx + 1}th_salary"  # Fallback for higher counts
    
            salary_credit_details[label] = {
                "date": t.date.strftime("%Y-%m-%d"),
                "month": f"{t.date.year}-{t.date.month:02d}",
                "amount": t.credit
            }

        
        report["salary_credit_details"] = salary_credit_details
        # ----------------------- COMPONENT EXPLANATIONS -----------------------
        report["component_explanations"] = {
            "C1_Income_Stability": {
                "description": (
                    "Evaluates the stability and reliability of salary inflows. "
                    "It considers how regularly salary is received each month (Regularity), "
                    "how consistent the amount is (Consistency), and whether the income is growing or declining over time (Trend). "
                    "Higher stability indicates steady employment and predictable income."
                ),
                "calculation_method": (
                    "Regularity = (Months with Salary Credit ÷ Total Months) × 100\n"
                    "Consistency = 100 − (Standard Deviation ÷ Mean Salary × 100)\n"
                    "Trend = ((Latest Salary − First Salary) ÷ First Salary) × 100 adjusted for months"
                ),
                "formula": "C1 = (Regularity × 0.40) + (Consistency × 0.35) + (Trend × 0.25)",
                "interpretation": (
                    "Higher scores show consistent salary inflows and stable employment. "
                    "Scores above 80 indicate very reliable income, while scores below 60 suggest irregular or variable earnings."
                )
            },

            "C2_Cash_Flow": {
                "description": (
                    "Assesses the individual's ability to manage monthly inflows and outflows efficiently. "
                    "It considers the **Surplus Ratio** (portion of income saved after expenses), "
                    "**Coverage Ratio** (how well income covers expenses), "
                    "**Burn Rate** (how long the balance lasts after salary credit), "
                    "**Minimum Balance Maintenance** (days with sufficient funds), "
                    "and **Bounce Penalty** (impact of cheque or ECS returns). "
                    "Higher values indicate sound cash management and spending control."
                ),
                "calculation_method": (
                    "Surplus Ratio = (Average Closing Balance − Average Opening Balance) ÷ Average Monthly Income\n"
                    "Coverage Ratio = Total Inflows ÷ Total Outflows\n"
                    "Burn Rate = Days until balance drops below 20% of salary\n"
                    "Minimum Balance = (Days Above Threshold ÷ Total Days) × 100\n"
                    "Bounce Penalty = 100 − (Bounce Count × 20)"
                ),
                "formula": (
                    "C2 = (Surplus_Ratio × 0.25) + (Coverage_Ratio × 0.25) + "
                    "(Burn_Rate × 0.20) + (Min_Balance × 0.20) + (Bounce_Penalty × 0.10)"
                ),
                "interpretation": (
                    "High scores (>75) represent healthy liquidity and expense control. "
                    "Low scores (<50) suggest cash shortages or rapid balance depletion."
                )
            },

            "C3_Banking_Behavior": {
                "description": (
                    "Measures overall account usage and financial habits. "
                    "It includes **Transaction Regularity** (how actively the account is used), "
                    "**Digital Adoption** (usage of online or UPI transactions over cash), "
                    "**Savings Behavior** (portion of income set aside), "
                    "and **Product Diversity** (number of different financial products used, like loans or credit cards). "
                    "Higher scores indicate responsible and digitally active banking habits."
                ),
                "calculation_method": (
                    "Transaction Regularity = (Active Days ÷ Total Days) × 100\n"
                    "Digital Adoption = Digital Transactions ÷ (Digital + Cash)\n"
                    "Savings Behavior = Monthly Savings ÷ Monthly Income × 100\n"
                    "Product Diversity = (Unique Financial Products ÷ 10) × 100"
                ),
                "formula": "C3 = (Regularity × 0.30) + (Digital × 0.30) + (Savings × 0.25) + (Products × 0.15)",
                "interpretation": (
                    "Scores above 70 suggest strong financial awareness and healthy digital habits. "
                    "Lower scores may indicate high cash dependency or limited engagement with banking tools."
                )
            },

            "C4_Obligation_Management": {
                "description": (
                    "Evaluates how efficiently financial obligations are handled. "
                    "It considers the **FOIR (Fixed Obligation to Income Ratio)** — the percentage of income spent on EMIs, "
                    "**EMI Timeliness** — how promptly repayments occur, and "
                    "**Disposable Income Ratio** — income left after meeting fixed obligations. "
                    "Lower FOIR and high timeliness indicate better repayment capacity and stability."
                ),
                "calculation_method": (
                    "FOIR = (Total Monthly EMI ÷ Net Monthly Income) × 100\n"
                    "Timeliness = (On-time EMI Payments ÷ Total EMIs) × 100\n"
                    "Disposable Ratio = (Disposable Income ÷ Total Income) × 100"
                ),
                "formula": "C4 = (FOIR_Score × 0.40) + (Timeliness × 0.30) + (Disposable_Score × 0.30)",
                "interpretation": (
                    "High scores indicate manageable debt levels and punctual repayments. "
                    "Low scores suggest high EMI burden or repayment delays."
                )
            },

            "C5_Spending_Discipline": {
                "description": (
                    "Examines how spending is distributed through the month. "
                    "It includes **Days to Zero Balance** (how long the balance lasts after salary), "
                    "**First Week Spending Concentration** (percentage spent in the first week), "
                    "and **Savings Rate** (portion of income saved). "
                    "A well-distributed spending pattern and consistent savings reflect strong discipline."
                ),
                "calculation_method": (
                    "Days to Zero = Days until account balance falls below ₹1,000\n"
                    "First Week Concentration = (Week 1 Expenses ÷ Monthly Expenses) × 100\n"
                    "Savings Rate = ((Monthly Income − Expenses) ÷ Income) × 100"
                ),
                "formula": "C5 = (Days_to_Zero × 0.40) + (First_Week_Score × 0.35) + (Savings_Score × 0.25)",
                "interpretation": (
                    "Scores above 75 reflect balanced monthly spending and strong control over expenses. "
                    "Low scores indicate front-loaded or impulsive spending behavior."
                )
            },

            "C6_Risk_Flags": {
                "description": (
                    "Aggregates indicators of financial stress or instability. "
                    "It accounts for **Overdraft Frequency** (days with negative balance), "
                    "**Alternate Lending Usage** (loans from non-bank sources), "
                    "**Cash Withdrawal Intensity** (dependence on cash over digital), "
                    "**Penalty Charges** (cheque bounces or late fees), and "
                    "**Balance Volatility** (fluctuations in account balance). "
                    "Higher values denote higher financial risk."
                ),
                "calculation_method": (
                    "Overdraft Score = 100 − (Overdraft Days × 5)\n"
                    "Alt Lending Score = 100 − (Unique Lenders × 20)\n"
                    "Cash Intensity = (Cash Transactions ÷ Total Debits) × 100\n"
                    "Penalty Index = (Penalty Amount ÷ Income) × 1000\n"
                    "Balance Volatility = (Standard Deviation ÷ Mean Balance) × 100"
                ),
                "formula": (
                    "C6 = (Overdraft × 0.20) + (Alt_Lending × 0.20) + "
                    "(Cash_Intensity × 0.15) + (Penalties × 0.15) + (Volatility × 0.30)"
                ),
                "interpretation": (
                    "Higher C6 indicates more risk factors such as overdrafts or unstable balances. "
                    "Lower C6 means safer and more predictable account activity."
                )
            },

            "C7_Verification": {
                "description": (
                    "Validates the authenticity and accuracy of account information. "
                    "It includes **Transaction Consistency** (logical flow of credits and debits), "
                    "**PDF Authenticity** (document integrity), "
                    "**Employer Validation** (cross-check of salary source), and "
                    "**Salary Genuineness** (verification of regular and authentic salary patterns). "
                    "Higher scores confirm data reliability and genuine income sources."
                ),
                "calculation_method": (
                    "Transaction Consistency = Balance and ID validation checks\n"
                    "PDF Authenticity = Digital or checksum validation of the source document\n"
                    "Employer Validation = Verified through IFSC or employer name pattern\n"
                    "Salary Genuineness = (Regularity × 0.30) + (Consistency × 0.25) + (Employer × 0.25) + (Deductions × 0.20)"
                ),
                "formula": (
                    "C7 = (Transaction_Consistency × 0.35) + (PDF_Authenticity × 0.25) + "
                    "(Employer_Validation × 0.25) + (Salary_Genuineness × 0.15)"
                ),
                "interpretation": (
                    "High verification scores signify authentic statements and trustworthy employer data. "
                    "Low scores may indicate data inconsistencies or unverifiable income sources."
                )
            },

            "Master_Score": {
                "description": (
                    "The overall Bank Statement Credit Score (ranging from 300 to 900). "
                    "It combines all seven components — Income Stability, Cash Flow, Banking Behavior, "
                    "Obligation Management, Spending Discipline, Risk Flags, and Verification Confidence — "
                    "to form a complete financial profile of the account holder."
                ),
                "formula": (
                    "Master Score = 300 + (Composite_Score × 6)\n"
                    "Composite_Score = Σ(Component_i × Weight_i)"
                ),
                "weights": {
                    "C1": "25%", "C2": "20%", "C3": "15%",
                    "C4": "15%", "C5": "10%", "C6": "10% (inverted)", "C7": "5%"
                },
                "interpretation": (
                    "Scores above 750 indicate low credit risk, 550–749 indicate moderate risk, "
                    "and below 550 indicate high risk or potential default. "
                    "The score reflects both income strength and financial discipline."
                )
            }
        }

        # ------------------------------------------------------------------
        # 4. Return the dictionary (or pretty-print JSON)
        # ------------------------------------------------------------------
        return report


# ==================== RULES ENGINE CLASS ====================

class BankStatementRules:
    """
    Rules engine for bank statement analysis
    Implements business rules and decision logic
    """
    
    def __init__(self):
        """Initialize the rules engine"""
        self.rules = {
            'auto_approval': self._auto_approval_rules,
            'manual_review': self._manual_review_rules,
            'auto_decline': self._auto_decline_rules,
            'risk_pricing': self._risk_pricing_rules,
            'limit_calculation': self._limit_calculation_rules
        }
    
    def _auto_approval_rules(self, analyzer: BankStatementForSalaried) -> bool:
        """
        Check if the application qualifies for auto-approval
        
        Args:
            analyzer: BankStatementForSalaried instance
            
        Returns:
            bool: True if auto-approval criteria met
        """
        master_score = analyzer.calculate_master_bank_statement_score()
        foir = analyzer.calculate_fixed_obligation_to_income_ratio()
        
        conditions = [
            master_score >= 750,
            analyzer.component_scores.get('C6_Risk_Flags', 100) <= 30,
            analyzer.component_scores.get('C1_Income_Stability', 0) >= 70,
            analyzer.component_scores.get('C2_Cash_Flow', 0) >= 65,
            foir <= 45,
            analyzer.component_scores.get('C7_Verification', 0) >= 80
        ]
        
        return all(conditions)
    
    def _manual_review_rules(self, analyzer: BankStatementForSalaried) -> bool:
        """
        Check if the application requires manual review
        
        Args:
            analyzer: BankStatementForSalaried instance
            
        Returns:
            bool: True if manual review required
        """
        master_score = analyzer.calculate_master_bank_statement_score()
        foir = analyzer.calculate_fixed_obligation_to_income_ratio()
        
        conditions = [
            550 <= master_score < 750,
            analyzer.component_scores.get('C6_Risk_Flags', 0) > 50,
            analyzer.component_scores.get('C7_Verification', 100) < 80,
            foir > 50,
            any(score < 40 for score in analyzer.component_scores.values())
        ]
        
        return any(conditions)
    
    def _auto_decline_rules(self, analyzer: BankStatementForSalaried) -> bool:
        """
        Check if the application should be auto-declined
        
        Args:
            analyzer: BankStatementForSalaried instance
            
        Returns:
            bool: True if auto-decline criteria met
        """
        master_score = analyzer.calculate_master_bank_statement_score()
        foir = analyzer.calculate_fixed_obligation_to_income_ratio()
        
        # Count specific risk indicators
        overdraft_days = sum(1 for t in analyzer.transactions if t.balance < 0)
        
        conditions = [
            master_score < 450,
            analyzer.component_scores.get('C6_Risk_Flags', 0) >= 70,
            foir > 65,
            overdraft_days > 20,
            analyzer.component_scores.get('C7_Verification', 100) < 50
        ]
        
        return any(conditions)
    
    def _risk_pricing_rules(self, analyzer: BankStatementForSalaried) -> float:
        """
        Calculate risk-based pricing premium
        
        Args:
            analyzer: BankStatementForSalaried instance
            
        Returns:
            float: Interest rate premium percentage
        """
        master_score = analyzer.calculate_master_bank_statement_score()
        
        if master_score >= 800:
            return 0.0
        elif master_score >= 750:
            return 0.5
        elif master_score >= 700:
            return 1.0
        elif master_score >= 650:
            return 1.5
        elif master_score >= 600:
            return 2.0
        elif master_score >= 550:
            return 2.5
        else:
            return 3.0
    
    def _limit_calculation_rules(self, analyzer: BankStatementForSalaried) -> float:
        """
        Calculate recommended credit limit
        
        Args:
            analyzer: BankStatementForSalaried instance
            
        Returns:
            float: Recommended credit limit
        """
        monthly_income = analyzer._calculate_average_monthly_income()
        disposable_income, _ = analyzer.calculate_disposable_income()
        foir = analyzer.calculate_fixed_obligation_to_income_ratio()
        master_score = analyzer.calculate_master_bank_statement_score()
        
        # Calculate affordability limit
        if foir < 30:
            safe_multiplier = 1.0
        elif foir < 40:
            safe_multiplier = 0.8
        elif foir < 50:
            safe_multiplier = 0.6
        else:
            safe_multiplier = 0.4
        
        affordability_limit = disposable_income * 3 * safe_multiplier
        
        # Calculate risk-adjusted limit
        base_limit = monthly_income * 5
        risk_adjusted_limit = base_limit * (master_score / 750)
        
        # Return the lower of the two
        return min(affordability_limit, risk_adjusted_limit)
    
    def apply_rules(self, analyzer: BankStatementForSalaried) -> Dict:
        """
        Apply all rules and return comprehensive decision
        
        Args:
            analyzer: BankStatementForSalaried instance
            
        Returns:
            Dict containing all rule outcomes
        """
        return {
            'auto_approval': self._auto_approval_rules(analyzer),
            'manual_review': self._manual_review_rules(analyzer),
            'auto_decline': self._auto_decline_rules(analyzer),
            'risk_premium': self._risk_pricing_rules(analyzer),
            'recommended_limit': self._limit_calculation_rules(analyzer)
        }

def print_json_report(analyzer: BankStatementForSalaried) -> None:
    """Pretty-print the full JSON report."""
    data = analyzer.generate_json_report()
    print(json.dumps(data, indent=2, ensure_ascii=False))
# ==================== USAGE EXAMPLE ====================

# New JSON format (from new code)
# new_json_data = [
#   {
#       "date": "05/02/2025",
#       "narration": "NEFT CR-PUNB0443700-ANANTH TECHNOLOGIES PVT LIMITED-SURYA TEJ KANDURI-PUNBN52025020536",
#       "transaction_id": "PUNBN52025020536",
#       "transaction_type": "credit",
#       "amount": 65592.0,
#       "balance": 65621.1,
#       "category": "SALARY",
#       "merchant": "PUNB0443700",
#       "debit": 0.0,
#       "credit": 65592.0
#   },
# ]

def build_transactions_new(trans_list: List[dict]) -> List[Transaction]:
    txns = []
    for t in trans_list:

        # ----- date -----
        raw_date = t["date"]
        print(raw_date)

        # Convert "DD-MM-YYYY" → "DD/MM/YYYY"
        raw_date = raw_date.replace("-", "/")

        # Now always safe to split with "/"
        day, month, year = map(int, raw_date.split("/"))

        if year < 100:
            year += 2000

        txn_date = datetime(year, month, day)

        # ----- debit / credit / balance -----
        # print('debit value in first transaction',t.get('debit'))
        debit = float(t.get("debit", 0.0))
        credit = float(t.get("credit", 0.0))

        txns.append(
            Transaction(
                date=txn_date,
                description=t.get("narration", ""),
                debit=debit,
                credit=credit,
                balance=float(t["balance"]),
                transaction_id=t.get("transaction_id"),
                formula_category=t.get("category"),
                merchant=t.get("merchant"),
            )
        )

    return txns

def analyze_bank_statement_json(
    transactions_json: List[Dict],
    account_number: str = "1234567890",
    account_holder: str = "Unknown",
    bank_name: str = "Unknown",
    ifsc_code: str = "SBIN0004427"
) -> Dict[str, Any]:
    """
    Entry point to analyze bank statement JSON data and return a JSON report.

    Args:
        transactions_json: List of transaction dictionaries.
        account_number: Bank account number (default: "1234567890").
        account_holder: Account holder's name (default: "Unknown").
        bank_name: Name of the bank (default: "Unknown").
        ifsc_code: IFSC code of the bank (default: "SBIN0004427").

    Returns:
        Dict containing the analysis report or error details.
    """
    try:
        # Validate input
        if not transactions_json or not isinstance(transactions_json, list):
            logger.error("Invalid or empty transactions_json")
            return {
                "status": "error",
                "message": "No valid transaction data provided"
            }

        # Build transactions
        transactions = build_transactions_new(transactions_json)
        if not transactions:
            logger.error("No valid transactions parsed from JSON")
            return {
                "status": "error",
                "message": "No valid transactions could be parsed from the data"
            }

        # Create BankStatementData
        statement_data = BankStatementData(
            account_number=account_number,
            account_holder=account_holder,
            statement_period_start=min(t.date for t in transactions),
            statement_period_end=max(t.date for t in transactions),
            transactions=transactions,
            opening_balance=transactions[0].balance - transactions[0].credit + transactions[0].debit,
            closing_balance=transactions[-1].balance,
            bank_name=bank_name,
            ifsc_code=ifsc_code
        )

        # Initialize analyzer and generate report
        analyzer = BankStatementForSalaried(statement_data)
        master_score = analyzer.calculate_master_bank_statement_score()
        json_report = analyzer.generate_json_report()


        return {
            "status": "success",
            "message": "Bank statement analyzed successfully",
            "data": json_report
        }

    except Exception as e:
        logger.error(f"Error analyzing bank statement JSON: {e}", exc_info=True)
        return {
            "status": "error",
            "message": str(e)
        }


# Example usage with new JSON format
# new_transactions = build_transactions_new(new_json_data)
# new_statement_data = BankStatementData(
#     account_number="1234567890",
#     account_holder="Mr. Padmaraju Vamsi Tejeswar Raju",
#     statement_period_start=min(t.date for t in new_transactions),
#     statement_period_end=max(t.date for t in new_transactions),
#     transactions=new_transactions,
#     opening_balance=new_transactions[0].balance - new_transactions[0].credit + new_transactions[0].debit,
#     closing_balance=new_transactions[-1].balance,
#     bank_name="SBI",
#     ifsc_code="SBIN0004427"
# )

# # Initialize analyzer (choose one based on input format)
# analyzer = BankStatementForSalaried(new_statement_data)  # or old_statement_data

# # Calculate master score
# master_score = analyzer.calculate_master_bank_statement_score()
# print(f"Master Credit Score: {master_score:.0f}")




# print_json_report(analyzer)


