import re
from datetime import datetime
from typing import Any, Dict, List, Tuple

from rapidfuzz import fuzz

PAN_REGEX = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
IFSC_REGEX = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")

VERHOEFF_TABLE_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
VERHOEFF_TABLE_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]
VERHOEFF_TABLE_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def verhoeff_validate(number: str) -> bool:
    if not number.isdigit() or len(number) != 12:
        return False

    c = 0
    for i, digit in enumerate(reversed(number)):
        c = VERHOEFF_TABLE_D[c][VERHOEFF_TABLE_P[i % 8][int(digit)]]
    return c == 0


def normalize_name(name: str) -> str:
    if not isinstance(name, str):
        return ""
    normalized = " ".join(name.strip().upper().split())
    return normalized


def normalize_dob(dob: str) -> str:
    if not isinstance(dob, str):
        return ""
    value = dob.strip()
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d")
        return parsed.strftime("%Y-%m-%d")
    except ValueError:
        return ""


def similarity_score(a: str, b: str) -> float:
    return float(fuzz.ratio(a, b))


def authoritative_name_resolution(pan_name: str, aadhaar_name: str, statement_name: str) -> Tuple[str, List[Dict[str, Any]]]:
    audit = []
    if pan_name == statement_name and pan_name:
        audit.append({"event": "authoritative_name", "choice": "PAN", "reason": "PAN equals Statement"})
        return pan_name, audit

    if pan_name == aadhaar_name and pan_name:
        audit.append({"event": "authoritative_name", "choice": "PAN", "reason": "PAN equals Aadhaar"})
        return pan_name, audit

    if aadhaar_name == statement_name and aadhaar_name:
        audit.append({"event": "authoritative_name", "choice": "Aadhaar", "reason": "Aadhaar equals Statement"})
        return aadhaar_name, audit

    # fallback: highest pairwise similarity
    scores = {
        "pan_aadhaar": similarity_score(pan_name, aadhaar_name),
        "pan_statement": similarity_score(pan_name, statement_name),
        "aadhaar_statement": similarity_score(aadhaar_name, statement_name),
    }
    best_pair = max(scores, key=scores.get)
    if best_pair == "pan_aadhaar":
        chosen = pan_name if len(pan_name) >= len(aadhaar_name) else aadhaar_name
    elif best_pair == "pan_statement":
        chosen = pan_name if len(pan_name) >= len(statement_name) else statement_name
    else:
        chosen = aadhaar_name if len(aadhaar_name) >= len(statement_name) else statement_name

    audit.append({
        "event": "authoritative_name",
        "choice": "%s" % best_pair,
        "best_pair_score": scores[best_pair],
        "reason": "Fallback to highest similarity pair"
    })
    return chosen, audit


def compute_identity_risk(similarity: float) -> float:
    if similarity >= 95:
        return 5.0
    if similarity >= 90:
        return 20.0
    if similarity >= 80:
        return 45.0
    if similarity >= 70:
        return 65.0
    if similarity >= 60:
        return 80.0
    return 92.0


def compute_fraud_signals(validation_issues: List[str], name_inconsistency_score: float, dob_mismatch: bool) -> Tuple[float, List[str]]:
    signals = []
    score = 0.0

    for issue in validation_issues:
        if issue:
            signals.append(issue)
            score += 15.0

    if dob_mismatch:
        signals.append("DOB mismatch between PAN and Aadhaar")
        score += 20.0

    if name_inconsistency_score < 70:
        signals.append("Name contradiction across documents")
        score += 30.0
    elif name_inconsistency_score < 85:
        signals.append("Minor name variation across documents")
        score += 10.0

    if score > 100:
        score = 100.0

    return score, signals


def humanize_messages(signals: List[str]) -> str:
    if not signals:
        return "All documents match and passed deterministic validation checks."

    mapping = {
        "Verhoeff failed": "The Aadhaar number digits are incorrect.",
        "PAN format invalid": "The PAN number does not meet official formatting requirements.",
        "Aadhaar format invalid": "The Aadhaar number must be 12 digits.",
        "IFSC format invalid": "The IFSC code format is invalid.",
        "Name contradiction across documents": "The names on your documents do not match.",
        "Minor name variation across documents": "The names are slightly different across documents; please review.",
        "DOB mismatch between PAN and Aadhaar": "The date of birth does not match between PAN and Aadhaar data.",
    }

    pieces = []
    for signal in signals:
        if signal in mapping:
            pieces.append(mapping[signal])
        else:
            pieces.append(signal)

    return " ".join(pieces)


