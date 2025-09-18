from bs4 import BeautifulSoup

def update_actualites(html_content, articles):
    """
    Update the 'actualité' section with exactly three columns (template-based).
    Each article is a dict: {"titre": str, "contenu": str, "source": str}
    """
    soup = BeautifulSoup(html_content, "html.parser")
    
    print(f"🔍 Looking for 'Latest News' section...")
    print(f"🔍 Received {len(articles)} articles to insert")
    
    # Find the H1 that contains "Latest News"
    actualite_section = soup.find("h1", string=None)
    while actualite_section and "Latest News" not in actualite_section.get_text():
        actualite_section = actualite_section.find_next("h1")
    if not actualite_section:
        raise ValueError("Section 'Latest News' not found")
    
    print(f"✅ Found 'Latest News' H1 section")
    
    # Go up to its parent table, then find the next multi-column table
    parent_table = actualite_section.find_parent("table")
    if not parent_table:
        raise ValueError("Could not find parent table of 'Latest News' section")
    
    print(f"✅ Found parent table")
    
    container_table = parent_table.find_next("table", class_="multi")
    if not container_table:
        raise ValueError("Columns container not found after 'Latest News'")
    
    print(f"✅ Found multi-column container table")
    
    # Clear old columns
    container_table.clear()
    row = soup.new_tag("tr")
    container_table.append(row)
    
    # Always 3 columns
    for i in range(3):
        col = soup.new_tag("th", **{
            "data-container": "true",
            "class": "columnContainer",
            "data-container-width": "33.33",
            "style": "vertical-align: top; padding: 7px; min-width: 180px; word-wrap: break-word;"
        })
        row.append(col)

        inner_table = soup.new_tag("table", width="100%", cellpadding="0", cellspacing="0", style="height: 100%;")
        col.append(inner_table)
        inner_tr = soup.new_tag("tr")
        inner_table.append(inner_tr)
        inner_th = soup.new_tag("th", **{"class": "columnContainer inner",
                                         "style": "padding: 7px; vertical-align: top; word-wrap: break-word; word-break: break-word;"})
        inner_tr.append(inner_th)

        if i < len(articles):
            article = articles[i]
            print(f"📝 Processing article {i+1}: {article.get('titre', 'NO TITLE')[:50]}...")
            print(f"   Keys available: {list(article.keys())}")
            
            # Title
            title_div = soup.new_tag("div", **{"data-editorblocktype": "Text", "style": "margin:10px;"})
            title_p = soup.new_tag("p")
            title_span = soup.new_tag("span", style="font-size:14px; font-weight:bold; font-family:Aptos;")
            title_span.string = article.get("titre", f"Article {i+1}")
            title_p.append(title_span)
            title_div.append(title_p)
            inner_th.append(title_div)

            # Content
            content_div = soup.new_tag("div", **{"data-editorblocktype": "Text", "style": "margin:10px;"})
            content_p = soup.new_tag("p")
            content_span = soup.new_tag("span", style="font-size:12px; font-family:Aptos; color:rgb(100,100,100);")
            content_span.string = article.get("contenu", "Content not available")
            content_p.append(content_span)
            content_div.append(content_p)
            inner_th.append(content_div)

            # "Learn more >" link
            link_div = soup.new_tag("div", **{"data-editorblocktype": "Text", "style": "margin:10px;"})
            link_a = soup.new_tag("a", href=article.get("source", "#"),
                                  style="text-decoration:underline; color:rgb(255,61,71); font-size:12px; font-family:Aptos;")
            link_a.string = "Learn more >"
            link_div.append(link_a)
            inner_th.append(link_div)
        else:
            print(f"📄 Column {i+1}: Empty (no more articles)")

    print(f"✅ Successfully updated HTML with {len(articles)} articles")
    return str(soup)
