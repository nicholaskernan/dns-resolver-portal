from ripe.atlas.cousteau import AtlasResultsRequest
import os
import json

def successful_measurement(ssl_id):
    kwargs = { "msm_id": ssl_id }
    is_success, results = AtlasResultsRequest(**kwargs).create()

    if is_success:
        if len(results) == 0:
            print("No result.")
        else:
            if 'cert' not in results[0].keys():
                print("no cert.")
            else:
                if not results[0]['cert'][0].startswith('-----BEGIN CERTIFICATE-----'):
                    print("wrong cert.")
                else: 
                    return True
    else:
        print("failed.")  
    return False

start = len('dns_measurement_ids_')
end = - len('.json')


successful_websites = []
nearly_successful = []
for filename in os.listdir('./logs'):
    if 'dns' in filename:
        print(filename)
        file = os.path.join('./logs', filename)
        with open(file) as f:
            dns_ids = json.load(f)
            
        successful_resolvers = 0
        for resolver in dns_ids.keys():
            print(resolver)
            dns_id = dns_ids[resolver]['0'][0]
            successful_probes = 0
            with open('logs/ssl_measurement_ids_' + str(dns_id) + ".json") as f:
                ssl_ids = json.load(f)
                for id in ssl_ids.values():
                    if successful_measurement(id[0]):
                        successful_probes += 1
            if successful_probes > 0:
                successful_resolvers += 1
        if successful_resolvers == 8:
            successful_websites.append(filename[start:end])
            print('website verified.')
        elif successful_resolvers >= 5:
            nearly_successful.append((filename[start:end], successful_resolvers))
        print()