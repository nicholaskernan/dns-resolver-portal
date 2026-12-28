from ripe.atlas.cousteau import Probe, ProbeRequest

from math import radians, cos, sin, asin, sqrt
import math

class probe():
    def __init__(self, probe_id, longitude, latitude):
        self.id = probe_id
        self.long = longitude
        self.lat = latitude
    def distance(self, other):
        lat_diff = abs(self.lat - other.lat) 
        long_diff = abs(self.long - other.long)
        return ((lat_diff ** 2) + (long_diff ** 2)) ** .5
    def great_circle_distance(self, other):
         # convert decimal degrees to radians 
        lon1, lat1, lon2, lat2 = map(radians, [self.long, self.lat, other.long, other.lat])
        # haversine formula 
        dlon = lon2 - lon1 
        dlat = lat2 - lat1 
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a)) 
        # Radius of earth in kilometers is 6371
        km = 6371* c
        return km

probe_list = []

versions = {"anchor":[],"v4":[],"v3":[]}

for version in versions.keys():
    tags = "system-ipv4-works,system-ipv6-works,system-resolves-a-correctly,system-resolves-aaaa-correctly,"
    filters = {"tags" : tags + "system-" + version, "status" : "1"} #Grabs probes that are dual-stack and connected
    probes = ProbeRequest(**filters)  
    for pr in probes:
        if(pr["geometry"] != None):
            coordinates = pr["geometry"]["coordinates"]
            probe_list.append(probe(pr["id"],coordinates[0],coordinates[1]))
    print("Number of " + version + ":", probes.total_count)

selected = [probe_list[0]]
while len(selected) < 200:
    max_min_dist = 0
    best_probe = None
    for pr in probe_list:
        min_dist = math.inf
        for picked in selected:
            dist = picked.great_circle_distance(pr)
            if(dist < min_dist):
                min_dist = dist
        if(min_dist > max_min_dist):
            max_min_dist = min_dist
            best_probe = pr
    selected.append(best_probe)
    probe_list.remove(best_probe) #Not efficient?
    
for pr in selected:
    print('addMarker(' + str(pr.lat) + "," + str(pr.long) + ")")