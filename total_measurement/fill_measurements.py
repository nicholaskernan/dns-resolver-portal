"""total_measurement.py
Nicholas Kernan
Uses the probes and websites selected from previous scripts to schedule large-scale DNS and SSL measurements.
Every probe involved should produce 7 results (4 DNS, 3 SSL) for us every 4.4 minutes over the course of 2 days.

Make sure there is a logs folder and a logs/progress.txt file.
"""

from curses import ERR
import ipaddress
import json
import time
import threading

from ipaddress import ip_address
from datetime import datetime, timedelta
from ripe.atlas.cousteau import (
  Sslcert,
  Dns,
  AtlasSource,
  AtlasCreateRequest,
  AtlasResultsRequest,
  Measurement,
  AtlasStream
)
from ripe.atlas.sagan import DnsResult


#An Atlas API key is required to create measurements. For security purposes, mine is not shown.
ATLAS_API_KEY = open('atlas_key.txt').readline()[:-1]
SSL_MEASUREMENT_IDS = {}
DNS_MEASUREMENT_IDS = {}
CURRENT_DNS_MEASUREMENTS = {}

PROBE_REACTION_TIMES = {}

PROGRESS_STRING = ""

ERRORS = 0

with open('isp_probes/isp_probes_and_resolvers.json', 'r') as f:
    ISP_RESOLVERS = json.load(fp=f)

class probe_list:
    def __init__(self, string, count):
        self.string = string
        self.num = count

def split_probes(probes, slice=50):
    probe_lists = []
    index = 0
    while index < len(probes):
        slice = min(slice, len(probes) - index)
        probe_str = ", ".join(probes[index: index + slice])
        index += slice
        probe_lists.append(probe_list(probe_str, slice))
    return probe_lists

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
    if not is_success:
        global PROGRESS_STRING
        PROGRESS_STRING += str(response) + "\n"
    return is_success, response

