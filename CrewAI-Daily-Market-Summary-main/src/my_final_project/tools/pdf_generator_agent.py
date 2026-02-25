import os
import logging
from typing import Dict, Any, List, Optional
from pathlib import Path
from fpdf import FPDF
from datetime import datetime

from my_final_project.tools.pdf_generator import PDFGenerator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class PDFGeneratorAgent:
    """
    Agent responsible for generating professional PDF reports from the financial summary.
    """
    
    def __init__(self, output_dir: str = "reports"):
        """
        Initialize the PDF Generator Agent.
        
        Args:
            output_dir: Directory to save generated PDFs (default: "reports")
        """
        
        # Ensure output directory exists
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize PDF generator
        self.pdf_generator = PDFGenerator(output_dir=str(self.output_dir))
        
        logger.info(f"PDFGeneratorAgent initialized. Output directory: {self.output_dir.absolute()}")
    
    def _add_translations_section(self, pdf: FPDF, translations: Dict[str, str]) -> None:
        """Add a section with translated content to the PDF."""
        if not translations:
            return
            
        self._add_section_header(pdf, "Multilingual Summary")
        pdf.set_font('helvetica', '', 11)
        
        for lang, text in translations.items():
            # Add language header
            pdf.set_font('helvetica', 'B', 12)
            language_name = {
                'en': 'English',
                'hi': 'हिंदी (Hindi)',
                'ar': 'العربية (Arabic)',
                'he': 'עברית (Hebrew)'
            }.get(lang, lang.upper())
            
            pdf.cell(0, 10, language_name, 0, 1)
            
            # Add translated text
            pdf.set_font('helvetica', '', 11)
            pdf.multi_cell(0, 6, text)
            pdf.ln(5)
    
    def run(self, **kwargs) -> Dict[str, Any]:
        """
        Run method called by CrewAI pipeline.
        """
        content = kwargs.get("content", {})
        translations = content.get("translations", {})
        summary = content.get("summary", "")
        
        # Prepare content for PDF generation
        pdf_content = {
            "translations": translations,
            "summary": summary,
            "news_items": content.get("news_items", [])
        }
        
        return self.generate_report(pdf_content)
    
    def generate_report(
        self, 
        content: Dict[str, Any],
        title: str = "Financial Market Summary",
        subtitle: str = "Daily Market Intelligence Report"
    ) -> Dict[str, Any]:
        """
        Generate a PDF report from the given content.
        
        Args:
            content: Dictionary containing the content to include in the report
            title: Title of the report
            subtitle: Subtitle of the report
            
        Returns:
            Dictionary containing the path to the generated PDF file
        """
        try:
            logger.info("Generating PDF report...")
            
            # Prepare articles from news items
            articles = []
            for item in content.get("news_items", [])[:10]:  # Limit to 10 most recent items
                # Handle both flattened and nested schemas
                source_val = item.get('source')
                if isinstance(source_val, dict):
                    source_name = source_val.get('name', 'Unknown')
                else:
                    source_name = source_val or 'Unknown'
                published_val = item.get('published_date') or item.get('publishedAt', '')
                description = item.get('snippet') or item.get('description', 'No content available')
                articles.append({
                    'title': item.get('title', 'No title'),
                    'source': source_name,
                    'published_date': str(published_val).split('T')[0] if published_val else '',
                    'content': description
                })
            
            # Generate the PDF with all content
            pdf_path = self.pdf_generator.create_pdf(
                content={
                    'articles': articles,
                    'summary': content.get('summary', ''),
                    'translations': content.get('translations', {})
                },
                title=title,
                subtitle=subtitle,
                translations=content.get("translations", {})
            )
            
            logger.info(f"PDF report generated successfully: {pdf_path}")
            
            return {
                'status': 'success',
                'pdf_path': pdf_path,
                'pdf_report': pdf_path,
                'message': 'PDF report generated successfully with translations and news'
            }
            
        except Exception as e:
            error_msg = f"Error generating PDF report: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {
                'status': 'error',
                'pdf_path': None,
                'message': error_msg
            }

# Example usage
if __name__ == "__main__":
    # Example content
    sample_content = {
        "articles": [
            {
                "title": "Sample Article 1",
                "source": "Financial Times",
                "published_date": "2023-06-15",
                "content": "This is a sample article content. It would contain the main text of the article."
            },
            {
                "title": "Sample Article 2",
                "source": "Wall Street Journal",
                "published_date": "2023-06-14",
                "content": "Another sample article with some financial news content."
            }
        ]
    }
    
    # Initialize agent
    pdf_agent = PDFGeneratorAgent()
    
    # Generate report
    result = pdf_agent.generate_report(
        content=sample_content,
        title="Sample Financial Report",
        subtitle="Example of PDF Generation"
    )
    
    print(f"PDF Generation Result: {result}")
