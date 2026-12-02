# PyTorch Neural Network Evaluation Report (Held-Out Synthetic Unseen Templates)

- **Model:** `pytorch-embed-pool-v1.0` (PyTorch Embedding+MeanMaxPool MLP)
- **Evaluated At (UTC):** `2026-12-02T08:16:27.854967+00:00`
- **Scope Caveat:** Synthetic Unseen-Template Test Split (does not represent real-world generalization)
- **Test Records:** `150`
- **Train / Val Macro F1:** `0.4982` / `0.4508`
- **Training Time:** `0.4479 s` | **Mean Single-Doc Latency:** `0.475 ms`

## Summary Metrics

| Metric | Score |
| :--- | :---: |
| Accuracy | `0.7667` |
| Macro Precision | `0.6637` |
| Macro Recall | `0.7667` |
| Macro F1 | `0.6967` |
| Weighted F1 | `0.6967` |

## Per-Class Metrics

| Category | Precision | Recall | F1-Score | Support |
| :--- | :---: | :---: | :---: | :---: |
| Identity & KYC | `0.0000` | `0.0000` | `0.0000` | `30` |
| Banking & Finance | `0.8333` | `1.0000` | `0.9091` | `30` |
| Land & Legal / Property | `0.5172` | `1.0000` | `0.6818` | `30` |
| Personal Documents | `1.0000` | `0.8333` | `0.9091` | `30` |
| Spam / Junk | `0.9677` | `1.0000` | `0.9836` | `30` |

## Confusion Matrix (Rows = True, Cols = Predicted)

| True \ Pred | KYC | Fin | Prop | Pers | Spam |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Identity & KYC | 0 | 1 | 28 | 0 | 1 |
| Banking & Finance | 0 | 30 | 0 | 0 | 0 |
| Land & Legal / Property | 0 | 0 | 30 | 0 | 0 |
| Personal Documents | 0 | 5 | 0 | 25 | 0 |
| Spam / Junk | 0 | 0 | 0 | 0 | 30 |

Misclassified test records: `35`
