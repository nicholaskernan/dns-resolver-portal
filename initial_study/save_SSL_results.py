from operator import ge
import os
import json
from ripe.atlas.cousteau import Probe, AtlasResultsRequest
from ripe.atlas.sagan import DnsResult

import time
import concurrent.futures
import threading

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

folder = '../logs/'

def save_msm_results(ssl_set, resolver, prb_id, all_results):
    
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
    print("starting", filename)

    errors = ""
    with open(folder + filename) as f:
        dns_ids = json.load(f)

    index = filename.find("dns_measurement_ids_")
    web = filename[index + len("dns_measurement_ids_") : -5]
    
    filename = filename.replace("dns_measurement", "ssl_measurement")
    
    with open(folder + filename) as f:
        ssl_ids = json.load(f)
    
    #print(ssl_ids)
    filename = filename.replace("ssl_measurement_ids_", "")
    
    all_results = {}
    
    for resolver in dns_ids:
        active_probes = isp_probes if 'local' in resolver else probes  
        all_results[resolver] = {prb_id : [None, None, None] for prb_id in active_probes}
        for probe_group in dns_ids[resolver]:
            msm_id = dns_ids[resolver][probe_group][1]

            ssl_measurements = ssl_ids[str(msm_id)]
            for probe_id in ssl_measurements:
                try:
                    save_msm_results(ssl_measurements[probe_id], resolver, probe_id, all_results)      
                except Exception:
                    errors += "Exception with " + ssl_measurements[probe_id]  + "\n" 

    with open('./ssl_measurements/' + filename, 'w') as f:
        json.dump(all_results, fp=f)

    with open(filename + "_errors.txt", 'w') as f:
        f.write(errors)
    print("finished with", filename)


if __name__ == "__main__":

    probes = get_probes()
    isp_probes = get_isp_probes()

    #files = ["a1659.dscw10.akamai.net..json", "wildcard-ion.scene7.com.edgekey.net..json", "131826.edgesuite.net..json", "s4-cloudinary-pin.map.fastly.net..json", 
    #"www.prosieben.de-v1.edgekey.net..json", "gdb.rferl.org.edgekey.net..json", "cdn4.thumbrio.edgekey.net..json", "enterprise-5centscdn-http.akamaized.net..json"]
    
    files = ['cs340.wpc.edgecastcdn.net..json', 'www.renfe.com.edgekey.net..json', 'www.edx.org.cdn.cloudflare.net..json', 'scdn1.wpc.2bb44.systemcdn.net..json', 'akamai.vgc.no.akamaized.net..json', 'san-ion.secure4.scene7.com.edgekey.net..json', 'www1.wdr.de.v1.edgekey.net..json', 'cs510.wpc.edgecastcdn.net..json', 'www.bajajfinserv.in.edgekey.net..json', 'www.newsbomb.gr.edgesuite.net..json', 'cdn.prod.www.manager-magazin.de.edgesuite.net..json', 'a1999.dscg2.akamai.net..json', 'www.propublica.org.cdn.cloudflare.net..json', 'a1992.dscd.akamai.net..json', 'www-gov-uk.map.fastly.net..json', 'www.afpw.af.mil.edgekey.net..json', 'www.fordham.edu.edgekey.net..json', 'media.amazon.map.fastly.net..json', 'san.redcross.org.edgekey.net..json', 'static.nrk.no.edgesuite.net..json', 'scdn1aef6.wpc.c2b63.systemcdn.net..json', 'www.ucsf.edu.cdn.cloudflare.net..json', 'cdn4.thumbrio.edgekey.net..json', 'www.prosieben.de-v1.edgekey.net..json', 'a1659.dscw10.akamai.net..json', '131826.edgesuite.net..json', 's4-cloudinary-pin.map.fastly.net..json', 'gdb.rferl.org.edgekey.net..json', 'enterprise-5centscdn-http.akamaized.net..json', 'wildcard-ion.scene7.com.edgekey.net..json', 'azureedge.mdc.akamaized.net..json', 'www.mfa.gr.edgesuite.net..json', 'www.gsis.gr.edgesuite.net..json', 'res-1.cdn.office.net-c.edgekey.net..json', 'api.anwb.nl.edgesuite.net..json', 'stls.adobe.com-cn.edgesuite.net..json', 'cdn.buienradar.nl.edgesuite.net..json', 'www.ebu.ch.edgekey.net..json', 'douglas.edgekey.net..json', '132934.edgesuite.net..json', 'outer-global-dual.ibmcom-tls12.edgekey.net..json', 'www.rfa.org.edgekey.net..json', 's4-san.cloudinary.com.edgekey.net..json', 'www.geeksforgeeks.org.edgesuite.net..json', 'video.weibocdn.com.edgesuite.net..json', 'ou-resources.sdsu.edu.cdn.cloudflare.net..json', 'scdn1.wpc.81638.systemcdn.net..json']

    #for filename in os.listdir(folder):
        #if 'dns_measurement' in filename:
            #files.append(filename)

    files = ["dns_measurement_ids_" + file for file in files]

    print(files)

    with open("./fill-in-measurements.json") as f:
        msms = json.load(f)

    with concurrent.futures.ThreadPoolExecutor() as executor:
       results = executor.map(iterate_dns_file, files)

    #for file in files:
        #iterate_dns_file(file)

    print("sleeping for a gazillion years.")
    time.sleep(60 * 60 * 60 * 60)

    print("finished.")