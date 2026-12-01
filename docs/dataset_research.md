# DocuSense AI — Dataset Investigation & Selection Report

**Phase:** ML Step 1 (Research, Strategy & Selection — No Downloads or Code Executed)  
**Target Categories:**
1. `Identity & KYC`
2. `Banking & Finance`
3. `Land & Legal / Property`
4. `Personal Documents`
5. `Spam / Junk`

---

## 1. Selection Decisions & Justifications

| Dataset | Decision | Justification & Constraints |
| :--- | :--- | :--- |
| **Synthetic Fictional Corpus** (`data/synthetic/`) | **Approved (Primary)** | Primary dataset covering all 5 target categories with zero real PII, controlled Indian-style document templates, metadata ground truth, and reproducible OCR noise. |
| **CUAD** (`theatticusproject/cuad`) | **Conditionally Approved** | Reserve **only** for supplementary legal-language analysis and long-document RAG/chunking evaluation. Do **not** automatically label corporate contracts as `Land & Legal / Property` or include them in 5-class test evaluation unless a defensible mapping is established. See Section 3 for underlying contract licensing caveats. |
| **SROIE** (ICDAR 2019) | **Conditionally Approved** | Reserve **strictly** for OCR (`document_processing/ocr.py`) and receipt metadata extraction experiments. Must **not** be automatically mapped into `Banking & Finance` training labels. Requires free registration on the official portal. |
| **Enron-Spam** (`SetFit/enron_spam`) | **Pending** | Excluded until original FERC/CMU/Metsis et al. provenance, licensing mismatch on Hugging Face mirrors, and real-employee email PII concerns are resolved (Section 3). |
| **Open Resumes** (`datasetmaster/resumes`, `opensporks/resumes`) | **Pending** | Excluded until original scraping provenance, site Terms of Service permissions, license validity, and real-candidate PII exposure are audited (Section 3). |
| **DocLayNet** (`ds4sd/DocLayNet`) | **Deferred** | Primarily a page-layout segmentation benchmark (~30–40 GB full). Its layout/domain labels (`financial_reports`, `laws_and_regulations`) must **not** be forced into our 5 semantic vault categories. |
| **CORD** (`clovaai/cord`) | **Deferred** | Documented for reference; excluded from initial corpus due to Indonesian language and receipt-KIE focus with no document-classification labels. |
| **FUNSD** | **Deferred** | Documented for reference; excluded due to strict non-commercial EPFL-LTS5 license, tiny size (199 forms), and single-type RVL-CDIP form coverage. |
| **RVL-CDIP** | **Rejected** | **Do not download.** ~37 GB image archive derived from IIT-CDIP / Legacy Tobacco Document Library with uncertain commercial terms, heavy OCR cost, and 1990s tobacco-era domain mismatch. |

---

## 2. Detailed Dataset Evaluations

### A. Core Benchmark Datasets

