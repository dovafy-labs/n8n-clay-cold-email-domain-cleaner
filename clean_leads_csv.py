#!/usr/bin/env python3
"""Zero-dependency B2B CSV lead cleaner calling MailTrust Batch API.
Preserves all original CSV columns (First Name, Company, Title, etc.), auto-detects
Apollo/HubSpot email headers case-insensitively, and chunks by <=8 unique domains per call.
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request

RAPIDAPI_HOST = "mailtrust-email-deliverability-domain-security.p.rapidapi.com"
MAX_ITEMS_PER_CHUNK = 100
MAX_UNIQUE_DOMAINS_PER_CHUNK = 8
EMAIL_HEADER_CANDIDATES = ("email", "email address", "work email", "e-mail", "contact email")


def extract_domain(item: str) -> str:
    s = item.strip().lower()
    if "@" in s:
        return s.rsplit("@", 1)[1]
    return s.replace("https://", "").replace("http://", "").split("/", 1)[0]


def chunk_by_unique_domains(items: list[str]) -> list[list[str]]:
    chunks: list[list[str]] = []
    current: list[str] = []
    domains: set[str] = set()
    for item in items:
        dom = extract_domain(item)
        if current and (
            len(current) >= MAX_ITEMS_PER_CHUNK
            or (dom not in domains and len(domains) >= MAX_UNIQUE_DOMAINS_PER_CHUNK)
        ):
            chunks.append(current)
            current = []
            domains = set()
        current.append(item)
        domains.add(dom)
    if current:
        chunks.append(current)
    return chunks


def clean_chunk(items: list[str], api_key: str, attempts: int = 2) -> list[dict]:
    url = f"https://{RAPIDAPI_HOST}/v1/batch/clean"
    payload = json.dumps({"items": items, "mode": "email"}).encode("utf-8")
    last_err: Exception | None = None
    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(
            url,
            data=payload,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "MailTrust-CSV-Cleaner/1.1",
                "X-RapidAPI-Key": api_key,
                "X-RapidAPI-Host": RAPIDAPI_HOST,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=28) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return body.get("results", [])
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as err:
            last_err = err
            if attempt < attempts:
                time.sleep(1.0)
                continue
            raise
    raise last_err or RuntimeError("MailTrust batch request failed")


def detect_email_column(fieldnames: list[str]) -> str | None:
    lower_map = {name.strip().lower(): name for name in fieldnames}
    for cand in EMAIL_HEADER_CANDIDATES:
        if cand in lower_map:
            return lower_map[cand]
    for name in fieldnames:
        if "email" in name.strip().lower():
            return name
    return None


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: RAPIDAPI_KEY=... python clean_leads_csv.py input.csv output.csv")
        sys.exit(1)

    api_key = os.environ.get("RAPIDAPI_KEY", "").strip()
    if not api_key:
        print("Error: set RAPIDAPI_KEY environment variable first.")
        sys.exit(1)

    in_path, out_path = sys.argv[1], sys.argv[2]
    with open(in_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        orig_fields = list(reader.fieldnames or [])
        rows = list(reader)

    email_col = detect_email_column(orig_fields)
    if not email_col:
        print(f"Error: could not find an email column in headers: {orig_fields}")
        sys.exit(1)

    unique_emails: list[str] = []
    seen: set[str] = set()
    for r in rows:
        em = (r.get(email_col) or "").strip()
        if em and em.lower() not in seen:
            seen.add(em.lower())
            unique_emails.append(em)

    verdict_by_email: dict[str, dict] = {}
    chunks = chunk_by_unique_domains(unique_emails)
    for idx, chunk in enumerate(chunks, start=1):
        for res in clean_chunk(chunk, api_key):
            key = str(res.get("input", "")).strip().lower()
            if key:
                verdict_by_email[key] = res
        print(f"Processed chunk {idx}/{len(chunks)} ({len(chunk)} leads)")

    added_fields = [
        "mailtrust_coldEmailVerdict",
        "mailtrust_signupVerdict",
        "mailtrust_trustScore",
        "mailtrust_provider",
        "mailtrust_isSegGateway",
        "mailtrust_segGateway",
        "mailtrust_isDisposable",
        "mailtrust_isThreatListed",
        "mailtrust_suggestedEmail",
        "mailtrust_domainAgeDays",
        "mailtrust_reasons",
    ]
    out_fields = orig_fields + [c for c in added_fields if c not in orig_fields]

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=out_fields, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            em_key = (r.get(email_col) or "").strip().lower()
            v = verdict_by_email.get(em_key, {})
            merged = dict(r)
            merged["mailtrust_coldEmailVerdict"] = v.get("coldEmailVerdict", "")
            merged["mailtrust_signupVerdict"] = v.get("signupVerdict", "")
            merged["mailtrust_trustScore"] = v.get("trustScore", "")
            merged["mailtrust_provider"] = v.get("provider", "")
            merged["mailtrust_isSegGateway"] = v.get("isSegGateway", "")
            merged["mailtrust_segGateway"] = v.get("segGateway") or ""
            merged["mailtrust_isDisposable"] = v.get("isDisposable", "")
            merged["mailtrust_isThreatListed"] = v.get("isThreatListed", "")
            merged["mailtrust_suggestedEmail"] = v.get("suggestedEmail") or ""
            merged["mailtrust_domainAgeDays"] = v.get("domainAgeDays") if v.get("domainAgeDays") is not None else ""
            merged["mailtrust_reasons"] = ",".join(v.get("reasons") or [])
            writer.writerow(merged)

    print(f"Enriched {len(rows)} rows ({len(verdict_by_email)} unique emails) -> {out_path}")


if __name__ == "__main__":
    main()
