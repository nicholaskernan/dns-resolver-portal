# total_measurement

Scripts for the one-time total measurement of January 2022 (thesis chapter 3). The results are in `../data/total_measurement_2022.zip`.

| File | What it is |
| --- | --- |
| `total_measurement.py` | Schedules the measurements. For every hostname in `../website_selection/verified_websites.txt`, every probe in `../probe_selection/probe_list.txt` and every resolver (Google, Cloudflare, OpenDNS and Quad9 over IPv4 and IPv6, plus the ISP resolver for ISP probes), it schedules one DNS query to warm the resolver's cache and three more to measure. As each DNS answer streams in, it immediately schedules a TLS measurement from the same probe to the edge server returned, to measure the quality of the mapping. Measurement ids are written to `logs/`. |
| `fill_measurements.py` | Re-runs the measurements that did not return results in the first round. |
| `save_DNS_results.py` | Downloads the DNS results for the logged measurement ids and saves them per hostname, keyed by resolver and probe. |
| `save_SSL_results.py` | Does the same for the TLS results. |

The scripts expect a RIPE Atlas API key in `atlas_key.txt`. They were run from the original project folder, so their relative paths may need adjusting.
