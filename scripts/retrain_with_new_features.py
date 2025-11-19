# retrain_with_new_features.py
import pandas as pd
import joblib
import re
from urllib.parse import urlparse
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, accuracy_score

# ----- helper functions (sama persis dengan app.py) -----
SUSP_TLDS = ['tk','ga','cf','ml','xyz','top','club']
SUSP_DOMAIN_KEYWORDS = ['winner','claim','lottery','prize','free','reward','bonus']

def extract_urls(urls_text):
    if not urls_text: return []
    return re.findall(r'https?://[^\s]+|www\.[^\s]+', str(urls_text))

def count_suspicious_words(text):
    suspicious_keywords = [
        'urgent','immediately','password','verify','account','security',
        'login','confirm','bank','paypal','amazon','microsoft',
        'suspended','limited','click','update','winner','prize','free',
        'money','lottery','inheritance'
    ]
    text_lower = str(text).lower()
    return sum(1 for word in suspicious_keywords if word in text_lower)

def is_urgent_subject(subject):
    urgent_words = ['urgent','important','immediate','attention','alert']
    return int(any(word in str(subject).lower() for word in urgent_words))

def count_suspicious_urls(urls):
    suspicious_domains = [
        'bit.ly','tinyurl','goo.gl','t.co','ow.ly','is.gd',
        'cli.gs','yfrog.com','migre.me','ff.im','tiny.cc',
        'url4.eu','tr.im','twit.ac','su.pr','twurl.nl',
        'snipurl.com','short.to','budurl.com','ping.fm'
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

def domain_info_from_url(url):
    try:
        net = urlparse(url).netloc.lower()
        net = net.split(':')[0]
        return net
    except:
        return ''

def has_suspicious_tld(domain):
    parts = domain.split('.')
    if len(parts) < 2: return 0
    tld = parts[-1]
    return int(tld in SUSP_TLDS)

def domain_contains_keyword(domain):
    return int(any(k in domain for k in SUSP_DOMAIN_KEYWORDS))

def has_ip_in_url(url):
    return int(bool(re.search(r'\d+\.\d+\.\d+\.\d+', url)))

def money_pattern(text):
    return int(bool(re.search(r'(\$\s?\d+|\d+\s?(usd|dollar|rp|idr)|won)', str(text).lower())))

def exclamation_count(text):
    return min(5, str(text).count('!'))

def is_suspicious_sender(sender_email):
    s = str(sender_email).lower()
    if re.search(r'@.*\.(tk|ml|ga|cf|xyz|top|club)$', s): return True
    if re.search(r'\d{3,}', s): return True
    if any(k in s for k in SUSP_DOMAIN_KEYWORDS): return True
    return False

# ----- load dataset -----
df = pd.read_csv('email_phishing_dataset.csv').fillna('')
if 'label' not in df.columns:
    raise SystemExit("ERROR: kolom 'label' tidak ditemukan pada dataset")

# ----- build features -----
X = pd.DataFrame()
X['url_count'] = df.get('urls','').apply(lambda x: len(extract_urls(x)))
X['subject_length'] = df.get('subject','').astype(str).apply(len)
X['body_length'] = df.get('email_body','').astype(str).apply(len)
X['has_attachments'] = pd.to_numeric(df.get('has_attachments', 0), errors='coerce').fillna(0).astype(int)
X['suspicious_words'] = df.get('email_body','').apply(count_suspicious_words)
X['urgent_subject'] = df.get('subject','').apply(is_urgent_subject)
X['suspicious_urls'] = df.get('urls','').apply(lambda x: count_suspicious_urls(extract_urls(x)))
X['suspicious_sender'] = df.get('sender_email','').apply(lambda x: int(is_suspicious_sender(x)))
X['suspicious_domain_tld_count'] = df.get('urls','').apply(lambda txt: sum(has_suspicious_tld(domain_info_from_url(u)) for u in extract_urls(txt)))
X['suspicious_domain_keyword_count'] = df.get('urls','').apply(lambda txt: sum(domain_contains_keyword(domain_info_from_url(u)) for u in extract_urls(txt)))
X['has_ip_in_url'] = df.get('urls','').apply(lambda txt: int(any(re.search(r'\d+\.\d+\.\d+\.\d+', u) for u in extract_urls(txt))))
X['money_pattern'] = df.get('email_body','').apply(money_pattern)
X['exclamation_count'] = df.get('email_body','').apply(exclamation_count)

# ----- labels -----
y = df['label']
if y.dtype == 'object':
    le = LabelEncoder()
    y = le.fit_transform(y)
    joblib.dump(le, 'label_encoder.pkl')

# ----- train/test split & train -----
X = X.fillna(0)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

model = LogisticRegression(max_iter=1000, class_weight='balanced')
model.fit(X_train, y_train)

# ----- evaluate -----
y_pred = model.predict(X_test)
print("Accuracy:", accuracy_score(y_test, y_pred))
print(classification_report(y_test, y_pred))

# ----- save model -----
joblib.dump(model, 'model_with_extra_features.pkl')
print("Saved model_with_extra_features.pkl")
