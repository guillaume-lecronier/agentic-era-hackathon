# AI Newsletter Agent

An automated newsletter generation system built with Google ADK that scrapes AI news, generates content using AI, formats it into HTML emails, and distributes to a contact list from Google Cloud Storage.

## Features

- 🔍 **Automated Web Scraping** - Scrapes articles from multiple AI news sources
- 🤖 **AI Content Selection** - Uses Gemini AI to select the most relevant articles
- ✍️ **AI Newsletter Writing** - Generates professional newsletter content
- 🎨 **HTML Email Templates** - Formats content into beautiful HTML emails
- 📂 **GCS Contact Management** - Reads recipient lists from Excel files in Google Cloud Storage
- 📧 **Gmail Integration** - Sends newsletters via Gmail API

## How It Works

The agent follows an 8-step automated workflow:

1. **Scrape Articles** - Collects latest articles from AI news sources
2. **Extract Titles** - Processes article titles for selection
3. **AI Selection** - Gemini AI selects 3 most relevant articles
4. **Content Extraction** - Retrieves full content of selected articles
5. **Newsletter Generation** - AI writes a professional newsletter
6. **HTML Formatting** - Converts content to HTML email template
7. **Contact Loading** - Reads email list from GCS bucket
8. **Email Distribution** - Sends HTML newsletter to all contacts

## Installation

1. **Create virtual environment:**
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Setup Google Cloud authentication:**
```bash
gcloud components update
gcloud auth application-default login
```

4. **Create .env file:**
```bash
GOOGLE_CLOUD_PROJECT="your-project-id"
GOOGLE_CLOUD_LOCATION="us-central1"
GOOGLE_GENAI_USE_VERTEXAI="True"
```

5. **Setup Gmail credentials:**
   - Place your `credentials.json` file in the `credentials/` folder
   - First run will open browser for OAuth consent

## Usage

### Automated Newsletter Generation
```bash
cd agent/
python run_newsletter_agent.py
```

This will automatically execute the entire workflow and send newsletters to all contacts.

### Using ADK Web Interface
```bash
adk web
```

## Configuration

- **Contact List**: Excel file at `gs://newsletter-bucket-hackaton/contacts/contact_list.xlsx`
- **Required columns**: `Name` and `e-mail`
- **HTML Template**: `agent/template/news_letter.html` (customizable email template)
- **Output**: Generated HTML newsletter saved as `agent/template/news_letter_updated.html`

## Project Structure

```
BE-Agents-Lab/
├── agent/                          # Main agent directory
│   ├── newsletter_agent.py         # Main newsletter workflow orchestrator
│   ├── run_newsletter_agent.py     # Automated execution script
│   ├── sub_agents/                 # Modular sub-agents
│   │   ├── scraper.py              # Web scraping agent
│   │   ├── title_extractor.py      # Article title extraction
│   │   ├── article_selector.py     # AI article selection
│   │   ├── content_extractor.py    # Article content extraction
│   │   ├── newsletter_writer.py    # AI newsletter generation
│   │   ├── html_formatter.py       # HTML template formatting
│   │   ├── contact_reader.py       # GCS contact list reader
│   │   └── gmail_sender.py         # Gmail email distribution
│   ├── tools/                      # Utility tools
│   │   ├── scrapping.py            # Web scraping utilities
│   │   ├── gcs_tool.py             # Google Cloud Storage integration
│   │   ├── gmail_tool.py           # Gmail API integration
│   │   └── utils.py                # HTML template utilities
│   └── template/                   # Email templates
│       ├── news_letter.html        # Base HTML email template
│       └── news_letter_updated.html # Generated newsletter output
├── credentials/                    # Gmail API credentials
└── requirements.txt                # Python dependencies
```

## Requirements

- Python 3.8+
- Google Cloud Project with enabled APIs:
  - Gmail API
  - Cloud Storage API
  - Vertex AI API
- Contact list Excel file in GCS bucket