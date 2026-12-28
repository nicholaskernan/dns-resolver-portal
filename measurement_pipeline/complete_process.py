# Runs the monthly measurement, analysis and graph steps on the measurement server.

from datetime import datetime, timedelta
import time
import calendar
import os
import sys

import repeat_measurement
import save_results
import cdn_setup
import get_cdf_data
import make_cdfs

import isp_probes.make_measurements, isp_probes.isp_measurement_parser, isp_probes.isp_probe_finder
from emails import send_email, NOTIFY_ADDRESS

def make_folders(month):
    os.makedirs(f"{month}/msm_ids/dns")
    os.makedirs(f"{month}/msm_ids/ssl")
    os.makedirs(f"{month}/msm_ids/stats")
    os.makedirs(f"{month}/results/dns")
    os.makedirs(f"{month}/results/ssl")
    
    for region in ["Global", "Africa", "Asia", "Europe", "N. America", "Oceania", "S. America"]:
        for ip_verison in ["IPv4", "IPv6", "Dual-stack"]:
            os.makedirs(f"{month}/images/{region}/{ip_verison}")
    
    os.makedirs(f"{month}/next_isp_probes")
    for provider in ["akamai", "cloudflare", "edgecast", "fastly"]:
        os.makedirs(f"{month}/analysis/{provider}")       

def is_completed(month):
    return len(repeat_measurement.get_websites(month)) == 0


def main():
    while(True):
        date = datetime.now()
        month = calendar.month_name[date.month] + "_" + str(date.year)

        if date.month == 1:
            prev_month = calendar.month_name[12] + "_" + str(date.year - 1)
        else:
            prev_month = calendar.month_name[date.month - 1] + "_" + str(date.year)

        if date.day >= 27 and not os.path.exists(f"{month}/next_isp_probes/isp_probes_and_resolvers.json"):
            print("Refreshing ISP resolvers for", month)
            send_email("DNS Research", f"Refreshing ISP resolvers for {month}", NOTIFY_ADDRESS)
            try:
                isp_probes.make_measurements.main(month)
                time.sleep(60*60*8)
                isp_probes.isp_measurement_parser.main(month)
                isp_probes.isp_probe_finder.main(month, prev_month)
            except BaseException as e: 
                send_email("DNS Research", str(e), NOTIFY_ADDRESS)
                sys.exit("unexpected error, quitting")
            send_email("DNS Research", f"Finished refreshing ISP resolvers for {month}", NOTIFY_ADDRESS) 

        try:
            make_folders(month)
        except FileExistsError:       
            if(is_completed(month)): 
                time.sleep(60 * 60) #Sleep for an hour 
                continue 
            
        print("\n\n\n\n\n Starting measurements for", month)

        completed = False
        fails = 0
        while not completed and fails <= 2:
            try:
                send_email("DNS Research", f"Starting {month} measurements", NOTIFY_ADDRESS)
                repeat_measurement.main(month, prev_month)
                completed = True
            except repeat_measurement.SSLError as e:
                send_email("DNS Research", str(e), NOTIFY_ADDRESS)
                fails += 1
                time.sleep(60 * 60 * 2)
            except BaseException as e:
                send_email("DNS Research", "Unexpected error: " + str(e), NOTIFY_ADDRESS)
                sys.exit(0)
        
        if fails >= 2 or not is_completed(month):
            send_email("DNS Research", "Main program quitting", NOTIFY_ADDRESS)
            sys.exit("Main program quitting.")

        send_email("DNS Research", f"Finished {month} measurements", NOTIFY_ADDRESS)
        time.sleep(60 * 60 * 24)
        save_results.main(month, prev_month)
        cdn_setup.main(month)
        get_cdf_data.main(month)
        make_cdfs.main(month)
        send_email("DNS Research", f"Finished {month} cdfs", NOTIFY_ADDRESS)
    
if __name__ == "__main__":
    main()