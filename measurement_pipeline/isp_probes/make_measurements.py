"""
Credits: 20 credits * 428 probes * 2 ISP versions = 17,120
"""
import json
import time

from datetime import datetime, timedelta
from ripe.atlas.cousteau import (
  Dns, AtlasSource, AtlasCreateRequest
)

#An Atlas API key is required to create measurements. For security purposes, mine is not shown.
ATLAS_API_KEY = open('../atlas_key.txt').readline()[:-1]

class probe_list:
    def __init__(self, string, count):
        self.string = string
        self.num = count

def get_probes():
    with open("isp_probes.txt", "r") as input_file:
        probes = [line.strip() for line in input_file.readlines()]     
        return probe_list(", ".join(probes), len(probes))

def main(month):
    probe_list = get_probes()

    dns_ids = {}
    for ip_version in (4, 6):
        dns = [Dns(af=ip_version,target=None, use_probe_resolver=True, description=f'DNS research - finding ISP resolvers', 
        query_class = "IN", query_type = "TXT", query_argument = f"whoami.ipv{ip_version}.akahelp.net.",tags = ["dns", "akamai"], 
        protocol="UDP", set_rd_bit = True, retry = 2)]

        source = AtlasSource(type="probes", value=probe_list.string, requested=probe_list.num)

        atlas_request = AtlasCreateRequest(
            key=ATLAS_API_KEY,
            measurements=dns,
            sources=[source],
            is_oneoff=True
        )
        
        (is_success, response) = atlas_request.create()     
        print(is_success, response)
        if is_success:
            dns_ids[ip_version] = response['measurements'][0]
            
    with open(f"{month}/next_isp_probes/dns_ids.json", "w") as f:
        json.dump(dns_ids)

if __name__ == "__main__":
    main("July_2022")