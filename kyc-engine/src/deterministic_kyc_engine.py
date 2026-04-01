"""
Deterministic KYC Validation, Fraud Detection & Risk Scoring Engine
===================================================================

Senior Backend Risk & Compliance Engineer Implementation

NO AI/ML: 100% deterministic, explainable, auditable logic.
10-step pipeline for multi-document KYC validation.

Input: JSON with PAN, Aadhaar, Bank Statement data
Output: Deterministic risk score and decision with full audit trail
"""

import re
import json
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from rapidfuzz import fuzz

class DeterministicKYCValidator:
    """
    Deterministic KYC Validation Engine

    Implements 10-step pipeline:
    1. Strict Field Validation
    2. Name Normalization
    3. Name Similarity Matching
    4. Authoritative Name Resolution
    5. Identity Risk Scoring
    6. Fraud Signal Detection
    7. Final Calculation
    8. Determination
    9. Message Humanizer
    10. Audit Logging
    """

    # Verhoeff algorithm tables for Aadhaar checksum validation
    VERHOEFF_D = [
        [0,1,2,3,4,5,6,7,8,9],
        [1,2,3,4,0,6,7,8,9,5],
        [2,3,4,0,1,7,8,9,5,6],
        [3,4,0,1,2,8,9,5,6,7],
        [4,0,1,2,3,9,5,6,7,8],
        [5,9,8,7,6,0,4,3,2,1],
        [6,5,9,8,7,1,0,4,3,2],
        [7,6,0,9,8,2,1,5,4,3],
        [8,7,1,0,9,3,2,6,5,4],
        [9,8,2,1,0,4,3,7,6,5]
    ]

    VERHOEFF_P = [
        [0,1,2,3,4,5,6,7,8,9],
        [1,5,7,6,2,8,3,0,9,4],
        [5,8,0,3,7,9,6,1,4,2],
        [8,9,1,6,0,4,3,5,2,7],
        [9,4,5,3,1,2,6,8,7,0],
        [4,2,8,6,5,7,3,9,0,1],
        [2,7,9,3,8,0,6,4,1,5],
        [7,0,4,6,9,1,3,2,5,8]
    ]

    VERHOEFF_INV = [0,4,3,2,1,5,6,7,8,9]

    # Regex patterns
    PAN_PATTERN = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]$')
    IFSC_PATTERN = re.compile(r'^[A-Z]{4}0[A-Z0-9]{6}$')
    DOB_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}$')

    def __init__(self):
        self.audit_log: List[Dict[str, Any]] = []

    def _log_step(self, step: str, details: Dict[str, Any], timestamp: Optional[str] = None) -> None:
        """Log a pipeline step for audit trail."""
        if timestamp is None:
            timestamp = datetime.now().isoformat()

        self.audit_log.append({
            "timestamp": timestamp,
            "step": step,
            "details": details
        })

    def _verhoeff_checksum(self, num: str) -> bool:
        """Validate Aadhaar number using Verhoeff algorithm."""
        if not num.isdigit() or len(num) != 12:
            return False

        c = 0
        for i, digit in enumerate(reversed(num)):
            c = self.VERHOEFF_D[c][self.VERHOEFF_P[i % 8][int(digit)]]

        return c == 0

    def _normalize_name(self, name: str) -> str:
        """Normalize name: uppercase, trim, collapse whitespace."""
        if not name:
            return ""
        return re.sub(r'\s+', ' ', name.strip().upper())

    def _normalize_dob(self, dob: str) -> str:
        """Normalize DOB to YYYY-MM-DD format."""
        if not dob:
            return ""

        # If already in YYYY-MM-DD, return as-is
        if self.DOB_PATTERN.match(dob):
            return dob

        # Try to parse other formats (basic implementation)
        # For now, assume input is already YYYY-MM-DD or handle simple cases
        return dob.strip()

    def _calculate_similarity(self, name1: str, name2: str) -> float:
        """Calculate Levenshtein similarity score (0-100)."""
        if not name1 or not name2:
            return 0.0
        return fuzz.ratio(name1, name2)

    def _resolve_authoritative_name(self, names: Dict[str, str]) -> str:
        """Apply cascading rules for authoritative name resolution."""
        # Rule 1: If PAN and Statement match exactly, use PAN
        if names.get('pan') and names.get('statement'):
            if names['pan'] == names['statement']:
                return names['pan']

        # Rule 2: If PAN and Aadhaar match exactly, use PAN
        if names.get('pan') and names.get('aadhaar'):
            if names['pan'] == names['aadhaar']:
                return names['pan']

        # Rule 3: If Aadhaar and Statement match exactly, use Aadhaar
        if names.get('aadhaar') and names.get('statement'):
            if names['aadhaar'] == names['statement']:
                return names['aadhaar']

        # Rule 4: Use PAN if available (most authoritative)
        if names.get('pan'):
            return names['pan']

        # Rule 5: Use Aadhaar if available
        if names.get('aadhaar'):
            return names['aadhaar']

        # Rule 6: Use Statement as last resort
        if names.get('statement'):
            return names['statement']

        return ""

    def _calculate_identity_risk_score(self, similarities: Dict[str, float]) -> float:
        """
        Calculate identity risk score (0-100).
        0-30: Safe (strong consistency)
        30-70: Review (minor variations)
        70-100: Reject (fundamental mismatch)
        """
        scores = list(similarities.values())
        if not scores:
            return 100.0  # High risk if no comparisons possible

        avg_similarity = sum(scores) / len(scores)

        # Invert similarity to risk score
        # 100% similarity = 0 risk, 0% similarity = 100 risk
        risk_score = 100.0 - avg_similarity

        return min(100.0, max(0.0, risk_score))

    def _detect_fraud_signals(self, data: Dict[str, Any]) -> Tuple[float, List[str]]:
        """Detect fraud signals and calculate fraud score."""
        fraud_score = 0.0
        signals = []

        # Check PAN format anomalies
        pan_no = data.get('pan', {}).get('pan_no', '')
        if pan_no and not self.PAN_PATTERN.match(pan_no):
            fraud_score += 30
            signals.append("PAN format is invalid")

        # Check Aadhaar checksum
        aadhaar_no = data.get('aadhaar', {}).get('aadhaar_no', '').replace(' ', '')
        if aadhaar_no and not self._verhoeff_checksum(aadhaar_no):
            fraud_score += 30
            signals.append("Aadhaar number checksum is invalid")

        # Check IFSC format
        ifsc_no = data.get('statement', {}).get('ifsc_no', '')
        if ifsc_no and not self.IFSC_PATTERN.match(ifsc_no):
            fraud_score += 20
            signals.append("IFSC code format is invalid")

        # Check DOB consistency
        pan_dob = data.get('pan', {}).get('dob', '')
        aadhaar_dob = data.get('aadhaar', {}).get('dob', '')
        if pan_dob and aadhaar_dob and pan_dob != aadhaar_dob:
            fraud_score += 20
            signals.append("Date of birth mismatch between documents")

        # Check for missing critical data
        if not pan_no:
            fraud_score += 15
            signals.append("PAN number is missing")

        if not aadhaar_no:
            fraud_score += 15
            signals.append("Aadhaar number is missing")

        if not data.get('statement', {}).get('acc_no'):
            fraud_score += 10
            signals.append("Bank account number is missing")

        return min(100.0, fraud_score), signals

    def _humanize_message(self, status: str, identity_score: float, fraud_signals: List[str], similarities: Dict[str, float]) -> str:
        """Convert technical signals into simple English message."""
        messages = []

        if status == "APPROVE":
            messages.append("Your documents have been successfully verified with strong consistency across all provided information.")
        elif status == "REVIEW":
            messages.append("Your documents require manual review due to some variations found.")
        else:  # REJECT
            messages.append("Your documents could not be verified due to significant inconsistencies.")

        # Add specific issues
        if fraud_signals:
            technical_issues = []
            for signal in fraud_signals:
                if "PAN format" in signal:
                    technical_issues.append("the PAN number format is incorrect")
                elif "Aadhaar number checksum" in signal:
                    technical_issues.append("the Aadhaar number digits are incorrect")
                elif "IFSC code format" in signal:
                    technical_issues.append("the IFSC code format is incorrect")
                elif "Date of birth mismatch" in signal:
                    technical_issues.append("the dates of birth do not match between documents")
                elif "PAN number is missing" in signal:
                    technical_issues.append("the PAN number is missing")
                elif "Aadhaar number is missing" in signal:
                    technical_issues.append("the Aadhaar number is missing")
                elif "Bank account number is missing" in signal:
                    technical_issues.append("the bank account number is missing")
                else:
                    technical_issues.append(signal.lower())

            if technical_issues:
                messages.append(f"We found issues with {', '.join(technical_issues)}.")

        # Add name similarity information
        low_similarity_pairs = []
        for pair, score in similarities.items():
            if score < 70:
                names = pair.replace('_', ' ').title()
                low_similarity_pairs.append(f"{names} ({int(score)}% match)")

        if low_similarity_pairs:
            messages.append(f"The names on your documents show variations: {', '.join(low_similarity_pairs)}.")

        return ' '.join(messages)

    def _determine_status(self, final_score: float) -> str:
        """Determine APPROVE/REVIEW/REJECT based on score."""
        if final_score <= 30:
            return "APPROVE"
        elif final_score <= 70:
            return "REVIEW"
        else:
            return "REJECT"

    def validate_kyc(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main validation pipeline - 10 steps.

        Input: JSON with pan, aadhaar, statement data
        Output: Deterministic validation result with audit trail
        """
        self.audit_log = []  # Reset audit log

        # Step 1: Strict Field Validation
        self._log_step("1. Strict Field Validation", {"input": input_data})

        # Validate PAN
        pan_data = input_data.get('pan', {})
        pan_no = pan_data.get('pan_no', '').strip()
        if pan_no and not self.PAN_PATTERN.match(pan_no):
            return {
                "status": "REJECT",
                "finalScore": 100.0,
                "finalName": "",
                "message": "The PAN number format is invalid. Please check your PAN card and try again.",
                "auditLog": self.audit_log
            }

        # Validate Aadhaar
        aadhaar_data = input_data.get('aadhaar', {})
        aadhaar_no = aadhaar_data.get('aadhaar_no', '').replace(' ', '')
        if aadhaar_no and not self._verhoeff_checksum(aadhaar_no):
            return {
                "status": "REJECT",
                "finalScore": 100.0,
                "finalName": "",
                "message": "The Aadhaar number digits are incorrect. Please verify your Aadhaar card number.",
                "auditLog": self.audit_log
            }

        # Validate IFSC
        statement_data = input_data.get('statement', {})
        ifsc_no = statement_data.get('ifsc_no', '').strip()
        if ifsc_no and not self.IFSC_PATTERN.match(ifsc_no):
            return {
                "status": "REJECT",
                "finalScore": 100.0,
                "finalName": "",
                "message": "The IFSC code format is incorrect. Please check your bank statement.",
                "auditLog": self.audit_log
            }

        # Step 2: Name Normalization
        normalized_names = {}
        normalized_names['pan'] = self._normalize_name(pan_data.get('name', ''))
        normalized_names['aadhaar'] = self._normalize_name(aadhaar_data.get('name', ''))
        normalized_names['statement'] = self._normalize_name(statement_data.get('name', ''))

        self._log_step("2. Name Normalization", {"normalized_names": normalized_names})

        # Step 3: Name Similarity Matching
        similarities = {}
        name_pairs = [
            ('pan', 'aadhaar'),
            ('pan', 'statement'),
            ('aadhaar', 'statement')
        ]

        for pair1, pair2 in name_pairs:
            if normalized_names.get(pair1) and normalized_names.get(pair2):
                key = f"{pair1}_vs_{pair2}"
                similarities[key] = self._calculate_similarity(
                    normalized_names[pair1],
                    normalized_names[pair2]
                )

        self._log_step("3. Name Similarity Matching", {"similarities": similarities})

        # Step 4: Authoritative Name Resolution
        final_name = self._resolve_authoritative_name(normalized_names)
        self._log_step("4. Authoritative Name Resolution", {"final_name": final_name})

        # Step 5: Identity Risk Scoring
        identity_score = self._calculate_identity_risk_score(similarities)
        self._log_step("5. Identity Risk Scoring", {"identity_score": identity_score})

        # Step 6: Fraud Signal Detection
        fraud_score, fraud_signals = self._detect_fraud_signals(input_data)
        self._log_step("6. Fraud Signal Detection", {"fraud_score": fraud_score, "signals": fraud_signals})

        # Step 7: Final Calculation
        final_score = (identity_score * 0.6) + (fraud_score * 0.4)
        self._log_step("7. Final Calculation", {
            "formula": "(identity_score * 0.6) + (fraud_score * 0.4)",
            "identity_score": identity_score,
            "fraud_score": fraud_score,
            "final_score": final_score
        })

        # Step 8: Determination
        status = self._determine_status(final_score)
        self._log_step("8. Determination", {
            "final_score": final_score,
            "thresholds": "0-30: APPROVE, 31-70: REVIEW, 71-100: REJECT",
            "status": status
        })

        # Step 9: Message Humanizer
        message = self._humanize_message(status, identity_score, fraud_signals, similarities)
        self._log_step("9. Message Humanizer", {"message": message})

        # Step 10: Audit Logging
        self._log_step("10. Audit Logging", {"audit_complete": True, "total_steps": len(self.audit_log)})

        return {
            "status": status,
            "finalScore": round(final_score, 2),
            "finalName": final_name,
            "message": message,
            "auditLog": self.audit_log
        }


# Example usage and testing
if __name__ == "__main__":
    # Test data
    test_input = {
        "pan": {
            "pan_no": "AAAPJ5055K",
            "name": "John Doe",
            "dob": "1990-01-01",
            "father_name": "Robert Doe"
        },
        "aadhaar": {
            "aadhaar_no": "123456789012",
            "name": "John Doe",
            "dob": "1990-01-01"
        },
        "statement": {
            "acc_no": "12345678901234",
            "name": "John Doe",
            "ifsc_no": "SBIN0001234"
        }
    }

    validator = DeterministicKYCValidator()
    result = validator.validate_kyc(test_input)

    print(json.dumps(result, indent=2))