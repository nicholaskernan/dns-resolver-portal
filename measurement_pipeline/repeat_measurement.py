"""total_measurement.py
Nicholas Kernan
Uses the probes and websites selected from previous scripts to schedule large-scale DNS and SSL measurements.
Every probe involved should produce 7 results (4 DNS, 3 SSL) for us every 4.4 minutes over the course of 2 days.

Make sure there is a logs folder.

Timing: 5 minutes for all probes, 1 resolver.  --> bumping this up to 6 minutes
50 minutes for an entire website. 
1000 minutes for all 20 websites. 
16.6 hours --> 19.92

Credits: 20 credits * 20 websites * 10 resolvers * 100 probes * (4 DNS + 3 SSL) 
= 2,800,000


20 * 25 * 10 * 428 * (4 + 3) = 14,980,000
20 * 20 * 10 * 428 * (4 + 3) = 11,984,000

"""

import json
import time
import threading
import sys

from datetime import datetime, timedelta
from ripe.atlas.cousteau import (
  Sslcert,
  Dns,
  AtlasSource,
  AtlasCreateRequest,
  AtlasStream
)
from ripe.atlas.sagan import DnsResult
from emails import send_email, NOTIFY_ADDRESS
import random

WEBSITE_INPUT_FILE = "websites.json"

#An Atlas API key is required to create measurements. For security purposes, mine is not shown.
ATLAS_API_KEY = open('../atlas_key.txt').readline()[:-1]
SSL_MEASUREMENT_IDS = {}
DNS_MEASUREMENT_IDS = {}
CURRENT_DNS_MEASUREMENTS = {}

TARGET_SSL = None
ISP_RESOLVERS = None

SSL_TIMER = None

def get_isp_resolvers(prev_month):
    global ISP_RESOLVERS, TARGET_SSL
    with open(f'{prev_month}/next_isp_probes/isp_probes_and_resolvers.json', 'r') as f:
        ISP_RESOLVERS = json.load(fp=f)
    TARGET_SSL = len(ISP_RESOLVERS) * 10 * 3 #Number of probes * number of resolvers * 3
    #TARGET_SSL = 2 * 2 * 3

class probe_list:
    def __init__(self, string, count):
        self.string = string
        self.num = count

class SSLError(Exception):
    pass

def get_probes(max=5000, slice=50):
    probe_lists = []

    probes = list(ISP_RESOLVERS.keys())
    max = min(max, len(probes))
    slice = min(max, slice)

    index = 0
    while index < max:
        if index + slice > max:
            slice = max - index

        probe_string = ", ".join(probes[index:index + slice])
        probe_lists.append(probe_list(probe_string, slice))
        index += slice
    return probe_lists

def get_websites(month):
    with open(WEBSITE_INPUT_FILE) as f:
        websites = json.load(fp=f)
    sites = []
    for key in websites:
        for site in websites[key]:
            try:
                with open(f'{month}/msm_ids/stats/' + site + ".json", 'r') as f:
                    stats = json.load(fp=f)
                    if stats["Success rate"] >= .5:
                        continue
            except FileNotFoundError:
                pass
            sites.append(site)
    return sites

def make_dns_measurement(website, probe_list, resolver, ip_version):
    query = 'A' if ip_version == 4 else'AAAA'
    
    dns = [Dns(af=ip_version,target=resolver, description=f'DNS research | target:{resolver} | website:{website}', 
    query_class = "IN", query_type = query, query_argument = website,tags = ["dns", "cname"], 
    protocol="UDP", set_rd_bit = True, retry = 2)]

    if "local" in resolver:
        dns[0].target = None
        dns[0].add_option(use_probe_resolver = True)
    
    source = AtlasSource(type="probes", value=probe_list.string, requested=probe_list.num)

    atlas_request = AtlasCreateRequest(
        key=ATLAS_API_KEY,
        measurements=dns,
        sources=[source],
        is_oneoff=True
    )
    
    (is_success, response) = atlas_request.create()     
    
    print(is_success, response)
    return is_success, response

