from fpdf import FPDF
from datetime import datetime
import os
import logging
import tempfile
from typing import Dict, List, Optional, Any
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PDFGenerator:
    """
    Generates professional PDF reports with formatted text, embedded images, and charts.
    Supports multi-language content and article formatting.
    Uses fpdf2 with built-in Unicode support.
    """
    
    def __init__(self, output_dir: str = "reports"):
        """
        Initialize the PDF generator with output directory.
        
        Args:
            output_dir: Directory to save generated PDFs (default: "reports")
        """
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        self.temp_dir = tempfile.mkdtemp()
        self.logger = logging.getLogger(__name__)
    
    def _ensure_temp_dir(self) -> None:
        """Ensure the temporary directory exists (recreate if it was cleaned up)."""
        if not self.temp_dir or not os.path.isdir(self.temp_dir):
            self.temp_dir = tempfile.mkdtemp()
        
    def _setup_fonts(self, pdf: FPDF) -> None:
        """Set up fonts with Unicode support."""
        try:
            # Use built-in helvetica font with Unicode support
            pdf.set_font('helvetica', '', 12)
            self.logger.info("Using built-in helvetica font")
        except Exception as e:
            self.logger.error(f"Could not set up fonts: {str(e)}")
            raise Exception("No suitable fonts found for PDF generation")
    
    def _create_title_page(self, pdf: FPDF, title: str, subtitle: str = "") -> None:
        """Create a title page for the report."""
        pdf.add_page()
        
        # Title
        pdf.set_font('helvetica', 'B', 24)
        pdf.cell(0, 100, title, 0, 1, 'C')
        
        # Subtitle
        if subtitle:
            pdf.set_font('helvetica', 'I', 16)
            pdf.cell(0, 10, subtitle, 0, 1, 'C')
        
        # Add date and time
        pdf.ln(20)
        pdf.set_font('helvetica', '', 12)
        pdf.cell(0, 10, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 0, 1, 'C')
    
    def _add_section_header(self, pdf: FPDF, title: str, level: int = 1) -> None:
        """Add a section header with consistent styling."""
        if level == 1:
            pdf.set_font('helvetica', 'B', 18)
            pdf.ln(10)
            pdf.cell(0, 10, title, 0, 1, 'L')
            pdf.line(10, pdf.get_y(), 200, pdf.get_y())
            pdf.ln(5)
        else:
            pdf.set_font('helvetica', 'B', 14)
            pdf.ln(5)
            pdf.cell(0, 8, title, 0, 1, 'L')
            pdf.ln(2)
    
    def _add_article(self, pdf: FPDF, article: Dict[str, Any]) -> None:
        """Add an article to the PDF with proper formatting."""
        # Article title
        pdf.set_font('helvetica', 'B', 12)
        pdf.set_text_color(0, 0, 139)  # Dark blue
        pdf.multi_cell(0, 8, article.get('title', 'Untitled'), 0, 'L')
        pdf.set_text_color(0, 0, 0)  # Reset to black
        
        # Source and date
        pdf.set_font('helvetica', 'I', 10)
        source = article.get('source', 'Unknown source')
        date = article.get('published_date', '')
        pdf.cell(0, 6, f"Source: {source} | {date}", 0, 1, 'L')
        
        # Content
        pdf.set_font('helvetica', '', 11)
        content = article.get('content', 'No content available')
        # Ensure content is not too long
        if len(content) > 1000:
            content = content[:1000] + "... [content truncated]"
        pdf.multi_cell(0, 6, content)
        
        # Add space after article
        pdf.ln(5)
    
    def _generate_sample_chart(self, symbol: str, days: int) -> str:
        """
        Generate a sample chart when real data is not available.
        
        Args:
            symbol: Stock/market index symbol
            days: Number of days of historical data to simulate
            
        Returns:
            Path to the generated chart image file
        """
        try:
            import numpy as np
            from datetime import datetime, timedelta
            
            # Generate sample data
            dates = [datetime.now() - timedelta(days=i) for i in range(days, 0, -1)]
            base = 100 + (hash(symbol) % 100)  # Different base for each symbol
            noise = np.random.normal(0, 1, days)
            prices = base + np.cumsum(np.random.normal(0.1, 2, days)) + noise
            volume = np.random.lognormal(mean=1, sigma=0.5, size=days) * 1e6
            
            # Create figure with improved styling
            plt.style.use('default')
            plt.rcParams['axes.grid'] = True
            plt.rcParams['grid.linestyle'] = '--'
            plt.rcParams['grid.alpha'] = 0.7
            
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), gridspec_kw={'height_ratios': [3, 1]})
            
            # Plot sample data
            ax1.plot(dates, prices, color='#1f77b4', linewidth=2)
            ax1.set_title(f'{symbol} - Sample Data ({days} Days)', 
                         fontsize=14, fontweight='bold')
            ax1.set_ylabel('Price (USD)', fontsize=10)
            
            # Format x-axis
            ax1.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
            ax1.xaxis.set_major_locator(mdates.WeekdayLocator(interval=7))
            
            # Plot volume
            ax2.bar(dates, volume / 1e6, color='#2ca02c', width=1.0)
            ax2.set_ylabel('Volume (M)', fontsize=10)
            
            # Add sample annotation
            pct_change = ((prices[-1] - prices[0]) / prices[0]) * 100
            color = 'green' if pct_change >= 0 else 'red'
            ax1.annotate(f'Sample Data\n({pct_change:+.2f}%)', 
                        xy=(dates[-1], prices[-1]),
                        xytext=(10, 0), textcoords='offset points',
                        color=color, fontsize=10, fontweight='bold')
            
            # Save the figure
            plt.tight_layout()
            self._ensure_temp_dir()
            chart_path = os.path.join(self.temp_dir, f'sample_chart_{symbol.replace("^", "")}.png')
            os.makedirs(os.path.dirname(chart_path), exist_ok=True)
            plt.savefig(chart_path, dpi=120, bbox_inches='tight')
            plt.close()
            
            return chart_path
            
        except Exception as e:
            self.logger.error(f"Error generating sample chart: {str(e)}")
            return None
    
    def _generate_market_chart(self, symbol: str = '^GSPC', days: int = 30) -> Optional[str]:
        """
        Generate a market chart using yfinance for the given symbol.
        
        Args:
            symbol: Stock/market index symbol (default: ^GSPC for S&P 500)
            days: Number of days of historical data to include
            
        Returns:
            Path to the generated chart image file, or None if generation fails
        """
        try:
            # Fallback to sample data if yfinance fails
            if not hasattr(self, '_yfinance_available'):
                try:
                    import yfinance as yf
                    self.yf = yf
                    self._yfinance_available = True
                except ImportError:
                    self.logger.warning("yfinance not available, using sample data")
                    self._yfinance_available = False
            
            if not self._yfinance_available:
                return self._generate_sample_chart(symbol, days)
                
            # Download market data
            self.logger.info(f"Downloading market data for {symbol}...")
            stock = self.yf.Ticker(symbol)
            hist = stock.history(period=f"{days}d")
            
            if hist.empty:
                self.logger.warning(f"No data found for symbol: {symbol}")
                return self._generate_sample_chart(symbol, days)
                    
            # Create figure with improved styling
            plt.style.use('default')
            plt.rcParams['axes.grid'] = True
            plt.rcParams['grid.linestyle'] = '--'
            plt.rcParams['grid.alpha'] = 0.7
            
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), gridspec_kw={'height_ratios': [3, 1]})
            
            try:
                # Plot closing prices
                ax1.plot(hist.index, hist['Close'], color='#1f77b4', linewidth=2)
                
                # Get company name if available
                try:
                    company_name = stock.info.get('shortName', symbol)
                except:
                    company_name = symbol
                    
                ax1.set_title(f'{company_name} - {days} Day Performance', 
                            fontsize=14, fontweight='bold')
                ax1.set_ylabel('Price (USD)', fontsize=10)
                
                # Format x-axis
                ax1.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
                ax1.xaxis.set_major_locator(mdates.WeekdayLocator(interval=7))
                
                # Calculate and plot volume
                ax2.bar(hist.index, hist['Volume'] / 1e6, color='#2ca02c', width=1.0)
                ax2.set_ylabel('Volume (M)', fontsize=10)
                
                # Calculate performance metrics
                start_price = hist['Close'].iloc[0]
                end_price = hist['Close'].iloc[-1]
                pct_change = ((end_price - start_price) / start_price) * 100
                
                # Add performance annotation
                color = 'green' if pct_change >= 0 else 'red'
                ax1.annotate(f'{pct_change:+.2f}%', 
                            xy=(hist.index[-1], end_price),
                            xytext=(10, 0), textcoords='offset points',
                            color=color, fontsize=12, fontweight='bold')
                
            except Exception as e:
                self.logger.error(f"Error plotting chart: {str(e)}")
                return self._generate_sample_chart(symbol, days)
                
            # Adjust layout and save
            plt.tight_layout()
            self._ensure_temp_dir()
            chart_path = os.path.join(self.temp_dir, f'market_chart_{symbol.replace("^", "")}.png')
            os.makedirs(os.path.dirname(chart_path), exist_ok=True)
            plt.savefig(chart_path, dpi=120, bbox_inches='tight')
            plt.close()
            
            return chart_path
            
        except Exception as e:
            self.logger.error(f"Error generating market chart: {str(e)}", exc_info=True)
            return self._generate_sample_chart(symbol, days)
    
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
    
    def create_pdf(
        self, 
        content: Dict[str, Any],
        title: str = "Financial Market Summary",
        subtitle: str = "Daily Market Intelligence Report",
        market_indices: List[str] = ['^GSPC', '^DJI', '^IXIC', '^FTSE'],
        translations: Dict[str, str] = None
    ) -> str:
        """
        Create a professional PDF report with articles and market charts.
        
        Args:
            content: Dictionary containing 'articles' list
            title: Main title of the report
            subtitle: Subtitle for the report
            market_indices: List of market indices to include charts for
            translations: Dictionary of translations to include in the report
            
        Returns:
            Path to the generated PDF file
        """
        try:
            # Initialize PDF with custom settings
            self._ensure_temp_dir()
            pdf = FPDF('P', 'mm', 'A4')
            pdf.set_auto_page_break(auto=True, margin=15)
            self._setup_fonts(pdf)
            
            # Create title page
            self._create_title_page(pdf, title, subtitle)
            
            # Add table of contents if there are multiple sections
            has_articles = bool(content.get('articles'))
            has_translations = bool(translations)
            
            if has_articles or has_translations:
                pdf.add_page()
                self._add_section_header(pdf, "Table of Contents")
                
                # Add TOC entries
                pdf.set_font('Arial', 'B', 12)
                pdf.cell(0, 10, "Market Overview", 0, 1, 'L')
                
                if has_articles:
                    pdf.cell(0, 10, "Latest News", 0, 1, 'L')
                if has_translations:
                    pdf.cell(0, 10, "Multilingual Summary", 0, 1, 'L')
            
            # Add market overview section
            pdf.add_page()
            self._add_section_header(pdf, "Market Overview", 1)
            
            # Add market summary if available
            if content.get('summary'):
                pdf.set_font('Arial', '', 11)
                pdf.multi_cell(0, 10, content['summary'])
                pdf.ln(10)
            
            # Add market charts in a grid
            if market_indices:
                # Calculate chart dimensions (2x2 grid)
                chart_width = 90
                chart_height = 60
                x_positions = [15, 110]  # Left and right positions
                y_positions = [pdf.get_y(), pdf.get_y() + chart_height + 10]
                
                for i, symbol in enumerate(market_indices[:4]):  # Max 4 charts
                    row = i // 2
                    col = i % 2
                    
                    # Add chart
                    chart_path = self._generate_market_chart(symbol)
                    if chart_path and os.path.exists(chart_path):
                        try:
                            pdf.image(
                                chart_path,
                                x=x_positions[col],
                                y=y_positions[row],
                                w=chart_width,
                                h=chart_height
                            )
                            # Add chart label
                            pdf.set_xy(x_positions[col], y_positions[row] + chart_height + 2)
                            pdf.set_font('Arial', 'I', 8)
                            pdf.cell(chart_width, 4, f"{symbol} - {datetime.now().strftime('%Y-%m-%d')}", 0, 1, 'C')
                        except Exception as e:
                            self.logger.error(f"Error adding chart {symbol}: {str(e)}")
            
            # Add news section if available
            if has_articles:
                pdf.add_page()
                self._add_section_header(pdf, "Latest News", 1)
                
                for article in content.get('articles', []):
                    self._add_article(pdf, article)
            
            # Add translations section if available
            if has_translations:
                pdf.add_page()
                self._add_translations_section(pdf, translations)
            
            # Save the PDF
            os.makedirs(self.output_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(self.output_dir, f"market_report_{timestamp}.pdf")
            pdf.output(output_path)
            
            # Clean up temporary files
            try:
                import shutil
                shutil.rmtree(self.temp_dir, ignore_errors=True)
            except Exception as e:
                self.logger.warning(f"Error cleaning up temporary files: {str(e)}")
            
            self.logger.info(f"PDF report generated: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Error generating PDF: {str(e)}", exc_info=True)
            raise

    def generate_report(self, title: str, subtitle: str, market_data: Dict[str, Any], 
                       output_file: str = None) -> str:
        """
        Generate a PDF report with the given content.
        
        Args:
            title: Report title
            subtitle: Report subtitle
            market_data: Dictionary containing market data including:
                - summary: Market summary text
                - news: List of news articles
                - charts: List of chart configurations
            output_file: Output file path (optional, will generate if not provided)
            
        Returns:
            Path to the generated PDF file
        """
        # Initialize PDF
        pdf = FPDF()
        self._setup_fonts(pdf)
        
        # Add title page
        self._create_title_page(pdf, title, subtitle)
        
        # Add summary section
        if 'summary' in market_data and market_data['summary']:
            self._add_section_header(pdf, "Market Summary")
            pdf.set_font('helvetica', '', 12)
            pdf.multi_cell(0, 10, market_data['summary'])
        
        # Add news section
        if 'news' in market_data and market_data['news']:
            self._add_section_header(pdf, "Latest News")
            for article in market_data['news']:
                self._add_article(pdf, article)
        
        # Add charts section
        if 'charts' in market_data and market_data['charts']:
            self._add_section_header(pdf, "Market Charts")
            for chart in market_data['charts']:
                chart_path = self._generate_market_chart(
                    chart.get('symbol', '^GSPC'),
                    chart.get('days', 30)
                )
                if chart_path and os.path.exists(chart_path):
                    pdf.add_page()
                    pdf.set_font('helvetica', 'B', 14)
                    pdf.cell(0, 10, chart.get('title', 'Market Chart'), 0, 1)
                    pdf.ln(5)
                    try:
                        pdf.image(chart_path, x=10, w=190)
                        # Clean up the temporary chart file
                        os.remove(chart_path)
                    except Exception as e:
                        self.logger.error(f"Error adding chart to PDF: {str(e)}")
        
        # Generate output filename if not provided
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"market_report_{timestamp}.pdf"
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
        output_path = os.path.join(self.output_dir, output_file)
        
        # Save the PDF
        pdf.output(output_path)
        self.logger.info(f"Generated report: {output_path}")
        
        return output_path
        
if __name__ == "__main__":
    # Example usage
    import json
    from dotenv import load_dotenv
    
    # Load environment variables
    load_dotenv()
    
    # Create sample content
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
    
    # Generate PDF
    pdf_generator = PDFGenerator()
    output_file = pdf_generator.create_pdf(
        content=sample_content,
        title="Financial Market Report",
        subtitle="Sample Report"
    )
    
    print(f"PDF generated: {output_file}")
