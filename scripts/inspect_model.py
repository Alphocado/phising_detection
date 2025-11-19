import joblib
model = joblib.load('model_with_extra_features.pkl')  # atau model_engineered.pkl sesuai load
import numpy as np
try:
    feats = model.feature_names_in_
except AttributeError:
    # jika tidak ada, tulis manual sesuai retrain
    feats = ['url_count','subject_length','body_length','has_attachments','suspicious_words','urgent_subject','suspicious_urls','suspicious_sender','suspicious_domain_tld_count','suspicious_domain_keyword_count','has_ip_in_url','money_pattern','exclamation_count']
print("Features:", feats)
if hasattr(model, 'coef_'):
    coefs = model.coef_[0]
    for f,c in sorted(zip(feats, coefs), key=lambda x: -abs(x[1])):
        print(f, c)
else:
    print("Model has no coef_ (not LogisticRegression). Model type:", type(model))
