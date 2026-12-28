# analysis

Jupyter notebooks used to analyze the January 2022 total measurement for the thesis. Outputs are cleared, and paths point to the original project folder, so they need the data from `../data/total_measurement_2022.zip` and some path changes to re-run.

| Notebook | What it does |
| --- | --- |
| `get_DNS_results.ipynb`, `get_SSL_results.ipynb` | Download and save results for measurement ids, and replace results that came back with errors. |
| `combine_results.ipynb` | Merges the first round with the fill-in round. |
| `eliminate_probes.ipynb` | Counts missing and failed results per probe, to drop probes without enough complete results. |
| `probe_cdn_stats.ipynb` | Works out which probes have usable results for which sites and CDNs, and writes the probe and site lists used for the plots. It also produced the site list for the monthly measurement. |
| `table.ipynb` | Builds the tables of median latencies by region. |
| `ip_distribution.ipynb` | Looks at which edge server addresses each CDN returned, by resolver. |
| `ttl_distribution.ipynb` | Looks at the TTLs each CDN returns. |
| `SSL.ipynb` | Spot checks of individual TLS measurements. |
