# Data for the DNS resolver performance portal

The data files are `monthly_measurements.zip` and `total_measurement_2022.zip` in this folder. This file describes what is inside them.

Data behind https://dns-web-portal.netlify.app/. All measurements were run on the RIPE Atlas platform.
This work was supported by NSF through grant CNS-2219736.

## monthly_measurements.zip

The recurring monthly measurements (Chapter 4 of the thesis) from the 428 ISP probes.

### raw_monthly_results/<Month_Year>/

- `results/dns/<cdn hostname>.json`: raw DNS results. Keyed by resolver (`8.8.8.8`, `2001:4860:4860::8888`, `1.1.1.1`, `2606:4700:4700::1111`, `208.67.222.222`, `2620:119:35::35`, `9.9.9.9`, `2620:fe::fe`, and `local-4` / `local-6` for the probe's own ISP resolver), then by RIPE Atlas probe id. Each entry is a list of repeated queries, each one `[rcode, resolver address, CDN edge address returned, response time in ms, TTL, unix timestamp]`.
- `results/ssl/<cdn hostname>.json`: raw TLS results to the returned edge servers. Same keys; each entry is `[result code, time to connect in ms, response time in ms]`.
- `analysis/<cdn>/{dns,ssl}_{mean,median}.json`: per-probe mean and median latencies used to draw the portal's graphs; `sites.txt` lists the CDN hostnames measured; `probes_websites.json` maps each probe to the sites it measured successfully.
- `msm_ids/`: RIPE Atlas measurement ids for every measurement, so any result can be fetched again from RIPE Atlas. `stats/` has per-site success counts.
- `next_isp_probes/`: the ISP resolver discovery run that picks probes and ISP resolvers for the following month.

Months with full raw results: August-November 2022, March 2023, June-November 2023.
December 2022 and December 2023 have measurement ids only. Raw results for the other months (January-February and April-May 2023, and all of 2024) are not included.

### portal_data/

The trimmed files the live portal reads, for every month from August 2022 to December 2024 except August and September 2024, which the portal does not have:
- `months.json`: months shown on the portal.
- `probe_coordinates.json`: continent, latitude and longitude of each RIPE Atlas probe used.
- `<Month_Year>/probes_websites.json`: sites each probe measured successfully that month.
- `<Month_Year>/isp_probes_and_resolvers.json`: each probe's ISP resolvers (IPv4 key `4`, IPv6 key `6`), with a flag for whether the resolver answered.

The pre-rendered graph images are in https://github.com/nicholaskernan/netlify-site under `images/`.

## total_measurement_2022.zip

Results of the one-time total measurement from January 2022 (Chapter 3 of the thesis): 2056 RIPE Atlas probes, 65 CDN-accelerated hostnames, four public resolvers plus the ISP resolver for 494 probes, IPv4 and IPv6.

- `dns_measurements/<cdn hostname>.json` and `ssl_measurements/<cdn hostname>.json`: results from the first round combined with the fill-in round, in the same layout as the monthly raw results (keyed by resolver, then RIPE Atlas probe id).
