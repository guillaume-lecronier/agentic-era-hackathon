#!/usr/bin/env python3
"""
Example script showing how to auto-start the newsletter agent workflow.
This script demonstrates how to run the newsletter generation workflow
without requiring any user input.
"""

import asyncio
import logging
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai import types
from newsletter_agent import root_agent
import os 
from dotenv import load_dotenv

load_dotenv()

GOOGLE_CLOUD_PROJECT=os.getenv("GOOGLE_CLOUD_PROJECT")
GOOGLE_CLOUD_LOCATION=os.getenv("GOOGLE_CLOUD_LOCATION")
GOOGLE_GENAI_USE_VERTEXAI=os.getenv("GOOGLE_GENAI_USE_VERTEXAI")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)



# Constants
APP_NAME = "newsletter_app"
USER_ID = "newsletter_user"
SESSION_ID = "newsletter_session_001"

# Initial state - can be empty since the agent auto-starts
INITIAL_STATE = {
    "auto_start": True,
    "workflow_name": "AI Newsletter Generation"
}

async def setup_session_and_runner():
    """Set up the session service and runner."""
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=APP_NAME, 
        user_id=USER_ID, 
        session_id=SESSION_ID, 
        state=INITIAL_STATE
    )
    logger.info(f"Initial session state: {session.state}")
    
    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service
    )
    return session_service, runner

async def run_newsletter_workflow():
    """
    Auto-start the newsletter workflow without requiring user input.
    The agent will automatically:
    1. Scrape articles from various sources
    2. Extract article titles
    3. Select most relevant articles using AI
    4. Extract content of selected articles
    5. Generate newsletter content using AI
    6. Format newsletter into professional HTML email template
    7. Read contact list from GCS bucket (newsletter-bucket-hackaton)
    8. Send newsletter via Gmail to all contacts (HTML format if template available)
    """
    
    logger.info("🚀 Starting automated newsletter generation workflow...")
    
    try:
        session_service, runner = await setup_session_and_runner()
        
        # Create a minimal "auto-start" message to trigger the workflow
        # The agent is designed to auto-start regardless of the message content
        content = types.Content(
            role='user', 
            parts=[types.Part(text="Start newsletter generation workflow")]
        )
        
        events = runner.run_async(
            user_id=USER_ID, 
            session_id=SESSION_ID, 
            new_message=content
        )
        
        # Process all events from the workflow
        event_count = 0
        final_response = "No final response captured."
        
        async for event in events:
            event_count += 1
            logger.info(f"📨 Event {event_count} from [{event.author}]: {type(event).__name__}")
            
            # Capture potential final responses
            if event.is_final_response() and event.content and event.content.parts:
                final_response = event.content.parts[0].text
                logger.info(f"📋 Final response from [{event.author}]: {final_response[:100]}...")
            
            # Log state changes
            if hasattr(event, 'actions') and event.actions and event.actions.state_delta:
                delta_keys = list(event.actions.state_delta.keys())
                if delta_keys:
                    logger.info(f"🔄 State updated with keys: {delta_keys}")
        
        # Get final session state
        final_session = await session_service.get_session(
            app_name=APP_NAME, 
            user_id=USER_ID, 
            session_id=SESSION_ID
        )
        
        # Print workflow results
        print("\n" + "="*60)
        print("🎉 NEWSLETTER WORKFLOW COMPLETED")
        print("="*60)
        print(f"📊 Total events processed: {event_count}")
        
        if final_session and final_session.state:
            state = final_session.state
            
            # Show key metrics from the workflow
            if 'all_articles' in state:
                print(f"🔍 Articles scraped: {len(state['all_articles'])}")
            
            if 'article_titles' in state:
                print(f"📝 Article titles extracted: {len(state['article_titles'])}")
            
            if 'found_articles_count' in state:
                print(f"✅ Articles processed: {state['found_articles_count']}")
            
            if 'newsletter_content' in state:
                newsletter_length = len(state['newsletter_content'])
                print(f"📄 Newsletter generated: {newsletter_length} characters")
            
            if 'updated_html_content' in state:
                html_length = len(state['updated_html_content'])
                print(f"🎨 HTML newsletter formatted: {html_length} characters")
                print(f"💾 HTML newsletter saved to: news_letter_updated.html")
            
            if 'contact_count' in state:
                contact_count = state['contact_count']
                print(f"📋 Contacts loaded: {contact_count} recipients")
            
            if 'email_id' in state:
                email_format = "HTML" if state.get('updated_html_content') else "Plain Text"
                recipient_count = state.get('contact_count', 1)
                print(f"📧 Email sent ({email_format}) to {recipient_count} recipients with ID: {state['email_id']}")
            
            # Show any errors
            if 'workflow_error' in state:
                print(f"❌ Workflow error: {state['workflow_error']}")
        
        print("="*60)
        logger.info("✨ Newsletter workflow execution completed!")
        
    except Exception as e:
        logger.error(f"❌ Error running newsletter workflow: {e}")
        raise

if __name__ == "__main__":
    # Run the newsletter workflow
    asyncio.run(run_newsletter_workflow())
