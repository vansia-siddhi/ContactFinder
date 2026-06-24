import requests
import json
from urllib.parse import urlparse, quote_plus
import logging
from googlesearch import search
import tldextract
import time

logger = logging.getLogger(__name__)

class WebSearcher:
    """Search for business websites using Google"""

    def __init__(self):
        self.user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        self.headers = {'User-Agent': self.user_agent}

    def find_website(self, business_name):
        """Find the official website of a business - IMPROVED"""
        try:
            # Clean the business name
            business_clean = business_name.strip()

            # Build search queries with variations
            queries = [
                f'"{business_clean}" official website',
                f'"{business_clean}" contact',
                f'{business_clean} official site',
                f'{business_clean} company website',
                f'{business_clean} business',
                f'{business_clean} contact us',
                f'{business_clean} phone number'
            ]

            found_websites = []

            for query in queries:
                logger.info(f"Searching: {query}")

                try:
                    # Use googlesearch-python library
                    results = list(search(query, num_results=5, user_agent=self.user_agent))

                    for url in results:
                        if self._is_valid_business_website(url, business_clean):
                            found_websites.append(url)
                            logger.info(f"Found potential website: {url}")
                            return url  # Return first valid one

                except Exception as e:
                    logger.warning(f"Search failed for query '{query}': {str(e)}")
                    continue

                # Add a small delay between searches
                time.sleep(1)

            # If no website found, try to find by username (if it looks like a username)
            if not found_websites and ' ' not in business_clean and len(business_clean) > 3:
                username_query = f"{business_clean} company official"
                try:
                    results = list(search(username_query, num_results=3, user_agent=self.user_agent))
                    for url in results:
                        if self._is_valid_business_website(url, business_clean):
                            logger.info(f"Found website via username: {url}")
                            return url
                except:
                    pass

            return None

        except Exception as e:
            logger.error(f"Error in find_website: {str(e)}")
            return None

    def _is_valid_business_website(self, url, business_name):
        """Check if URL is a valid business website - UPDATED"""
        try:
            # Parse the URL
            parsed = urlparse(url)
            domain = parsed.netloc.lower()

            # Exclude social media and general platforms
            exclude_domains = [
                'facebook.com', 'twitter.com', 'x.com', 'instagram.com',
                'linkedin.com', 'youtube.com', 'youtu.be', 'tiktok.com',
                'wikipedia.org', 'yelp.com', 'justdial.com', 'google.com',
                'pinterest.com', 'reddit.com', 'quora.com', 'medium.com',
                'apple.com', 'play.google.com', 'itunes.apple.com'
            ]

            for ex in exclude_domains:
                if ex in domain:
                    return False

            # Check if it's a proper domain
            ext = tldextract.extract(url)
            if ext.domain and len(ext.domain) > 1:
                # Check if business name appears in domain or URL
                business_clean = business_name.lower().replace(' ', '').replace('-', '').replace('_', '')
                domain_clean = ext.domain.lower().replace(' ', '').replace('-', '').replace('_', '')

                # If domain contains business name or vice versa
                if (business_clean in domain_clean or
                        domain_clean in business_clean or
                        any(word in domain_clean for word in business_name.lower().split()[:2])):
                    return True

                # Check for common business keywords
                common_business = ['clinic', 'hospital', 'restaurant', 'shop', 'store',
                                   'cafe', 'hotel', 'spa', 'salon', 'dentist', 'doctor',
                                   'pharmacy', 'gym', 'studio', 'school', 'college',
                                   'tech', 'solutions', 'services', 'digital', 'agency']

                if any(word in domain_clean for word in common_business):
                    # Try to make a request to check if it's real
                    try:
                        response = requests.head(url, timeout=5, headers=self.headers, allow_redirects=True)
                        if response.status_code < 400:
                            return True
                    except:
                        pass

            return False

        except Exception as e:
            logger.error(f"Error validating website: {str(e)}")
            return False

    def search_google_maps(self, business_name, location=None):
        """Search for business on Google Maps"""
        try:
            query = f"{business_name} {location or ''} site:maps.google.com"
            results = list(search(query, num_results=3, user_agent=self.user_agent))
            return results if results else None

        except Exception as e:
            logger.error(f"Google Maps search error: {str(e)}")
            return None

    def find_by_social_username(self, username):
        """Find business website from social media username"""
        try:
            queries = [
                f"{username} company",
                f"{username} business",
                f"{username} official",
                f"{username} contact",
                f"{username} website",
                f'"{username}" official site'
            ]

            for query in queries:
                try:
                    results = list(search(query, num_results=5, user_agent=self.user_agent))
                    for url in results:
                        if self._is_valid_business_website(url, username):
                            return url
                except:
                    continue

            return None

        except Exception as e:
            logger.error(f"Find by username error: {str(e)}")
            return None
