import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import logging
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

logger = logging.getLogger(__name__)

class SocialMediaScraper:
    """Specialized scraper for social media platforms"""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def scrape_social_profile(self, url):
        """Scrape social media profile for business information"""
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        if 'instagram.com' in domain:
            return self._scrape_instagram(url)
        elif 'facebook.com' in domain:
            return self._scrape_facebook(url)
        elif 'twitter.com' in domain or 'x.com' in domain:
            return self._scrape_twitter(url)
        elif 'linkedin.com' in domain:
            return self._scrape_linkedin(url)
        else:
            return None

    def _scrape_instagram(self, url):
        """Scrape Instagram profile for business info"""
        try:
            username = url.split('/')[-1]
            if not username:
                username = url.split('/')[-2]

            result = {
                'business_name': username.replace('_', ' ').replace('-', ' ').title(),
                'username': username,
                'platform': 'instagram'
            }

            # Try to get bio using Selenium
            try:
                options = Options()
                options.add_argument('--headless')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')

                driver = webdriver.Chrome(options=options)
                driver.get(url)
                time.sleep(3)

                # Try to find bio
                try:
                    bio_elem = driver.find_element(By.CSS_SELECTOR, '._ap3a._aaco._aacu._aacx._aad7._aade')
                    if bio_elem:
                        bio_text = bio_elem.text
                        # Extract contact info from bio
                        result['bio'] = bio_text
                        result['extracted_contact'] = self._extract_from_text(bio_text)
                except:
                    pass

                # Try to find website in bio
                try:
                    website_elem = driver.find_element(By.CSS_SELECTOR, '._acnz a')
                    if website_elem:
                        result['website'] = website_elem.get_attribute('href')
                except:
                    pass

                driver.quit()
            except Exception as e:
                logger.warning(f"Selenium Instagram error: {str(e)}")

            return result

        except Exception as e:
            logger.error(f"Instagram scrape error: {str(e)}")
            return None

    def _scrape_facebook(self, url):
        """Scrape Facebook page for business info"""
        try:
            # Extract page name from URL
            parsed = urlparse(url)
            path = parsed.path.strip('/')
            page_name = path.split('/')[-1] if path else None

            result = {
                'business_name': page_name.replace('-', ' ').replace('_', ' ').title() if page_name else None,
                'platform': 'facebook'
            }

            # Try to get page info using Selenium (Facebook blocks requests)
            try:
                options = Options()
                options.add_argument('--headless')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')

                driver = webdriver.Chrome(options=options)
                driver.get(url)
                time.sleep(3)

                # Try to find page title
                try:
                    title_elem = driver.find_element(By.CSS_SELECTOR, 'h1[data-testid="page_title"]')
                    if title_elem:
                        result['business_name'] = title_elem.text
                except:
                    pass

                # Try to find about info
                try:
                    about_elem = driver.find_element(By.CSS_SELECTOR, 'div[data-testid="page_about"]')
                    if about_elem:
                        result['about'] = about_elem.text
                        result['extracted_contact'] = self._extract_from_text(about_elem.text)
                except:
                    pass

                driver.quit()
            except Exception as e:
                logger.warning(f"Selenium Facebook error: {str(e)}")

            return result

        except Exception as e:
            logger.error(f"Facebook scrape error: {str(e)}")
            return None

    def _scrape_twitter(self, url):
        """Scrape Twitter/X profile for business info"""
        try:
            username = url.split('/')[-1]

            result = {
                'business_name': username.replace('_', ' ').replace('-', ' ').title(),
                'username': username,
                'platform': 'twitter'
            }

            # Twitter/X API is limited, use search
            try:
                # Try to get profile using requests
                response = self.session.get(url, timeout=10)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')

                    # Try to find bio
                    meta_desc = soup.find('meta', attrs={'name': 'description'})
                    if meta_desc and meta_desc.get('content'):
                        result['bio'] = meta_desc['content']
                        result['extracted_contact'] = self._extract_from_text(meta_desc['content'])
            except:
                pass

            return result

        except Exception as e:
            logger.error(f"Twitter scrape error: {str(e)}")
            return None

    def _scrape_linkedin(self, url):
        """Scrape LinkedIn company page"""
        try:
            # Extract company name
            if 'company' in url:
                parts = url.split('/')
                for i, part in enumerate(parts):
                    if part.lower() == 'company' and i + 1 < len(parts):
                        company = parts[i + 1]
                        result = {
                            'business_name': company.replace('-', ' ').replace('_', ' ').title(),
                            'platform': 'linkedin'
                        }
                        return result

            return None

        except Exception as e:
            logger.error(f"LinkedIn scrape error: {str(e)}")
            return None

    def _extract_from_text(self, text):
        """Extract phone, email, address from text"""
        result = {'phone': [], 'email': [], 'address': []}

        # Phone patterns
        phone_patterns = [
            r'\+?\d{1,3}[-.\s]?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}',
            r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
            r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',
            r'\d{10}',
        ]

        for pattern in phone_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                clean = re.sub(r'[^0-9+]', '', match)
                if 7 <= len(clean) <= 15:
                    result['phone'].append(match.strip())

        # Email pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        for email in emails:
            if not any(x in email for x in ['example', 'domain.com']):
                result['email'].append(email)

        # Address patterns
        address_patterns = [
            r'\d+\s+[A-Za-z]+\s+(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr)',
            r'\d+\s+[A-Za-z]+,\s+[A-Za-z]+,\s+[A-Z]{2}\s+\d{5}',
        ]

        for pattern in address_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if len(match) > 10 and len(match) < 200:
                    result['address'].append(match.strip())

        # Remove duplicates
        result['phone'] = list(dict.fromkeys(result['phone']))[:3]
        result['email'] = list(dict.fromkeys(result['email']))[:3]
        result['address'] = list(dict.fromkeys(result['address']))[:1]

        return result
