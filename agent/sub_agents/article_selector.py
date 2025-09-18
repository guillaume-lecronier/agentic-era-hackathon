from google.adk.agents import Agent, SequentialAgent, BaseAgent, InvocationContext


article_selector_agent = Agent(
    name="article_selector_agent",
    model="gemini-2.5-flash",
    instruction='''You are an article selection agent. From the following list of article titles, select the 3 most relevant for a newsletter on AI and technology. 

IMPORTANT: Return ONLY the exact titles of the selected articles, one per line, with no numbering, bullets, or additional text.

Example format:
Title of first selected article
Title of second selected article  
Title of third selected article

Article titles to choose from: {article_titles}''',
    output_key="selected_titles"
)