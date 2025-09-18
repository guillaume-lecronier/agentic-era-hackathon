from google.adk.agents import Agent, SequentialAgent, BaseAgent, InvocationContext
from google.adk.events import Event, EventActions
from typing import AsyncGenerator
from typing_extensions import override
from google.genai.types import Part


# Import tools
from tools.scrapping import scrape_all 

# Import libraries
from difflib import get_close_matches
import re
import logging
import os
 



# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def web_scraper_tool() -> dict:
    """
    A tool that scrapes articles from various sources.
    """
    print("--- Tool: web_scraper_tool called ---")
    df = scrape_all()
    print(f"Found {len(df.to_dict('records'))} articles from scraping")
    return {"all_articles": df.to_dict('records')}

# --- Step 2: Custom Tool-running Agents (Inheriting from BaseAgent) ---

class ScraperToolAgent(BaseAgent):
    """A custom agent to run the web_scraper_tool without an LLM."""
    async def _run_async_impl(self, context: InvocationContext) -> AsyncGenerator[Event, None]:
        last_event = context.session.events[-1] if context.session.events else None
        user_message = ""
        if last_event and last_event.author == "user" and last_event.content and last_event.content.parts:
            user_message = last_event.content.parts[0].text

        
        tool_result = web_scraper_tool()
        print(f"🔍 Found {len(tool_result['all_articles'])} articles from scraping")
        if len(tool_result['all_articles']) == 0:
            print("⚠️ Warning: No articles found during scraping")
        yield Event(author=self.name, actions=EventActions(state_delta=tool_result))
            


