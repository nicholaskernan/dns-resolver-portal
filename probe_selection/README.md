# probe_selection

Picks the RIPE Atlas probes used as vantage points (thesis sections 3.1 and 4.1).

## Eligible probes

RIPE Atlas lets users spend credits to run measurements from large numbers of probes, and its API describes each probe: hardware version, approximate location and whether it supports IPv6. We consider every connected probe that is fully dual-stack (it resolves both A and AAAA records correctly) and has recent hardware: v3 or v4 probes, or anchors. There are over 3000 of these.

![All eligible probes](./all_probes.png)

There are far more RIPE Atlas probes in the US and Europe than anywhere else.

## Total measurement probes (January 2022)

To avoid oversampling the US and Europe, the total measurement also required probes there to carry all of RIPE Atlas's stability tags. That left 2056 probes in 97 countries and 959 networks (ASNs). The 494 probes that use their own ISP's resolver are shown in red (see `../isp_probes/`).

![2056 probes used in the total measurement, ISP probes in red](./total_measurement_2056_probes.png)

## Picking a diverse subset

Measuring from every probe each month would use far too many credits, so `diverse_probe_selection.py` picks a geographically spread-out subset with a greedy algorithm: start from one probe, then repeatedly add the probe whose distance to its nearest already-picked probe is largest (great-circle distance). Close duplicates are picked last. Below, the algorithm picks 100 probes from the eligible set above. They are far more spread out.

![100 most diverse probes](./diverse_100_probes.png)

## Monthly measurement probes

For the monthly measurement we kept only ISP probes, so every probe can be compared across public and ISP resolvers. These are the 428 ISP probes that gave reliable results in the total measurement:

![428 ISP probes](./isp_probes_428.png)

A first monthly trial in June 2022 used 100 diverse ISP probes picked by the algorithm. Some otherwise reliable probes returned no results, so from August 2022 on, every month used all 428.

![100 diverse ISP probes used in June 2022](./monthly_100_diverse_isp_probes.png)

## Files

| File | What it is |
| --- | --- |
| `diverse_probe_selection.py` | The eligibility filter and the greedy diversity algorithm. |
| `probe_list.txt` | The 2056 probe ids used in the total measurement. |
| `continents.txt`, `isp_probes.txt` | Map markers (latitude, longitude, color) for the 1717 responsive probes and the 428 ISP probes, used to draw the maps above. |
| `*.png` | The maps above. |

A cleaned-up, reusable version of the selection code is published at https://github.com/nicholaskernan/probe-filters.
