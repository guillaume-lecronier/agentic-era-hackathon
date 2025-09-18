from google.adk.agents import Agent, SequentialAgent, BaseAgent, InvocationContext
from google.adk.events import Event, EventActions
from typing import AsyncGenerator
from typing_extensions import override
from google.genai.types import Part


# Import tools


# Import libraries
from difflib import get_close_matches
import re
import logging
import os
 



# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TitleExtractorAgent(BaseAgent):
    """A custom agent to extract titles from the scraped articles."""
    async def _run_async_impl(self, context: InvocationContext) -> AsyncGenerator[Event, None]:
        yield Event(
            author=self.name,
            content={"parts": [{"function_call": {"name": "extract_article_titles", "args": {}}}]}
        )
        all_articles = context.session.state.get("all_articles", [])
        titles = [article['title'] for article in all_articles]
        print(f"📝 Extracted {len(titles)} article titles for selection")
        for i, title in enumerate(titles[:5]):  # Show first 5 titles
            print(f"   {i+1}. {title[:80]}{'...' if len(title) > 80 else ''}")
        if len(titles) > 5:
            print(f"   ... and {len(titles)-5} more")
        yield Event(author=self.name, actions=EventActions(state_delta={"article_titles": titles}))

