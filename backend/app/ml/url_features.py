"""Shared deterministic lexical URL feature extraction for training and inference."""

from __future__ import annotations

import ipaddress
import math
import re
from collections import Counter
from dataclasses import dataclass
from urllib.parse import urlparse

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

URL_SHORTENERS = frozenset(
    {
        "bit.ly",
        "tinyurl.com",
        "goo.gl",
        "t.co",
        "ow.ly",
        "is.gd",
        "buff.ly",
        "adf.ly",
        "bit.do",
        "mcaf.ee",
        "su.pr",
        "rb.gy",
        "cutt.ly",
        "shorturl.at",
    }
)

SUSPICIOUS_TOKENS = (
    "login",
    "signin",
    "sign-in",
    "verify",
    "verification",
    "update",
    "secure",
    "account",
    "banking",
    "confirm",
    "wallet",
    "webscr",
    "password",
    "credential",
    "recover",
    "unlock",
    "suspend",
    "invoice",
    "billing",
    "auth",
)

BRAND_TOKENS = (
    "paypal",
    "apple",
    "icloud",
    "microsoft",
    "office365",
    "google",
    "amazon",
    "netflix",
    "facebook",
    "instagram",
    "whatsapp",
    "chase",
    "wellsfargo",
    "bankofamerica",
    "citibank",
    "dhl",
    "fedex",
    "usps",
    "dropbox",
    "adobe",
)

FEATURE_NAMES = (
    "url_length",
    "hostname_length",
    "path_length",
    "query_length",
    "dot_count",
    "hyphen_count",
    "underscore_count",
    "slash_count",
    "question_count",
    "equal_count",
    "at_count",
    "percent_count",
    "digit_count",
    "digit_ratio",
    "host_digit_ratio",
    "subdomain_depth",
    "is_ip_host",
    "has_punycode",
    "has_https",
    "has_port",
    "has_shortener",
    "suspicious_keyword_count",
    "brand_in_subdomain_or_path",
    "url_entropy",
    "host_entropy",
    "longest_token_length",
)


@dataclass(frozen=True)
class UrlRiskSignal:
    code: str
    label: str
    detail: str
    severity: str


def shannon_entropy(text: str) -> float:
    """Compute character-level Shannon entropy in bits."""
    if not text:
        return 0.0
    counts = Counter(text)
    length = len(text)
    return -sum((count / length) * math.log2(count / length) for count in counts.values())


def is_ip_address(host: str) -> bool:
    """Return True if the hostname is a literal IPv4 or IPv6 address."""
    if not host:
        return False
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def strip_scheme(url: str) -> str:
    """Remove protocol prefix so n-grams focus on domain/path patterns."""
    cleaned = url.strip().lower()
    if "://" in cleaned:
        return cleaned.split("://", 1)[1]
    return cleaned


def extract_numeric_vector(url: str) -> list[float]:
    """Extract fixed-order numerical features from a raw URL string."""
    full = url.strip()
    lower = full.lower()
    parsed = urlparse(full)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""
    query = parsed.query or ""

    host_no_www = host[4:] if host.startswith("www.") else host
    labels = [label for label in host_no_www.split(".") if label]
    subdomain_depth = max(0, len(labels) - 2)

    digits = sum(ch.isdigit() for ch in full)
    host_digits = sum(ch.isdigit() for ch in host)
    tokens = re.findall(r"[a-zA-Z0-9]+", full)
    longest_token = max((len(token) for token in tokens), default=0)

    registered_root = labels[-2] if len(labels) >= 2 else (labels[0] if labels else "")
    brand_mismatch = 0
    for brand in BRAND_TOKENS:
        if brand in lower and brand != registered_root:
            brand_mismatch = 1
            break

    suspicious_hits = sum(1 for token in SUSPICIOUS_TOKENS if token in lower)
    without_scheme = strip_scheme(full)

    return [
        float(len(full)),
        float(len(host)),
        float(len(path)),
        float(len(query)),
        float(without_scheme.count(".")),
        float(without_scheme.count("-")),
        float(without_scheme.count("_")),
        float(without_scheme.count("/")),
        float(without_scheme.count("?")),
        float(without_scheme.count("=")),
        float(without_scheme.count("@")),
        float(without_scheme.count("%")),
        float(digits),
        float(digits / max(1, len(full))),
        float(host_digits / max(1, len(host))),
        float(subdomain_depth),
        float(1 if is_ip_address(host) else 0),
        float(1 if "xn--" in host else 0),
        float(1 if scheme == "https" else 0),
        float(1 if parsed.port is not None else 0),
        float(1 if host_no_www in URL_SHORTENERS else 0),
        float(suspicious_hits),
        float(brand_mismatch),
        float(shannon_entropy(without_scheme)),
        float(shannon_entropy(host)),
        float(longest_token),
    ]


