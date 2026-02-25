import os
import json
from datetime import datetime
from litellm import completion
from my_final_project.config.config import LLM_MODEL, GEMINI_API_KEY

class SummaryAgent:
    def __init__(self, model=LLM_MODEL):
        self.model = model

    def generate_summary(self, news_items, max_tokens=400):
        """
        Generates a concise trading-focused summary under 500 words.
        """
        if not news_items:
            return {"summary": "No recent financial news found for analysis.", "sources": []}
            
        # Prioritize most relevant news items
        top_news = news_items[:6] if len(news_items) > 6 else news_items
        
        news_text = ""
        for i, item in enumerate(top_news, 1):
            news_text += f"{i}. {item.get('title','')}\n   {item.get('snippet', '')}\n   Source: {item.get('source', '')}\n\n"

        prompt = (
            "Create a concise financial summary under 500 words for traders based on these recent US market news items. "
            "Focus on:\n"
            "- Key market movements and trading opportunities\n"
            "- Important earnings, economic data, or policy changes\n"
            "- Actionable insights for today's trading\n"
            "- Market sentiment and trends\n\n"
            "Structure with clear sections and bullet points. Be direct and trading-focused:\n\n"
            f"{news_text}\n\nTRADING SUMMARY:"
        )

        try:
            response = completion(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.3,  # Lower temperature for more focused output
            )
            summary_text = response.choices[0].message.content.strip()
            
            # Ensure it's under 500 words
            word_count = len(summary_text.split())
            if word_count > 500:
                # Truncate to approximately 500 words
                words = summary_text.split()[:480]
                summary_text = " ".join(words) + "..."
            
            return {"summary": summary_text, "sources": top_news, "word_count": len(summary_text.split())}
        except Exception as e:
            print(f"Error generating summary: {str(e)}")
            return {"summary": f"Failed to generate summary: {str(e)}", "sources": news_items}
            
    def run(self, **kwargs):
        """
        Run the summary agent to create trading-focused summaries.
        This method is called by the CrewAI pipeline.
        """
        news_data = kwargs.get("news_data", [])
        news_items = news_data if isinstance(news_data, list) else news_data.get("news_items", [])
        max_tokens = kwargs.get("max_tokens", 400)
        
        result = self.generate_summary(news_items, max_tokens)
        return {
            "summary": result["summary"],
            "word_count": result.get("word_count", 0),
            "sources_used": len(result.get("sources", []))
        }

if __name__ == "__main__":
    # For testing: Import your SearchAgent and run the pipeline
    from search_agent import SearchAgent
    sa = SearchAgent()
    news_items, tavily_summary = sa.search_financial_news()
    agent = SummaryAgent()
    result = agent.generate_summary(news_items)  # pass only the list
    print("\n--- My Generated Summary ---\n")
    print(result["summary"])

    if tavily_summary:
        print("\n--- Tavily LLM-Generated Summary ---\n")
        print(tavily_summary)

    # Save results to JSON file
    output_data = result.copy()
    if tavily_summary:
        output_data["tavily_summary"] = tavily_summary

    os.makedirs("summaries", exist_ok=True)
    date_str = datetime.now().date().isoformat()
    filepath = f"summaries/summary_{date_str}.json"
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=4)
