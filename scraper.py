import requests
from bs4 import BeautifulSoup
import re
import logging

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

def scrape_website(url: str, timeout: int = 15) -> dict | None:
    """
    Scrape a Web3 project website and extract structured content.
    Returns dict with title, description, features, tokenomics, etc.
    """
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Remove noise elements
        for tag in soup(["script", "style", "nav", "footer", "iframe", "noscript"]):
            tag.decompose()

        content = {
            "url": url,
            "title": _extract_title(soup),
            "meta_description": _extract_meta_description(soup),
            "main_content": _extract_main_content(soup),
            "features": _extract_features(soup),
            "stats": _extract_stats(soup),
            "social_links": _extract_social_links(soup, url),
            "keywords": _extract_keywords(soup),
            "raw_text": _extract_clean_text(soup),
        }

        logger.info(f"Successfully scraped: {url} | Title: {content['title']}")
        return content

    except requests.exceptions.Timeout:
        logger.error(f"Timeout scraping {url}")
        return None
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP error scraping {url}: {e}")
        return None
    except Exception as e:
        logger.error(f"Error scraping {url}: {e}")
        return None


def _extract_title(soup) -> str:
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        return og_title["content"].strip()

    title_tag = soup.find("title")
    if title_tag:
        return title_tag.get_text().strip()

    h1 = soup.find("h1")
    if h1:
        return h1.get_text().strip()

    return "Unknown Project"


def _extract_meta_description(soup) -> str:
    og_desc = soup.find("meta", property="og:description")
    if og_desc and og_desc.get("content"):
        return og_desc["content"].strip()

    meta_desc = soup.find("meta", attrs={"name": "description"})
    if meta_desc and meta_desc.get("content"):
        return meta_desc["content"].strip()

    return ""


def _extract_main_content(soup) -> str:
    """Extract hero/main content sections."""
    sections = []

    # Look for hero sections
    hero_selectors = [
        "section.hero", ".hero", "#hero",
        "section.banner", ".banner",
        "section.intro", ".intro",
        "[class*='hero']", "[class*='banner']", "[class*='intro']",
        "main > section:first-child",
    ]

    for selector in hero_selectors:
        try:
            el = soup.select_one(selector)
            if el:
                text = el.get_text(separator=" ", strip=True)
                if len(text) > 50:
                    sections.append(text[:1000])
                    break
        except Exception:
            continue

    # Extract all headings and their context
    for tag in soup.find_all(["h1", "h2", "h3"]):
        heading = tag.get_text().strip()
        if heading and len(heading) > 3:
            # Get following paragraph
            next_p = tag.find_next_sibling(["p", "div"])
            context = ""
            if next_p:
                context = next_p.get_text(separator=" ", strip=True)[:300]
            sections.append(f"{heading}: {context}")

    return "\n".join(sections[:20])


def _extract_features(soup) -> list[str]:
    """Extract product features/benefits."""
    features = []

    feature_keywords = [
        "feature", "benefit", "advantage", "capability",
        "solution", "product", "service", "protocol"
    ]

    # Look for feature sections
    for keyword in feature_keywords:
        sections = soup.find_all(
            True,
            class_=lambda c: c and keyword in c.lower() if c else False
        )
        for section in sections[:3]:
            items = section.find_all(["li", "p", "h3", "h4"])
            for item in items[:5]:
                text = item.get_text().strip()
                if 10 < len(text) < 200:
                    features.append(text)

    # Also grab list items that look like features
    for ul in soup.find_all("ul"):
        items = ul.find_all("li")
        if 3 <= len(items) <= 10:
            for li in items:
                text = li.get_text().strip()
                if 10 < len(text) < 200:
                    features.append(text)

    # Deduplicate
    seen = set()
    unique = []
    for f in features:
        clean = re.sub(r'\s+', ' ', f).strip()
        if clean not in seen:
            seen.add(clean)
            unique.append(clean)

    return unique[:15]


def _extract_stats(soup) -> list[str]:
    """Extract numeric stats/metrics (TVL, users, volume, etc.)."""
    stats = []

    stat_patterns = [
        r'\$[\d,]+(?:\.\d+)?[MBT]?\+?',  # Dollar amounts
        r'[\d,]+\+?\s*(?:users|wallets|transactions|protocols)',
        r'[\d,]+(?:\.\d+)?\s*(?:TVL|APY|APR|%)',
        r'[\d]+[KMB]\+?\s*(?:users|wallets|transactions)',
    ]

    text = soup.get_text()
    for pattern in stat_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        stats.extend(matches[:5])

    return list(set(stats))[:10]


def _extract_social_links(soup, base_url: str) -> dict:
    """Extract Twitter, Discord, Telegram, GitHub links."""
    links = {}
    platforms = {
        "twitter": ["twitter.com", "x.com"],
        "discord": ["discord.gg", "discord.com"],
        "telegram": ["t.me", "telegram.me"],
        "github": ["github.com"],
        "docs": ["docs.", "documentation", "gitbook"],
    }

    for a in soup.find_all("a", href=True):
        href = a["href"]
        for platform, domains in platforms.items():
            if platform not in links:
                for domain in domains:
                    if domain in href:
                        links[platform] = href
                        break

    return links


def _extract_keywords(soup) -> list[str]:
    """Extract Web3 related keywords from the page."""
    web3_terms = [
        "defi", "dex", "amm", "liquidity", "yield", "staking", "farming",
        "nft", "dao", "governance", "token", "blockchain", "ethereum",
        "solana", "polygon", "layer2", "l2", "bridge", "swap", "lending",
        "borrowing", "collateral", "vault", "protocol", "smart contract",
        "wallet", "web3", "crypto", "decentralized", "permissionless",
        "trustless", "immutable", "transparent", "audit", "tvl",
        "apy", "apr", "tokenomics", "whitepaper", "roadmap",
    ]

    text = soup.get_text().lower()
    found = [term for term in web3_terms if term in text]
    return found


def _extract_clean_text(soup) -> str:
    """Get clean readable text from the entire page."""
    text = soup.get_text(separator="\n", strip=True)
    # Clean up excessive whitespace
    lines = [line.strip() for line in text.split("\n") if len(line.strip()) > 20]
    return "\n".join(lines[:100])  # Limit to first 100 meaningful lines
