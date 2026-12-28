"""isp_measurement_parser.py
Nicholas Kernan
Intakes DNS measurements that were made using each probes "list of local resolvers".
Uses Team Cymru's DNS tool to find the ASN and network prefixes for all involved probes
Also finds the ASN for the resolver used by the probe (given in SERVER: line in dig command) 
and the resolver given in the "ns" response 
Outputs such info in a json file for later use.
"""

import ipaddress
import json
import dns

from dns.resolver import Resolver
from ripe.atlas.cousteau import Probe, AtlasResultsRequest
from ripe.atlas.sagan import DnsResult

def reverse_ip_address(ip):
    """Reverses IP addresses in the particular way required by the Cymru DNS lookup
    Examples: The ASN for 94.31.98.47 is found with 47.98.31.94.origin.asn.cymru.com
    And 2a00:6020:15d5:4300:1:4aff:fe50:127c becomes: 
    c.7.2.1.0.5.e.f.f.f.a.4.1.0.0.0.0.0.3.4.5.d.5.1.0.2.0.6.0.0.a.2.origin6.asn.cymru.com
    """
    ip = ipaddress.ip_address(ip)
    if ip.version == 6:
        ip = ip.exploded
        list = ip.split(":")
        new_list = []
        for string in list:
            for char in string:
                new_list.append(char)
        new_list.reverse()
        return True, ".".join(new_list)
    else:
        list = str(ip).split(".")
        list.reverse()
        return False, ".".join(list)
    

def find_asn_network(ip_address, resolver): 
    """Does a cymru lookup to find the ASN and network prefix of an IP address"""
    if ip_address is None:
        return None, None
    is_v6, reversed_address = reverse_ip_address(ip_address)
    if is_v6:
        domain = reversed_address + ".origin6.asn.cymru.com"
    else:
        domain = reversed_address + ".origin.asn.cymru.com"
    try:
        response = resolver.resolve(domain, "TXT") 
        answers = response.response.answer[0].to_text().split("|")  
        ASN = answers[0]
        ASN = ASN[ASN.find("\"")+1:-1]
        
        ASN = [int(asn) for asn in ASN.split(" ")]        
        
        network = answers[1][1:-1]
        return ASN, network
    except Exception as e:
        #print(f'Error for domain "{domain}": {str(e)}')
        return None, None
             
def shares_prefix(v4_network, v6_network, resolver_ip):
    """Checks if the resolver shares the network portion of the probe's IP address, indicating they belong to the same network."""
    if v4_network is None or v6_network is None or resolver_ip is None:
        return False
    resolver_ip = ipaddress.ip_network(resolver_ip)
    if resolver_ip.version == 6:
        v6_network = ipaddress.ip_network(v6_network)
        return resolver_ip.subnet_of(v6_network)
    else:
        v4_network = ipaddress.ip_network(v4_network)
        return resolver_ip.subnet_of(v4_network)

def create_result_dictionary_addresses(msm_ids):
    """Parses the Ripe-Atlas DNS measurement and maintains IP addresses for all probes and resolvers"""
    result_dict = {}
    for id in msm_ids:
        kwargs = {
            "msm_id": id,
        }
        is_success, results = AtlasResultsRequest(**kwargs).create()
        if is_success:
            for result in results:
                prb_id = str(result['prb_id'])
                
                try:
                    probe = Probe(id=int(prb_id))
                    result_dict[str(prb_id)] = {'v4': {'address' : probe.address_v4}, 'v6': {'address' : probe.address_v6}}
                except: #Some probes raise an API exception, making us unable to find their IP addresses
                    result_dict[str(prb_id)] = {'v4': {'address' : None}, 'v6': {'address' : None}}

                dns_result = DnsResult(result)
                for i in range(len(dns_result.responses)):
                    number = f'response {i+1}'
                    result_dict[prb_id][number] = {}
                    response = dns_result.responses[i]
                    
                    if response.abuf is None:
                        continue
                    
                    #The 'dst_addr' field in resultset is equivalent to the 'SERVER' line from a dig command. 
                    #It is the resolver that the probe used to obtain that response. 
                    resultset = result['resultset'][i] 
                    result_dict[prb_id][number]['server'] = {'address' : resultset['dst_addr']}
                                
                    if response.abuf.raw_data['HEADER']['ReturnCode'] != "NOERROR":
                        continue
                    for answer in response.abuf.answers:
                    #The ns answer returned by Akamai indicates a backend resolver which contacted them for the ultimate answer
                        if(answer.data_string[:3] == 'ns '): 
                            result_dict[prb_id][number]['ns'] = {'address' : answer.data_string[3:]}
    return result_dict
        

def add_dictionary_asns(result_dict):
    """Does an ASN lookup of each address obtained earlier and adds it to the dictionary"""
    resolver = Resolver(configure=False)
    resolver.nameservers = ['8.8.8.8']
    resolver.timeout = 30
    resolver.lifetime = 30
    
    for key in result_dict.keys():           
        v4_asn, v4_network = find_asn_network(result_dict[key]['v4']['address'], resolver)
        result_dict[key]['v4']['asn'] = v4_asn
        result_dict[key]['v4']['network'] = v4_network
        
        v6_asn, v6_network = find_asn_network(result_dict[key]['v6']['address'], resolver)
        result_dict[key]['v6']['asn'] = v6_asn    
        result_dict[key]['v6']['network'] = v6_network
        
        for inner_key in result_dict[key].keys():
            if 'response' in inner_key:
                response = result_dict[key][inner_key]
                for resp_key in response.keys():
                    resp_address = response[resp_key]['address']
                    asn, _ = find_asn_network(resp_address, resolver)
                    result_dict[key][inner_key][resp_key]['asn'] = asn
                    prefix_match = shares_prefix(v4_network, v6_network, resp_address)
                    result_dict[key][inner_key][resp_key]['prefix_match'] = prefix_match
                    
    return result_dict

if __name__ == '__main__':

    #These are the measurement ids of DNS measurements for IPv4 and IPv6 I have done previously.
    #Probes used their list of local resolvers and therefore typically received multiple responses
    #The query argument was whoami.ds.akahelp.net, which returns an ns answer with the address of theresolver that contacted it
    with open('isp_measurement_ids.json') as f:
        msm_id_sets = json.load(f)

    for ip_version in msm_id_sets.keys():
        msm_ids = msm_id_sets[ip_version]
        print(f'Obtaining addresses for IP{ip_version}, this may take a while...')
        print("(ignore NOERROR warnings)")
        result_dict = create_result_dictionary_addresses(msm_ids)
        print("Obtaining ASNS...")
        result_dict = add_dictionary_asns(result_dict)
        
        file_string = f'isp_probes_{ip_version}_full_results.json'
        with open(file_string, 'w') as f:
            json.dump(result_dict, fp=f)
        print("done.")