def make_ssl_measurement(edge_server_address, ip_version, probe_id, desc):
    
    ssl = Sslcert(af=ip_version, target=edge_server_address, description=desc, 
    tags = ["ssl", "cname"])

    source = AtlasSource(type="probes", value=probe_id, requested=1)

    atlas_request = AtlasCreateRequest(
        key=ATLAS_API_KEY,
        measurements=[ssl],
        sources=[source],
        is_oneoff=True
    )
    
    t1 = datetime.now().timestamp()
    (is_success, response) = atlas_request.create()
    
    if not is_success:
        print(is_success, response)

    #print("ssl", is_success, response)
    return is_success, response


def get_index(result, resolver, ip_version, probe_id):
    if "local" not in resolver:
        return 0, None
    if 'resultset' not in result:
        print("No resultset.")
        return -1, None
    
    for i in range(len(result['resultset'])):
        if 'dst_addr' not in result['resultset'][i]:
            continue
        
        addr_list = {item[0]:item[1] for item in ISP_RESOLVERS[str(probe_id)][str(ip_version)]}
        if result['resultset'][i]['dst_addr'] in addr_list.keys():
            #print('using resolver: ', result['resultset'][i]['dst_addr'])
            return i, addr_list[result['resultset'][i]['dst_addr']]
    print("No ISP resolvers used.")
    return -1, None


def ssl_thread(result): 
    dns_result = DnsResult(result)
    probe_id = dns_result.probe_id
    msm_id = dns_result.measurement_id
    try:
        resolver = CURRENT_DNS_MEASUREMENTS[msm_id]["resolver"]
        ip_version = CURRENT_DNS_MEASUREMENTS[msm_id]["ip_version"]
        index, known_server_match = get_index(result, resolver, ip_version, probe_id)
    except KeyError:
        print("Version dictionary gone.")
        return 
    
    if index == -1:
        return

    if(dns_result.responses is None or len(dns_result.responses) < 1):
        return

    if(dns_result.responses[index].abuf is None or 
        dns_result.responses[index].abuf.raw_data['HEADER']['ReturnCode'] != "NOERROR"):
        return

    description = f'DNS research | 1 probe: {probe_id} | dns_id: {msm_id}'
    if known_server_match is not None:
        description += f'| Known server match: {known_server_match}'

    for answer in dns_result.responses[index].abuf.answers:
        if answer.type == "A" or answer.type == "AAAA":            
            for x in range(3):             
                success, ssl_id = make_ssl_measurement(answer.address, ip_version, probe_id, description)
                backoff = 1
                while not success and backoff < 5:
                    time.sleep(backoff)
                    backoff = backoff * 2
                    success, ssl_id = make_ssl_measurement(answer.address, ip_version, probe_id, description)

                if not success:
                    return
                ssl_id = ssl_id['measurements'][0]    

                try:
                    if x == 0:
                        SSL_MEASUREMENT_IDS[msm_id][probe_id] = [ssl_id]
                    else:
                        SSL_MEASUREMENT_IDS[msm_id][probe_id].append(ssl_id)
                except KeyError:
                    print("KeyError: SSL deletion too early")
                    return
            global SSL_TIMER
            SSL_TIMER = datetime.now()
            return

def on_result_response(*args):
    #print("Number of threads:",threading.active_count())
    th = threading.Thread(target=ssl_thread, args=(args[0],))
    th.start()

def stream_dns(atlas_stream, msm_id):
    stream_parameters = {"msm": msm_id} #TODO: Count the number of results to make sure you're getting them all
    atlas_stream.start_stream(stream_type="result", **stream_parameters) 
    atlas_stream.timeout(seconds=4*60) 
    CURRENT_DNS_MEASUREMENTS.pop(msm_id)

def make_measurement_sets(website, probe_list, resolver, ip_version, atlas_stream):
    DNS_MEASUREMENT_IDS[website][resolver] = {}

    def make_four_measurements(index, pr_list):
        for x in range(4):
            success, dns_id = make_dns_measurement(website, pr_list, resolver, ip_version)
            if not success:
                time.sleep(30)
                success, dns_id = make_dns_measurement(website, pr_list, resolver, ip_version)
                if not success:
                    return

            dns_id = dns_id['measurements'][0]

            if x == 1:
                SSL_MEASUREMENT_IDS[dns_id] = {}
                CURRENT_DNS_MEASUREMENTS[dns_id] = {"resolver" : resolver, "ip_version" : ip_version}
                th = threading.Thread(target=stream_dns, args=(atlas_stream, dns_id))
                th.start()          
            if x == 0:
                DNS_MEASUREMENT_IDS[website][resolver][index] = [dns_id]
                time.sleep(15)
            else:
                DNS_MEASUREMENT_IDS[website][resolver][index].append(dns_id)
        

    for i, list in enumerate(probe_list):
        th = threading.Thread(target=make_four_measurements, args=(i, list))
        th.start()
        time.sleep(360 / len(probe_list))

