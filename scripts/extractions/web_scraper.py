#!/usr/bin/env python3
"""
Advanced Web Scraper with JavaScript Support
Usage: python3 web_scraper.py <url> [options]
"""

import requests
import sys
import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import time
import json
import os

class WebScraper:
    def __init__(self, base_url):
        self.base_url = base_url
        self.domain = urlparse(base_url).netloc
        self.visited_urls = set()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        self.extracted_data = {
            'urls': [],
            'emails': [],
            'phone_numbers': [],
            'forms': [],
            'comments': [],
            'metadata': {},
            'files': []
        }
    
    def is_same_domain(self, url):
        return urlparse(url).netloc == self.domain or urlparse(url).netloc == ''
    
    def extract_emails(self, text):
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        return list(set(emails))
    
    def extract_phone_numbers(self, text):
        phone_patterns = [
            r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',  # US format
            r'\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}'  # International
        ]
        
        phone_numbers = []
        for pattern in phone_patterns:
            matches = re.findall(pattern, text)
            phone_numbers.extend(matches)
        
        return list(set(phone_numbers))
    
    def extract_urls(self, soup, current_url):
        urls = []
        
        # Extract links
        for link in soup.find_all('a', href=True):
            href = link['href']
            full_url = urljoin(current_url, href)
            
            if self.is_same_domain(full_url):
                urls.append(full_url)
        
        # Extract from other elements
        for element in soup.find_all(['link', 'script', 'img'], src=True):
            src = element['src']
            full_url = urljoin(current_url, src)
            urls.append(full_url)
        
        return list(set(urls))
    
    def extract_forms(self, soup, current_url):
        forms = []
        
        for form in soup.find_all('form'):
            form_data = {
                'action': form.get('action', ''),
                'method': form.get('method', 'GET').upper(),
                'inputs': [],
                'url': current_url
            }
            
            # Extract form inputs
            for input_tag in form.find_all(['input', 'textarea', 'select']):
                input_data = {
                    'type': input_tag.get('type', 'text'),
                    'name': input_tag.get('name', ''),
                    'value': input_tag.get('value', ''),
                    'tag': input_tag.name
                }
                form_data['inputs'].append(input_data)
            
            forms.append(form_data)
        
        return forms
    
    def extract_metadata(self, soup):
        metadata = {}
        
        # Meta tags
        for meta in soup.find_all('meta'):
            name = meta.get('name') or meta.get('property')
            content = meta.get('content', '')
            
            if name and content:
                metadata[name] = content
        
        # Title
        title = soup.find('title')
        if title:
            metadata['title'] = title.get_text().strip()
        
        # Scripts
        scripts = [script.get('src', '') for script in soup.find_all('script')]
        metadata['scripts'] = [s for s in scripts if s]
        
        # Stylesheets
        stylesheets = [link.get('href', '') for link in soup.find_all('link', rel='stylesheet')]
        metadata['stylesheets'] = [s for s in stylesheets if s]
        
        return metadata
    
    def extract_comments(self, soup):
        comments = []
        for comment in soup.find_all(string=lambda text: isinstance(text, str) and text.strip().startswith('<!--')):
            comments.append(comment.strip())
        return comments
    
    def scrape_page(self, url):
        if url in self.visited_urls:
            return
        
        self.visited_urls.add(url)
        print(f"[*] Scraping: {url}")
        
        try:
            response = self.session.get(url, timeout=10)
            
            if response.status_code != 200:
                print(f"[-] Failed to fetch {url}: {response.status_code}")
                return
            
            # Parse HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract data
            page_text = soup.get_text()
            
            # Emails
            emails = self.extract_emails(page_text)
            self.extracted_data['emails'].extend(emails)
            
            # Phone numbers
            phone_numbers = self.extract_phone_numbers(page_text)
            self.extracted_data['phone_numbers'].extend(phone_numbers)
            
            # URLs
            urls = self.extract_urls(soup, url)
            self.extracted_data['urls'].extend(urls)
            
            # Forms
            forms = self.extract_forms(soup, url)
            self.extracted_data['forms'].extend(forms)
            
            # Metadata
            metadata = self.extract_metadata(soup)
            self.extracted_data['metadata'][url] = metadata
            
            # Comments
            comments = self.extract_comments(soup)
            self.extracted_data['comments'].extend(comments)
            
            # Find new URLs to visit
            new_urls = [u for u in urls if u not in self.visited_urls]
            return new_urls
            
        except Exception as e:
            print(f"[-] Error scraping {url}: {e}")
            return []
    
    def crawl_website(self, max_depth=2, max_pages=50):
        print(f"[*] Starting web crawl of {self.base_url}")
        print(f"[*] Max depth: {max_depth}, Max pages: {max_pages}")
        
        urls_to_visit = [(self.base_url, 0)]
        pages_scraped = 0
        
        while urls_to_visit and pages_scraped < max_pages:
            current_url, depth = urls_to_visit.pop(0)
            
            if depth > max_depth:
                continue
            
            new_urls = self.scrape_page(current_url)
            pages_scraped += 1
            
            if new_urls:
                for new_url in new_urls:
                    if new_url not in self.visited_urls:
                        urls_to_visit.append((new_url, depth + 1))
            
            time.sleep(0.5)  # Be respectful to the server
        
        print(f"[*] Crawl completed. Scraped {pages_scraped} pages")
    
    def clean_and_deduplicate_data(self):
        # Remove duplicates
        self.extracted_data['emails'] = list(set(self.extracted_data['emails']))
        self.extracted_data['phone_numbers'] = list(set(self.extracted_data['phone_numbers']))
        self.extracted_data['urls'] = list(set(self.extracted_data['urls']))
        self.extracted_data['comments'] = list(set(self.extracted_data['comments']))
    
    def save_results(self, output_dir):
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        timestamp = time.strftime('%Y%m%d_%H%M%S')
        
        # Save emails
        if self.extracted_data['emails']:
            with open(f'{output_dir}/emails_{timestamp}.txt', 'w') as f:
                for email in self.extracted_data['emails']:
                    f.write(f"{email}\n")
        
        # Save phone numbers
        if self.extracted_data['phone_numbers']:
            with open(f'{output_dir}/phone_numbers_{timestamp}.txt', 'w') as f:
                for phone in self.extracted_data['phone_numbers']:
                    f.write(f"{phone}\n")
        
        # Save URLs
        if self.extracted_data['urls']:
            with open(f'{output_dir}/urls_{timestamp}.txt', 'w') as f:
                for url in self.extracted_data['urls']:
                    f.write(f"{url}\n")
        
        # Save forms
        if self.extracted_data['forms']:
            with open(f'{output_dir}/forms_{timestamp}.json', 'w') as f:
                json.dump(self.extracted_data['forms'], f, indent=2)
        
        # Save metadata
        if self.extracted_data['metadata']:
            with open(f'{output_dir}/metadata_{timestamp}.json', 'w') as f:
                json.dump(self.extracted_data['metadata'], f, indent=2)
        
        # Save comments
        if self.extracted_data['comments']:
            with open(f'{output_dir}/comments_{timestamp}.txt', 'w') as f:
                for comment in self.extracted_data['comments']:
                    f.write(f"{comment}\n")
        
        print(f"[*] Results saved to {output_dir}/")
    
    def generate_report(self):
        print("\n" + "="*60)
        print("WEB SCRAPING REPORT")
        print("="*60)
        print(f"Target: {self.base_url}")
        print(f"Scan Date: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Pages Scraped: {len(self.visited_urls)}")
        print("-"*60)
        
        print(f"\nEMAILS FOUND: {len(self.extracted_data['emails'])}")
        for email in self.extracted_data['emails'][:10]:  # Show first 10
            print(f"  - {email}")
        if len(self.extracted_data['emails']) > 10:
            print(f"  ... and {len(self.extracted_data['emails']) - 10} more")
        
        print(f"\nPHONE NUMBERS FOUND: {len(self.extracted_data['phone_numbers'])}")
        for phone in self.extracted_data['phone_numbers'][:10]:
            print(f"  - {phone}")
        if len(self.extracted_data['phone_numbers']) > 10:
            print(f"  ... and {len(self.extracted_data['phone_numbers']) - 10} more")
        
        print(f"\nURLS FOUND: {len(self.extracted_data['urls'])}")
        print(f"FORMS FOUND: {len(self.extracted_data['forms'])}")
        print(f"COMMENTS FOUND: {len(self.extracted_data['comments'])}")
        
        if self.extracted_data['forms']:
            print("\nFORMS DETAILS:")
            for i, form in enumerate(self.extracted_data['forms'], 1):
                print(f"  Form {i}:")
                print(f"    Action: {form.get('action', 'None')}")
                print(f"    Method: {form.get('method', 'GET')}")
                print(f"    URL: {form.get('url', 'Unknown')}")
                print(f"    Inputs: {len(form.get('inputs', []))}")
        
        print("\n" + "="*60)

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 web_scraper.py <url> [output_dir]")
        print("Example: python3 web_scraper.py https://example.com")
        print("Example: python3 web_scraper.py https://example.com ./results")
        sys.exit(1)
    
    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else './scraped_data'
    
    scraper = WebScraper(url)
    
    try:
        # Start scraping
        scraper.crawl_website(max_depth=2, max_pages=20)
        
        # Clean and deduplicate data
        scraper.clean_and_deduplicate_data()
        
        # Generate report
        scraper.generate_report()
        
        # Save results
        scraper.save_results(output_dir)
        
    except KeyboardInterrupt:
        print("\n[*] Scraping interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
