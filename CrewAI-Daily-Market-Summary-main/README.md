# Financial News Pipeline

An automated financial news aggregation and distribution system that fetches, summarizes, translates, and delivers financial news via Telegram.

## 🚀 Features

- **Real-time News Fetching**: Uses Tavily API to search for the latest US financial news
- **AI-Powered Summarization**: Creates concise summaries using Gemini via LiteLLM
- **Multi-language Translation**: Translates summaries into Arabic, Hindi, and Hebrew
- **Visual Enhancement**: Adds relevant financial charts and images
- **Telegram Distribution**: Delivers formatted reports to Telegram channels
- **Scheduled Execution**: Runs automatically after market close

## 🏗️ Architecture

The system uses a CrewAI-based multi-agent architecture with 5 specialized agents:

1. **Search Agent**: Fetches financial news using Tavily API
2. **Summary Agent**: Creates trading-focused summaries using Gemini AI  
3. **Formatting Agent**: Enhances content with charts and visual elements
4. **Translation Agent**: Translates content into multiple languages
5. **Telegram Agent**: Delivers content to Telegram channels

## 📦 Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd my_final_project
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.template .env
# Edit .env with your API keys
```

## ⚙️ Configuration

### Required API Keys

Add these to your `.env` file:

```env
TAVILY_API_KEY=your_tavily_api_key
GEMINI_API_KEY=your_gemini_api_key
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id
MODEL=gemini/gemini-1.5-flash
```

## 🚀 Usage

### Run Once (Crew with YAML agents)
```bash
python -m my_final_project.main --once
```

### Scheduled Execution  
```bash
python -m my_final_project.main --schedule
```

### Run CrewAI Flow (end-to-end pipeline)
```bash
python -m my_final_project.flow_improved
```

### Test Telegram Delivery
```bash
python test_telegram_direct.py
```

## 📁 Project Structure

```
my_final_project/
├── src/
│   └── my_final_project/
│       ├── config/
│       │   ├── agents.yaml          # Agent configurations
│       │   ├── tasks.yaml           # Task definitions
│       │   └── config.py            # Configuration loader
│       ├── tools/
│       │   ├── search_agent.py      # News fetching with Tavily API
│       │   ├── summary_agent.py     # AI summarization with Gemini
│       │   ├── formatting_agent.py  # Visual enhancement
│       │   ├── translation_agent.py # Multi-language translation
│       │   ├── telegram_agent.py    # Telegram delivery
│       │   ├── pdf_generator.py     # PDF creation utilities
│       │   └── pdf_generator_agent.py # PDF agent wrapper
│       ├── crew.py                  # CrewAI orchestration (YAML agents/tasks)
│       ├── flow_improved.py         # CrewAI Flow orchestration (guardrails, end-to-end)
│       ├── main.py                  # Application entry point
│       └── scheduler.py             # Task scheduling
├── .env                             # Environment variables (create from template)
├── .env.template                    # Environment template
├── requirements.txt                 # Python dependencies
├── pyproject.toml                   # Project metadata
├── test_telegram_direct.py          # Telegram delivery test
└── README.md                        # This file
```

## 🔧 API Integrations

### Tavily API
- Searches trusted financial news sources (Reuters, Bloomberg, CNBC, etc.)
- Filters for recent US market news
- Returns structured article data with relevance scoring

### Gemini (via LiteLLM)
- Generates concise financial summaries (<500 words)
- Translates content while preserving formatting
- Maintains financial terminology accuracy

### Telegram Bot API
- Sends formatted messages to channels with emoji flags
- Supports rich text formatting (Markdown)
- Real-time delivery confirmation

## 📊 Output Formats

### Text Summaries
- **Length**: Under 500 words per language
- **Focus**: Trading insights and market movements
- **Languages**: English, Arabic, Hindi, Hebrew
- **Format**: Structured with clear sections

### Visual Elements
- **Charts**: 2 strategically placed financial charts (from sources and/or synthetic market charts)
- **Sources**: Proper attribution for all visuals
- **Integration**: Seamlessly embedded in text flow

## 📝 Logging

Comprehensive logging system:
- **Application logs**: Detailed execution tracking
- **Market logs**: `financial_market_summary.log` 
- **Console output**: Real-time progress with timestamps
- **Error tracking**: Full stack traces for debugging

## 🛠️ Troubleshooting

### Common Issues

1. **API Rate Limits**: 
   - Gemini free tier: 50 requests/day
   - Solution: Wait 24 hours or upgrade to paid plan

2. **Telegram Permissions**: 
   - Ensure bot has channel posting permissions
   - Verify chat ID is correct (negative for channels)

3. **News Access**: 
   - Some sites may block automated requests
   - Tavily API handles this automatically

### Debug Commands
```bash
# Test individual components
python -c "from src.my_final_project.tools.search_agent import SearchAgent; print(SearchAgent().run())"
python test_telegram_direct.py
```

## ✅ Deliverables (what to submit)

- Runnable Python code using CrewAI Flow + tools
- Example PDF report in `reports/` with charts/images and at least two languages
- Clear documentation (this README) describing architecture and approach
- Short video of running the code end-to-end (Flow or main)

## 🎯 Production Deployment

The pipeline is **production-ready** with:
- ✅ Real API integrations (Tavily, Gemini, Telegram)
- ✅ Error handling and retry mechanisms  
- ✅ Multi-language support with proper formatting
- ✅ Automated scheduling capabilities
- ✅ Comprehensive logging and monitoring

### Deployment Checklist
- [ ] All API keys configured in `.env`
- [ ] Telegram bot permissions set
- [ ] Virtual environment activated
- [ ] Dependencies installed
- [ ] Test run completed successfully

## 📄 License

This project is licensed under the MIT License.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes  
4. Test thoroughly
5. Submit a pull request
