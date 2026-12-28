from operator import ge
import os
import json
from ripe.atlas.cousteau import Probe, AtlasResultsRequest
from ripe.atlas.sagan import DnsResult

import time
import concurrent.futures
import threading

fillins = False

with open('../isp_probes/isp_probes_and_resolvers.json') as f:
    ISP_RESOLVERS = json.load(fp=f)

def get_probes():
    with open('../probe_selection/probe_list.txt', "r") as input_file:
        probes = [line.strip() for line in input_file.readlines()]  
    return probes

def get_isp_probes():
    return ISP_RESOLVERS.keys()

probes = get_probes()
isp_probes = get_isp_probes()
msms = {}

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


def save_msm_results(dns_set, resolver, all_results):
    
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
            

def iterate_dns_file(filename):
    print('saving results for', filename)
    print('number of threads: ', threading.active_count())

    if fillins:
        with open('../fillins/logs/' + filename) as f: 
            dns_ids = json.load(f)
    else:
        with open('../logs/' + filename) as f: 
            dns_ids = json.load(f)

    index = filename.find("dns_measurement_ids_")
    web = filename[index + len("dns_measurement_ids_") : -5]
    
    all_results = {}
    for resolver in dns_ids:
        if fillins:
            active_probes = msms[web][resolver]
        else:
            active_probes = isp_probes if 'local' in resolver else probes 
        all_results[resolver] = {prb_id : [None, None, None, None] for prb_id in active_probes}

        for probe_group in dns_ids[resolver]:
            save_msm_results(dns_ids[resolver][probe_group], resolver, all_results)     
    
    filename = filename.replace("dns_measurement_ids_", "")

    if fillins:
        with open('./fillins/dns_measurements/' + filename, 'w') as f:
            json.dump(all_results, fp=f)
    else:
        with open('./dns_measurements/' + filename, 'w') as f:
            json.dump(all_results, fp=f)
    print("finished with", filename)


if __name__ == "__main__":

    probes = get_probes()
    isp_probes = get_isp_probes()

    #files = ["a1659.dscw10.akamai.net..json", "wildcard-ion.scene7.com.edgekey.net..json", "131826.edgesuite.net..json", "s4-cloudinary-pin.map.fastly.net..json", 
    #"www.prosieben.de-v1.edgekey.net..json", "gdb.rferl.org.edgekey.net..json", "cdn4.thumbrio.edgekey.net..json", "enterprise-5centscdn-http.akamaized.net..json"]
    
    files = []
    for filename in os.listdir('../logs'):
        if 'dns_measurement' in filename:
            files.append(filename)

    print(files)

    with open("./fill-in-measurements.json") as f:
        msms = json.load(f)

    #for file in files:
        #results = iterate_dns_file(file)

    with concurrent.futures.ThreadPoolExecutor() as executor:
        results = executor.map(iterate_dns_file, files)

    #print("sleeping for an hour.")
    #time.sleep(60 * 60)

    print("finished.")