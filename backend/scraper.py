import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
import logging
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

logger = logging.getLogger(__name__)

class SocialMediaScraper:
    """Extract business name from social media profiles"""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def get_business_name(self, url):
        """Extract business name from profile URL - UPDATED for better handling"""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()

            # SPECIAL HANDLING: For Instagram, Twitter, etc.
            if 'instagram.com' in domain:
                return self._extract_from_instagram_enhanced(url)
            elif 'facebook.com' in domain:
                return self._extract_from_facebook_enhanced(url)
            elif 'twitter.com' in domain or 'x.com' in domain:
                return self._extract_from_twitter(url)
            elif 'linkedin.com' in domain:
                return self._extract_from_linkedin(url)
            else:
                # For regular websites, extract from URL
                path = parsed.path.strip('/').split('/')
                if path:
                    name = path[-1].replace('-', ' ').replace('_', ' ').replace('.html', '')
                    name = ' '.join(word.capitalize() for word in name.split())
                    if name and len(name) > 2:
                        return name
                return None

        except Exception as e:
            logger.error(f"Error extracting business name: {str(e)}")
            return None

    def _extract_from_instagram_enhanced(self, url):
        """Enhanced Instagram extraction - gets username and searches for website"""
        try:
            # Get username from URL
            username = url.split('/')[-1]
            if not username:
                username = url.split('/')[-2]

            if username:
                # Return username as business name - we'll search for it later
                return username.replace('_', ' ').replace('-', ' ').title()
            return None

        except Exception as e:
            logger.error(f"Instagram extraction error: {str(e)}")
            return None

    def _extract_from_facebook_enhanced(self, url):
        """Enhanced Facebook extraction - gets page name from URL"""
        try:
            # Parse the URL to get the page name
            parsed = urlparse(url)
            path = parsed.path.strip('/')

            # For URLs like: /McDonalds/ or /McDonalds
            if path:
                # Remove trailing slash and split
                path_parts = path.split('/')
                # Get the last meaningful part
                page_name = path_parts[-1] if path_parts else None

                if page_name:
                    # Clean up the name
                    page_name = page_name.replace('-', ' ').replace('_', ' ').title()
                    # Remove common Facebook URL parts
                    if 'people' in page_name.lower() or 'profile' in page_name.lower():
                        return None
                    return page_name

            return None

        except Exception as e:
            logger.error(f"Facebook extraction error: {str(e)}")
            return None

    def _extract_from_twitter(self, url):
        """Extract business name from Twitter/X"""
        try:
            # Get username
            username = url.split('/')[-1]
            if username:
                return username.replace('_', ' ').replace('-', ' ').title()
            return None
        except:
            return None

    def _extract_from_linkedin(self, url):
        """Extract business name from LinkedIn"""
        try:
            # For LinkedIn company pages
            if 'company' in url:
                parts = url.split('/')
                for i, part in enumerate(parts):
                    if part.lower() == 'company' and i + 1 < len(parts):
                        name = parts[i + 1]
                        return name.replace('-', ' ').replace('_', ' ').title()
            return None
        except:
            return None

    def scrape_contact_page(self, website_url):
        """Scrape the contact page of a website with better error handling"""
        try:
            # Try common contact page URLs
            contact_urls = [
                website_url,
                urljoin(website_url, '/contact'),
                urljoin(website_url, '/contact-us'),
                urljoin(website_url, '/about'),
                urljoin(website_url, '/about-us'),
                urljoin(website_url, '/reach-us'),
                urljoin(website_url, '/get-in-touch'),
                urljoin(website_url, '/connect'),
                urljoin(website_url, '/company/contact'),
                urljoin(website_url, '/contact-us/')
            ]

            for url in contact_urls:
                try:
                    logger.info(f"Trying contact page: {url}")
                    response = self.session.get(url, timeout=15, allow_redirects=True)
                    if response.status_code == 200:
                        # Check if the page has content
                        if len(response.text) > 1000:  # Meaningful content
                            logger.info(f"Found contact page: {url}")
                            soup = BeautifulSoup(response.text, 'html.parser')
                            return {
                                'html': response.text,
                                'url': url,
                                'text': soup.get_text(separator=' ', strip=True)
                            }
                except Exception as e:
                    logger.warning(f"Could not load {url}: {str(e)}")
                    continue

            # If no contact page found, try to find a contact link on the homepage
            try:
                logger.info("Searching homepage for contact links...")
                response = self.session.get(website_url, timeout=10)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    # Look for contact links
                    contact_links = []
                    for link in soup.find_all('a', href=True):
                        href = link.get('href', '').lower()
                        text = link.get_text().lower()
                        if ('contact' in href or 'contact' in text or
                                'reach' in href or 'reach' in text or
                                'get in touch' in text):
                            contact_url = urljoin(website_url, link['href'])
                            contact_links.append(contact_url)

                    # Try the first found contact link
                    for contact_url in contact_links[:3]:
                        try:
                            response = self.session.get(contact_url, timeout=10)
                            if response.status_code == 200:
                                soup = BeautifulSoup(response.text, 'html.parser')
                                return {
                                    'html': response.text,
                                    'url': contact_url,
                                    'text': soup.get_text(separator=' ', strip=True)
                                }
                        except:
                            continue
            except:
                pass

            return None

        except Exception as e:
            logger.error(f"Error scraping contact page: {str(e)}")
            return None

    def scrape_with_selenium(self, url):
        """Scrape dynamic content using Selenium"""
        try:
            options = Options()
            options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)

            driver = webdriver.Chrome(options=options)
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

            driver.get(url)
            time.sleep(3)

            html = driver.page_source
            driver.quit()

            soup = BeautifulSoup(html, 'html.parser')
            return {
                'html': html,
                'url': url,
                'text': soup.get_text(separator=' ', strip=True)
            }

        except Exception as e:
            logger.error(f"Selenium scraping error: {str(e)}")
            return None
