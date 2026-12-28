# DNS Resolver Performance Portal

This repo includes all the scripts that implement the web portal for the performance evaluation of DNS resolvers in terms of their DNS latency and quality of CDN mappings. See https://dns-web-portal.netlify.app/ for the actual portal in operation. See below for an explanation of what the different parts of this repo are.

This work was supported by NSF through grant CNS-2219736.

## How it works

Every month, a measurement server ran the pipeline in `measurement_pipeline/`. It used the RIPE Atlas platform to send DNS queries for CDN-hosted websites (Akamai, Cloudflare, Edgecast and Fastly) from about 400 probes around the world, through four public resolvers (Google, Cloudflare, OpenDNS, Quad9) and each probe's own ISP resolver, over IPv4 and IPv6. It then connected to the CDN edge server each resolver returned to measure the quality of the mapping. The results were summarized into latency distributions, drawn as graphs, and published to the portal.

## Repository layout

| Folder | What it does |
| --- | --- |
| `probe_selection/` | Picks a geographically and network-diverse set of RIPE Atlas probes (`diverse_probe_selection.py`) and the resulting probe lists. |
| `website_selection/` | Finds popular websites served by each CDN (`cdnfinder.py`, `csv_trimmer.py`) and checks they support IPv6 and HTTPS (`website_validation/`). The Majestic Million list it starts from is available at https://majestic.com/reports/majestic-million. |
| `isp_probes/` | Finds each probe's ISP resolvers and parses those measurements. |
| `initial_study/` | The scripts for the first large measurement campaign in 2022 and for saving its DNS and TLS results. |
| `measurement_pipeline/` | The monthly pipeline. `complete_process.py` runs a whole month: refresh ISP resolvers (`isp_probes/`), schedule and collect DNS and TLS measurements (`repeat_measurement.py`, `save_results.py`, `cdn_setup.py`), compute per-probe averages (`get_cdf_data.py`) and draw the graphs shown on the portal (`make_cdfs.py`, `rerun_graphs.py`). `emails.py` sends status emails. |
| `analysis/` | Jupyter notebooks used to analyze the results for the paper (outputs cleared). |
| `portal/` | The web front end: `index.html` (map and graph picker) and the Netlify functions in `functions/` that serve months, probe status and graph images. `github_script.sh` and `trim_folders.py` published each month's data to the live site. To run the page yourself, replace `YOUR_GOOGLE_MAPS_API_KEY` in `index.html` with your own Google Maps JavaScript API key. The live site is deployed from https://github.com/nicholaskernan/netlify-site, which also holds the pre-rendered graph images. |
| `data/` | The raw data as two zip files, with a README describing them. |

## Running the pipeline

Requirements: Python 3 with `ripe.atlas.cousteau`, `ripe.atlas.sagan` and `matplotlib`.

Put a RIPE Atlas API key in `atlas_key.txt` in the repository root. For status emails, set `SENDER_ADDRESS` and `NOTIFY_ADDRESS` and put the sender's app password in `email_password.txt`. Both files are ignored by git. Then run `python3 complete_process.py` from `measurement_pipeline/`.

## Data

See `data/README.md`. The raw monthly results, per-probe summaries and RIPE Atlas measurement ids are in `data/monthly_measurements.zip`, and the 2022 study's results are in `data/initial_study_2022.zip`.
