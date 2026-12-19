
"""Static email parsing and phishing-indicator analysis for VERITAS AI.

This module extracts email metadata, message text, and URLs without
executing attachments, opening links, or claiming definitive malware detection.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from email import policy
from email.parser import BytesParser
from email.utils import getaddresses
from html.parser import HTMLParser
from urllib.parse import urlparse


@dataclass(frozen=True)
class EmailThreatIndicator:
    code: str
    label: str
    detail: str
    severity: str
    points: int


@dataclass(frozen=True)
class EmailAnalysisResult:
    sender: str
    reply_to: str | None
    subject: str
    body_text: str
    extracted_urls: list[str]
    risk_score: int
    risk_level: str
    indicators: list[EmailThreatIndicator]
    summary: str
    analysis_method: str


URL_PATTERN = re.compile(
    r"https?://[^\s<>\"']+",
    re.IGNORECASE,
)

SUSPICIOUS_TERMS = {
    "urgent": 8,
    "immediately": 8,
    "verify your account": 12,
    "account suspended": 12,
    "password expired": 10,
    "confirm your identity": 10,
    "click here": 6,
    "payment failed": 10,
    "unusual activity": 8,
    "limited time": 6,
    "claim your reward": 10,
    "update your payment": 10,
    "wire transfer": 10,
    "confidential information": 8,
}

URL_SHORTENERS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "is.gd",
    "rb.gy",
    "cutt.ly",
    "shorturl.at",
}

SUSPICIOUS_AUTH_RESULTS = (
    "spf=fail",
    "dkim=fail",
    "dmarc=fail",
)


class _HTMLTextExtractor(HTMLParser):
    """Extract readable text and links from HTML email content."""

    def __init__(self) -> None:
        super().__init__()
        self.text_parts: list[str] = []
        self.links: list[str] = []

    def handle_data(self, data: str) -> None:
        self.text_parts.append(data)

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        if tag.lower() == "a":
            for key, value in attrs:
                if key.lower() == "href" and value:
                    self.links.append(value.strip())


def _extract_email_address(value: str) -> str:
    """Return the first normalized email address from a header."""
    addresses = getaddresses([value])
    if not addresses:
        return ""

    return addresses[0][1].strip().lower()


def _extract_domain(address: str) -> str:
    """Extract the domain portion of an email address."""
    if "@" not in address:
        return ""

    return address.rsplit("@", 1)[1].lower().rstrip(".")


def _extract_body(message: object) -> tuple[str, list[str]]:
    """Extract plain-text body and HTML links without processing attachments."""
    text_parts: list[str] = []
    html_parts: list[str] = []
    html_links: list[str] = []

    for part in message.walk():  # type: ignore[attr-defined]
        if part.is_multipart():
            continue

        if part.get_content_disposition() == "attachment":
            continue

        content_type = part.get_content_type()

        if content_type not in {"text/plain", "text/html"}:
            continue

        try:
            content = part.get_content()
        except (LookupError, UnicodeError, ValueError):
            continue

        if not isinstance(content, str):
            continue

        if content_type == "text/plain":
            text_parts.append(content)
        else:
            html_parts.append(content)

    for html in html_parts:
        extractor = _HTMLTextExtractor()

        try:
            extractor.feed(html)
        except Exception:
            continue

        text_parts.append(" ".join(extractor.text_parts))
        html_links.extend(extractor.links)

    return "\n".join(text_parts), html_links


def _extract_urls(body: str, html_links: list[str]) -> list[str]:
    """Extract HTTP(S) URLs from message text and HTML href attributes."""
    candidates = URL_PATTERN.findall(body)
    candidates.extend(html_links)

    urls: list[str] = []

    for candidate in candidates:
        url = candidate.strip().rstrip(".,;:!?)\"]}")

        parsed = urlparse(url)

        if parsed.scheme.lower() not in {"http", "https"}:
            continue

        if not parsed.hostname:
            continue

        if url not in urls:
            urls.append(url)

    return urls


def _add_indicator(
    indicators: list[EmailThreatIndicator],
    code: str,
    label: str,
    detail: str,
    severity: str,
    points: int,
) -> None:
    """Append an explainable indicator."""
    indicators.append(
        EmailThreatIndicator(
            code=code,
            label=label,
            detail=detail,
            severity=severity,
            points=points,
        )
    )


def analyze_email(raw_email: bytes) -> EmailAnalysisResult:
    """Parse an RFC-compatible email and evaluate static phishing indicators."""
    if not isinstance(raw_email, bytes) or not raw_email.strip():
        raise ValueError("Email content must be non-empty bytes.")

    message = BytesParser(policy=policy.default).parsebytes(raw_email)

    sender_header = str(message.get("From", ""))
    reply_to_header = str(message.get("Reply-To", ""))
    subject = str(message.get("Subject", ""))

    sender = _extract_email_address(sender_header)
    reply_to = _extract_email_address(reply_to_header) or None

    body_text, html_links = _extract_body(message)
    extracted_urls = _extract_urls(body_text, html_links)

    indicators: list[EmailThreatIndicator] = []

    # Sender and Reply-To consistency check.
    sender_domain = _extract_domain(sender)
    reply_domain = _extract_domain(reply_to or "")

    if sender_domain and reply_domain and sender_domain != reply_domain:
        _add_indicator(
            indicators,
            code="sender_reply_to_mismatch",
            label="Sender and Reply-To mismatch",
            detail=(
                f"The sender domain is '{sender_domain}', but the "
                f"Reply-To domain is '{reply_domain}'."
            ),
            severity="high",
            points=30,
        )

    # Missing sender information.
    if not sender:
        _add_indicator(
            indicators,
            code="missing_sender",
            label="Missing or invalid sender",
            detail="The email does not contain a recognizable sender address.",
            severity="medium",
            points=15,
        )

    # Suspicious language in subject and body.
    searchable_text = f"{subject}\n{body_text}".lower()
    matched_terms = [
        term for term in SUSPICIOUS_TERMS if term in searchable_text
    ]

    if matched_terms:
        points = min(
            25,
            sum(SUSPICIOUS_TERMS[term] for term in matched_terms),
        )

        _add_indicator(
            indicators,
            code="suspicious_language",
            label="Potential social-engineering language",
            detail=(
                "Suspicious phrases detected: "
                + ", ".join(matched_terms[:8])
            ),
            severity="medium",
            points=points,
        )

    # URL characteristics.
    for url in extracted_urls:
        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower()

        try:
            is_ip_address = bool(
                re.fullmatch(
                    r"(?:\d{1,3}\.){3}\d{1,3}",
                    hostname,
                )
            )
        except ValueError:
            is_ip_address = False

        if is_ip_address:
            _add_indicator(
                indicators,
                code="ip_address_url",
                label="URL uses an IP address",
                detail=f"The email contains a link using an IP address: {hostname}.",
                severity="high",
                points=20,
            )

        if hostname in URL_SHORTENERS:
            _add_indicator(
                indicators,
                code="shortened_url",
                label="URL shortening service detected",
                detail=(
                    f"The email contains a shortened URL using {hostname}. "
                    "Its final destination is not verified."
                ),
                severity="medium",
                points=15,
            )

        if parsed.scheme.lower() == "http":
            _add_indicator(
                indicators,
                code="non_https_url",
                label="Non-encrypted HTTP link",
                detail=f"The email contains a link without HTTPS: {hostname}.",
                severity="low",
                points=8,
            )

    # Authentication results are informative only when present.
    authentication_results = " ".join(
        str(value)
        for value in message.get_all("Authentication-Results", [])
    ).lower()

    failed_checks = [
        result for result in SUSPICIOUS_AUTH_RESULTS
        if result in authentication_results
    ]

    if failed_checks:
        _add_indicator(
            indicators,
            code="email_authentication_failure",
            label="Email authentication failure reported",
            detail=(
                "Authentication-Results contains: "
                + ", ".join(failed_checks)
                + ". These headers are not independently verified."
            ),
            severity="high",
            points=20,
        )

    # Cap the score at 100.
    risk_score = min(100, sum(item.points for item in indicators))

    if risk_score >= 50:
        risk_level = "high"
    elif risk_score >= 25:
        risk_level = "medium"
    else:
        risk_level = "low"

    if indicators:
        summary = (
            f"Detected {len(indicators)} potential email threat indicator(s). "
            "Review the evidence before trusting this message."
        )
    else:
        summary = (
            "No configured suspicious indicators were detected. "
            "This does not guarantee that the email is legitimate."
        )

    return EmailAnalysisResult(
        sender=sender,
        reply_to=reply_to,
        subject=subject,
        body_text=body_text,
        extracted_urls=extracted_urls,
        risk_score=risk_score,
        risk_level=risk_level,
        indicators=indicators,
        summary=summary,
        analysis_method="static_heuristics",
    )