def make_ssl_measurement(edge_server_address, probe_id, msm_id, desc):
    #Note: msm_id only used for recording times
    version = ip_address(edge_server_address).version
    
    ssl = Sslcert(af=version, target=edge_server_address, description=desc, 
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

    if msm_id in PROBE_REACTION_TIMES.keys():
        PROBE_REACTION_TIMES[msm_id][probe_id]['Requested time'].append(t1)
        PROBE_REACTION_TIMES[msm_id][probe_id]['Created time'].append(datetime.now().timestamp())
    
    if not is_success:
        global PROGRESS_STRING
        PROGRESS_STRING += str(response) + "\n"
    return is_success, response


def get_index(result, msm_id, probe_id):
    msm = CURRENT_DNS_MEASUREMENTS[msm_id]
    if msm.target is not None:
        return 0, None
    
    version = str(msm.protocol)

    #print("Is ISP resolver")
    if 'resultset' not in result:
        return -1, None
    for i in range(len(result['resultset'])):
        if 'dst_addr' not in result['resultset'][i]:
            continue

        addr_list = {item[0]:item[1] for item in ISP_RESOLVERS[str(probe_id)][version]}
        if result['resultset'][i]['dst_addr'] in addr_list.keys():
            #print('using resolver: ', result['resultset'][i]['dst_addr'])
            return i, addr_list[result['resultset'][i]['dst_addr']]
    return -1, None


def ssl_thread(result):
  
      
    dns_result = DnsResult(result)
    probe_id = dns_result.probe_id
    msm_id = dns_result.measurement_id

    try:
        PROBE_REACTION_TIMES[msm_id][probe_id]['Thread start time:'] = datetime.now().timestamp()
    except KeyError:
        return

    index, known_server_match = get_index(result, msm_id, probe_id)

    if index == -1:
        return

    if(dns_result.responses is None or len(dns_result.responses) < 1):
        return

    if(dns_result.responses[index].abuf is None or 
        dns_result.responses[index].abuf.raw_data['HEADER']['ReturnCode'] != "NOERROR"):
        return

    description = f'DNS research | 1 probe: {probe_id} | dns_id: {msm_id}'
    if index > 0:
        description += f' | Known server match: {known_server_match}'

    for answer in dns_result.responses[index].abuf.answers:
        if answer.type == "A" or answer.type == "AAAA":            
            try:
                PROBE_REACTION_TIMES[msm_id][probe_id]['Method call time:'] = []
                PROBE_REACTION_TIMES[msm_id][probe_id]['Requested time'] = []
                PROBE_REACTION_TIMES[msm_id][probe_id]['Created time'] = []
                PROBE_REACTION_TIMES[msm_id][probe_id]['Backoffs'] = [0, 0, 0]
            except KeyError:
                return

            for x in range(3):             

                try:
                    PROBE_REACTION_TIMES[msm_id][probe_id]['Method call time:'].append(datetime.now().timestamp())
                except KeyError:
                    return
                success, ssl_id = make_ssl_measurement(answer.address, probe_id, msm_id, description)
                backoff = 1
                while not success and backoff < 5:
                    try:
                        PROBE_REACTION_TIMES[msm_id][probe_id]['Backoffs'][x] += 1
                    except KeyError:
                        return
                    time.sleep(backoff)
                    backoff = backoff * 2
                    success, ssl_id = make_ssl_measurement(answer.address, probe_id, msm_id, description)

                if not success:
                    global ERRORS
                    ERRORS += 1
                    return
                ssl_id = ssl_id['measurements'][0]    

                try:
                    if x == 0:
                        SSL_MEASUREMENT_IDS[msm_id][probe_id] = [ssl_id]
                    else:
                        SSL_MEASUREMENT_IDS[msm_id][probe_id].append(ssl_id)
                except KeyError:
                    return
            return

def on_result_response(*args):
    msm_id = args[0]['msm_id']
    prb_id = args[0]['prb_id']

    try:
        PROBE_REACTION_TIMES[msm_id][prb_id] = {'DNS completion time:' : args[0]['timestamp'], 
            'Received time:': datetime.now().timestamp()}
    except KeyError:
        return

    #print("Number of threads:",threading.active_count())
    th = threading.Thread(target=ssl_thread, args=(args[0],))
    th.start()

def stream_dns(atlas_stream, msm_id):
    stream_parameters = {"msm": msm_id} #TODO: Count the number of results to make sure you're getting them all
    PROBE_REACTION_TIMES[msm_id] = {"Streaming time:": datetime.now().timestamp()}
    atlas_stream.start_stream(stream_type="result", **stream_parameters) 
    CURRENT_DNS_MEASUREMENTS[msm_id] = Measurement(id=msm_id)
    atlas_stream.timeout(seconds=4*60)
    CURRENT_DNS_MEASUREMENTS.pop(msm_id)


def make_measurement_sets(website, resolver, probes, atlas_stream):
    DNS_MEASUREMENT_IDS[website][resolver] = {}

    if 'local' in resolver: 
        ip_version = int(resolver[-1])
    else:
        ip_version = ip_address(resolver).version

    probe_lists = split_probes(probes)

    def make_four_measurements(index, pr_list):
        for x in range(4):
            success, dns_id = make_dns_measurement(website, pr_list, resolver, ip_version)
            backoff = 30
            while not success and backoff < 300:
                time.sleep(backoff)
                backoff *= 2
                success, dns_id = make_dns_measurement(website, pr_list, resolver, ip_version)
            if backoff > 300:
                return
            dns_id = dns_id['measurements'][0]

            if x == 1:
                SSL_MEASUREMENT_IDS[dns_id] = {}
                th = threading.Thread(target=stream_dns, args=(atlas_stream, dns_id))
                th.start()          
            if x == 0:
                DNS_MEASUREMENT_IDS[website][resolver][index] = [dns_id]
                time.sleep(15)
            else:
                DNS_MEASUREMENT_IDS[website][resolver][index].append(dns_id)
        
    global ERRORS
    global PROGRESS_STRING
    PROGRESS_STRING += "resolver: " + resolver + "\n" 

    prev_errors = ERRORS
    for i, list in enumerate(probe_lists):
        if ERRORS - prev_errors > 50:
            ERRORS = 0
            PROGRESS_STRING += "Too many errors: main thread stopping for 10 minutes"
            time.sleep(10 * 60)     
        th = threading.Thread(target=make_four_measurements, args=(i, list))
        th.start()
        time.sleep(30)
    ERRORS = 0


def write_dictionaries(website):
    time.sleep(2000)
    global PROGRESS_STRING
    global ERRORS
    PROGRESS_STRING += "writing timestamp" + str(datetime.now()) + "\n"
    PROGRESS_STRING += "ERRORS: " + str(ERRORS)

    mini_dict = DNS_MEASUREMENT_IDS[website]
    with open('logs/dns_measurement_ids_' + website + ".json", 'w') as f:
        json.dump(mini_dict, fp=f) 
    del DNS_MEASUREMENT_IDS[website]

    ids = []
    for resolver in mini_dict.keys():
        for list in mini_dict[resolver].keys():
            ids.append(mini_dict[resolver][list][1])

    ssl_dict = {}
    reaction_dict = {}
    for id in ids: 
        ssl_dict[id] = SSL_MEASUREMENT_IDS[id]
        del SSL_MEASUREMENT_IDS[id]
        reaction_dict[id] = PROBE_REACTION_TIMES[id]
        del PROBE_REACTION_TIMES[id]

    with open('logs/ssl_measurement_ids_' + website + ".json", 'w') as f:
        json.dump(ssl_dict, fp=f)

    with open('logs/probe_reaction_times_' + website + ".json", 'w') as f:
        json.dump(reaction_dict, fp=f)
    with open('logs/progress.txt', 'a') as f:
        f.write(PROGRESS_STRING)
    PROGRESS_STRING = ""

if __name__ == "__main__":

    atlas_stream = AtlasStream()
    atlas_stream.connect()
    channel = "atlas_result"
    atlas_stream.bind_channel(channel, on_result_response)

    print("measurement starting timestamp:",datetime.now().timestamp())
    
    with open('fill-in-measurements.json') as f:
        measurements = json.load(f)

    print("websites", measurements.keys())

    web_count = 0
    for website in measurements.keys():
        DNS_MEASUREMENT_IDS[website] = {}
        PROGRESS_STRING += f'making measurements for {website}\n'

        for resolver in measurements[website].keys():
            make_measurement_sets(website, resolver, measurements[website][resolver], atlas_stream)                       

        th = threading.Thread(target=write_dictionaries, args=(website,))
        th.start()
        
    time.sleep(2200)
    print("measurement completion timestamp:",datetime.now().timestamp())
    atlas_stream.disconnect()