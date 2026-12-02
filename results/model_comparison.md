# DocuSense AI — Model Evaluation Comparison

> **Evaluation Scope:** Held-out synthetic unseen-template test split (`150` docs). Does **not** imply real-world generalization without real-document evaluation.

| Model | Train Macro F1 | Val Macro F1 | Test Accuracy | Test Macro F1 | Macro Prec | Macro Rec | Train Time (s) | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| TF-IDF + LogisticRegression (`tfidf-logreg-v1.0`) | `1.0` | `0.6129` | `1.0000` | `1.0000` | `1.0000` | `1.0000` | `0.1047` | `0.645` |
| TF-IDF + Calibrated LinearSVC (`tfidf-svm-v1.0`) | `1.0` | `0.635` | `1.0000` | `1.0000` | `1.0000` | `1.0000` | `0.0908` | `2.554` |
| TF-IDF + DecisionTreeClassifier (`tfidf-dt-v1.0`) | `1.0` | `0.6459` | `0.7000` | `0.6476` | `0.6800` | `0.7000` | `0.0692` | `0.666` |
| TF-IDF + TruncatedSVD + LDA (`tfidf-svd-lda-v1.0`) | `1.0` | `0.6344` | `0.9667` | `0.9664` | `0.9714` | `0.9667` | `0.1796` | `1.143` |
| PyTorch Embedding+MeanMaxPool MLP (`pytorch-embed-pool-v1.0`) | `0.4982` | `0.4508` | `0.7667` | `0.6967` | `0.6637` | `0.7667` | `0.4479` | `0.475` |
| DistilBERT (distilbert-base-uncased) (`distilbert-finetuned-v1.0`) | `0.824` | `0.7933` | `1.0000` | `1.0000` | `1.0000` | `1.0000` | `525.3738` | `49.806` |
