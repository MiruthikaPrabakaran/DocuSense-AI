# TF-IDF + TruncatedSVD + LDA Evaluation Report (Held-Out Synthetic Unseen Templates)

- **Model:** `tfidf-svd-lda-v1.0` (TF-IDF + TruncatedSVD + LDA)
- **Evaluated At (UTC):** `2026-12-02T08:16:22.438035+00:00`
- **Scope Caveat:** Synthetic Unseen-Template Test Split (does not represent real-world generalization)
- **Test Records:** `150`
- **Train / Val Macro F1:** `1.0` / `0.6344`
- **Training Time:** `0.1796 s` | **Mean Single-Doc Latency:** `1.143 ms`

## Summary Metrics

| Metric | Score |
| :--- | :---: |
| Accuracy | `0.9667` |
| Macro Precision | `0.9714` |
| Macro Recall | `0.9667` |
| Macro F1 | `0.9664` |
| Weighted F1 | `0.9664` |

## Per-Class Metrics

| Category | Precision | Recall | F1-Score | Support |
| :--- | :---: | :---: | :---: | :---: |
| Identity & KYC | `0.8571` | `1.0000` | `0.9231` | `30` |
| Banking & Finance | `1.0000` | `1.0000` | `1.0000` | `30` |
| Land & Legal / Property | `1.0000` | `1.0000` | `1.0000` | `30` |
| Personal Documents | `1.0000` | `1.0000` | `1.0000` | `30` |
| Spam / Junk | `1.0000` | `0.8333` | `0.9091` | `30` |

## Confusion Matrix (Rows = True, Cols = Predicted)

| True \ Pred | KYC | Fin | Prop | Pers | Spam |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Identity & KYC | 30 | 0 | 0 | 0 | 0 |
| Banking & Finance | 0 | 30 | 0 | 0 | 0 |
| Land & Legal / Property | 0 | 0 | 30 | 0 | 0 |
| Personal Documents | 0 | 0 | 0 | 30 | 0 |
| Spam / Junk | 5 | 0 | 0 | 0 | 25 |

Misclassified test records: `5`
