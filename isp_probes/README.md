# isp_probes

Finds "ISP probes": RIPE Atlas probes whose default resolver belongs to their own ISP, and records those resolver addresses (thesis section 3.2).

Each probe is asked to resolve Akamai's `whoami.ipv4.akahelp.net` and `whoami.ipv6.akahelp.net` using its own resolver list. A probe counts as an ISP probe when at least one IPv4 and one IPv6 resolver on its list is in the same network (ASN) as the probe. For private resolver addresses, the egress resolver that Akamai saw is checked instead.

| File | What it is |
| --- | --- |
| `isp_measurement_parser.py` | Reads those DNS measurements and looks up the ASN and network prefix of each probe, each resolver on its list and each egress resolver, using Team Cymru's IP-to-ASN service. |
| `isp_probe_finder.py` | Uses the parser's output to decide which probes are ISP probes and lists their IPv4 and IPv6 resolver addresses. |
| `isp_measurement_ids.json` | RIPE Atlas ids of the whoami measurements. |
| `isp_probe_list.txt` | The ISP probes found (494 in the total measurement). |
| `isp_probes_and_resolvers.json` | For each ISP probe, its ISP resolvers by IP version, with whether each answered. |

The monthly pipeline repeats this process each month with its own copy in `../measurement_pipeline/isp_probes/`.
