# VERITAS AI — Phishing URL Dataset & Modeling Documentation

## Selected Dataset

- **Dataset:** Web Page Phishing Detection Dataset
- **Authors:** Abdelhakim Hannousse and Salima Yahiouche (*Engineering Applications of Artificial Intelligence*, 2021; [arXiv:2010.12847](https://arxiv.org/abs/2010.12847))
- **Original Source:** Mendeley Data — [https://data.mendeley.com/datasets/c2gw7fy2j4/3](https://data.mendeley.com/datasets/c2gw7fy2j4/3) (DOI: `10.17632/c2gw7fy2j4`)
- **Reproducible CSV Mirror:** `https://raw.githubusercontent.com/Khiladi-786/Phishing_Deployment/main/dataset_phishing.csv`
- **License:** **Creative Commons Attribution 4.0 International (CC BY 4.0)** — [https://creativecommons.org/licenses/by/4.0/](https://creativecommons.org/licenses/by/4.0/)

## Why This Dataset Is Suitable

1. **Balanced classes:** Contains 11,430 URLs evenly balanced between `5,715` phishing and `5,715` legitimate URLs (`11,429` unique URLs across `8,241` unique hostnames).
2. **Realistic URL structures:** Both legitimate and phishing classes include a healthy mix of `http://` and `https://` schemes, root domains, subdomains, paths, and query parameters—unlike homepage-only datasets where legitimate examples are restricted to `https://` root domains.
3. **Peer-reviewed & open license:** Published in a peer-reviewed journal and freely usable/reproducible under CC BY 4.0.

## Data Leakage Prevention

- **Raw URL strings only:** All 87 precomputed columns in the CSV (including HTML webpage-content features and external service/WHOIS/PageRank features) are **discarded**. Features are extracted strictly from the raw URL string so the production API never relies on unavailable webpage fetches or external metadata.
- **Deduplication:** Duplicate URL strings are removed prior to splitting.
- **Hostname-grouped splitting:** Splits are created with `StratifiedGroupKFold` grouped by `hostname` into **Train (~70%)**, **Validation (~15%)**, and **Held-out Test (~15%)**, guaranteeing zero shared hostnames across splits so the model cannot memorize a domain in training and score artificially high on another path of the same domain in testing.
- **Pipeline isolation:** `StandardScaler` and `TfidfVectorizer` are fit strictly inside the Scikit-learn `Pipeline` on training folds only.
- **Single-use held-out Test set:** Regularization hyperparameter `alpha` is chosen using Validation metrics only, and the final model is evaluated once on the untouched Test split.