def evaluate_kyc(input_json: Dict[str, Any]) -> Dict[str, Any]:
    audit_log: List[Dict[str, Any]] = []

    pan = input_json.get("pan", {})
    aadhaar = input_json.get("aadhaar", {})
    statement = input_json.get("statement", {})

    # Validation
    pan_no = (pan.get("pan_no") or "").strip().upper()
    pan_name_raw = pan.get("name", "")
    pan_dob_raw = pan.get("dob", "")
    pan_father_name_raw = pan.get("father_name", "")

    aadhaar_no = (aadhaar.get("aadhaar_no") or "").replace(" ", "")
    aadhaar_name_raw = aadhaar.get("name", "")
    aadhaar_dob_raw = aadhaar.get("dob", "")

    statement_acc = (statement.get("acc_no") or "").strip()
    statement_name_raw = statement.get("name", "")
    ifsc_no = (statement.get("ifsc_no") or "").strip().upper()

    audit_log.append({"timestamp": datetime.utcnow().isoformat() + "Z", "event": "input_received", "pan": pan_no, "aadhaar": aadhaar_no, "statement": statement_acc})

    issues = []
    if not PAN_REGEX.match(pan_no):
        issues.append("PAN format invalid")

    if not (aadhaar_no.isdigit() and len(aadhaar_no) == 12):
        issues.append("Aadhaar format invalid")
    elif not verhoeff_validate(aadhaar_no):
        issues.append("Verhoeff failed")

    if not IFSC_REGEX.match(ifsc_no):
        issues.append("IFSC format invalid")

    pan_name = normalize_name(pan_name_raw)
    aadhaar_name = normalize_name(aadhaar_name_raw)
    statement_name = normalize_name(statement_name_raw)

    pan_dob = normalize_dob(pan_dob_raw)
    aadhaar_dob = normalize_dob(aadhaar_dob_raw)

    audit_log.append({"timestamp": datetime.utcnow().isoformat() + "Z", "event": "normalized", "pan_name": pan_name, "aadhaar_name": aadhaar_name, "statement_name": statement_name, "pan_dob": pan_dob, "aadhaar_dob": aadhaar_dob})

    if issues:
        message = humanize_messages(issues)
        audit_log.append({"timestamp": datetime.utcnow().isoformat() + "Z", "event": "validation_error", "issues": issues})
        return {
            "status": "REJECT",
            "finalScore": 100.0,
            "finalName": pan_name or aadhaar_name or statement_name,
            "message": message,
            "auditLog": audit_log,
        }

    # Similarity scoring
    s_pan_aadhaar = similarity_score(pan_name, aadhaar_name) if pan_name and aadhaar_name else 0.0
    s_pan_statement = similarity_score(pan_name, statement_name) if pan_name and statement_name else 0.0
    s_aadhaar_statement = similarity_score(aadhaar_name, statement_name) if aadhaar_name and statement_name else 0.0

    audit_log.append({"timestamp": datetime.utcnow().isoformat() + "Z", "event": "name_similarity", "pan_aadhaar": s_pan_aadhaar, "pan_statement": s_pan_statement, "aadhaar_statement": s_aadhaar_statement})

    avg_similarity = (s_pan_aadhaar + s_pan_statement + s_aadhaar_statement) / (3 if all([pan_name, aadhaar_name, statement_name]) else 1)

    final_name, auth_audit = authoritative_name_resolution(pan_name, aadhaar_name, statement_name)
    audit_log.extend({"timestamp": datetime.utcnow().isoformat() + "Z", **entry} for entry in auth_audit)

    dob_mismatch = bool(pan_dob and aadhaar_dob and pan_dob != aadhaar_dob)
    identity_risk = compute_identity_risk(avg_similarity)

    fraud_score, fraud_signals = compute_fraud_signals(issues, min(s_pan_aadhaar, s_pan_statement, s_aadhaar_statement), dob_mismatch)

    audit_log.append({"timestamp": datetime.utcnow().isoformat() + "Z", "event": "identity_risk", "avg_similarity": avg_similarity, "identity_risk": identity_risk, "fraud_score": fraud_score})

    final_score = round((identity_risk * 0.6) + (fraud_score * 0.4), 2)
    final_score = min(max(final_score, 0.0), 100.0)

    if final_score <= 30:
        status = "APPROVE"
    elif final_score <= 70:
        status = "REVIEW"
    else:
        status = "REJECT"

    signal_desc = humanize_messages(fraud_signals)

    message = (
        f"Your documents show a normalized name of {final_name}. {signal_desc} "
        f"The system calculated a risk score of {final_score:.2f}, resulting in {status}."
    )

    audit_log.append({"timestamp": datetime.utcnow().isoformat() + "Z", "event": "final_decision", "status": status, "finalScore": final_score, "finalName": final_name})

    return {
        "status": status,
        "finalScore": final_score,
        "finalName": final_name,
        "message": message,
        "auditLog": audit_log,
    }


if __name__ == "__main__":
    example = {
        "pan": {"pan_no": "AAAPJ5055K", "name": "John  Doe", "dob": "1990-05-15", "father_name": "Robert Doe"},
        "aadhaar": {"aadhaar_no": "123412341234", "name": "John Doe", "dob": "1990-05-15"},
        "statement": {"acc_no": "123456789012", "name": "JOHN DOE", "ifsc_no": "SBIN0001234"},
    }
    import json

    result = evaluate_kyc(example)
    print(json.dumps(result, indent=2))
