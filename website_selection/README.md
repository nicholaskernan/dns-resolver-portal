# website_selection

Finds popular websites served by each CDN under study (thesis section 3.3).

| File | What it is |
| --- | --- |
| `cdnfinder.py` | Walks the Majestic Million list in rank order, downloads each site's home page, follows the CNAME chain of the site and the domains it links to, and keeps hostnames whose chain ends in a known CDN suffix (for example `.edgekey.net` for Akamai). It keeps at most one hostname per site, and only those that also answer AAAA queries. Stops once each CDN has enough sites. |
| `providers.json` | The CNAME suffixes that identify each CDN. |
| `csv_trimmer.py` | Turns the Majestic Million CSV into a plain list of domains for `cdnfinder.py`. |
| `cdnfinder_output.json` | The hostnames `cdnfinder.py` found. |
| `verified_websites.txt` | The 65 hostnames used in the total measurement: 50 Akamai, and 5 each for Cloudflare, Edgecast and Fastly. |
| `website_validation/` | Checks that candidate hostnames resolve and serve HTTPS from RIPE Atlas probes: `three_probe_test.py` runs DNS and TLS measurements from a few probes, and `verify_websites.py` keeps the sites whose TLS measurements returned a certificate. |

The Majestic Million list itself is not included. It is available at https://majestic.com/reports/majestic-million.
