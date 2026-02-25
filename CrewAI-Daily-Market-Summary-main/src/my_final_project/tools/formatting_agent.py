import requests
from bs4 import BeautifulSoup

class FormattingAgent:
    def __init__(self):
        pass

    def find_images(self, url, max_images=2):
        """
        Scrape up to max_images URLs of charts and images from a given finance news/article URL.
        Returns a list of image URLs.
        """
        images = []
        try:
            resp = requests.get(url, timeout=5)
            soup = BeautifulSoup(resp.content, "html.parser")
            # Find images with 'chart', 'graph', 'market', or 'finance' in alt or src; fallback to any image
            prioritized = soup.find_all("img", src=True)
            for img in prioritized:
                src = img["src"]
                alt_text = img.get("alt", "").lower()
                if any(keyword in src.lower() or keyword in alt_text
                        for keyword in ["chart", "trend", "graph", "market", "finance", "stocks", "nasdaq", "dow", "sp500"]):
                    images.append(requests.compat.urljoin(url, src))
                if len(images) >= max_images:
                    break
            # If not enough, add more images from page (no filter)
            if len(images) < max_images:
                for img in prioritized:
                    src = img["src"]
                    full_src = requests.compat.urljoin(url, src)
                    if full_src not in images:
                        images.append(full_src)
                    if len(images) >= max_images:
                        break
        except Exception as e:
            print(f"Could not get images from {url}: {e}")
        # Deduplicate, resolve relative URLs if needed, and trim
        images = [img for i, img in enumerate(images) if img not in images[:i]][:max_images]
        return images

    def insert_images_into_summary(self, summary, news_items):
        """
        Find exactly 2 relevant financial charts/images and place them logically in the summary.
        Returns a dictionary with enhanced summary and image metadata.
        """
        all_images = []
        image_sources = []
        
        # Collect images from news sources
        for item in news_items:
            url = item.get('url', '')
            if url:
                imgs = self.find_images(url, max_images=1)  # Get 1 image per source
                if imgs:
                    all_images.extend(imgs)
                    image_sources.append({
                        'url': imgs[0],
                        'source': item.get('source', ''),
                        'title': item.get('title', '')
                    })
                if len(all_images) >= 2:
                    break
        
        # Ensure we have exactly 2 images
        all_images = all_images[:2]
        image_sources = image_sources[:2]
        
        # Strategically place images in the summary
        summary_lines = summary.split('\n')
        enhanced_summary = ""
        
        # Insert first image after first paragraph/section
        first_break = len(summary_lines) // 3
        # Insert second image after second section
        second_break = (len(summary_lines) * 2) // 3
        
        for i, line in enumerate(summary_lines):
            enhanced_summary += line + '\n'
            
            # Insert first image
            if i == first_break and len(all_images) > 0:
                enhanced_summary += f"\n📊 **Chart 1:** ![Financial Chart]({all_images[0]})\n"
                enhanced_summary += f"*Source: {image_sources[0].get('source', 'Financial News')}*\n\n"
            
            # Insert second image
            elif i == second_break and len(all_images) > 1:
                enhanced_summary += f"\n📈 **Chart 2:** ![Market Data]({all_images[1]})\n"
                enhanced_summary += f"*Source: {image_sources[1].get('source', 'Market Data')}*\n\n"
        
        return {
            "enhanced_summary": enhanced_summary.strip(),
            "images_used": all_images,
            "image_sources": image_sources,
            "images_count": len(all_images)
        }
        
    def run(self, **kwargs):
        """
        Run the formatting agent to add exactly 2 charts/images to the summary.
        This method is called by the CrewAI pipeline.
        """
        content = kwargs.get("content")
        if isinstance(content, dict):
            summary = content.get("summary", "")
            news_data = content.get("news_items", []) or content.get("news_data", [])
        else:
            summary = kwargs.get("summary", "")
            news_data = kwargs.get("news_data", [])
        news_items = news_data if isinstance(news_data, list) else news_data.get("news_items", [])
        
        result = self.insert_images_into_summary(summary, news_items)
        return {
            "enhanced_summary": result["enhanced_summary"],
            "images_used": result["images_used"],
            "images_count": result["images_count"],
            "image_sources": result["image_sources"]
        }

if __name__ == "__main__":
    # Example use; integrate in your CrewAI pipeline as needed
    news_items = [
      # ...your output from SearchAgent goes here as a test...
    ]
    generated_summary = (
      "US financial markets are exhibiting mixed signals. Inflationary pressures remain a concern, ... (truncated)"
    )
    fa = FormattingAgent()
    res = fa.insert_images_into_summary(generated_summary, news_items)
    print(res["enhanced_summary"])
    print("\nImages used:", res["images_used"])
