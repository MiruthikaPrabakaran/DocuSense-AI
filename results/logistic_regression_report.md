# TF-IDF + LogisticRegression Evaluation Report (Held-Out Synthetic Unseen Templates)

- **Model:** `tfidf-logreg-v1.0` (TF-IDF + LogisticRegression)
- **Evaluated At (UTC):** `2026-12-02T08:16:21.405526+00:00`
- **Scope Caveat:** Synthetic Unseen-Template Test Split (does not represent real-world generalization)
- **Test Records:** `150`
- **Train / Val Macro F1:** `1.0` / `0.6129`
- **Training Time:** `0.1047 s` | **Mean Single-Doc Latency:** `0.645 ms`

## Summary Metrics

| Metric | Score |
| :--- | :---: |
| Accuracy | `1.0000` |
| Macro Precision | `1.0000` |
| Macro Recall | `1.0000` |
| Macro F1 | `1.0000` |
| Weighted F1 | `1.0000` |

## Per-Class Metrics

| Category | Precision | Recall | F1-Score | Support |
| :--- | :---: | :---: | :---: | :---: |
| Identity & KYC | `1.0000` | `1.0000` | `1.0000` | `30` |
| Banking & Finance | `1.0000` | `1.0000` | `1.0000` | `30` |
| Land & Legal / Property | `1.0000` | `1.0000` | `1.0000` | `30` |
| Personal Documents | `1.0000` | `1.0000` | `1.0000` | `30` |
| Spam / Junk | `1.0000` | `1.0000` | `1.0000` | `30` |

## Confusion Matrix (Rows = True, Cols = Predicted)

| True \ Pred | KYC | Fin | Prop | Pers | Spam |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Identity & KYC | 30 | 0 | 0 | 0 | 0 |
| Banking & Finance | 0 | 30 | 0 | 0 | 0 |
| Land & Legal / Property | 0 | 0 | 30 | 0 | 0 |
| Personal Documents | 0 | 0 | 0 | 30 | 0 |
| Spam / Junk | 0 | 0 | 0 | 0 | 30 |

Misclassified test records: `0`
