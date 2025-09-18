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


class GmailSenderToolAgent(BaseAgent):
    """A custom agent to run the send_gmail_tool."""
    async def _run_async_impl(self, context: InvocationContext) -> AsyncGenerator[Event, None]:
        # Access content from the accumulated state - prioritize HTML if available
        html_content = context.session.state.get("updated_html_content", "")
        newsletter_content = context.session.state.get("newsletter_content", "No newsletter content available")
        found_articles_count = context.session.state.get("found_articles_count", 0)
        
        # Get contact list from session state
        contact_emails = context.session.state.get("contact_emails", ["guillaume.lecronier@bearingpoint.com"])
        contact_count = len(contact_emails)
        
        # Use HTML content if available, otherwise fall back to plain text
        email_body = html_content if html_content else newsletter_content
        is_html = bool(html_content)
        
        print(f"📧 Sending newsletter to {contact_count} recipients ({'HTML' if is_html else 'Plain Text'})")
        
        yield Event(
            author=self.name,
            content={"parts": [{"function_call": {"name": "send_email", "args": {}}}]}
        )
        try:
            # Send email with the generated content (HTML if available, otherwise plain text)
            tool_result = send_email(
                to=contact_emails,  # Use dynamic contact list from GCS
                subject="BearingPoint Hackathon Newsletter - Latest Updates", 
                body=email_body,
                html=is_html  # Set html=True when sending HTML content
            )
            print(f"✅ Successfully sent email with ID: {tool_result}")
            # Wrap the result in a dictionary since EventActions expects state_delta to be a dict
            yield Event(author=self.name, actions=EventActions(state_delta={"email_id": tool_result}))
        except Exception as e:
            print(f"❌ Error sending email: {e}")