def extract_explainable_signals(url: str) -> list[UrlRiskSignal]:
    """Return human-readable lexical observations observed in the URL."""
    full = url.strip()
    lower = full.lower()
    parsed = urlparse(full)
    host = (parsed.hostname or "").lower()
    host_no_www = host[4:] if host.startswith("www.") else host
    labels = [label for label in host_no_www.split(".") if label]
    registered_root = labels[-2] if len(labels) >= 2 else (labels[0] if labels else "")

    signals: list[UrlRiskSignal] = []

    if is_ip_address(host):
        signals.append(
            UrlRiskSignal(
                code="ip_literal_host",
                label="IP address used as host",
                detail=f"Uses raw IP address '{host}' instead of a registered domain name.",
                severity="high",
            )
        )

    if "xn--" in host:
        signals.append(
            UrlRiskSignal(
                code="punycode_domain",
                label="Punycode domain encoding",
                detail="Hostname contains 'xn--', which can be used in lookalike IDN domains.",
                severity="high",
            )
        )

    matched_brands = [
        brand for brand in BRAND_TOKENS if brand in lower and brand != registered_root
    ]
    if matched_brands:
        signals.append(
            UrlRiskSignal(
                code="brand_mismatch",
                label="Brand keyword outside root domain",
                detail=f"Contains brand term ({', '.join(matched_brands[:3])}) outside primary domain '{registered_root}'.",
                severity="high",
            )
        )

    if "@" in strip_scheme(full):
        signals.append(
            UrlRiskSignal(
                code="at_symbol_in_url",
                label="'@' symbol in URL",
                detail="Contains '@' after the scheme, a classic technique to obscure the real destination host.",
                severity="high",
            )
        )

    matched_tokens = [token for token in SUSPICIOUS_TOKENS if token in lower]
    if matched_tokens:
        signals.append(
            UrlRiskSignal(
                code="credential_lure_tokens",
                label="Account/verification keywords present",
                detail=f"Matched sensitive terms: {', '.join(matched_tokens[:4])}.",
                severity="medium",
            )
        )

    if host_no_www in URL_SHORTENERS:
        signals.append(
            UrlRiskSignal(
                code="url_shortener",
                label="Known URL shortener domain",
                detail=f"'{host_no_www}' masks the final destination URL.",
                severity="medium",
            )
        )

    if parsed.scheme.lower() != "https":
        signals.append(
            UrlRiskSignal(
                code="non_https_scheme",
                label="Unencrypted HTTP scheme",
                detail="Uses http:// rather than https://.",
                severity="medium",
            )
        )

    subdomain_depth = max(0, len(labels) - 2)
    if subdomain_depth >= 2:
        signals.append(
            UrlRiskSignal(
                code="deep_subdomains",
                label="Multiple nested subdomains",
                detail=f"Hostname has {subdomain_depth} subdomain levels before the root domain.",
                severity="medium",
            )
        )

    if len(full) >= 85:
        signals.append(
            UrlRiskSignal(
                code="long_url",
                label="Unusually long URL",
                detail=f"URL length is {len(full)} characters.",
                severity="low",
            )
        )

    return signals


class LexicalUrlTransformer(BaseEstimator, TransformerMixin):
    """Scikit-learn transformer converting an iterable of URLs into lexical feature vectors."""

    def fit(self, X, y=None):  # noqa: N803
        return self

    def transform(self, X):  # noqa: N803
        return np.array([extract_numeric_vector(url) for url in X], dtype=np.float64)


class StripSchemeTransformer(BaseEstimator, TransformerMixin):
    """Scikit-learn transformer stripping http(s):// before TF-IDF vectorization."""

    def fit(self, X, y=None):  # noqa: N803
        return self

    def transform(self, X):  # noqa: N803
        return [strip_scheme(url) for url in X]
