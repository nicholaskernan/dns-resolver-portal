import json
import statistics
import matplotlib.pyplot as plt
import math

mapping = {"8.8.8.8": "Google (IPv4)", "2001:4860:4860::8888": "Google (IPv6)", "1.1.1.1" : "Cloudflare (IPv4)", 
    "2606:4700:4700::1111" : "Cloudflare (IPv6)", "208.67.222.222" : "OpenDNS (IPv4)", "2620:119:35::35" : "OpenDNS (IPv6)", 
    "9.9.9.9" : "Quad9 (IPv4)", "2620:fe::fe" : "Quad9 (IPv6)", "local-4" : "ISP (IPv4)", "local-6" : "ISP (IPv6)"}

month = None
probes_to_continents = {}

def take_avg(avg_latencies, avg_function, region):
    avg_latencies = [avg_function(avg_latencies[probe_id]) for probe_id in avg_latencies.keys() if len(avg_latencies[probe_id]) > 0
    and (region == "Global" or probes_to_continents[probe_id] == region)]
    overall_avg = avg_function(avg_latencies)

    return avg_latencies, overall_avg
        
def take_avg(avg_latencies, avg_function, region):
    avg_latencies = [avg_function(avg_latencies[probe_id]) for probe_id in avg_latencies.keys() if len(avg_latencies[probe_id]) > 0
    and (region == "Global" or probes_to_continents[probe_id] == region)]
    overall_avg = avg_function(avg_latencies)

    return avg_latencies, overall_avg
        
def make_cdf(msm_type, avg_type, provider, region, ip):    
    
    with open(month + f"/analysis/{provider}/{msm_type}_{avg_type}.json") as f:
        avg_latencies = json.load(fp=f)
    
    plt.figure(figsize=(8, 6), dpi=80)
    format_provider = provider[0].upper() + provider[1:]
    format_msm = "TCP" if msm_type == "ssl" else "DNS"
    plt.title(f"{month}: {format_msm} Latency Comparison with {format_provider} ({avg_type})")
    plt.xlabel('Latency in ms')
    plt.ylabel('# Probes')
    plt.xscale('log')
    
    ipv4 = {"min": [math.inf, None], "max": [- math.inf, None], "all": []}
    ipv6 = {"min": [math.inf, None], "max": [- math.inf, None], "all": []}
    
    avg_function = statistics.mean if avg_type == "mean" else statistics.median
    for resolver in avg_latencies:
        if ip != "Dual-stack" and ip not in mapping[resolver]:
            continue
        avg_resolver, resolv_avg = take_avg(avg_latencies[resolver], avg_function, region)
        avg_resolver.sort()
        plt.plot(avg_resolver, range(1, len(avg_resolver)+1), label=mapping[resolver])
        
        working_dict = ipv4 if "IPv4" in mapping[resolver] else ipv6
            
        if resolv_avg > working_dict["max"][0]:
            working_dict["max"] = [resolv_avg, mapping[resolver]]
        if resolv_avg < working_dict["min"][0]:
            working_dict["min"] = [resolv_avg, mapping[resolver]]
        working_dict["all"].append(resolv_avg)

    plt.legend(loc="lower right")
    
    txt = r"                    $\bf{Best}$                                  $\bf{Worst}$                     $\bf{Overall}$ $\bf{Avg}$"
    for d in [ipv4, ipv6]:
        if len(d["all"]) == 0:
            continue
        row = r"$\bf{IPv4: }$" if d == ipv4 else r"$\bf{IPv6: }$"
        overall = avg_function(d["all"])
        txt += f"\n{row}{d['min'][1]}: {round(d['min'][0], 2)} ms     {d['max'][1]}: {round(d['max'][0], 2)} ms      {round(overall, 2)} ms" 
    plt.figtext(0.48, -.075, txt, wrap=False, horizontalalignment='center', fontsize=12)
    plt.savefig(f"{month}/images/{region}/{ip}/{provider}_{msm_type}_{avg_type}.png", bbox_inches="tight")
    plt.close()
    

def main(curr_month):
    global month
    month = curr_month

    global probes_to_continents
    with open("probes_to_continents.json") as f:
        probes_to_continents = json.load(fp=f)

   # make_cdf("dns", "median", "akamai", "Global", "IPv4")
   # make_cdf("dns", "median", "akamai", "Global", "Dual-stack")
    
    for region in ["Global", "Africa", "Asia", "Europe", "N. America", "Oceania", "S. America"]:
        for msm_type in ["dns", "ssl"]:
            for provider in ["akamai", "cloudflare", "edgecast", "fastly"]:
                for avg_type in ["median", "mean"]:
                    for ip_verison in ["IPv4", "IPv6", "Dual-stack"]:
                        make_cdf(msm_type, avg_type, provider, region, ip_verison)
    

if __name__ == "__main__":
    main("August_2022")
    main("September_2022")