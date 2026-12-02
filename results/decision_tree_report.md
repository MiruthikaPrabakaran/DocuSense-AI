# TF-IDF + DecisionTreeClassifier Evaluation Report (Held-Out Synthetic Unseen Templates)

- **Model:** `tfidf-dt-v1.0` (TF-IDF + DecisionTreeClassifier)
- **Evaluated At (UTC):** `2026-12-02T08:16:22.134929+00:00`
- **Scope Caveat:** Synthetic Unseen-Template Test Split (does not represent real-world generalization)
- **Test Records:** `150`
- **Train / Val Macro F1:** `1.0` / `0.6459`
- **Training Time:** `0.0692 s` | **Mean Single-Doc Latency:** `0.666 ms`

## Summary Metrics

| Metric | Score |
| :--- | :---: |
| Accuracy | `0.7000` |
| Macro Precision | `0.6800` |
| Macro Recall | `0.7000` |
| Macro F1 | `0.6476` |
| Weighted F1 | `0.6476` |

## Per-Class Metrics

| Category | Precision | Recall | F1-Score | Support |
| :--- | :---: | :---: | :---: | :---: |
| Identity & KYC | `1.0000` | `0.5000` | `0.6667` | `30` |
| Banking & Finance | `0.4000` | `1.0000` | `0.5714` | `30` |
| Land & Legal / Property | `1.0000` | `1.0000` | `1.0000` | `30` |
| Personal Documents | `0.0000` | `0.0000` | `0.0000` | `30` |
| Spam / Junk | `1.0000` | `1.0000` | `1.0000` | `30` |

## Confusion Matrix (Rows = True, Cols = Predicted)

| True \ Pred | KYC | Fin | Prop | Pers | Spam |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Identity & KYC | 15 | 15 | 0 | 0 | 0 |
| Banking & Finance | 0 | 30 | 0 | 0 | 0 |
| Land & Legal / Property | 0 | 0 | 30 | 0 | 0 |
| Personal Documents | 0 | 30 | 0 | 0 | 0 |
| Spam / Junk | 0 | 0 | 0 | 0 | 30 |

Misclassified test records: `45`
