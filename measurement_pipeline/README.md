# measurement_pipeline

The monthly recurring measurement behind the portal (thesis chapter 4). It ran unattended on a lab server from August 2022 to December 2024.

## How a month runs

`complete_process.py` loops forever and, for the current month:

1. From the 27th of each month, it refreshes the ISP resolvers of the 428 ISP probes in `isp_probes.txt` (`isp_probes/make_measurements.py`, then `isp_measurement_parser.py` and `isp_probe_finder.py`), in case probes changed resolvers. The next month's run uses this list.
2. On the 1st, it runs `repeat_measurement.py`: DNS measurements (one cache-warming query and three measured ones) for each hostname in `websites.json` (10 Akamai sites and 5 each for Cloudflare, Edgecast and Fastly), each resolver and each probe, plus a TLS measurement to each edge server returned. A hostname that stops resolving is swapped for another site on the same CDN; the script that did this ran on the measurement server and is not in this repository.
3. A day after the measurements finish, it runs the analysis: `save_results.py` downloads the raw results, `cdn_setup.py` records which probes measured which sites successfully, `get_cdf_data.py` computes each probe's mean and median latencies per CDN, and `make_cdfs.py` draws the graphs for each region, IP version, CDN and measure.

`rerun_graphs.py` repeats step 3 for the current month without new measurements. `emails.py` sends a status email at each step.

The month's files go in a folder named after it, such as `November_2023/` (`msm_ids/`, `results/`, `analysis/`, `images/`, `next_isp_probes/`). The data in `../data/monthly_measurements.zip` has the same layout. Publishing each month to the portal was also done by a script on the measurement server, see `../portal/`.

## Files

| File | What it is |
| --- | --- |
| `complete_process.py` | The monthly loop above. |
| `repeat_measurement.py` | Schedules the month's DNS and TLS measurements. |
| `save_results.py`, `cdn_setup.py`, `get_cdf_data.py`, `make_cdfs.py` | The analysis steps above. |
| `rerun_graphs.py` | Re-runs the analysis for the current month. |
| `emails.py` | Status emails. Set `SENDER_ADDRESS` and `NOTIFY_ADDRESS`, and put the sender's app password in `../email_password.txt`. |
| `isp_probes/` | Monthly refresh of ISP resolvers (see `../isp_probes/` for how it works). |
| `isp_probes.txt` | The 428 ISP probes measured each month. |
| `websites.json` | The hostnames measured each month, by CDN. |
| `probe_coordinates.json`, `probes_to_continents.json`, `continents_to_probes.json` | Probe locations and continents, used for the regional graphs and the portal map. |

## Running it

Needs Python 3 with `ripe.atlas.cousteau`, `ripe.atlas.sagan`, `dnspython` and `matplotlib`, and a RIPE Atlas API key with enough credits in `../atlas_key.txt`. Run `python3 complete_process.py` from this folder.
