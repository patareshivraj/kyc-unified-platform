from deterministic_kyc_engine import DeterministicKYCValidator
import json

test_data = {
    'pan': {
        'pan_no': 'AAAPJ5055K',
        'name': 'JOHN DOE',
        'dob': '1990-01-01',
        'father_name': 'ROBERT DOE'
    },
    'aadhaar': {
        'aadhaar_no': '100000000006',  # Valid Verhoeff checksum
        'name': 'JOHN DOE',
        'dob': '1990-01-01'
    },
    'statement': {
        'acc_no': '12345678901234',
        'name': 'JOHN DOE',
        'ifsc_no': 'SBIN0001234'
    }
}

validator = DeterministicKYCValidator()
result = validator.validate_kyc(test_data)
print('Validation successful!')
print('Status:', result['status'])
print('Score:', result['finalScore'])
print('Name:', result['finalName'])
print('Message:', result['message'])
print('Audit steps:', len(result['auditLog']))
print()
print('Audit Log:')
for step in result['auditLog']:
    print(f"- {step['timestamp']}: {step['step']} - {step.get('details', 'No details')}")