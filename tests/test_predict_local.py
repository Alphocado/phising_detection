# tests/test_predict_local.py
# Jalankan dari folder project: python tests/test_predict_local.py
import requests

BASE = "http://127.0.0.1:5000/predict"

cases = [
    {
        "name": "clear_phishing_example",
        "data": {
            "subject":"URGENT: Verify Your Bank Account",
            "sender_email":"security@bank-verify-now.com",
            "email_body":"Dear customer, verify now or account suspended. Click link:",
            "urls":"http://bit.ly/fake,http://192.168.1.1/login",
            "has_attachments":"0"
        }
    },
    {
        "name": "likely_legit",
        "data": {
            "subject":"Invoice for your recent purchase",
            "sender_email":"orders@onlineshop.com",
            "email_body":"Thank you for your order. Attached invoice.",
            "urls":"",
            "has_attachments":"1"
        }
    },
    {
        "name": "suspicious_sender_no_url",
        "data": {
            "subject":"Important update to your account",
            "sender_email":"support@bank.tk",
            "email_body":"Please login and verify your details",
            "urls":"",
            "has_attachments":"0"
        }
    }
]

for c in cases:
    print(f"=== Test: {c['name']} ===")
    try:
        r = requests.post(BASE, data=c['data'], timeout=5)
        print("Status:", r.status_code)
        print("Response:", r.json())
    except Exception as e:
        print("Error:", str(e))
    print()
