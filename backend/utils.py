import re
import json
from datetime import datetime
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

def validate_url(url: str) -> bool:
    """Validate if the URL is properly formatted"""
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return url_pattern.match(url) is not None

def clean_text(text: str) -> str:
    """Clean text by removing extra whitespace and special characters"""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters except basic punctuation
    text = re.sub(r'[^\w\s.,!?@-]', '', text)
    return text.strip()

def save_result(result: Dict[str, Any], filename: str = 'data/results.json'):
    """Save extraction result to file"""
    try:
        result['saved_at'] = datetime.now().isoformat()
        with open(filename, 'w') as f:
            json.dump(result, f, indent=2)
        logger.info(f"Result saved to {filename}")
        return True
    except Exception as e:
        logger.error(f"Error saving result: {str(e)}")
        return False

def load_result(filename: str = 'data/results.json') -> Dict[str, Any]:
    """Load extraction result from file"""
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading result: {str(e)}")
        return {}

def get_domain_from_url(url: str) -> str:
    """Extract domain name from URL"""
    from urllib.parse import urlparse
    parsed = urlparse(url)
    return parsed.netloc

def is_social_media_url(url: str) -> bool:
    """Check if URL is a social media profile"""
    social_domains = [
        'instagram.com', 'facebook.com', 'twitter.com', 'x.com',
        'linkedin.com', 'tiktok.com', 'youtube.com', 'pinterest.com',
        'reddit.com', 'snapchat.com', 'whatsapp.com'
    ]

    domain = get_domain_from_url(url).lower()
    return any(domain.endswith(social) for social in social_domains)

def format_phone(phone: str) -> str:
    """Format phone number for display"""
    # Remove all non-digit characters except +
    clean = re.sub(r'[^0-9+]', '', phone)

    # If it's 10 digits, format as (XXX) XXX-XXXX
    if len(clean) == 10 and clean.isdigit():
        return f"({clean[:3]}) {clean[3:6]}-{clean[6:]}"

    # If it's 10 digits with +91, format as +91-XXXXX-XXXXX
    if clean.startswith('+91') and len(clean) == 13:
        return f"+91-{clean[3:8]}-{clean[8:]}"

    return phone