def write_dictionaries(website, month, atlas_stream):
    mini_dict = DNS_MEASUREMENT_IDS[website]
    with open(f'{month}/msm_ids/dns/' + website + ".json", 'w') as f:
        json.dump(mini_dict, fp=f) 
    del DNS_MEASUREMENT_IDS[website]

    ids = []
    for resolver in mini_dict.keys():
        for list in mini_dict[resolver].keys():
            ids.append(mini_dict[resolver][list][1])

    ssl_dict = {}
    total_ssl = 0
    for id in ids: 
        ssl_dict[id] = SSL_MEASUREMENT_IDS[id]
        if ssl_dict[id]:
            for probe_id in ssl_dict[id].keys():
                total_ssl += len(SSL_MEASUREMENT_IDS[id][probe_id])
        del SSL_MEASUREMENT_IDS[id]

    success_rate = total_ssl / TARGET_SSL
    with open(f'{month}/msm_ids/stats/' + website + ".json", 'w') as f:
        stats = {"Total SSL": total_ssl, "Target SSL": TARGET_SSL, "Success rate": success_rate}
        json.dump(stats, fp=f)
        send_email("DNS Research", website + str(stats), NOTIFY_ADDRESS)
    with open(f'{month}/msm_ids/ssl/' + website + ".json", 'w') as f:
        json.dump(ssl_dict, fp=f)

    if success_rate < .5:
        atlas_stream.disconnect()
        print("SSL Success rate too low, quitting")
        raise SSLError("SSL Success rate too low, quitting")

def make_stream():
    atlas_stream = AtlasStream()
    atlas_stream.connect()
    channel = "atlas_result"
    atlas_stream.bind_channel(channel, on_result_response)
    return atlas_stream

def main(month, prev_month):
    #public_resolvers = [(4, "Google", "8.8.8.8"), (6, "ISP", "local-6")]

    global SSL_TIMER
    SSL_TIMER = datetime.now()

    public_resolvers = [(4, "Google", "8.8.8.8"), (6, "Google", "2001:4860:4860::8888"), (4, "Cloudflare", "1.1.1.1"), 
    (6, "Cloudflare", "2606:4700:4700::1111"), (4, "OpenDNS", "208.67.222.222"), (6, "OpenDNS", "2620:119:35::35"), 
    (4, "Quad9", "9.9.9.9"),  (6, "Quad9", "2620:fe::fe"), (4, "ISP", "local-4"), (6, "ISP", "local-6")] 

    get_isp_resolvers(prev_month)

    websites = get_websites(month)
    
    print(websites, "length", len(websites))
    print(public_resolvers)

    print("Probes")
    probes = get_probes() 
    for probe in probes:
        print(probe.string, probe.num)

    print("measurement starting timestamp:",datetime.now().timestamp())

    count = 0
    atlas_stream = make_stream()
    for website in websites:
        print(website)
        send_email("DNS Research", f"Starting measurements for {website}", NOTIFY_ADDRESS)
        count += 1
        if count % 10 == 0:
            atlas_stream.disconnect()
            print("recreating stream")
            time.sleep(60)
            atlas_stream = make_stream()
            
        DNS_MEASUREMENT_IDS[website] = {}
        for resolver in public_resolvers:       
            if datetime.now() - SSL_TIMER > timedelta(minutes=10):
                atlas_stream.disconnect()
                print("More than 10 minutes without SSL, quitting")
                try:
                    write_dictionaries(website,month, atlas_stream)
                    raise SSLError("More than 10 minutes without SSL, quitting")
                except SSLError:
                    raise SSLError("More than 10 minutes without SSL, quitting")

            make_measurement_sets(website, probes, resolver[2], resolver[0], atlas_stream)                       

        time.sleep(4*60)
        write_dictionaries(website,month, atlas_stream)

    atlas_stream.disconnect() 
    print("measurement completion timestamp:",datetime.now().timestamp())
    
if __name__ == "__main__":
    print("main")