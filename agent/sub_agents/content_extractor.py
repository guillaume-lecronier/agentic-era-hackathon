from google.adk.agents import Agent, SequentialAgent, BaseAgent, InvocationContext
from google.adk.events import Event, EventActions
from typing import AsyncGenerator
from typing_extensions import override
from google.genai.types import Part


# Import tools
from tools.gmail_tool import send_email

from tools.scrapping import scrape_all
from tools.utils import update_actualites
from tools.gcs_tool import read_excel_from_gcs  

# Import libraries
from difflib import get_close_matches
import re
import logging
import os
 



# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ContentExtractorAgent(BaseAgent):
    """A custom agent to extract content of selected articles."""
    async def _run_async_impl(self, context: InvocationContext) -> AsyncGenerator[Event, None]:
        yield Event(
            author=self.name,
            content={"parts": [{"function_call": {"name": "extract_article_content", "args": {}}}]}
        )
        all_articles = context.session.state.get("all_articles", [])
        selected_titles_str = context.session.state.get("selected_titles", "")
        
        # More robust parsing of selected titles
        selected_titles = self._parse_selected_titles(selected_titles_str)
        print(f"🎯 Processing {len(selected_titles)} selected articles:")
        
        content = ""
        found_articles = []
        available_titles = [article['title'] for article in all_articles]
        
        for title in selected_titles:
            title = title.strip()
            if not title:
                continue
                
            # Try exact match first
            matched_article = None
            for article in all_articles:
                if article['title'].strip() == title:
                    matched_article = article
                    break
            
            # If no exact match, try fuzzy matching
            if not matched_article:
                close_matches = get_close_matches(title, available_titles, n=1, cutoff=0.6)
                if close_matches:
                    for article in all_articles:
                        if article['title'] == close_matches[0]:
                            matched_article = article
                            print(f"   📍 Fuzzy matched: '{title}' → '{close_matches[0]}'")
                            break
            
            if matched_article:
                content += f"Title: {matched_article['title']}\nSource: {matched_article['source']}\nURL: {matched_article['url']}\n\n{matched_article['content']}\n\n---\n\n"
                found_articles.append(matched_article['title'])
                print(f"   ✅ Found: {matched_article['title'][:60]}{'...' if len(matched_article['title']) > 60 else ''}")
            else:
                print(f"   ❌ Not found: {title[:60]}{'...' if len(title) > 60 else ''}")
        
        print(f"📄 Successfully extracted content from {len(found_articles)} articles")
        yield Event(author=self.name, actions=EventActions(state_delta={
            "selected_articles_content": content,
            "found_articles_count": len(found_articles)
        }))
    
    def _parse_selected_titles(self, selected_titles_str: str) -> list:
        """Parse selected titles from LLM response, handling various formats."""
        if not selected_titles_str:
            return []
        
        # Remove common prefixes and clean up
        lines = selected_titles_str.strip().split('\n')
        titles = []
        
        for line in lines:
            # Remove numbering, bullets, and common prefixes
            cleaned = re.sub(r'^\s*[\d\-\*•]+\.?\s*', '', line.strip())
            cleaned = re.sub(r'^(Title:|Selected:|Article:)\s*', '', cleaned, flags=re.IGNORECASE)
            cleaned = cleaned.strip('"\'')
            
            if cleaned:
                titles.append(cleaned)
        
        return titles