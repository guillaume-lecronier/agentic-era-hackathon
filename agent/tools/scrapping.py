import requests
from bs4 import BeautifulSoup
import pandas as pd
import json
from urllib.parse import urljoin
from datetime import datetime, timedelta

URL_MISTRAL_AI = 'https://mistral.ai/fr/news/'
URL_ANTHROPIC = 'https://www.anthropic.com/news'
URL_OPENAI = 'https://openai.com/news/'
URL_TECHCRUNCH = 'https://techcrunch.com/latest/'
URL_FT = 'https://www.ft.com/'
URL_GOOGLE_NEWS = 'https://news.google.com/home?hl=fr&gl=FR&ceid=FR%3Afr'

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
}

def scrape_mistral_ai():
    articles_data = []
    response = requests.get(URL_MISTRAL_AI, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")
    # Find the JSON data in the page source
    page_source = str(soup)
    start_index = page_source.find('{\\"posts\\":')
    end_index = page_source.find('}]}]}],')
    
    if start_index != -1 and end_index != -1:
        json_data = page_source[start_index:end_index+1].replace('\\"', '"')
    else:
        json_data = '{}'
    list_of_articles = json.loads(json_data)['posts']
    for article in list_of_articles:
        title = article['title']
        url = URL_MISTRAL_AI + article['slug']
        date = article['date']
        response_article = requests.get(url, headers=headers)
        soup_article = BeautifulSoup(response_article.text, "html.parser")
        content = ''
        article_content = soup_article.select_one('div.blog-rich-text')
        if article_content:
            paragraphs = article_content.find_all('p', {'dir': 'ltr'})
            content = ' '.join(p.get_text(strip=True) for p in paragraphs)
        
        articles_data.append({
            'source': 'mistral.ai',
            'title': title,
            'url': url,
            'date': date,
            'content': content,
        })
    return articles_data

def scrape_anthropic():
    response = requests.get(URL_ANTHROPIC, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")
    articles_data = []

    # Find all post cards
    post_cards = soup.select('a.PostCard_post-card__z_Sqq')
    
    for card in post_cards:
        # Get the relative URL and make it absolute
        relative_url = card.get('href', '')
        url = urljoin(URL_ANTHROPIC, relative_url)
        
        # Get the title
        title_element = card.select_one('h3.PostCard_post-heading__Ob1pu')
        title = title_element.get_text(strip=True) if title_element else ''
        
        # Get the date
        date_element = card.select_one('div.PostList_post-date__djrOA')
        date = date_element.get_text(strip=True) if date_element else ''
        
        # Get article content
        article_response = requests.get(url, headers=headers)
        article_soup = BeautifulSoup(article_response.text, "html.parser")
        content = ''
        article_content = article_soup.select_one('div.Body_body__XEXq7')
        if article_content:
            paragraphs = article_content.find_all('p')
            content = ' '.join(p.get_text(strip=True) for p in paragraphs)
        
        articles_data.append({
            'source': 'anthropic',
            'title': title,
            'url': url,
            'date': date,
            'content': content,
        })
    return articles_data

def scrape_techcrunch():
    articles_data = []
    for i in range(1, 2): # Scrape only the first page for brevity
        response = requests.get(URL_TECHCRUNCH + f'page/{i}/', headers=headers)
        soup = BeautifulSoup(response.text, "html.parser")

        # Find all article list items
        article_items = soup.select('li.wp-block-post')

        for article in article_items:
            # Get the title and URL
            title_link = article.select_one('.loop-card__title-link')
            if title_link:
                title = title_link.get_text(strip=True)
                url = title_link.get('href', '')

                # Get the date
                date_element = article.select_one('time.loop-card__meta-item')
                date = date_element.get('datetime') if date_element else ''

                # Get article content
                article_response = requests.get(url, headers=headers)
                article_soup = BeautifulSoup(article_response.text, "html.parser")
                content = ''
                # article_content = article_soup.select_one('div.article-content')
                # if article_content:
                #     paragraphs = article_content.find_all('p')
                #     content = ' '.join(p.get_text(strip=True) for p in paragraphs)
                article_content = article_soup.select_one('div.entry-content')
                if article_content:
                    # Get all paragraphs with class wp-block-paragraph
                    paragraphs = article_content.select('p.wp-block-paragraph')
                    # Join the text from all paragraphs
                    content = ' '.join(p.get_text(strip=True) for p in paragraphs)
                articles_data.append({
                    'source': 'techcrunch',
                    'title': title,
                    'url': url,
                    'date': date,
                    'content': content
                })

    return articles_data

def scrape_all():
    # Scrape data from all sources
    mistral_data = scrape_mistral_ai()
    techcrunch_data = scrape_techcrunch()
    anthropic_data = scrape_anthropic()

    # Combine all data into a single list
    all_articles = mistral_data + techcrunch_data + anthropic_data

    # Convert to DataFrame
    df = pd.DataFrame(all_articles)
    
    # Filter articles from the last 2 weeks
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    # two_weeks_ago = datetime.now() - timedelta(weeks=2)
    # df = df[df['date'] >= two_weeks_ago]
    
    # Convert dates back to strings for JSON serialization compatibility
    # Replace NaT values with empty strings and format the rest
    df['date'] = df['date'].dt.strftime('%Y-%m-%d %H:%M:%S').fillna('')
    
    return df
