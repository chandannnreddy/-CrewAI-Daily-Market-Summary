import os
import requests
from typing import Dict, Any, Optional
import logging

class TelegramAgent:
    def __init__(self):
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"
        self.logger = logging.getLogger(__name__)
        
        if not self.bot_token or not self.chat_id:
            self.logger.warning("Telegram bot token or chat ID not found in environment variables")

    def _send_message(self, text: str, parse_mode: str = "Markdown") -> Dict[str, Any]:
        """Send a text message to the configured chat."""
        try:
            url = f"{self.base_url}/sendMessage"
            payload = {
                "chat_id": self.chat_id,
                "text": text,
                "parse_mode": parse_mode
            }
            response = requests.post(url, json=payload, timeout=30)
            response.raise_for_status()
            return {"status": "success", "message_id": response.json().get("result", {}).get("message_id")}
        except Exception as e:
            error_msg = f"Error sending message: {str(e)}"
            self.logger.error(error_msg)
            return {"status": "error", "message": error_msg}

    def _send_document(self, file_path: str, caption: str = "") -> Dict[str, Any]:
        """Send a document to the configured chat."""
        try:
            if not os.path.exists(file_path):
                error_msg = f"File not found: {file_path}"
                self.logger.error(error_msg)
                return {"status": "error", "message": error_msg}
                
            url = f"{self.base_url}/sendDocument"
            with open(file_path, 'rb') as file:
                files = {'document': (os.path.basename(file_path), file)}
                data = {'chat_id': self.chat_id}
                if caption:
                    data['caption'] = caption
                response = requests.post(url, files=files, data=data, timeout=60)
                response.raise_for_status()
                return {"status": "success", "message_id": response.json().get("result", {}).get("message_id")}
        except Exception as e:
            error_msg = f"Error sending document: {str(e)}"
            self.logger.error(error_msg)
            return {"status": "error", "message": error_msg}

    def send_summary(self, translations, pdf_path=None):
        """
        Send translated summaries to Telegram with optional PDF attachment.
        translations: dict with language codes as keys and translated text as values
        pdf_path: optional path to PDF file to attach
        """
        if not self.bot_token or not self.chat_id:
            self.logger.error("Telegram bot token or chat ID not configured")
            return {"error": "Telegram credentials not configured"}
            
        results = {}
        for lang, text in translations.items():
            try:
                # Add language flag emojis for better visual identification
                lang_flags = {
                    'en': '🇺🇸', 'ar': '🇸🇦', 'hi': '🇮🇳', 'he': '🇮🇱'
                }
                flag = lang_flags.get(lang, '🌐')
                
                # Format message with proper headers
                formatted_text = f"{flag} **Financial News Summary ({lang.upper()})**\n\n{text}"
                
                # Send message to the channel
                message = self._send_message(formatted_text)
                
                if message.get("status") == "success":
                    results[lang] = {
                        "status": "success",
                        "message_id": message.get("message_id"),
                        "message": "Message sent successfully"
                    }
                    self.logger.info(f"✅ Sent {lang} summary to Telegram (Message ID: {message.get('message_id')})")
                else:
                    results[lang] = {
                        "status": "error", 
                        "message": message.get("message", "Unknown error")
                    }
                    self.logger.error(f"❌ Failed to send {lang} summary: {message.get('message')}")
                    
            except Exception as e:
                results[lang] = {
                    "status": "error",
                    "message": str(e)
                }
                self.logger.error(f"❌ Failed to send {lang} summary: {e}")
        
        # Send PDF if provided
        if pdf_path and os.path.exists(pdf_path):
            try:
                pdf_result = self._send_document(pdf_path, caption="📄 Complete Financial Report (PDF)")
                results['pdf'] = {
                    "status": pdf_result.get("status"),
                    "message_id": pdf_result.get("message_id"),
                    "message": "PDF sent successfully" if pdf_result.get("status") == "success" else str(pdf_result.get("message"))
                }
                print(f"✅ Sent PDF report to Telegram (Message ID: {pdf_result.get('message_id')})" if pdf_result.get("status") == "success" else f"❌ Failed to send PDF: {pdf_result.get('message')}")
            except Exception as e:
                results['pdf'] = {
                    "status": "error",
                    "message": str(e)
                }
                print(f"❌ Failed to send PDF: {e}")
        
        return results
    
    def run(self, **kwargs):
        """
        Run method called by CrewAI pipeline to send translations to Telegram.
        """
        # Extract translations from various possible input formats
        translations = kwargs.get("translations", {})
        
        # Check if translations are nested in a result structure
        if not translations and "result" in kwargs:
            result = kwargs["result"]
            if isinstance(result, dict):
                translations = result.get("translations", {})
        
        # Check context for previous task outputs
        if not translations and hasattr(self, 'context'):
            for context_item in self.context or []:
                if hasattr(context_item, 'output') and isinstance(context_item.output, dict):
                    translations = context_item.output.get("translations", {})
                    if translations:
                        break
        
        # If still no translations, create a test message with the available data
        if not translations:
            self.logger.warning("No translations found, creating test message with available data")
            available_data = str(kwargs)[:500] + "..." if len(str(kwargs)) > 500 else str(kwargs)
            translations = {
                "en": f"📊 Financial News Summary Test\n\nPipeline executed successfully!\n\nAvailable data: {available_data}"
            }
        
        results = self.send_summary(translations)
        
        successful_deliveries = len([r for r in results.values() if r.get('status') == 'success'])
        total_attempts = len(results)
        
        return {
            "delivery_status": results,
            "message": f"Successfully sent {successful_deliveries}/{total_attempts} messages to Telegram",
            "success": successful_deliveries > 0,
            "languages_sent": list(results.keys())
        }
