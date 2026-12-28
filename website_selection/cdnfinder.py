"""cdnfinder.py
Nicholas Kernan
Scans the top 1 million websites to select those using certain CDNs
"""

import json
import time
import urllib
import requests
import urllib3
from bs4 import BeautifulSoup
from requests import ConnectionError, HTTPError, Timeout, TooManyRedirects
import dns
from dns.resolver import Resolver
import sys
import threading

TIMEOUT = 5 #Too long?
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_14_0) " \
             "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/70.0.3538.77 Safari/537.36"

OUTPUT_FILE = "cdnfinder_output.json"

with open("providers.json", 'r') as f:
        providers = json.load(fp=f)
    
selected_sites = {key: [] for key in providers.keys()}   
num_threads = 0

def get_domains(domains_file): 
    """Creates a list of all the domains"""
    with open(domains_file, 'r') as f:
        return [line.strip() for line in f.readlines()]
    
def download_page(url_preferences): 
    """Tries all url_preferences, returning the page html when finding a successful one"""
    try:
        response = requests.get(url_preferences[0], timeout=TIMEOUT, verify=False, headers={'User-Agent': USER_AGENT})
        string_response = response.text
        return string_response, None
    except Exception as e:
        if len(url_preferences) == 1 or isinstance(e, Timeout):
            return None, e
        else:
            return download_page(url_preferences[1:])
        
def extract_domains_from_html(html): 
    """Looks through the page html to return linked webpage domains"""
    soup = BeautifulSoup(html, features="html.parser")

    def extract_domain(uri):
        return urllib.parse.urlsplit(uri).netloc.split('\\')[0]

    valid_protocols = {'http', 'https', ''}

    domains_href = {extract_domain(tag.attrs['href']) for tag
                    in soup.findAll(lambda tag: tag.name == 'link' and 'href' in tag.attrs and
                                                urllib.parse.urlsplit(tag.attrs['href']).scheme in valid_protocols)}
    domains_src = {extract_domain(tag.attrs['src']) for tag
                   in soup.findAll(lambda tag: 'src' in tag.attrs)}

    return (domains_src | domains_href) - {''}


def scan_domain(domain): 
    """Calls the above methods to return a set of linked domains"""
    #urls = [f'http://{domain}/',
     #       f'http://www.{domain}/',
      #      f'https://{domain}/',
       #     f'https://www.{domain}/']

    urls = [f'https://{domain}/',
            f'https://www.{domain}/']  #Should make sure it supports https for handshake?

    page_html, error = download_page(urls)

    #print("scanning", domain)
    if error is None:
        try:
            domains = set(extract_domains_from_html(page_html))
            return domains
        except Exception as e:
            print(e)
    #print(error)
    return set()
        
def resolve_cnames(domain, resolver): 
    """Resolves "domain", returning all cname type records if any"""
    try:
        response = resolver.resolve(domain)
        cnames = []
        for answer in response.response.answer:
            if answer.rdtype == dns.rdatatype.CNAME:
                cnames.append(answer.to_text().split("CNAME ")[1])
        return cnames
    except Exception as e:
        #print(f'Error for domain "{domain}": {str(e)}')
        return []
    
def find_provider(domain, providers): 
    """Checks if the domain belongs to any of the CDN's in providers, by matching suffixes"""
    for key in providers.keys():
        for provider_suffix in providers[key]["suffixes"]:
            #We want it to match even if domain has an extra . at the end
            if domain.endswith(provider_suffix) or domain[:-1].endswith(provider_suffix):
                return key
    return None

def find_provider_cname(domain, resolver, providers): 
    """Sees if there are any matching providers in the domain's cnames"""
    cnames = resolve_cnames(domain, resolver)
    if cnames is not None:
        for cname in cnames:
            provider = find_provider(cname, providers)
            if provider is not None:
                return provider, cname
    return None, None 

def trim_domain(domain): 
    """Extracts the main domain, for example grabs "google" from "maps.google.com" """
    last_dot = domain.rfind(".")
    if domain.count(".") <= 1:
        return domain[:last_dot]
    second_last_dot = domain.rfind(".",0,last_dot)+1
    return domain[second_last_dot:last_dot] 

def check_completion(selected_sites, providers): 
    """Sees if we have reached the desired counts of websites for all CDNs"""
    for key in selected_sites.keys():
        if len(selected_sites[key]) < providers[key]["desired_count"]:
            return False
    return True

def redundant_domain(domain, selected_sites): 
    """Checks if we have already selected the same domain, e.g. we don't want to pick "google.com" and "maps.google.com" """
    trimmed_domain = trim_domain(domain)
    for website_lists in selected_sites.values():
        for previously_selected in website_lists:
            trimmed_prev_domain = trim_domain(previously_selected[0])
            if trimmed_prev_domain in domain or trimmed_domain in previously_selected[0]:
                return True
    return False

def verify_AAAA(domain, resolver):
    """We want the site to support both A and AAAA records. This verifies that it can resolve to an AAAA record."""
    try:
        response = resolver.resolve(domain, 'AAAA')
        return True
    except Exception as e:
        return False


def main_thread(domain, lock):
    linked_domains = scan_domain(domain)
    linked_domains.add(domain) #Sometimes the domain itself will have cnames, so we check it too
    
    trimmed_domain = trim_domain(domain)
   
    for linked_domain in linked_domains:     
        if linked_domain.find(trimmed_domain) == -1:
            continue
        provider,cname = find_provider_cname(linked_domain, resolver, providers)
        if provider is not None:
            lock.acquire()
            global selected_sites  
            if verify_AAAA(cname, resolver) and len(selected_sites[provider]) < providers[provider]["desired_count"]:              
                selected_sites[provider].append((domain,linked_domain,cname, website_rank))     
            lock.release()
            break
    


if(__name__ == "__main__"): #Main loop, iterates through the million domains until finding the desired sites
    t0 = time.time()
    

    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    all_domains = get_domains("majestic_million.txt")
    
    resolver = Resolver(configure=False)
    resolver.nameservers = ['8.8.8.8']
    resolver.timeout = 30
    resolver.lifetime = 30

    if len(sys.argv) > 1:
        website_rank = int(sys.argv[1])
    else:
        website_rank = 0

    print("Finding websites with your requested CDNs. This may take a while.")
    print("Updates will be printed every 100 domains.")

    lock = threading.Lock()

    while check_completion(selected_sites,providers) == False and website_rank < 1000000: 
        website_rank += 1 
        domain = all_domains[website_rank - 1]            
        if website_rank % 100 == 1: #Prints occasional results to check that it is on track
            print("Examining",domain," rank: ",website_rank)   
            print(selected_sites)
            print("Number of threads:", threading.active_count())
        if redundant_domain(domain, selected_sites):
            continue
        
        while threading.active_count() > 100:
            print("Threads",threading.active_count())
            print("Sleeping until less than 100")
            time.sleep(10)

        thread = threading.Thread(target=main_thread, args=(domain, lock))
        thread.start()
        
    t1 = time.time()
    runtime = t1 - t0
    print(f'Runtime: {runtime} seconds.')
    print(selected_sites)
    
    with open(OUTPUT_FILE, "w") as f:
        json.dump(selected_sites, f)