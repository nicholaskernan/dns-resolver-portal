# DNS Resolver Performance Portal

This repo includes all the scripts that implement the web portal for the performance evaluation of DNS resolvers in terms of their DNS latency and quality of CDN mappings. See https://dns-web-portal.netlify.app/ for the actual portal in operation. See below for an explanation of what the different parts of this repo are.

This work was supported by NSF through grant CNS-2219736.

## Background

This project is the work described in Nicholas Kernan's M.S. thesis, "A Large Scale Assessment of DNS Resolution Services" (Case Western Reserve University, 2023, advised by Michael Rabinovich). A copy is in [`docs/`](docs/Kernan_2023_Large_Scale_Assessment_of_DNS_Resolution_Services.pdf), and it is published in the OhioLINK ETD Center under accession number case1680907369308102 ([PDF](https://etd.ohiolink.edu/acprod/odb_etd/ws/send_file/send?accession=case1680907369308102&disposition=inline)). It is a follow-up to R. Al-Dalky and M. Rabinovich, "Revisiting Comparative Performance of DNS Resolvers in the IPv6 and ECS Era" (2020), which measured from 200 RIPE Atlas probes and found that in some regions the choice of resolver could change DNS latency by an order of magnitude. Later results appear in N. Kernan, J. Li, R. Al-Dalky and M. Rabinovich, "Public DNS Resolvers Meet Content Delivery Networks: A Performance Assessment of the Interplay" (arXiv:2502.05763, 2025).

The work had two parts:

1. **Total measurement (January 2022).** A one-time measurement from 2056 RIPE Atlas probes in 97 countries, resolving 65 CDN-accelerated hostnames (50 Akamai, 5 each for Cloudflare, Edgecast and Fastly) through four public resolvers (Google, Cloudflare, OpenDNS, Quad9) and, for 494 probes, the probe's own ISP resolver, over IPv4 and IPv6. After each DNS answer, a TLS measurement to the returned edge server measured the quality of the CDN mapping.
2. **Recurring measurement (from June 2022).** A smaller version run automatically on the 1st of each month from the 428 responsive ISP probes, with 10 Akamai sites and 5 sites for each other CDN. Each month the pipeline refreshes the probes' ISP resolvers, runs the measurements, computes per-probe latencies and draws the graphs shown on the portal. A site that stops resolving was swapped for another of the same CDN before the next run, as happened in December 2022 and again in 2024. June 2022 was a 100-probe trial and July 2022 failed because of a bug, so the portal starts in August 2022.

## Repository layout

| Folder | What it does |
| --- | --- |
| `probe_selection/` | Picks a geographically diverse set of RIPE Atlas probes with a greedy maximum-distance algorithm (`diverse_probe_selection.py`), and the resulting probe lists. A cleaned-up version is published at https://github.com/nicholaskernan/probe-filters. |
| `website_selection/` | Finds popular websites served by each CDN (`cdnfinder.py`, `csv_trimmer.py`) and checks they support IPv6 and HTTPS (`website_validation/`). The Majestic Million list it starts from is available at https://majestic.com/reports/majestic-million. |
| `isp_probes/` | Finds probes whose default resolvers are in the probe's own network ("ISP probes") by querying Akamai's whoami hostnames, and parses those results. |
| `total_measurement/` | Scripts for the January 2022 total measurement: scheduling DNS and TLS measurements, filling in missing results, and saving them. |
| `measurement_pipeline/` | The monthly pipeline. `complete_process.py` runs a whole month: refresh ISP resolvers (`isp_probes/`), schedule and collect DNS and TLS measurements (`repeat_measurement.py`, `save_results.py`, `cdn_setup.py`), compute per-probe averages (`get_cdf_data.py`) and draw the graphs shown on the portal (`make_cdfs.py`, `rerun_graphs.py`). `emails.py` sends status emails. |
| `analysis/` | Jupyter notebooks used to analyze the total measurement for the thesis (outputs cleared). |
| `portal/` | The web front end: `index.html` (map and graph picker) and the Netlify functions in `functions/` that serve months, probe status and graph images. `github_script.sh` and `trim_folders.py` published each month's data to the live site. To run the page yourself, replace `YOUR_GOOGLE_MAPS_API_KEY` in `index.html` with your own Google Maps JavaScript API key. The live site is deployed from https://github.com/nicholaskernan/netlify-site, which also holds the pre-rendered graph images. |
| `data/` | The raw data as two zip files, with a README describing them. |
| `docs/` | The thesis describing the project. |

## Running the pipeline

Requirements: Python 3 with `ripe.atlas.cousteau`, `ripe.atlas.sagan`, `dnspython` and `matplotlib` (and `requests` and `beautifulsoup4` for `website_selection/cdnfinder.py`).

Put a RIPE Atlas API key in `atlas_key.txt` in the repository root. For status emails, set `SENDER_ADDRESS` and `NOTIFY_ADDRESS` and put the sender's app password in `email_password.txt`. Both files are ignored by git. Then run `python3 complete_process.py` from `measurement_pipeline/`.

## Data

See `data/README.md`. The raw monthly results, per-probe summaries and RIPE Atlas measurement ids are in `data/monthly_measurements.zip`, and the January 2022 total measurement is in `data/total_measurement_2022.zip`.

## Citation

N. Kernan, "A Large Scale Assessment of DNS Resolution Services," M.S. thesis, Department of Computer and Data Sciences, Case Western Reserve University, Cleveland, OH, 2023. OhioLINK ETD Center, accession number case1680907369308102.
