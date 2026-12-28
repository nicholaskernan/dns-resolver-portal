import json
import statistics
import random
import math

month = None
dns_folder = None
ssl_folder = None

resolvers = ["8.8.8.8", "2001:4860:4860::8888", "1.1.1.1", "2606:4700:4700::1111", 
"208.67.222.222", "2620:119:35::35", "9.9.9.9", "2620:fe::fe", "local-4", "local-6"]

def remove_earliest(resultset):
    early_timestamp = math.inf
    i = 0
    for x, result in enumerate(resultset):
        if result[5] < early_timestamp:
            early_timestamp = result[5]
            i = x

    return resultset[0:i] + resultset[i+1:]

##Try counting up number of <3 and seeing if it matches what it should
def dns_probe_latencies(probes_websites, websites, remove_duplicates=False):
    probes = probes_websites.keys()
    
    median_latencies = {resolver: {probe: [] for probe in probes} for resolver in resolvers} 
    mean_latencies = {resolver: {probe: [] for probe in probes} for resolver in resolvers} 
    #print(len(median_latencies))
    
    for site in websites:
        #print(site)
        with open(dns_folder + site) as f:
            results = json.load(f)
        for resolver in results:
            for probe in probes:
                if site not in probes_websites[probe]:
                    continue
                                    
                resultset = [result for result in results[resolver][probe] if result is not None and result[0] == "NOERROR"]
                
                if len(resultset) == 4:
                    resultset = remove_earliest(resultset)
                    
                    times = [val[3] for val in resultset]
                    median_latencies[resolver][probe].append((statistics.median(times)))
                    mean_latencies[resolver][probe].append((statistics.mean(times)))
                    
                else:
                    if len(resultset) < 3:
                        print("ERROR: less than 3 results")
                    else:
                        #print("median of 3 results")
                        times = [val[3] for val in resultset]
                        median_latencies[resolver][probe].append((statistics.median(times)))
                        mean_latencies[resolver][probe].append((statistics.mean(times)))

    print(len(median_latencies))
    return median_latencies, mean_latencies

def ssl_probe_latencies(probes_websites, websites, remove_duplicates=False):
    probes = probes_websites.keys()
    
    median_latencies = {resolver: {probe: [] for probe in probes} for resolver in resolvers} 
    mean_latencies = {resolver: {probe: [] for probe in probes} for resolver in resolvers} 
    
    for site in websites:
        #print(site)
        with open(ssl_folder + site) as f:
            results = json.load(f)
        for resolver in results:
            for probe in probes:                   
                if site not in probes_websites[probe]:
                    continue
                            
                resultset = [result for result in results[resolver][probe] if result is not None]
                
                if len(resultset) == 3:
                    times = [val[1] for val in resultset]
                    median_latencies[resolver][probe].append((statistics.median(times)))
                    mean_latencies[resolver][probe].append((statistics.mean(times)))
                    
                else:
                    print("ERROR: less than 3 results")
    print(len(median_latencies))
    return median_latencies, mean_latencies

def cdn_results(msm_type, probes_websites):
    for provider in ['akamai', 'cloudflare', 'edgecast', 'fastly']:
        print(provider, msm_type)
        path = month + '/analysis/' + provider
        with open(path + "/sites.txt") as f:
            websites = [line.strip() for line in f.readlines()]
            print(websites)
        
        if msm_type == "dns":
            median_latencies, mean_latencies = dns_probe_latencies(probes_websites, websites)
        elif msm_type == "ssl":
            median_latencies, mean_latencies = ssl_probe_latencies(probes_websites, websites)
            
        with open(f"{path}/{msm_type}_median.json", "w") as f:
            json.dump(median_latencies, fp=f)
        with open(f"{path}/{msm_type}_mean.json", "w") as f:
            json.dump(mean_latencies, fp=f)

def main(curr_month):
    global month, dns_folder, ssl_folder
    month = curr_month
    dns_folder = f"{month}/results/dns/"
    ssl_folder = f"{month}/results/ssl/"

    with open(f"{month}/analysis/probes_websites.json") as f:
        probes_websites = json.load(f)
    
    cdn_results("dns", probes_websites)
    cdn_results("ssl", probes_websites)

if __name__ == "__main__":
    main("May")