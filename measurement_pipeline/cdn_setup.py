import os
import json

month = None
overall_count = 0

def complete_set(website, probe_web_counts):
    global overall_count
    print(website)
    with open(f'{month}/results/dns/' + website) as f:
        dns_results = json.load(f)
        
    with open(f'{month}/results/ssl/' + website) as f:
        ssl_results = json.load(f)
    
    for resolver in dns_results:    
        for probe_id in dns_results[resolver]:       
            dns_count = 0
            for result in dns_results[resolver][probe_id]:
                if isinstance(result, list) and result[0] == 'NOERROR':
                    dns_count += 1
            ssl_count = 0 
            for result in ssl_results[resolver][probe_id]:
                if isinstance(result, list) and result[1] is not None:
                    ssl_count += 1

            if dns_count >= 3 and ssl_count == 3:
                try:
                    probe_web_counts[probe_id][website] += 1
                except KeyError:
                    probe_web_counts[probe_id][website] = 1
                overall_count += 1
                    
    return probe_web_counts

def get_probes():
    with open('isp_probes.txt', "r") as input_file:
        probes = [line.strip() for line in input_file.readlines()]  
    return probes

def get_mapping(files):
    with open('../website_selection/providers.json') as f:
        providers = json.load(f)
    suffixes = {key : providers[key]['suffixes'] for key in providers}
    mapping = {}
    for website in files:
        for provider in suffixes:
            for suffix in suffixes[provider]:
                if suffix in website:
                    mapping[website] = provider
                    break
    return mapping

def main(curr_month):
    global month
    month = curr_month

    probes = get_probes()

    probe_web_counts = {probe_id : {} for probe_id in probes}

    files = []
    for filename in os.listdir(f'{month}/results/dns/'):
        if '.json' in filename:
            probe_web_counts = complete_set(filename, probe_web_counts)
            files.append(filename)

    print("Total number of complete sets", overall_count)

    probes_sites = {probe: [] for probe in probe_web_counts.keys()}
    for probe_id in probe_web_counts:
        for web in probe_web_counts[probe_id]:
            if probe_web_counts[probe_id][web] == 10:
                probes_sites[probe_id].append(web)

    with open(f"{month}/analysis/probes_websites.json", "w") as f:
        json.dump(probes_sites, fp=f)

    mapping = get_mapping(files)
    for provider in ['akamai', 'cloudflare', 'edgecast', 'fastly']:
        sites = []
        for web in mapping:
            if mapping[web] == provider:
                sites.append(web)
        print(provider, sites)
        with open(f'{month}/analysis/' + provider + '/sites.txt', 'w') as f:
            for site in sites:
                f.write(site + "\n")

if __name__ == "__main__":
    main("May")