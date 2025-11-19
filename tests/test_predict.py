# test_predict_local.py
import requests
url = "http://127.0.0.1:5000/predict"
cases = [
  {"subject":"URGENT: Verify Account", "sender_email":"no-reply@bank.tk", "email_body":"Please verify...", "urls":"http://bit.ly/abc", "has_attachments":"0"},
  {"subject":"Invoice for your purchase", "sender_email":"orders@tokoshop.com", "email_body":"Thank you for buying", "urls":"", "has_attachments":"0"},
]
for c in cases:
    r = requests.post(url, data=c)
    print(c['subject'], r.json())