#### 1. RVL-CDIP — *Rejected*
1. **Original Source:** Adam W. Harley, Alex Ufkes, Konstantinos G. Derpanis (ICDAR 2015) — [adamharley.com/rvl-cdip](https://www.cs.cmu.edu/~aharley/rvl-cdip/) (mirrored as `aharley/rvl_cdip`).
2. **Size & Format:** 400,000 grayscale `.tif` images (~37 GB `.tar.gz`); no embedded text.
3. **Labels & Splits:** 16 classes (25k/class): `letter`, `form`, `email`, `handwritten`, `advertisement`, `scientific report`, `scientific publication`, `specification`, `file folder`, `news article`, `budget`, `invoice`, `presentation`, `questionnaire`, `resume`, `memo`. Splits: 320k train / 40k val / 40k test.
4. **License:** Derived from IIT-CDIP Test Collection 1.0 / Legacy Tobacco Document Library (LTDL). Commercial licensing is **uncertain/restricted**; Hugging Face mirrors do not supersede upstream LTDL terms.
5. **Why Rejected:** 37 GB storage overhead, uncertain license, OCR required for all images, outdated 1980s–1990s corporate tobacco domain, and zero coverage of *Identity & KYC* or *Land & Legal / Property*.

#### 2. CORD — *Deferred*
1. **Original Source:** NAVER CLOVA AI Research — [`clovaai/cord`](https://github.com/clovaai/cord), [`naver-clova-ix/cord-v2`](https://huggingface.co/datasets/naver-clova-ix/cord-v2).
2. **Size & Format:** 1,000 annotated receipt images + JSON OCR/entity annotations (~1.5–2.5 GB; >11k unannotated images in wider release). Splits: 800 train / 100 val / 100 test.
3. **License:** **CC BY 4.0** (commercial and research use permitted with attribution).
4. **Why Deferred:** Indonesian-language retail receipts with entity-parsing labels only—no multi-class document classification labels and poor fit for an English personal-vault classifier.

#### 3. FUNSD — *Deferred*
1. **Original Source:** Guillaume Jaume et al., EPFL-LTS5 — [`guillaumejaume.github.io/FUNSD`](https://guillaumejaume.github.io/FUNSD/).
2. **Size & Format:** 199 noisy grayscale scanned forms (`.png` + `.json`), ~20–30 MB. Splits: 149 train / 50 test (no validation split).
3. **License:** **Non-commercial, research, and educational use only** (EPFL-LTS5), plus inherited RVL-CDIP/IIT-CDIP provenance.
4. **Why Deferred:** Strict non-commercial restriction, tiny sample size (199), and single form type.

#### 4. SROIE — *Conditionally Approved (OCR & Receipt Extraction Only)*
1. **Original Source:** ICDAR 2019 Robust Reading Challenge — [`rrc.cvc.uab.es/?ch=13&com=downloads`](https://rrc.cvc.uab.es/?ch=13&com=downloads).
2. **Size & Format:** ~1,000 English retail receipt `.jpg` scans + OCR `.txt` + KIE ground truth (`company`, `date`, `address`, `total`), ~200–400 MB. Splits: ~626 train / ~347 test (community cleanups note ~973–987 unique receipts after duplicates).
3. **License & Access:** **CC BY 4.0** listed on competition mirrors; official portal requires **free account registration**.
4. **Approved Scope:** Reserved strictly for benchmarking `document_processing/ocr.py` and regex/date extraction (`extractor.py`) on noisy scanned receipts. **Do not** map SROIE receipts automatically into `Banking & Finance` training data.

---

### B. Hugging Face & Public Alternatives

#### 5. CUAD (`theatticusproject/cuad`) — *Conditionally Approved*
1. **Original Source:** The Atticus Project — [atticusprojectai.org/cuad](https://www.atticusprojectai.org/cuad), [`The-Atticus-Project/cuad`](https://github.com/The-Atticus-Project/cuad).
2. **Size & Format:** 510 full commercial contracts (`.pdf`, `.txt`, master CSV, SQuAD-style QA JSON), ~100–300 MB for text/JSON.
3. **Labels & Tasks:** 41 legal clause types (>13,000 labels) for contract review / QA.
4. **Approved Scope & Caveat:** Reserved strictly for **supplementary legal-language analysis** and **long-document RAG/chunking evaluation**—**never** as a direct substitute for residential leases, sale deeds, or Indian property records. Do **not** automatically map corporate M&A contracts to `Land & Legal / Property` or include CUAD in the 5-class classifier test evaluation unless a defensible category mapping is established.

#### 6. IBM DocLayNet (`ds4sd/DocLayNet`) — *Deferred*
1. **Original Source:** IBM Research ([`github.com/DS4SD/DocLayNet`](https://github.com/DS4SD/DocLayNet)).
2. **Size & Format:** 80,863 pages (~30–40 GB full); **CDLA-Permissive-1.0**.
3. **Why Deferred:** Designed for document layout segmentation (11 element classes across 6 broad document genres: `financial_reports`, `laws_and_regulations`, `government_tenders`, `manuals`, `patents`, `scientific_articles`). Layout labels should not be equated with our 5 personal-vault semantic classes.

#### 7. Enron-Spam (`SetFit/enron_spam`) — *Pending Provenance & Privacy Review*
1. **Original Source:** Enron Email Dataset (public FERC disclosures -> William Cohen, CMU) -> Enron-Spam subset (Metsis, Androutsopoulos, Paliouras, 2006) -> community Hugging Face mirrors (`SetFit/enron_spam`).
2. **Size & Format:** ~33,716 rows (~20–30 MB), plain text (`subject` + `message` + `ham`/`spam` label).
3. **Why Pending:** Must resolve provenance, licensing, and PII questions before approval (see Section 3).

#### 8. Open Resumes (`datasetmaster/resumes`, `opensporks/resumes`) — *Pending Provenance & PII Review*
1. **Original Source:** Community Hugging Face uploads (~2,400–4,820 rows, ~10–17 MB).
2. **Why Pending:** Uploaders declare `MIT` or `CC0`, but underlying data appears scraped from public job boards/LiveCareer or mixed with synthetic text. Cannot accept uploader license tags at face value without verifying source scraping permissions and real-person PII exposure (Section 3).

*(Note: `ucirvine/sms_spam` [CC BY 4.0, 5,574 short SMS rows], `LexGLUE` [CC BY 4.0, legal clause snippets], and `MIDV-2020` [CC BY-SA 4.0/2.5, tens of GB synthetic ID videos/scans] were also inspected and excluded from initial classification training due to short-text length bias, clause-vs-document length mismatch, and multi-GB size/ShareAlike constraints respectively.)*

---

## 3. Remaining Licensing, Provenance & Privacy Questions

1. **CUAD Underlying Contract Caveat (Conditionally Approved):**
   - While The Atticus Project releases its CUAD annotations and dataset packaging under **CC BY 4.0**, the underlying 510 contracts originate from public **SEC EDGAR** filings created by third-party corporations and carry explicit "as-is / no warranty" disclaimers. Commercial redistribution of raw third-party exhibit PDFs requires caution, though academic/portfolio NLP evaluation on extracted text excerpts is standard practice.
2. **SROIE Official Portal Terms (Conditionally Approved):**
   - Verify exact terms on `rrc.cvc.uab.es` during registration (vs. CC BY 4.0 tags on community mirrors) and deduplicate repeated receipts before running OCR/KIE benchmarks.
3. **Enron-Spam Provenance, License & Privacy (Pending):**
   - **Mirror vs. Upstream Mismatch:** Hugging Face's `SetFit/enron_spam` card lists `MIT`, whereas the original Enron-Spam corpus (Metsis et al., 2006) and CMU Enron Email Dataset were released for research without a formal MIT/Apache grant from original copyright holders.
   - **Privacy:** The original Enron corpus contains real emails of former Enron employees (though `spam` messages came from external spam traps/public lists like SpamAssassin/BG, `ham` emails contain real employee PII and sensitive correspondence—so `ham` must never be used, and even `spam` headers/recipients must be inspected for residual recipient addresses).
4. **Open Resumes Scraping Rights & PII Exposure (Pending):**
   - **Provenance & Scraping:** `opensporks/resumes` originates from scraped LiveCareer resumes (originally uploaded to Kaggle), and `datasetmaster/resumes` describes a hybrid of real-world and synthetic JSON resumes. A Hugging Face uploader tagging `CC0` or `MIT` does **not** legally transfer copyright or scraping permission from the original resume authors or host platforms.
   - **PII Risk:** Scraped resumes frequently contain real people's names, phone numbers, email addresses, home cities, and employer histories, violating our project rule against exposing personal information. Unless an open source is proven 100% synthetic/anonymized with clear upstream permission, it will remain excluded.

---

## 4. Explicit Data Gaps & Recommended Sources per Category

| Category | Public Data Gap | Recommended Primary Source | Optional Supplementary Source |
| :--- | :--- | :--- | :--- |
| **1. Identity & KYC** | **Complete gap:** No privacy-safe, permissively licensed public text dataset of Indian-style KYC forms, masked IDs, or address proofs. | **Synthetic Fictional Corpus** (`data/synthetic/`) | None initially |
| **2. Banking & Finance** | **Severe gap:** Public datasets cover retail receipts (SROIE) or SEC annual reports (DocLayNet), *not* personal bank statements, IFSC advices, or loan sanction letters. | **Synthetic Fictional Corpus** (`data/synthetic/`) | None for classification initially *(SROIE reserved for OCR/receipt extraction tests only)* |
| **3. Land & Legal / Property** | **Domain gap:** CUAD/LexGLUE contain US corporate contracts/EU laws, *not* residential leases, sale deeds, property tax receipts, or survey records. | **Synthetic Fictional Corpus** (`data/synthetic/`) | None for 5-class classification initially *(CUAD reserved for supplementary legal-language & RAG/chunking evaluation only)* |
| **4. Personal Documents** | **Broad gap:** No clean public corpus for personal certificates, marksheets, medical bills, insurance schedules, or travel itineraries; public resume datasets have unresolved PII/scraping questions. | **Synthetic Fictional Corpus** (`data/synthetic/`) | *Open Resumes* **only if** provenance & zero-PII audit passes (currently Pending) |
| **5. Spam / Junk** | **Format gap:** Public spam datasets are mostly 2000s plain-text emails (Enron) or 1-line SMS (UCI), lacking modern multi-paragraph promotional/phishing document PDFs. | **Synthetic Fictional Corpus** (`data/synthetic/`) | *Enron-Spam (`spam` only)* **only if** provenance/PII review passes (currently Pending) |

---

## 5. Synthetic Fictional Document Corpus Design (`data/synthetic/`)

Because the **Synthetic Fictional Corpus** is our primary training and evaluation pillar across all five categories, it must be engineered to prevent trivial template memorization and protect privacy.

### A. Document Types by Category (Indian-Style Fictional Context)
1. **Identity & KYC:**
   - Masked national ID card OCR text (`Aadhaar-style` layout with fictional authority *National Civic Identity Registry*, masked `XXXX-XXXX-NNNN`)
   - Fictional Permanent Tax Account Card (`PAN-style` layout)
   - Fictional Passport bio-page OCR summary
   - Fictional Driving License & Vehicle Class extract
   - Bank / Telecom Customer KYC Update & Address Verification Form
   - Municipal Voter Registration / Address Proof Certificate
2. **Banking & Finance:**
   - Monthly Savings Bank Account Statement (tabular credits/debits, opening/closing balance, fictional IFSC)
   - Home / Education Loan Sanction Letter (principal, tenure, ROI, EMI schedule)
   - NEFT / RTGS / IMPS Fund Transfer Advice Slip
   - Fixed Deposit (FD) / Term Deposit Receipt
   - Credit Card Monthly Statement & Payment Due Summary
   - Annual TDS / Tax Deduction Summary Notice (Form-style summary)
3. **Land & Legal / Property:**
   - Residential Rental & Leave-and-License Agreement (lessor, lessee, monthly rent, deposit, lock-in, renewal/expiry date)
   - Immovable Property Sale Deed Abstract (vendor, vendee, consideration, schedule of property, Survey/Plot No.)
   - Municipal Property Tax Assessment & Payment Receipt
   - Land Record / Survey Extract (*Khata / Patta / 7-12*-style fictional extract with Survey No., Sub-Division, Hectares/Sq.Ft.)
   - Legal Affidavit / Property No-Objection Certificate (NOC)
4. **Personal Documents:**
   - University Semester Marksheet / Provisional Degree Certificate
   - School/College Transfer or Bonafide Certificate
   - Medical Clinic Discharge Summary & Diagnostic/Pharmacy Bill
   - Health / Motor Insurance Policy Certificate (policy no., insured name, validity dates)
   - Domestic Flight / Rail E-Ticket & Travel Booking Confirmation
   - Personal Employment Offer Letter & Fictional Candidate Resume
5. **Spam / Junk:**
   - Fraudulent "KYC Blocked / Account Suspension" Phishing Notice (crucial hard-negative test against real *Identity & KYC* and *Banking*!)
   - Fake Instant Pre-Approved Personal Loan / Credit Limit Scam Letter (hard negative against *Banking & Finance*!)
   - Unsolicited Real-Estate / Plot Investment Promotional Flyer (hard negative against *Land & Legal / Property*!)
   - Prize / Lottery / Lucky-Draw Claim Notice
   - Unsolicited Retail / Crypto / Coaching Marketing Email & Newsletter PDF

> **Design Note on Hard Negatives:** Including *KYC phishing* and *loan/property scam flyers* inside `Spam / Junk` forces models to learn semantic/structural cues rather than relying on single keywords like `"KYC"`, `"IFSC"`, `"Bank"`, or `"Plot"`.

### B. Diversity, Metadata, Length & OCR Noise Controls
- **Template Diversity:** Each category uses **6 to 8 structurally distinct template families** (identified by `template_id`, e.g., `kyc_aadhaar_v1`, `kyc_passport_v2`), with varied section ordering, header/footer styles, table vs. prose layouts, and paraphrased boilerplate.
- **Realistic Fictional Metadata Ground Truth:** Every generated document records structured JSON metadata (`holder_name`, `doc_number`, `issue_date`, `expiry_date`, `ifsc_code`, `account_masked`, `survey_number`, `issuing_org`) across varied date formats (`DD/MM/YYYY`, `DD-MMM-YYYY`, `YYYY-MM-DD`, `Month DD, YYYY`) so the same dataset supports both classification and `extractor.py` validation.
- **Length & Layout Variation:** Mix compact card OCR dumps (80–180 words), standard single-page notices/receipts (180–400 words), and multi-section agreements/statements (450–1,100 words) **across every category** so text length cannot leak class labels.
- **Controlled OCR Noise:** Apply deterministic, configurable noise profiles (clean digital PDF text ~40%, mild OCR noise ~40%, heavy scan noise ~20%): character confusions (`0`/`O`, `1`/`l`/`I`, `5`/`S`, `rn`/`m`), broken line wraps, extra whitespace, dropped colons/hyphens, and simulated page headers (`Page 1 of 2`).

### C. Safeguards Against Real Personal Information (Zero-PII Guarantees)
1. **Curated Fictional Entity Pools:** Use synthetic names, fictional organizations (*Aurelia National Bank*, *Vindhya Municipal Corporation*, *Kaveri Institute of Technology*), fictional streets/cities, and reserved test domains (`@example.invalid`, `@docusense-synth.test`).
2. **Unmistakable Placeholder Identifiers (No Realistic Invented Numbers):**
   - Phone numbers: unmistakable placeholders only (e.g., `+91-XXXXX-XXXXX`).
   - IFSC codes: unmistakable synthetic placeholder only (`SYNTH0000000`), avoiding realistic invented bank codes.
   - Bank account numbers: unmistakable masked placeholder (`XXXX-XXXX-XXXX`).
   - Document IDs: unmistakable synthetic identifier format (`SYNTH-DOC-000001`), plus pre-masked Aadhaar-style strings (`XXXX-XXXX-0000`) and non-credential placeholders (`SYNTH-ID-000001`) so generated identifiers can never be mistaken for real credentials.
3. **Automated Pre-Save Validator:** Every generator run executes a regex/sanity check verifying no unmasked real-domain emails (`@gmail.com`, etc.), unmasked phone digits, or real-looking ID patterns slip into output files.

---

## 6. Initial Dataset Size & Iterative Expansion Plan

Rather than starting immediately with 600–800 documents per class:

### Initial Corpus Target: **750 Synthetic Documents (150 per Class)**
- **Split Allocation (Group-Aware by `template_id`):**
  - `train`: **90 docs/class** (450 total) — generated from 4–5 distinct template families per class.
  - `val`: **30 docs/class** (150 total) — generated from 1–2 **held-out** template families per class.
  - `test`: **30 docs/class** (150 total) — generated from 2 **completely unseen** template families per class.
- **Supplementary Public Benchmarks (Kept Separate from 5-Class Classification):**
  - **CUAD:** Excluded from 5-class classification train/val/test evaluation unless a defensible category mapping is established; reserved for legal-language and RAG/chunking evaluation.
  - **SROIE:** Reserved strictly for OCR and receipt metadata extraction evaluation.

### Justification for Class Distribution & Size
- **Balanced Distribution (20% per class):** Equal representation (`150` per class) ensures Macro F1 and Accuracy behave cleanly during initial architecture comparison without needing class-reweighting heuristics.
- **Why 750 Docs First (Exploratory Scope):** Enables fast CPU iteration across TF-IDF, PyTorch NN, and DistilBERT. **Important caveat for DistilBERT:** 450 training documents are sufficient **only for an initial exploratory experiment**—not for making strong generalization claims. Fine-tuning a 66M-parameter transformer on 450 examples can exhibit high variance or overfitting.

### Learning-Curve & Overfitting Expansion Strategy
1. Evaluate **learning curves** across `25%`, `50%`, `75%`, and `100%` of the initial 450-sample training split (`112 -> 225 -> 337 -> 450` docs) for Classical ML, PyTorch NN, and DistilBERT.
2. Explicitly record **train vs. validation loss/F1 gaps (overfitting)**, variance across epochs/seeds, and per-class confusion matrices (especially hard negatives like *KYC Phishing* vs. *Identity & KYC*, and *Loan Scam* vs. *Banking & Finance*).
3. **Expansion rule:** Recommend and execute dataset expansion (e.g., to 300–500 docs/class with additional unseen template families or vetted public supplements) if DistilBERT or PyTorch NN performance is unstable, validation results are poor, or learning curves have not plateaued.

---

## 7. Leakage-Resistant Evaluation Strategy

1. **Template/Source Grouping Before Splitting:** Every document carries a `group_id` (`template_id` for synthetic, `source_doc_id` for supplementary public corpora). Splitting uses `StratifiedGroupKFold` / explicit template-family partitioning so **zero test templates or source documents ever appear in `train` or `val`**.
2. **Pre-Split Deduplication:** Normalize text, compute exact SHA-256 hashes to remove exact duplicates, and remove near-duplicates (e.g., character/word n-gram Jaccard or TF-IDF cosine similarity $\ge 0.90$) **before** assigning splits.
3. **Fixed Reproducible Seed:** `RANDOM_SEED = 42` for synthetic generation, deduplication tie-breaking, and split construction; frozen splits saved to `data/processed/{train,val,test_synthetic}.jsonl` with SHA-256 hashes recorded in `data/MANIFEST.md`.
4. **Metrics Reported (`ml/evaluate.py`):**
   - **Macro F1-score** (primary fairness metric), Overall Accuracy
   - **Per-class Precision, Recall, and F1-score**
   - **Full $5 \times 5$ Confusion Matrix**
   - **Training Time**, **Overfitting Gap (Train vs. Val)**, and **Single-Document Inference Latency (ms)**
5. **Strict Separation of Evaluation Claims:**
   - **Synthetic Unseen-Template Results:** Measure cross-template generalization within our synthetic vault corpus (`test_synthetic.jsonl`).
   - **Supplementary Public-Dataset Results:** Reported separately for their intended tasks (CUAD for legal-language/RAG chunking; SROIE for OCR/receipt extraction)—never blended into 5-class classification scores.
   - **Real-World Performance:** **Do not claim real-world generalization based solely on synthetic test performance.** Real-world accuracy requires future validation on genuine, user-consented/sanitized real-world documents or human-in-the-loop production feedback.

---

## 8. Consistent ML Preprocessing Strategy (`ml/preprocessing.py`)

### Shared Canonical Text Cleaning (Applied to All Samples)
- Unicode `NFKC` normalization, standardized `\n` line breaks, collapsed redundant whitespace, stripped non-printable control characters.
- Strip source-specific leakage markers (e.g., file extensions, dataset IDs, or exhibit/email wrapper headers).
- Preserve meaningful domain tokens (currency symbols, numbers, date formats, masked IDs, alphanumeric codes).

### Model-Specific Feature & Input Pipelines (Fit Strictly on `train` Only)

| Model | Preprocessing & Representation | Leakage & Mathematical Safeguards |
| :--- | :--- | :--- |
| **1. TF-IDF + Logistic Regression** | `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2, max_features=15000)` -> L2-normalized sparse matrix -> Multinomial Logistic Regression (`C` tuned on `val`). | Vectorizer vocabulary & IDF weights fit **exclusively on `train`**. |
| **2. TF-IDF + SVM** | Identical `train`-fit TF-IDF sparse features -> `LinearSVC` (with `CalibratedClassifierCV` on training CV folds for calibrated class probabilities). | Same feature space as Logistic Regression for a controlled linear-classifier comparison. |
| **3. Decision Tree** | `train`-fit TF-IDF features (optionally capped via `SelectKBest(chi2)` or `max_depth`/`min_samples_leaf` tuned on `val`). | Depth/leaf constraints prevent single-keyword overfitting on synthetic boilerplate. |
| **4. LDA (with Dimensionality Reduction)** | `train`-fit TF-IDF -> **`TruncatedSVD(n_components=k)`** (e.g., $k \in [50, 150]$, ensuring $k \ll n_{\text{train}}$) -> `LinearDiscriminantAnalysis` on dense LSA components. | High-dimensional sparse TF-IDF causes singular covariance matrices ($p \gg n$); SVD reduction makes LDA mathematically well-posed and memory-safe. |
| **5. Custom PyTorch Neural Network** | Build token vocabulary **strictly from `train`** (`<PAD>=0`, `<UNK>=1`, min frequency threshold) -> padded/truncated integer sequences (`max_len=384` or `512`) -> `nn.Embedding` + pooled/BiGRU/dense classifier trained with `CrossEntropyLoss` & `AdamW`. | Separate `train`-only vocabulary prevents test token leakage; handles word order/sub-sequence patterns differently from bag-of-ngrams TF-IDF. |
| **6. Hugging Face DistilBERT** | Lightly normalized text preserving natural casing/punctuation -> `DistilBertTokenizerFast('distilbert-base-uncased')` -> `truncation=True, max_length=512` (dynamic batch padding via `DataCollatorWithPadding`) -> `DistilBertForSequenceClassification(num_labels=5)`. | Log exact percentage of truncated documents (>512 tokens) in `train`/`val`/`test`; treat the initial 450-doc fine-tuning run strictly as an **exploratory baseline**, monitor overfitting/instability closely, and expand training data if validation results are weak or noisy. |
