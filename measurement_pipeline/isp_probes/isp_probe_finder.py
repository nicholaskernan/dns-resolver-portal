"""isp_probe_finder.py
Nicholas Kernan
Finds ISP Probes by using the output of isp_measurement_parser.py
An ISP Probe is one which uses a ISP resolver as one of its default resolvers. 
We infer that this is the case if the ASN of the probe matches that of a resolver it used. 
For each ISP probe, we try to find all IPv4 and IPv6 resolver addresses for use in later measurements. 
"""

import json
from ipaddress import ip_address

def shares_asn(v4_asns, v6_asns, resolver_asns):
    """Returns True if the resolver asn matches that of the probe.
    Usually the probe has only one ASN, and there is no difference between IPv4 and v6.
    To handle unique cases, returns True if any resolver asn matches any probe asn. 
    """
    if(resolver_asns == None):
        return False
    for asn in resolver_asns:
        if v4_asns is not None and asn in v4_asns:
            return True
        if v6_asns is not None and asn in v6_asns:
            return True
    return False

def get_server_line_matches(isp_probes, result_dict):
    """Scans result_dict and collects all probes with the resolvers they used if they had an asn match."""
    for probe_id in result_dict:
        v4_asn = result_dict[probe_id]['v4']['asn']
        v6_asn = result_dict[probe_id]['v6']['asn']
        for inner_key in result_dict[probe_id]:
            #Iterates through DNS responses received from the akahelp site
            if 'response' in inner_key and len(result_dict[probe_id][inner_key]) > 0:
                server_dict = result_dict[probe_id][inner_key]['server']
                #The 'server address' is the address of the resolver the probe was using
                server_address = server_dict['address']
                version = ip_address(server_address).version
                if shares_asn(v4_asn, v6_asn, server_dict['asn']): #If the ASN matches, add the (probe, resolver) pair                 
                    if probe_id in isp_probes:
                        if version not in isp_probes[probe_id]:
                            #The True indicates that this is a known (probe, resolver) match. 
                            isp_probes[probe_id][version] = [(server_address, True)]
                        elif (server_address, True) not in isp_probes[probe_id][version]:
                            isp_probes[probe_id][version].append((server_address, True))
                    else:
                        isp_probes[probe_id] = {version : [(server_address, True)]}
                elif ip_address(server_address).is_private: 
                    #For private server addresses, we can't determine their ASN. We therefore infer that its ASN matches
                    #that of the probe if there is an ASN match in the ns answer received by Akamai. 
                    #(The ns answer is the address of the server which talked to Akamai)
                    if 'ns' not in result_dict[probe_id][inner_key]:
                        continue
                    ns_dict = result_dict[probe_id][inner_key]['ns']
                    if shares_asn(v4_asn, v6_asn, ns_dict['asn']):
                        if probe_id in isp_probes:
                            if version not in isp_probes[probe_id]:
                                isp_probes[probe_id][version] = [(server_address, False)]
                            elif (server_address, False) not in isp_probes[probe_id][version]: 
                                isp_probes[probe_id][version].append((server_address, False))
                        else:
                            isp_probes[probe_id] = {version: [(server_address, False)]}
    return isp_probes

def remove_single_stack(isp_probes):
    """Only want to keep probes with both IPv4 and IPv6 ISP resolvers."""
    filtered_isp_probes = {}
    for probe_id in isp_probes:
        if (4 in isp_probes[probe_id] and 6 in isp_probes[probe_id]) or ("4" in isp_probes[probe_id] and "6" in isp_probes[probe_id]):
            filtered_isp_probes[probe_id] = isp_probes[probe_id]
    return filtered_isp_probes

def count_ns_matches(isp_probes):
    """Counts the number of probes with only inferred matches (as opposed to known matches)"""
    ns_count = 0
    for probe_id in isp_probes:
        for version in isp_probes[probe_id]:
            ns = True
            for probe in isp_probes[probe_id][version]:
                if probe[1] == True:
                    ns = False
                    break
            if ns:
                ns_count += 1
                break        
    return ns_count

def get_leftovers(isp_probes, prev_month):
    with open(f"{prev_month}/next_isp_probes/isp_probes_and_resolvers.json") as f:
        prev_probes = json.load(fp=f)

    for key in prev_probes:
        if key not in isp_probes:
            isp_probes[key] = prev_probes[key]
    return isp_probes

def main(month, prev_month):

    with open(f"{month}/next_isp_probes/ipv4_results.json", "r") as f:
        v4_results = json.load(f)
    with open(f"{month}/next_isp_probes/ipv6_results.json", "r") as f:
        v6_results = json.load(f)

    isp_probes = {}
    isp_probes = get_server_line_matches(isp_probes, v4_results)
    isp_probes = get_server_line_matches(isp_probes, v6_results)
    isp_probes = get_leftovers(isp_probes, prev_month)
    isp_probes = remove_single_stack(isp_probes)

    print("Total isp probes:", len(isp_probes))
    print("Number of probes with only ns matches:", count_ns_matches(isp_probes))

    with open(f"{month}/next_isp_probes/isp_probes_and_resolvers.json", "w") as f:
        json.dump(isp_probes, fp=f)

if __name__ == "__main__":
    main("July_2022", "June_2022")