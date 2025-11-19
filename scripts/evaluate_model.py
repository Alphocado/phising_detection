# evaluate_model.py
# Jalankan: python evaluate_model.py
import pandas as pd
import joblib
import re
from urllib.parse import urlparse
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from sklearn.preprocessing import LabelEncoder

# ---------- helper functions (sama seperti di app.py) ----------
def count_suspicious_words(text):
    suspicious_keywords = [
        'urgent', 'immediately', 'password', 'verify', 'account', 'security',
        'login', 'confirm', 'bank', 'paypal', 'amazon', 'microsoft',
        'suspended', 'limited', 'click', 'update', 'winner', 'prize', 'free',
        'money', 'lottery', 'inheritance'
    ]
    text_lower = str(text).lower()
    return sum(1 for word in suspicious_keywords if word in text_lower)

def is_urgent_subject(subject):
    urgent_words = ['urgent', 'important', 'immediate', 'attention', 'alert']
    return int(any(word in str(subject).lower() for word in urgent_words))

def extract_urls(urls_text):
    if not urls_text:
        return []
    url_pattern = r'https?://[^\s]+|www\.[^\s]+'
    return re.findall(url_pattern, str(urls_text))

def count_suspicious_urls(urls):
    suspicious_domains = [
        'bit.ly', 'tinyurl', 'goo.gl', 't.co', 'ow.ly', 'is.gd',
        'cli.gs', 'yfrog.com', 'migre.me', 'ff.im', 'tiny.cc',
        'url4.eu', 'tr.im', 'twit.ac', 'su.pr', 'twurl.nl',
        'snipurl.com', 'short.to', 'budurl.com', 'ping.fm'
    ]
    cnt = 0
    for url in urls:
        try:
            domain = urlparse(url).netloc.lower()
        except:
            domain = ''
        if any(sd in domain for sd in suspicious_domains):
            cnt += 1
        if re.search(r'\d+\.\d+\.\d+\.\d+', url):
            cnt += 1
    return cnt

def is_suspicious_sender(sender_email):
    suspicious_patterns = [
        r'@.*\.(tk|ml|ga|cf)$',
        r'\d{5,}@',
        r'no-reply@',
        r'support@.*\.(xyz|top|club)'
    ]
    s = str(sender_email).lower()
    return int(any(re.search(p, s) for p in suspicious_patterns))

# ---------- load model ----------
MODEL_PATH = 'model_engineered.pkl'  # cocokkan nama modelmu
print(f"Loading model from {MODEL_PATH} ...")
model = joblib.load(MODEL_PATH)
print("Loaded model:", type(model))

# ---------- load dataset ----------
CSV_PATH = 'email_phishing_dataset.csv'
print(f"Loading dataset from {CSV_PATH} ...")
df = pd.read_csv(CSV_PATH).fillna('')

if 'label' not in df.columns:
    raise SystemExit("ERROR: kolom 'label' tidak ditemukan di dataset.")

# ---------- build engineered features (sama seperti training) ----------
X = pd.DataFrame()
X['url_count'] = df.get('urls', '').apply(lambda x: len(extract_urls(x)))
X['subject_length'] = df.get('subject', '').astype(str).apply(len)
X['body_length'] = df.get('email_body', '').astype(str).apply(len)
X['has_attachments'] = pd.to_numeric(df.get('has_attachments', 0), errors='coerce').fillna(0).astype(int)
X['suspicious_words'] = df.get('email_body', '').apply(count_suspicious_words)
X['urgent_subject'] = df.get('subject', '').apply(is_urgent_subject)
X['suspicious_urls'] = df.get('urls', '').apply(lambda x: count_suspicious_urls(extract_urls(x)))
X['suspicious_sender'] = df.get('sender_email', '').apply(is_suspicious_sender)

# ---------- prepare labels ----------
y = df['label'].astype(str)
le = LabelEncoder()
y_enc = le.fit_transform(y)
print("Label mapping:", dict(zip(le.classes_, range(len(le.classes_)))))

# ---------- predict & evaluate ----------
y_pred = model.predict(X)
acc = accuracy_score(y_enc, y_pred)
print(f"\nAccuracy: {acc:.4f}\n")
print("Confusion Matrix:")
print(confusion_matrix(y_enc, y_pred))
print("\nClassification Report:")
print(classification_report(y_enc, y_pred, target_names=le.classes_))
