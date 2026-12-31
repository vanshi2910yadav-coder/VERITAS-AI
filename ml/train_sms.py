"""Train the SMS spam model. Data: UCI SMS Spam Collection (Almeida & Hidalgo), CC BY 4.0.
Usage: python train_sms.py SMSSpamCollection model.json"""
import json
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, precision_score, recall_score
from sklearn.model_selection import train_test_split

rows = [line.rstrip("\n").split("\t", 1) for line in open(sys.argv[1], encoding="utf-8")]
unique = {text: label for label, text in rows}
texts, y = list(unique), [int(label == "spam") for label in unique.values()]
a, b, ya, yb = train_test_split(texts, y, test_size=0.2, random_state=42, stratify=y)

vectorizer = TfidfVectorizer(max_features=3000)
model = LogisticRegression(C=10, class_weight="balanced", max_iter=2000)
model.fit(vectorizer.fit_transform(a), ya)
pred = model.predict(vectorizer.transform(b))
print(f"rows={len(rows)} unique={len(texts)} test={len(b)} accuracy={accuracy_score(yb, pred):.4f} "
      f"precision={precision_score(yb, pred):.4f} recall={recall_score(yb, pred):.4f}")
print("confusion [[ham ok, false alarm],[missed, spam caught]]:", confusion_matrix(yb, pred).tolist())

weights = {w: [round(float(vectorizer.idf_[i]), 4), round(float(model.coef_[0][i]), 4)]
           for w, i in vectorizer.vocabulary_.items()}
json.dump({"bias": round(float(model.intercept_[0]), 4), "words": weights}, open(sys.argv[2], "w"), separators=(",", ":"))
