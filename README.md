## Cara men-setup environment (step-by-step)

1. Clone repo:

```bash
git clone <URL_REPO_GITHUB>
cd deteksi_phising
```

2. Buat venv (rekomendasi Python 3.10) dan aktifkan:
   Windows (PowerShell):

```powershell
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
```

Windows (Git Bash/CMD):

```bash
py -3.10 -m venv venv
source venv/Scripts/activate   # Git Bash
# atau di cmd: venv\Scripts\activate.bat
```

Linux / Mac:

```bash
python3.10 -m venv venv
source venv/bin/activate
```

3. Upgrade pip dan install requirements:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Catatan penting untuk error saat `pip install -r requirements.txt`:**

- Jika `scikit-learn` gagal membuat build (error meminta Visual C++ 14), itu karena pip mencoba kompilasi C (tidak menemukan pre-built wheel untuk versi Python platformmu). Solusi:

  - Gunakan Python versi yang cocok dengan prebuilt wheels (3.10/3.11 umumnya aman).
  - Atau install Microsoft C++ Build Tools:

    - Buka [https://visualstudio.microsoft.com/visual-cpp-build-tools/](https://visualstudio.microsoft.com/visual-cpp-build-tools/) dan install “C++ build tools”.

  - Atau gunakan wheel biner yang cocok (mis. `pip install scikit-learn==1.3.0 --only-binary :all:`) — tetapi pastikan kompatibilitas.

- Jika kamu sudah punya venv yang sukses (seperti yang kamu lakukan), lanjut.

4. Jika muncul error `ModuleNotFoundError: No module named 'flask'` ketika menjalankan `python app.py`:

   - Itu berarti interpreter `python` yang kamu gunakan tidak sama environment yang diinstall. Pastikan venv aktif, atau jalankan `py -3.10 app.py` saat venv aktif.
   - Jalankan `which python` / `where python` untuk memastikan path yang benar.

---

## Cara menjalankan aplikasi (local)

1. Pastikan venv aktif.
2. Jalankan:

```bash
python app.py
```

3. Buka browser: `http://127.0.0.1:5000/` untuk UI atau gunakan curl:

```bash
curl -X POST http://127.0.0.1:5000/predict \
  -F "subject=Test subject" \
  -F "sender_email=test@example.com" \
  -F "email_body=Hello world" \
  -F "urls=https://example.com" \
  -F "has_attachments=0"
```

Respons JSON akan berisi:

- `prediction`: PHISHING | LEGITIMATE | REVIEW (jika kamu gunakan gray-zone)
- `phishing_probability`
- `features_used` — fitur yang dihitung dari input (berguna untuk debugging)

---

## Cara melatih ulang model (retrain)

Script: `scripts/retrain_with_new_features.py`

1. Pastikan dataset ada di `data/email_phishing_dataset.csv` dan memiliki kolom minimal:

   - `subject`, `sender_email`, `email_body`, `urls` (optional), `has_attachments` (optional, 0/1), `label` (0 atau 1, atau string '0'/'1').

2. Jalankan:

```bash
python scripts/retrain_with_new_features.py
```

3. Script akan menyimpan model sebagai `model_with_extra_features.pkl` di folder kerja. Pindahkan ke `models/` jika perlu.

**Catatan:** pastikan `retrain_with_new_features.py` memiliki helper yang sama persis dengan `app.py` untuk feature extraction sehingga model dan runtime konsisten.

---

## Cara evaluasi model

Gunakan `scripts/evaluate_model.py` (kode sudah tersedia). Contoh:

```bash
python scripts/evaluate_model.py
```

Output: accuracy, confusion matrix, classification report. Simpan hasil ini sebagai bukti eksperimen di `docs/`.

---

## Cara inspeksi bobot fitur (untuk LogisticRegression)

Gunakan `scripts/inspect_model.py`:

```bash
python scripts/inspect_model.py
```

Hasil mengurutkan fitur berdasarkan bobot (koefisien). Gunakan untuk mengidentifikasi fitur yang menyebabkan false positives (mis. `suspicious_sender`, `money_pattern`).

---

## Troubleshooting — SEMUA masalah yang kamu alami + solusi konkret

### 1) `py app.py` sukses, tapi `python app.py` gagal: `ModuleNotFoundError: No module named 'flask'`

**Penyebab:** `py` launcher dan `python` merujuk ke interpreter Python yang berbeda; modul diinstal di environment yang lain.
**Solusi:**

- Aktifkan virtualenv sebelum menjalankan: `source venv/Scripts/activate` (Git Bash) atau `.\venv\Scripts\Activate.ps1` (PowerShell).
- Jalankan dengan interpreter venv eksplisit:

  ```bash
  .\venv\Scripts\python.exe app.py
  ```

- Atau gunakan `py -3.10 -m pip install -r requirements.txt` lalu `py -3.10 app.py`.

### 2) `pip install -r requirements.txt` error saat build scikit-learn: `Microsoft Visual C++ 14.0 or greater is required`

**Penyebab:** pip mencoba kompilasi scikit-learn dari source karena tidak menemukan wheel binary untuk kombinasi Python/platform.
**Solusi:**

- Install Microsoft C++ Build Tools (Windows) OR
- Gunakan Python version with available wheels (3.10/3.11) and pip will fetch prebuilt wheels. Example: create venv with `py -3.10 -m venv venv`.
- Or explicitly install wheel binaries: `pip install numpy==1.24.3 scipy==1.15.3 scikit-learn==1.3.0` (if wheels available for that platform).

### 3) Saat load model: `❌ Error loading model.pkl: No module named 'numpy._core'`

**Penyebab:** Inkompatibilitas versi numpy/compiled wheel vs model pickle (model pickled with different numpy binary ABI) or numpy not installed in that interpreter.
**Solusi:**

- Pastikan numpy di-install di venv: `pip install numpy==1.24.3` (versi yang sesuai dengan model).
- Gunakan venv yang sama ketika menyimpan dan memuat model (pickle is ABI-sensitive).
- Jika masih error, buat ulang model di environment saat ini (retrain) atau use joblib to dump/load within same environment.

### 4) `inspect_model.py` menampilkan fitur dengan bobot besar pada `suspicious_sender`, `money_pattern`, dll.

**Analisis:** fitur ini mendorong keputusan phishing sehingga newsletter legit yang mengandung pola tertentu bisa menjadi false positive.
**Solusi praktik cepat:**

- Tambahkan `whitelist.json` untuk domain/sender legit yang sering dipicu.
- Pilih threshold lebih besar (mis. 0.55 → 0.6 → 0.75) atau gunakan gray-zone untuk review manual.
- Perbaiki definisi fitur (mis. kurangi kata kunci terlalu umum, perbaiki money regex).

### 5) Banyak model / file lama di root dan conflict fitur-order

**Masalah:** risk mapping features wrong if model expects different order.
**Solusi:**

- Simpan model terbaru `model_with_extra_features.pkl` di `models/`.
- Gunakan `model.feature_names_in_` (scikit-learn >= 1.0) OR prefer `sklearn.pipeline.Pipeline` with `FunctionTransformer` / ColumnTransformer to guarantee correct ordering.

### 6) Jika `tests/test_predict_local.py` muncul `ModuleNotFoundError: No module named 'requests'`

**Solusi:** install `requests` in venv: `pip install requests` or include it in `requirements.txt`.

---

## Rekomendasi praktis & kustomisasi untuk mengurangi false positives

- **Whitelist** domain senders yang sering benar (ex: `community.dev`, `noreply@...`) — `whitelist.json`.
- **Gray zone / human-in-the-loop**: kalau `0.25 < p < 0.75`, tandai review, jangan auto-block.
- **Kumpulan FP**: gunakan `predictions_log.jsonl` untuk kumpulkan FP, kemudian augment dataset dan retrain.
- **TF-IDF feature**: tambahkan representasi teks (subject/body) + engineered features → biasanya turunkan FP pada newsletter vs phishing.
- **Pipeline**: pindahkan feature extraction & classifier ke `sklearn.pipeline.Pipeline` untuk keandalan.

---

## Example: `whitelist.json`

Simpan contoh:

```json
{
  "senders": ["noreply@gdg.community.dev"],
  "domains": ["community.dev", "unm.ac.id"]
}
```

---

## .gitignore (rekomendasi)

Buat file `.gitignore` di root:

```
# Python
*.pyc
__pycache__/
.env
venv/
env/
.Python

# Logs
predictions_log.jsonl

# Models / large files (if using LFS, keep models in models/)
models/*.pkl

# Jupyter
.ipynb_checkpoints

# OS
.DS_Store
Thumbs.db

# archive (optional)
archive/
```

> Catatan: Jika kamu ingin menyertakan model binary kecil, hapus `models/*.pkl` dari `.gitignore`. Untuk model besar, gunakan Git LFS atau release assets di GitHub.

---

## Perintah berguna cepat (cheat sheet)

Aktifkan venv:

```bash
# Windows Git Bash
source venv/Scripts/activate
# PowerShell
.\venv\Scripts\Activate.ps1
```

Install deps:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Jalankan app:

```bash
python app.py
```

Retrain:

```bash
python scripts/retrain_with_new_features.py
# pindahkan model hasil ke models/
mv model_with_extra_features.pkl models/
```

Evaluate:

```bash
python scripts/evaluate_model.py
```

Inspect:

```bash
python scripts/inspect_model.py
```

Tes lewat curl:

```bash
curl -X POST http://127.0.0.1:5000/predict \
 -F "subject=Urgent: Verify" \
 -F "sender_email=no-reply@bank.com" \
 -F "email_body=Dear user, please verify" \
 -F "urls=http://bit.ly/test" \
 -F "has_attachments=0"
```
