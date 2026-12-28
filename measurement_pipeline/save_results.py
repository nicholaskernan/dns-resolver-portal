from operator import ge
import os
import json
from ripe.atlas.cousteau import Probe, AtlasResultsRequest
from ripe.atlas.sagan import DnsResult

import time
import concurrent.futures
import threading

ISP_RESOLVERS = None
def get_isp_resolvers(prev_month):
    global ISP_RESOLVERS
    with open(f'{prev_month}/next_isp_probes/isp_probes_and_resolvers.json', 'r') as f:
        ISP_RESOLVERS = json.load(fp=f)

def get_probes():
    with open('isp_probes.txt', "r") as input_file:
        probes = [line.strip() for line in input_file.readlines()]  
    return probes

probes = get_probes()
month = None

def get_index(result, resolver, probe_id):
    if 'local' not in resolver:
        return 0, None
    
    version = resolver[-1]

    if 'resultset' not in result:
        return -1, None
    for i in range(len(result['resultset'])):
        if 'dst_addr' not in result['resultset'][i]:
            continue

        addr_list = {item[0]:item[1] for item in ISP_RESOLVERS[str(probe_id)][version]}
        if result['resultset'][i]['dst_addr'] in addr_list.keys():
            return i, addr_list[result['resultset'][i]['dst_addr']]
    return -1, None


def save_dns_results(dns_set, resolver, all_results):
    
    for i, dns_id in enumerate(dns_set):
        kwargs = {
                "msm_id": dns_id,
            }
        is_success, results = AtlasResultsRequest(**kwargs).create()

        if is_success:
            result_string = ""
            for result in results:
                prb_id = str(result['prb_id'])

                index, known_server_match = get_index(result, resolver, prb_id)
                if index == -1:
                    all_results[resolver][prb_id][i] = "ISP resolver not found"
                    continue
                resultset = result
                if 'resultset' in result.keys():
                    resultset = result['resultset'][index]
                    timestamp = resultset['time']
                else:
                    timestamp = resultset['timestamp']
                
                if 'error' in resultset:
                    all_results[resolver][prb_id][i] = str(resultset['error'])
                    continue
                response_time = resultset['result']['rt']                               
                dns_result = DnsResult(result)
                response = dns_result.responses[index]

                if response.abuf is None:
                    all_results[resolver][prb_id][i] = "No DNS response"
                    continue

                server_address = resultset['dst_addr']
                code = response.abuf.raw_data['HEADER']['ReturnCode']
                
                if code != "NOERROR":
                    all_results[resolver][prb_id][i] = code
                    continue

                for answer in dns_result.responses[index].abuf.answers:
                    if answer.type == "A" or answer.type == "AAAA": 
                        all_results[resolver][prb_id][i] = (code, server_address, answer.address, response_time, answer.ttl, timestamp)
                        break
            
def save_ssl_results(ssl_set, resolver, prb_id, all_results):
    
    for i, ssl_id in enumerate(ssl_set):
        kwargs = {
                "msm_id": ssl_id,
            }
        is_success, results = AtlasResultsRequest(**kwargs).create()

        if is_success:
            result_string = ""
            for result in results:
                code = "FAILURE"
                if 'cert' in result and '-----BEGIN CERTIFICATE-----' in result['cert'][0]:
                    code = "SUCCESS"
                try:
                    ttc = result['ttc']
                except KeyError:
                    ttc = None
                try:
                    rt = result['rt']
                except KeyError:
                    rt = None         
                
                all_results[resolver][prb_id][i] = (code, ttc, rt)

def iterate_dns_file(filename):
    print('saving results for', filename)
    print('number of threads: ', threading.active_count())

    with open(f'{month}/msm_ids/dns/' + filename) as f: 
        dns_ids = json.load(f)
    
    all_results = {}
    for resolver in dns_ids:
        all_results[resolver] = {prb_id : [None, None, None, None] for prb_id in probes}

        for probe_group in dns_ids[resolver]:
            save_dns_results(dns_ids[resolver][probe_group], resolver, all_results)     


    with open(f'{month}/results/dns/' + filename, 'w') as f:
        json.dump(all_results, fp=f)
    print("dns: finished with", filename)
    iterate_ssl_file(filename, dns_ids)

def iterate_ssl_file(filename, dns_ids):
    with open(f'{month}/msm_ids/ssl/' + filename) as f: 
        ssl_ids = json.load(f)
    
    all_results = {}
    
    for resolver in dns_ids:
        all_results[resolver] = {prb_id : [None, None, None] for prb_id in probes}
        for probe_group in dns_ids[resolver]:
            msm_id = dns_ids[resolver][probe_group][1]

            ssl_measurements = ssl_ids[str(msm_id)]
            for probe_id in ssl_measurements:
                try:
                    save_ssl_results(ssl_measurements[probe_id], resolver, probe_id, all_results)      
                except Exception:
                    errors += "Exception with " + ssl_measurements[probe_id]  + "\n" 

    with open(f'{month}/results/ssl/' + filename, 'w') as f:
        json.dump(all_results, fp=f)
    print("ssl: finished with", filename)

def main(curr_month, prev_month):
    global month
    month = curr_month

    get_isp_resolvers(prev_month)

    files = []
    for filename in os.listdir(f'{month}/msm_ids/dns'):
        if '.json' in filename:
            files.append(filename)

    with concurrent.futures.ThreadPoolExecutor() as executor:
        results = executor.map(iterate_dns_file, files)

    print("sleeping for an hour.")
    time.sleep(60 * 60)

    print("finished.")

if __name__ == "__main__":
    main("May")