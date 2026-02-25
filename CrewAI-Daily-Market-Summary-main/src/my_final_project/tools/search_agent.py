import logging
import os
import time
from typing import Dict, Any, List
import requests
from bs4 import BeautifulSoup

from tavily import TavilyClient

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get API key from environment
TAVILY_API_KEY = os.getenv('TAVILY_API_KEY')

# Configure logging once at module level
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def retry_once_on_failure(func):
    """Simple retry decorator with single retry."""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.warning(f"Retrying after error: {e}")
            time.sleep(1)  # Brief pause before retry
            return func(*args, **kwargs)
    return wrapper

class SearchAgent:
    """Agent to fetch and process financial news from trusted sources.
    
    Provides a simple interface to search for financial news with basic
    error handling and content extraction.
    """

    def __init__(self, api_key: str = TAVILY_API_KEY):
        """Initialize with API key and default settings."""
        self.tavily_client = TavilyClient(api_key=api_key)
        self.last_request = 0
        
        
        # Configure session with reasonable defaults
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "FinancialNewsBot/1.0",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        })
        
    def _rate_limit(self) -> None:
        """Simple rate limiting to prevent API abuse."""
        now = time.time()
        if now - self.last_request < 0.2:  # 5 requests/second max
            time.sleep(0.2)
        self.last_request = time.time()

    def clean_text(self, text: str) -> str:
        """Clean and normalize extracted text."""
        if not text:
            return ""
        return ' '.join(str(text).split())

    @retry_once_on_failure
    def _extract_content(self, url: str) -> str:
        """Extract main article text via HTML parsing."""
        self._rate_limit()
        
        try:
            response = self.session.get(url, timeout=5)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Clean up the document
            for element in soup(["script", "style", "nav", "footer"]):
                element.decompose()
                
            # Try to find main content
            main_content = (soup.find('main') or 
                          soup.find('article') or 
                          soup.find('div', class_='article-content') or 
                          soup)
                          
            text = ' '.join(main_content.stripped_strings)
            return text if text.strip() else ""
            
        except Exception as e:
            logger.warning(f"Could not extract from {url}")
            return ""

    def search_financial_news(self, query="US financial markets breaking news", max_results=10):
        """
        Search for recent US financial news using Tavily API with real data.
        
        Args:
            query: Search query for recent financial news
            max_results: Maximum number of results to return
            
        Returns:
            Tuple of (news_items, tavily_summary)
        """
        try:
            # Enhanced query for recent US financial news with time relevance
            time_specific_query = f"{query} stock market NYSE NASDAQ S&P500 today latest trading"
            
            # Search for recent news articles with real API call
            search_results = self.tavily_client.search(
                query=time_specific_query,
                search_depth="advanced", 
                max_results=max_results,
                include_domains=["reuters.com", "bloomberg.com", "cnbc.com", "marketwatch.com", "wsj.com", "yahoo.com", "investing.com", "finance.yahoo.com"],
                days=1  # Focus on very recent news
            )
            
            news_items = []
            for result in search_results.get('results', []):
                news_item = {
                    'title': result.get('title', ''),
                    'snippet': result.get('content', ''),
                    'url': result.get('url', ''),
                    'published_date': result.get('published_date', '') or result.get('published_at', ''),
                    'source': self._extract_domain(result.get('url', '')),
                    'score': result.get('score', 0)  # Relevance score
                }
                news_items.append(news_item)
            
            # Sort by relevance score and recency
            news_items = sorted(news_items, key=lambda x: x.get('score', 0), reverse=True)
            
            # Get Tavily's summary if available
            tavily_summary = search_results.get('answer', '')
            
            logger.info(f"Found {len(news_items)} recent financial news items")
            return news_items, tavily_summary
            
        except Exception as e:
            logger.error(f"Error searching financial news: {str(e)}")
            return [], ""
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain name from URL."""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return parsed.netloc.replace('www.', '')
        except Exception:
            return 'Unknown'

    @retry_once_on_failure
    def search(self, query: str = "US financial news", limit: int = 5) -> List[Dict[str, str]]:
        """Search for financial news and return simplified results."""
        logger.info(f"Searching: {query}")
        
        try:
            # Trusted financial news sources
            trusted_domains = ['bloomberg.com', 'reuters.com', 'wsj.com', 
                             'ft.com', 'cnbc.com', 'marketwatch.com']
            
            self._rate_limit()
            results = self.tavily_client.search(
                query=query,
                max_results=limit * 2,  # Get extra in case some fail
                include_domains=trusted_domains,
                exclude_domains=['youtube.com', 'twitter.com']
            )
            
            news_items = []
            for item in results.get('results', [])[:limit]:
                try:
                    url = item.get('url', '').strip()
                    if not url:
                        continue
                        
                    content = self._extract_content(url)
                    if not content or len(content) < 20:  # Very short content
                        continue
                        
                    news_items.append({
                        'title': item.get('title', 'No title').strip(),
                        'url': url,
                        'source': item.get('source', 'Unknown').strip(),
                        'published': item.get('published_date', ''),
                        'content': content,
                        'snippet': content[:200] + '...' if len(content) > 200 else content
                    })
                    
                    if len(news_items) >= limit:
                        break
                        
                except Exception as e:
                    logger.warning(f"Skipping article: {e}")
                    continue
                    
            return news_items
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []


    def run(self, query: str = "US financial markets breaking news", limit: int = 5) -> Dict[str, Any]:
        """Run the search using real Tavily API and return results."""
        try:
            # Use the enhanced search method with real API
            news_items, tavily_summary = self.search_financial_news(query, limit)
            
            
            # Simple date-based sort if dates are available
            dated_items = [n for n in news_items if n.get('published_date')]
            if dated_items:
                dated_items.sort(key=lambda x: x.get('published_date', ''), reverse=True)
                # Add undated items at the end
                undated = [n for n in news_items if not n.get('published_date')]
                news_items = dated_items + undated
            
            return {
                "success": True,
                "news_items": news_items[:limit],
                "count": len(news_items),
                "tavily_summary": tavily_summary,
            }
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "news_items": []
            }

if __name__ == "__main__":
    # Simple test of the search agent
    agent = SearchAgent()
    
    print("Testing financial news search...")
    results = agent.run("latest stock market news", limit=3)
    
    if results["success"] and results["news_items"]:
        print(f"\nFound {len(results['news_items'])} articles:")
        for i, article in enumerate(results["news_items"], 1):
            print(f"\n{i}. {article['title']}")
            print(f"   Source: {article.get('source', 'Unknown')}")
            if article.get('published'):
                print(f"   Published: {article['published']}")
            print(f"   URL: {article['url']}")
            print(f"   Preview: {article.get('snippet', 'No preview')}")
    else:
        print("\nSearch failed:", results.get('error', 'Unknown error'))
