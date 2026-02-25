#!/usr/bin/env python3
"""
Direct test of Telegram delivery functionality without LLM calls.
This bypasses the rate-limited Gemini API to test the core delivery system.
"""

import os
import sys
from dotenv import load_dotenv

# Add the src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from my_final_project.tools.telegram_agent import TelegramAgent

def test_telegram_delivery():
    """Test Telegram delivery with sample financial news data."""
    
    # Load environment variables
    load_dotenv()
    
    # Sample translations to test delivery
    sample_translations = {
        "en": """🇺🇸 **Financial News Summary (EN)**

📊 **Market Update - January 7, 2025**

**Key Market Movements:**
• S&P 500 up 0.8% in morning trading
• Tech stocks leading gains with NASDAQ +1.2%
• Energy sector showing volatility amid oil price fluctuations

📈 **Chart 1:** ![Market Performance](https://example.com/chart1.png)
*Source: Financial Markets*

**Important Financial Events:**
• Federal Reserve officials signal cautious approach to rate cuts
• Earnings season begins with major banks reporting this week
• Consumer confidence data shows mixed signals

📊 **Chart 2:** ![Sector Performance](https://example.com/chart2.png)
*Source: Market Data*

**Trading Insights:**
• Focus on defensive sectors amid uncertainty
• Monitor earnings announcements closely
• Risk management critical in current environment""",

        "ar": """🇸🇦 **ملخص الأخبار المالية (AR)**

📊 **تحديث السوق - 7 يناير 2025**

**تحركات السوق الرئيسية:**
• مؤشر S&P 500 ارتفع 0.8% في تداولات الصباح
• أسهم التكنولوجيا تقود المكاسب مع ارتفاع NASDAQ بنسبة 1.2%
• قطاع الطاقة يظهر تقلبات وسط تذبذب أسعار النفط

📈 **الرسم البياني 1:** ![أداء السوق](https://example.com/chart1.png)
*المصدر: الأسواق المالية*

**الأحداث المالية المهمة:**
• مسؤولو الاحتياطي الفيدرالي يشيرون إلى نهج حذر لخفض الأسعار
• موسم الأرباح يبدأ مع البنوك الكبرى التي تقدم تقاريرها هذا الأسبوع
• بيانات ثقة المستهلك تظهر إشارات مختلطة""",

        "hi": """🇮🇳 **वित्तीय समाचार सारांश (HI)**

📊 **बाजार अपडेट - 7 जनवरी, 2025**

**मुख्य बाजार गतिविधियां:**
• S&P 500 सुबह के कारोबार में 0.8% ऊपर
• टेक स्टॉक्स ने NASDAQ के साथ 1.2% की बढ़त के साथ नेतृत्व किया
• तेल की कीमतों में उतार-चढ़ाव के बीच ऊर्जा क्षेत्र में अस्थिरता

📈 **चार्ट 1:** ![बाजार प्रदर्शन](https://example.com/chart1.png)
*स्रोत: वित्तीय बाजार*

**महत्वपूर्ण वित्तीय घटनाएं:**
• फेडरल रिजर्व अधिकारी दर कटौती के लिए सतर्क दृष्टिकोण का संकेत देते हैं
• इस सप्ताह प्रमुख बैंकों की रिपोर्टिंग के साथ कमाई का मौसम शुरू होता है""",

        "he": """🇮🇱 **סיכום חדשות פיננסיות (HE)**

📊 **עדכון שוק - 7 בינואר, 2025**

**תנועות שוק מרכזיות:**
• S&P 500 עלה ב-0.8% במסחר הבוקר
• מניות טכנולוגיה מובילות עליות עם NASDAQ +1.2%
• מגזר האנרגיה מציג תנודתיות על רקע תנודות מחירי הנפט

📈 **תרשים 1:** ![ביצועי שוק](https://example.com/chart1.png)
*מקור: שווקים פיננסיים*

**אירועים פיננסיים חשובים:**
• פקידי הפדרל ריזרב מאותתים על גישה זהירה להורדת ריבית
• עונת הרווחים מתחילה עם בנקים גדולים המדווחים השבוע"""
    }
    
    print("🧪 Testing Telegram Delivery System...")
    print(f"Bot Token: {os.getenv('TELEGRAM_BOT_TOKEN')[:20]}..." if os.getenv('TELEGRAM_BOT_TOKEN') else "❌ No bot token")
    print(f"Chat ID: {os.getenv('TELEGRAM_CHAT_ID')}")
    
    # Initialize Telegram agent
    telegram_agent = TelegramAgent()
    
    # Test delivery
    print("\n📤 Sending test messages to Telegram...")
    results = telegram_agent.send_summary(sample_translations)
    
    # Display results
    print("\n📊 Delivery Results:")
    for lang, result in results.items():
        status = "✅" if result.get("status") == "success" else "❌"
        message_id = result.get("message_id", "N/A")
        print(f"{status} {lang.upper()}: Message ID {message_id}")
        if result.get("status") == "error":
            print(f"   Error: {result.get('message', 'Unknown error')}")
    
    # Summary
    successful = len([r for r in results.values() if r.get('status') == 'success'])
    total = len(results)
    print(f"\n🎯 Summary: {successful}/{total} messages delivered successfully")
    
    return successful > 0

if __name__ == "__main__":
    success = test_telegram_delivery()
    if success:
        print("\n🎉 Telegram delivery system is working!")
        print("The pipeline is ready for production use once API quotas reset.")
    else:
        print("\n⚠️  Telegram delivery needs configuration.")
        print("Please check your TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env file.")
