from google.adk.agents import Agent, SequentialAgent, BaseAgent, InvocationContext
from google.adk.events import Event, EventActions
from typing import AsyncGenerator
from typing_extensions import override
from google.genai.types import Part
import logging

from sub_agents.scraper import ScraperToolAgent
from sub_agents.title_extractor import TitleExtractorAgent
from sub_agents.article_selector import article_selector_agent
from sub_agents.content_extractor import ContentExtractorAgent
from sub_agents.newsletter_writer import newsletter_writer_agent
from sub_agents.html_formatter import HtmlContentFormatter
from sub_agents.contact_reader import ContactReaderAgent
from sub_agents.gmail_sender import GmailSenderToolAgent


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NewsletterFlowAgent(BaseAgent):
    """
    Custom agent for newsletter generation and distribution workflow.
    
    This agent orchestrates the complete newsletter workflow:
    1. Scrapes articles from various sources
    2. Extracts article titles
    3. Selects most relevant articles using AI
    4. Extracts content of selected articles
    5. Generates newsletter content using AI
    6. Formats newsletter into HTML email template
    7. Reads contact list from GCS bucket
    8. Sends newsletter via Gmail to all contacts
    """
    
    # Field declarations for Pydantic
    scraper_agent: BaseAgent
    title_extractor_agent: BaseAgent
    article_selector_agent: Agent
    content_extractor_agent: BaseAgent
    newsletter_writer_agent: Agent
    html_formatter_agent: BaseAgent
    contact_reader_agent: BaseAgent
    gmail_sender_agent: BaseAgent
    
    model_config = {"arbitrary_types_allowed": True}
    
    def __init__(self, name: str):
        """Initialize the NewsletterFlowAgent with all sub-agents."""
        # Create sub-agents
        scraper_agent = ScraperToolAgent(name="scraper_agent")
        title_extractor_agent = TitleExtractorAgent(name="title_extractor_agent")
        content_extractor_agent = ContentExtractorAgent(name="content_extractor_agent")
        html_formatter_agent = HtmlContentFormatter(name="html_formatter_agent")
        contact_reader_agent = ContactReaderAgent(
            name="contact_reader_agent",
            bucket_name="newsletter-bucket-hackaton",
            object_key="contacts/contact_list.xlsx"
        )
        gmail_sender_agent = GmailSenderToolAgent(name="gmail_sender_agent")
        
        # Define the sub_agents list for the framework
        sub_agents_list = [
            scraper_agent,
            title_extractor_agent,
            article_selector_agent,
            content_extractor_agent,
            newsletter_writer_agent,
            html_formatter_agent,
            contact_reader_agent,
            gmail_sender_agent,
        ]
        
        super().__init__(
            name=name,
            scraper_agent=scraper_agent,
            title_extractor_agent=title_extractor_agent,
            article_selector_agent=article_selector_agent,
            content_extractor_agent=content_extractor_agent,
            newsletter_writer_agent=newsletter_writer_agent,
            html_formatter_agent=html_formatter_agent,
            contact_reader_agent=contact_reader_agent,
            gmail_sender_agent=gmail_sender_agent,
            sub_agents=sub_agents_list,
        )
    
    @override
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        """
        Implements the custom orchestration logic for the newsletter workflow.
        Auto-starts the workflow without requiring user input.
        """
        logger.info(f"[{self.name}] Starting newsletter generation workflow automatically...")
        
        try:
            # 1. Scrape Articles
            logger.info(f"[{self.name}] Step 1: Scraping articles from various sources...")
            async for event in self.scraper_agent.run_async(ctx):
                logger.info(f"[{self.name}] Scraper event: Articles found")
                yield event
            
            # Check if articles were scraped before proceeding
            all_articles = ctx.session.state.get("all_articles", [])
            if not all_articles:
                logger.error(f"[{self.name}] No articles found during scraping. Aborting workflow.")
                return
            
            logger.info(f"[{self.name}] Successfully scraped {len(all_articles)} articles")
            
            # 2. Extract Article Titles
            logger.info(f"[{self.name}] Step 2: Extracting article titles...")
            async for event in self.title_extractor_agent.run_async(ctx):
                logger.info(f"[{self.name}] Title extractor event")
                yield event
            
            # 3. Select Most Relevant Articles
            logger.info(f"[{self.name}] Step 3: Selecting most relevant articles...")
            async for event in self.article_selector_agent.run_async(ctx):
                logger.info(f"[{self.name}] Article selector event")
                yield event
            
            # Check if articles were selected
            selected_titles = ctx.session.state.get("selected_titles", "")
            if not selected_titles:
                logger.error(f"[{self.name}] No articles were selected. Aborting workflow.")
                return
            
            # 4. Extract Content of Selected Articles
            logger.info(f"[{self.name}] Step 4: Extracting content of selected articles...")
            async for event in self.content_extractor_agent.run_async(ctx):
                logger.info(f"[{self.name}] Content extractor event")
                yield event
            
            # Check if content was extracted
            selected_content = ctx.session.state.get("selected_articles_content", "")
            if not selected_content:
                logger.error(f"[{self.name}] No content extracted from selected articles. Aborting workflow.")
                return
            
            # 5. Generate Newsletter Content
            logger.info(f"[{self.name}] Step 5: Generating newsletter content...")
            async for event in self.newsletter_writer_agent.run_async(ctx):
                logger.info(f"[{self.name}] Newsletter writer event")
                yield event
            
            # Check if newsletter was generated
            newsletter_content = ctx.session.state.get("newsletter_content", "")
            if not newsletter_content:
                logger.error(f"[{self.name}] No newsletter content generated. Aborting workflow.")
                return
            
            # 6. Format Newsletter into HTML Template
            logger.info(f"[{self.name}] Step 6: Formatting newsletter into HTML email template...")
            async for event in self.html_formatter_agent.run_async(ctx):
                logger.info(f"[{self.name}] HTML formatter event")
                yield event
            
            # Check if HTML was generated
            html_content = ctx.session.state.get("updated_html_content", "")
            if not html_content:
                logger.warning(f"[{self.name}] HTML formatting failed, proceeding with plain text email...")
            else:
                logger.info(f"[{self.name}] Successfully generated HTML newsletter")
            
            # 7. Read Contact List from GCS
            logger.info(f"[{self.name}] Step 7: Reading contact list from GCS...")
            async for event in self.contact_reader_agent.run_async(ctx):
                yield event
                
            # 8. Send Newsletter via Gmail
            logger.info(f"[{self.name}] Step 8: Sending newsletter via Gmail...")
            async for event in self.gmail_sender_agent.run_async(ctx):
                logger.info(f"[{self.name}] Gmail sender event")
                yield event
            
            logger.info(f"[{self.name}] Newsletter workflow completed successfully!")
            
        except Exception as e:
            logger.error(f"[{self.name}] Error in newsletter workflow: {e}")
            # You might want to yield an error event here
            yield Event(
                author=self.name,
                actions=EventActions(state_delta={"workflow_error": str(e)})
            )


# Create the newsletter flow agent instance
newsletter_workflow_agent = NewsletterFlowAgent(name="newsletter_workflow_agent")

# For the ADK to recognize this agent, we need to assign it to a variable named root_agent.
root_agent = newsletter_workflow_agent