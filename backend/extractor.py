import re
from bs4 import BeautifulSoup
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

class ContactExtractor:
    """Extract contact information from HTML content - IMPROVED ADDRESS EXTRACTION"""

    def __init__(self):
        # Phone patterns
        self.phone_patterns = [
            r'\+?\d{1,3}[-.\s]?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}',
            r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
            r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',
            r'\d{10}',
            r'\d{3}\.\d{3}\.\d{4}',
            r'\(\d{3}\)\s*\d{3}-\d{4}',
        ]

        self.email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'

        # Address patterns - IMPROVED
        self.address_patterns = [
            # Full address with street number
            r'\d+\s+[A-Za-z]+\s+(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr|Boulevard|Blvd|Way|Place|Pl|Court|Ct|Circle|Cir)',
            # Address with comma
            r'\d+\s+[A-Za-z]+,\s+[A-Za-z]+,\s+[A-Z]{2}\s+\d{5}',
            # Address with zip code
            r'\d+\s+[A-Za-z]+\s+[A-Za-z]+,\s+[A-Z]{2}\s+\d{5}',
            # Simple address with number and street
            r'\d+\s+[A-Za-z]+\s+(?:Street|St|Road|Rd)',
            # Address with suite/apt
            r'\d+\s+[A-Za-z]+\s+(?:Street|St|Road|Rd|Avenue|Ave),\s+(?:Suite|Ste|Apt|Unit)\s+\d+',
        ]

        # Address keywords for detection
        self.address_keywords = [
            'street', 'st', 'road', 'rd', 'avenue', 'ave', 'boulevard', 'blvd',
            'lane', 'ln', 'drive', 'dr', 'court', 'ct', 'place', 'pl',
            'suite', 'ste', 'unit', 'building', 'bldg', 'floor', 'fl',
            'apartment', 'apt', 'po box', 'post office', 'box',
            'near', 'opposite', 'opp', 'beside', 'next to',
            'city', 'town', 'state', 'country',
            'pin', 'zip', 'postal', 'pincode', 'zipcode',
            'headquarters', 'office', 'address', 'location'
        ]

    def extract_all(self, content_data: Dict) -> Dict:
        """Extract all contact information"""
        text = content_data.get('text', '')
        html = content_data.get('html', '')
        url = content_data.get('url', '')

        # Extract from text
        phones = self._extract_phones(text)
        emails = self._extract_emails(text)
        address = self._extract_address_improved(text, html)

        # Also look for structured data
        structured = self._extract_structured_data(html)

        # Combine results
        result = {
            'phone_numbers': phones or structured.get('phone', []),
            'emails': emails or structured.get('email', []),
            'address': address or structured.get('address', ''),
            'website': url
        }

        # Clean and format
        result['phone_numbers'] = self._clean_phones(result['phone_numbers'])
        result['emails'] = list(set(result['emails']))

        return result

    def _extract_address_improved(self, text: str, html: str) -> Optional[str]:
        """Extract address from text - IMPROVED VERSION"""
        if not text:
            return None

        # Method 1: Look for "Address:" label
        address_label_patterns = [
            r'Address\s*[:：]\s*([^\n]+)',
            r'Location\s*[:：]\s*([^\n]+)',
            r'Our\s+Address\s*[:：]\s*([^\n]+)',
            r'Store\s+Address\s*[:：]\s*([^\n]+)',
            r'Office\s+Address\s*[:：]\s*([^\n]+)',
            r'Physical\s+Address\s*[:：]\s*([^\n]+)',
            r'Headquarters\s*[:：]\s*([^\n]+)',
            r'Address\s+Details\s*[:：]\s*([^\n]+)',
            r'Contact\s+Address\s*[:：]\s*([^\n]+)',
        ]

        for pattern in address_label_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                address = match.group(1).strip()
                # Clean up the address
                address = re.sub(r'\s+', ' ', address)
                if len(address) > 10 and len(address) < 200:
                    logger.info(f"Found address from label: {address[:50]}...")
                    return address

        # Method 2: Look for address in HTML with specific classes
        try:
            soup = BeautifulSoup(html, 'html.parser')

            # Look for common address container classes
            address_classes = ['address', 'store-address', 'location', 'contact-address',
                               'office-address', 'physical-address', 'footer-address']

            for class_name in address_classes:
                elements = soup.find_all(class_=re.compile(class_name, re.I))
                for elem in elements:
                    text_content = elem.get_text(separator=' ', strip=True)
                    if self._is_valid_address(text_content):
                        logger.info(f"Found address from class: {text_content[:50]}...")
                        return text_content

            # Look for address in div with itemprop
            elements = soup.find_all(itemprop=re.compile(r'address|streetAddress|addressLocality', re.I))
            for elem in elements:
                text_content = elem.get_text(separator=' ', strip=True)
                if self._is_valid_address(text_content):
                    logger.info(f"Found address from itemprop: {text_content[:50]}...")
                    return text_content

        except Exception as e:
            logger.warning(f"HTML parsing error: {str(e)}")

        # Method 3: Look for complete address in text
        # Split into lines and check each
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if not line or len(line) < 10 or len(line) > 300:
                continue

            # Check if line looks like an address
            if self._is_valid_address(line):
                logger.info(f"Found address from line: {line[:50]}...")
                return line

        # Method 4: Use regex patterns for address
        for pattern in self.address_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if self._is_valid_address(match):
                    logger.info(f"Found address from regex: {match[:50]}...")
                    return match

        # Method 5: Look for address with zip/pin code
        zip_patterns = [
            r'\b\d{5}(?:-\d{4})?\b',  # US ZIP: 12345 or 12345-6789
            r'\b\d{6}\b',             # Indian PIN: 123456
            r'\b[A-Z]\d[A-Z]\s?\d[A-Z]\d\b',  # Canadian: A1A 1A1
            r'\b\d{4}\s?[A-Z]{2}\b',  # UK: M1 1AA
        ]

        for zip_pattern in zip_patterns:
            zip_match = re.search(zip_pattern, text)
            if zip_match:
                # Get context around the zip code (2-3 lines)
                zip_pos = zip_match.start()
                context = text[max(0, zip_pos-100):zip_pos+100]
                if self._is_valid_address(context):
                    # Try to extract the full address
                    lines = context.split('\n')
                    for line in lines:
                        if re.search(zip_pattern, line) and self._is_valid_address(line):
                            logger.info(f"Found address from zip code: {line[:50]}...")
                            return line

        return None

    def _is_valid_address(self, text: str) -> bool:
        """Check if text is a valid address"""
        if not text or len(text) < 10 or len(text) > 300:
            return False

        # Must have at least one number
        if not re.search(r'\d+', text):
            return False

        # Must have at least one address keyword
        has_keyword = any(kw in text.lower() for kw in self.address_keywords)
        if not has_keyword:
            # Check for patterns like "123 Main St"
            if not re.search(r'\d+\s+[A-Za-z]+', text):
                return False

        # Must have at least 2 words
        words = text.split()
        if len(words) < 3:
            return False

        # Filter out common non-address text
        non_address_patterns = [
            r'phone',
            r'email',
            r'fax',
            r'www\.',
            r'http',
            r'@',
            r'copyright',
            r'privacy',
            r'terms',
            r'policy',
        ]

        for pattern in non_address_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return False

        return True

    def _extract_phones(self, text: str) -> List[str]:
        """Extract phone numbers from text"""
        if not text:
            return []

        phones = []
        for pattern in self.phone_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            phones.extend(matches)

        # Filter out invalid numbers
        valid_phones = []
        seen = set()
        for phone in phones:
            clean = re.sub(r'[^0-9+]', '', phone)
            digits = re.sub(r'[^0-9]', '', clean)
            # Phone should have at least 7 digits and at most 15 digits
            if 7 <= len(digits) <= 15 and clean not in seen:
                seen.add(clean)
                valid_phones.append(phone.strip())

        return valid_phones[:5]

    def _extract_emails(self, text: str) -> List[str]:
        """Extract email addresses from text"""
        if not text:
            return []

        emails = re.findall(self.email_pattern, text, re.IGNORECASE)

        # Filter common generic emails and invalid ones
        filtered = []
        seen = set()
        for e in emails:
            e = e.lower()
            if e.endswith('.png') or e.endswith('.jpg') or e.endswith('.gif'):
                continue
            if 'example' in e or 'domain.com' in e:
                continue
            if e not in seen:
                seen.add(e)
                filtered.append(e)

        return filtered[:5]

    def _extract_structured_data(self, html: str) -> Dict:
        """Extract structured data from HTML"""
        result = {'phone': [], 'email': [], 'address': ''}

        try:
            soup = BeautifulSoup(html, 'html.parser')

            # Look for schema.org data
            schema_items = soup.find_all(itemprop=True)
            for item in schema_items:
                prop = item.get('itemprop', '').lower()
                content = item.get('content', '')
                text = item.text.strip()

                if 'telephone' in prop or 'phone' in prop:
                    if content:
                        result['phone'].append(content)
                    elif text:
                        result['phone'].append(text)

                if 'email' in prop:
                    if content:
                        result['email'].append(content)
                    elif text:
                        result['email'].append(text)

                if 'address' in prop or 'streetaddress' in prop:
                    if content:
                        result['address'] = content
                    elif text:
                        result['address'] = text

            # Look for contact information in footer
            footer = soup.find('footer')
            if footer:
                footer_text = footer.get_text(separator=' ', strip=True)
                if self._is_valid_address(footer_text):
                    result['address'] = footer_text

        except Exception as e:
            logger.error(f"Structured data extraction error: {str(e)}")

        return result

    def _clean_phones(self, phones: List[str]) -> List[str]:
        """Clean and format phone numbers"""
        cleaned = []
        for phone in phones:
            # Remove extra whitespace
            clean = phone.strip()
            # Remove common non-phone characters
            clean = re.sub(r'[()\[\]{}]', '', clean)
            # Remove duplicate spaces
            clean = re.sub(r'\s+', ' ', clean)
            cleaned.append(clean)

        return cleaned
