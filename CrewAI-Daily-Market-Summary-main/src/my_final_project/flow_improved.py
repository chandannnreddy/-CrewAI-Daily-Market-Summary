import os
import logging
from typing import Dict, Any, List
from datetime import datetime

from crewai.flow.flow import Flow, listen, start
from crewai import Agent, Task, Crew, Process
from crewai.llm import LLM

from my_final_project.tools.search_agent import SearchAgent
from my_final_project.tools.summary_agent import SummaryAgent
from my_final_project.tools.formatting_agent import FormattingAgent
from my_final_project.tools.translation_agent import TranslationAgent
from my_final_project.tools.telegram_agent import TelegramAgent
from my_final_project.tools.pdf_generator_agent import PDFGeneratorAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class FinancialNewsFlow(Flow):
    """
    CrewAI Flow for financial news processing pipeline with proper data flow.
    """
    
    def __init__(self):
        super().__init__()
        
        # Workaround for CrewAI validation bug
        os.environ["OPENAI_API_KEY"] = "dummy-key-for-crewai-validation"
        
        # Configure LLM
        self.llm = LLM(
            model="gemini/gemini-1.5-flash",
            temperature=0.7,
            max_tokens=2000,
            top_p=0.9,
            frequency_penalty=0.1,
            presence_penalty=0.1
        )
        
        # Initialize agents
        self.search_agent_tool = SearchAgent()
        self.summary_agent_tool = SummaryAgent()
        self.formatting_agent_tool = FormattingAgent()
        self.translation_agent_tool = TranslationAgent()
        self.telegram_agent_tool = TelegramAgent()
        self.pdf_generator_tool = PDFGeneratorAgent()
        
        # Store flow state for data passing
        self.flow_data = {}
        
        logger.info("FinancialNewsFlow initialized with all agents")
    
    @start()
    def search_financial_news(self) -> Dict[str, Any]:
        """Step 1: Search for recent US financial news."""
        logger.info("Starting financial news search...")
        
        try:
            query = "US financial markets breaking news stock market trading"
            results = self.search_agent_tool.run(query=query, limit=5)
            
            if not results.get("success", False):
                raise Exception(f"Search failed: {results.get('error', 'Unknown error')}")
            
            # Store in flow data
            self.flow_data['search_results'] = results
            
            logger.info(f"Found {results.get('count', 0)} news items")
            return results
            
        except Exception as e:
            logger.error(f"Search step failed: {e}")
            return {
                "news_items": [],
                "tavily_summary": "",
                "groq_summary": "",
                "error": str(e)
            }
    
    @listen(search_financial_news)
    def create_summary(self, search_results: Dict[str, Any]) -> Dict[str, Any]:
        """Step 2: Create concise summary under 500 words."""
        logger.info("Creating financial summary...")
        
        try:
            # Pass news_data directly as expected by SummaryAgent
            summary_result = self.summary_agent_tool.run(news_data=search_results.get("news_items", []))
            
            # SummaryAgent doesn't return success flag, check if summary exists
            if not summary_result.get("summary"):
                raise Exception("Summary generation failed - no summary returned")
            
            # Store in flow data
            self.flow_data['summary_result'] = summary_result
            
            logger.info("Summary created successfully")
            return summary_result
            
        except Exception as e:
            logger.error(f"Summary step failed: {e}")
            return {
                "summary": "",
                "word_count": 0,
                "key_points": [],
                "error": str(e)
            }
    
    @listen(create_summary)
    def add_visual_elements(self, summary_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 3: Find and add 2 relevant charts/images."""
        logger.info("Adding visual elements...")
        
        try:
            content = {
                "summary": summary_data.get("summary", ""),
                "news_items": self.flow_data.get('search_results', {}).get("news_items", [])
            }
            
            formatting_result = self.formatting_agent_tool.run(content=content)
            
            if not formatting_result.get("enhanced_summary"):
                raise Exception("Formatting failed: no enhanced summary returned")
            
            # Store in flow data
            self.flow_data['formatting_result'] = formatting_result
            
            logger.info("Visual elements added successfully")
            return formatting_result
            
        except Exception as e:
            logger.error(f"Visual elements step failed: {e}")
            return {
                "enhanced_summary": summary_data.get("summary", ""),
                "charts": [],
                "chart_count": 0,
                "error": str(e)
            }
    
    @listen(add_visual_elements)
    def translate_content(self, formatted_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 4: Translate to Arabic, Hindi, and Hebrew."""
        logger.info("Translating content...")
        
        try:
            # Pass formatted_summary directly as expected by TranslationAgent
            translation_result = self.translation_agent_tool.run(formatted_summary=formatted_data.get("enhanced_summary", ""))
            
            # TranslationAgent doesn't return success flag, check if translations exist
            if not translation_result.get("translations"):
                raise Exception("Translation failed - no translations returned")
            
            # Store in flow data
            self.flow_data['translation_result'] = translation_result
            
            logger.info("Translation completed successfully")
            return translation_result
            
        except Exception as e:
            logger.error(f"Translation step failed: {e}")
            return {
                "translations": {},
                "languages": [],
                "error": str(e)
            }
    
    @listen(translate_content)
    def generate_pdf(self, translation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 5: Generate PDF report with all translations and charts."""
        logger.info("Generating PDF report...")
        
        try:
            # Get all accumulated data for PDF generation
            content = {
                "translations": translation_data.get("translations", {}),
                "summary": self.flow_data.get('summary_result', {}).get("summary", ""),
                "enhanced_summary": self.flow_data.get('formatting_result', {}).get("enhanced_summary", ""),
                "news_items": self.flow_data.get('search_results', {}).get("news_items", [])
            }
            
            pdf_result = self.pdf_generator_tool.run(content=content)
            
            if not pdf_result.get("status") == "success":
                raise Exception(f"PDF generation failed: {pdf_result.get('message', 'Unknown error')}")
            
            # Store in flow data
            self.flow_data['pdf_result'] = pdf_result
            
            logger.info(f"PDF generated: {pdf_result.get('pdf_path')}")
            return pdf_result
            
        except Exception as e:
            logger.error(f"PDF generation step failed: {e}")
            return {
                "pdf_path": None,
                "pdf_report": None,
                "status": "error",
                "error": str(e)
            }
    
    @listen(generate_pdf)
    def distribute_telegram(self, pdf_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 6: Send to Telegram channel with PDF attachment and translations."""
        logger.info("Distributing via Telegram...")
        
        try:
            # Get translations from flow data
            translations = self.flow_data.get('translation_result', {}).get("translations", {})
            
            # If no translations, use the enhanced summary
            if not translations:
                enhanced_summary = self.flow_data.get('formatting_result', {}).get("enhanced_summary", "")
                if enhanced_summary:
                    translations = {"en": enhanced_summary}
                else:
                    # Fallback to basic summary
                    basic_summary = self.flow_data.get('summary_result', {}).get("summary", "")
                    translations = {"en": basic_summary or "Financial market summary generated successfully."}
            
            content = {
                "translations": translations,
                "pdf_path": pdf_data.get("pdf_path")
            }
            
            telegram_result = self.telegram_agent_tool.run(**content)
            
            return {
                "message_ids": telegram_result.get("languages_sent", []),
                "delivery_status": "success",
                "timestamp": datetime.now().isoformat(),
                "telegram_result": telegram_result
            }
            
        except Exception as e:
            logger.error(f"Telegram distribution step failed: {e}")
            return {
                "message_ids": [],
                "delivery_status": "error",
                "error": str(e)
            }

# Flow execution function
def run_financial_news_flow():
    """Execute the complete financial news processing flow."""
    logger.info("Starting Financial News Flow execution...")
    
    try:
        flow = FinancialNewsFlow()
        result = flow.kickoff()
        
        logger.info("Financial News Flow completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"Flow execution failed: {e}")
        return {
            "status": "error",
            "error": str(e)
        }

if __name__ == "__main__":
    result = run_financial_news_flow()
    print(f"Flow Result: {result}")
