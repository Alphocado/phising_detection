# app.py (versi perbaikan)
from flask import Flask, render_template, request, jsonify
import pandas as pd
import joblib
import re
from urllib.parse import urlparse
import numpy as np
import os
import json, time

app = Flask(__name__)

# config
SUSP_TLDS = ['tk','ga','cf','ml','xyz','top','club']
SUSP_DOMAIN_KEYWORDS = ['winner','claim','lottery','prize','free','reward','bonus']
WHITELIST_PATH = 'whitelist.json'

# load whitelist
if os.path.exists(WHITELIST_PATH):
    with open(WHITELIST_PATH, 'r', encoding='utf8') as f:
        wl = json.load(f)
        WHITELIST_SENDERS = set(wl.get('senders', []))
        WHITELIST_DOMAINS = set(wl.get('domains', []))
else:
    WHITELIST_SENDERS = set()
    WHITELIST_DOMAINS = set()

# load model (pastikan file model_with_extra_features.pkl ada)
try:
    model = joblib.load('model_with_extra_features.pkl')
    print("✅ model loaded successfully!")
    print(f"Model type: {type(model)}")
    if hasattr(model, 'feature_names_in_'):
        print(f"Expected features: {model.feature_names_in_}")
    else:
        print("⚠️ Model doesn't have feature_names_in_")
except Exception as e:
    print(f"❌ Error loading model: {e}")
    exit(1)

# ---------------- helper functions ----------------
def sender_in_whitelist(sender_email):
    s = str(sender_email).lower()
    if s in WHITELIST_SENDERS:
        return True
    try:
        dom = s.split('@',1)[1]
    except:
        dom = ''
    for d in WHITELIST_DOMAINS:
        if dom.endswith(d):
            return True
    return False

def extract_urls(urls_text):
    if not urls_text:
        return []
    url_pattern = r'https?://[^\s]+|www\.[^\s]+'
    return re.findall(url_pattern, str(urls_text))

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
        return net.split(':')[0]
    except:
        return ''

def has_suspicious_tld(domain):
    parts = domain.split('.')
    if len(parts) < 2: return 0
    return int(parts[-1] in SUSP_TLDS)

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
    if re.search(r'@.*\.(tk|ml|ga|cf|xyz|top|club)$', s):
        return True
    if re.search(r'\d{3,}', s):
        return True
    if any(k in s for k in SUSP_DOMAIN_KEYWORDS):
        return True
    return False

def extract_features_from_input(email_data):
    features = {}
    email_body = email_data.get('email_body', '')
    features['body_length'] = len(email_body)
    features['suspicious_words'] = count_suspicious_words(email_body)
    features['money_pattern'] = money_pattern(email_body)
    features['exclamation_count'] = exclamation_count(email_body)

    subject = email_data.get('subject', '')
    features['subject_length'] = len(subject)
    features['urgent_subject'] = 1 if is_urgent_subject(subject) else 0

    urls = email_data.get('urls', '')
    url_list = extract_urls(urls)
    features['url_count'] = len(url_list)
    features['suspicious_urls'] = count_suspicious_urls(url_list)
    features['suspicious_domain_tld_count'] = sum(has_suspicious_tld(domain_info_from_url(u)) for u in url_list)
    features['suspicious_domain_keyword_count'] = sum(domain_contains_keyword(domain_info_from_url(u)) for u in url_list)
    features['has_ip_in_url'] = int(any(has_ip_in_url(u) for u in url_list))

    sender_email = email_data.get('sender_email', '')
    features['suspicious_sender'] = 1 if is_suspicious_sender(sender_email) else 0
    features['has_attachments'] = int(email_data.get('has_attachments', 0))
    return features

def prepare_features_for_model(features):
    if hasattr(model, 'feature_names_in_'):
        feature_names = list(model.feature_names_in_)
    else:
        feature_names = [
            'url_count','subject_length','body_length','has_attachments',
            'suspicious_words','urgent_subject','suspicious_urls','suspicious_sender',
            'suspicious_domain_tld_count','suspicious_domain_keyword_count',
            'has_ip_in_url','money_pattern','exclamation_count'
        ]
    feature_values = [features.get(f, 0) for f in feature_names]
    return feature_values, feature_names

# ---------------- endpoints ----------------
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    # Get data from form
    email_data = {
        'email_body': request.form.get('email_body', ''),
        'subject': request.form.get('subject', ''),
        'sender_email': request.form.get('sender_email', ''),
        'urls': request.form.get('urls', ''),
        'has_attachments': request.form.get('has_attachments', '0')
    }

    # bypass model if whitelisted
    if sender_in_whitelist(email_data['sender_email']):
        return jsonify({
            'prediction': 'LEGITIMATE',
            'confidence': 1.0,
            'phishing_probability': 0.0,
            'legitimate_probability': 1.0,
            'features_used': {}, 'model_features': {}
        })

    try:
        print("📨 Received data:", {k:v for k,v in email_data.items() if k!='email_body'})
        if not email_data['subject'] or not email_data['email_body']:
            return jsonify({'error': 'Subject dan Isi Email harus diisi'}), 400

        features = extract_features_from_input(email_data)
        print("🔍 Extracted features:", features)

        feature_values, feature_names = prepare_features_for_model(features)
        print("📊 Features for model:", dict(zip(feature_names, feature_values)))

        input_df = pd.DataFrame([feature_values], columns=feature_names)

        proba = model.predict_proba(input_df)[0]
        phishing_prob = float(proba[1])

        # threshold: increase to reduce false positives; decrease to increase recall
        threshold = 0.55
        prediction = 1 if phishing_prob >= threshold else 0

        print(f"🎯 Model prediction: {prediction}, probabilities: {proba}")

        result = {
            'prediction': 'PHISHING' if prediction == 1 else 'LEGITIMATE',
            'confidence': phishing_prob if prediction==1 else (1-phishing_prob),
            'phishing_probability': phishing_prob,
            'legitimate_probability': 1-phishing_prob,
            'features_used': features,
            'model_features': dict(zip(feature_names, feature_values))
        }

        # log
        log_entry = {'timestamp': time.time(), 'input': email_data, 'features': features, 'prediction': result['prediction'], 'phishing_prob': phishing_prob}
        with open('predictions_log.jsonl', 'a', encoding='utf8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')

        return jsonify(result)

    except Exception as e:
        print(f"❌ Prediction error: {str(e)}")
        return jsonify({'error': f'Prediction failed: {str(e)}'}), 500

@app.route('/model-info')
def model_info():
    try:
        info = {'model_type': str(type(model)), 'model_loaded': True, 'features_expected': None}
        if hasattr(model, 'feature_names_in_'):
            info['features_expected'] = model.feature_names_in_.tolist()
        return jsonify(info)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 Starting Email Phishing Detector")
    app.run(debug=True, host='0.0.0.0', port=5000)
