from google.adk.agents import Agent, SequentialAgent, BaseAgent, InvocationContext
from google.adk.events import Event, EventActions
from typing import AsyncGenerator
from typing_extensions import override
from google.genai.types import Part


# Import tools
from tools.scrapping import scrape_all
from tools.utils import update_actualites


# Import libraries
from difflib import get_close_matches
import re
import logging
import os
 



# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HtmlContentFormatter(BaseAgent):
    """A custom agent to format newsletter content into HTML email template."""
    
    async def _run_async_impl(self, context: InvocationContext) -> AsyncGenerator[Event, None]:
        yield Event(
            author=self.name,
            content={"parts": [{"function_call": {"name": "format_html_newsletter", "args": {}}}]}
        )
        
        try:
            # Get newsletter content from the session state
            newsletter_content = context.session.state.get("newsletter_content", "")
            if not newsletter_content:
                print("⚠️ Warning: No newsletter content found for HTML formatting")
                return
            
            print(f"🎨 Formatting newsletter content into HTML template...")
            
            # Parse the newsletter content and convert to structured format for HTML
            articles = self._parse_newsletter_content(newsletter_content)
            
            if not articles:
                print("⚠️ Warning: Could not parse newsletter content into articles")
                return
            
            print(f"📝 Parsed {len(articles)} articles from newsletter content")
            
            # Update the HTML template
            updated_html_content = self._update_actualites_newsletter(articles)
            
            print(f"✅ Successfully generated HTML newsletter ({len(updated_html_content)} characters)")
            
            yield Event(
                author=self.name, 
                actions=EventActions(state_delta={
                    "updated_html_content": updated_html_content,
                    "html_formatted": True
                })
            )
            
        except Exception as e:
            print(f"❌ Error formatting HTML newsletter: {e}")
            logger.error(f"HTML formatting error: {e}")
    
    def _update_actualites_newsletter(self, articles):
        """Update the HTML newsletter template with articles."""
        import os
        
        # Read the HTML template
        template_path = "template/news_letter.html"
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"HTML template not found: {template_path}")
        
        with open(template_path, "r", encoding="utf-8") as file:
            html_content = file.read()
        
        # Update the HTML content with articles
        updated_html_content = update_actualites(html_content, articles)
        
        # Save the updated HTML
        output_path = "template/news_letter_updated.html"
        with open(output_path, "w", encoding="utf-8") as file:
            file.write(updated_html_content)
        
        print(f"💾 Saved updated HTML newsletter to: {output_path}")
        
        return updated_html_content
    
    def _parse_newsletter_content(self, newsletter_content: str) -> list:
        """
        Parse the newsletter content into structured articles for HTML formatting.
        Expected format: === ARTICLE N === followed by title and content.
        """
        articles = []
        
        print(f"📄 Raw newsletter content to parse:")
        print(f"{'='*50}")
        print(newsletter_content[:500] + "..." if len(newsletter_content) > 500 else newsletter_content)
        print(f"{'='*50}")
        
        # Split by the article separators
        article_sections = re.split(r'=== ARTICLE \d+ ===', newsletter_content)
        
        # Remove empty first section (before first separator)
        if article_sections and not article_sections[0].strip():
            article_sections = article_sections[1:]
        
        print(f"📊 Found {len(article_sections)} article sections after splitting")
        
        for i, section in enumerate(article_sections):
            if not section.strip():
                continue
            
            print(f"🔍 Processing section {i+1}: {section[:100]}...")
            
            # Split section into lines and extract title and content
            lines = [line.strip() for line in section.strip().split('\n') if line.strip()]
            
            if len(lines) >= 2:
                # First non-empty line is the title
                title = lines[0].strip()
                
                # Rest of the lines are content
                content_lines = lines[1:]
                content = ' '.join(content_lines).strip()
                
                articles.append({
                    "titre": title[:80],  # Limit title length
                    "contenu": content,
                    "source": "https://example.com"  # Default source, could be enhanced
                })
                
                print(f"✅ Extracted article: '{title[:50]}{'...' if len(title) > 50 else ''}'")
            else:
                print(f"❌ Section {i+1} doesn't have enough content (only {len(lines)} lines)")
        
        # If we couldn't parse enough articles, create placeholder ones
        while len(articles) < 3:
            placeholder_num = len(articles) + 1
            articles.append({
                "titre": f"AI Update #{placeholder_num}",
                "contenu": "Latest developments in AI technology and innovation.",
                "source": "https://example.com"
            })
            print(f"⚠️ Added placeholder article #{placeholder_num}")
        
        print(f"📋 Final result: {len(articles)} articles parsed successfully")
        return articles[:3]  # Ensure exactly 3 articles