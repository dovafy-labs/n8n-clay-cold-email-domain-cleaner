# n8n & Clay Cold Email SEG Firewall + RDAP Domain Cleaner

Stop burning outbound sender domains on **Proofpoint, Mimecast, Symantec MessageLabs, Barracuda, Cisco IronPort, and Cloudflare Area 1** enterprise firewalls before pushing leads into Instantly or Smartlead.

This MIT-licensed starter pack contains ready-to-use **n8n workflows**, a **3-step Clay HTTP API recipe**, and a **zero-dependency Python CSV enricher** powered by [MailTrust](https://mailtrust.dovafy.com).

## What It Catches That Traditional SMTP Verifiers Miss

Traditional SMTP verifiers flag Proofpoint and Mimecast enterprise accounts as generic `Catch-All` and miss brand-new `<30d` fraud domains. MailTrust chains cleanly alongside any SMTP verifier:

1. **16 Enterprise Anti-Spam Firewalls (`CAUTION_SEG_GATEWAY`)**: Route Proofpoint/Mimecast-protected prospects to LinkedIn or plain-text 1:1 outreach instead of automated cold pools.
2. **Recursive RFC 7208 SPF `10-Lookup` PermErrors**: Audit your own sending domains to catch nested `include:` explosions (`>10` lookups) and get copy-paste subdomain split drafts.
3. **Custom-Domain Burner MX, Threat Intel & `<30d` RDAP Fraud**: Block throwaway domains, typos (`gnail.com -> gmail.com`), and Cloudflare `1.1.1.2` / OpenPhish phishing domains.

## Included Templates

- `n8n-official-creator-template.json`: Complete ready-to-run n8n workflow with 3 setup Sticky Notes, built-in 4-lead sample list, retry handling, field merging, and 3 destination lanes (`Safe for Cold Sequence`, `Proofpoint / Mimecast SEG Queue`, `Suppress Traps & Typos`). Ready for n8n Cloud and n8n Creator Portal submission.
- `n8n-workflow-mailtrust-seg-filter.json`: Minimal 3-node n8n starter template.
- `clean_leads_csv.py`: Zero-dependency Python 3 enricher (`urllib.request`, zero `pip install`). Auto-detects `Email` / `Email Address` / `email` columns from Apollo or HubSpot exports, **preserves all original columns** (`First Name`, `Company`, `Title`, etc.), and appends `mailtrust_*` verdict columns.

## 3-Step Clay HTTP API Column Recipe

1. In your Clay table, click **Add Enrichment -> HTTP API**.
2. Configure:
   - **Method**: `GET`
   - **Endpoint**: `https://mailtrust-email-deliverability-domain-security.p.rapidapi.com/v1/email/check?email={{Email}}`
   - **Headers**:
     - `X-RapidAPI-Key`: `YOUR_RAPIDAPI_KEY`
     - `X-RapidAPI-Host`: `mailtrust-email-deliverability-domain-security.p.rapidapi.com`
3. Map `coldEmailVerdict`, `mx.segGateway`, `rdap.domainAgeDays`, and `suggestedEmail` to columns, then push only `coldEmailVerdict == "SAFE_TO_SEND"` into Instantly / Smartlead (and route `CAUTION_SEG_GATEWAY` to LinkedIn).

## Quick Start (Python CSV Enricher)

1. Grab a free API key (100 free calls/month) on [RapidAPI](https://rapidapi.com/musicton/api/mailtrust-email-deliverability-domain-security) or run no-code bulk cleaning on [Apify Store](https://apify.com/dovafy/mailtrust-b2b-email-domain-cleaner).
2. Enrich any Apollo/HubSpot CSV without losing existing columns:

```bash
export RAPIDAPI_KEY="your_rapidapi_key"
python clean_leads_csv.py apollo_export.csv apollo_enriched.csv
```

## License

MIT
