import urllib.request
import urllib.parse
import re

def clean_html(text):
    return re.sub(r'<[^>]+>', '', text).strip()

def search_ddg(query):
    url = 'https://html.duckduckgo.com/html/?' + urllib.parse.urlencode({'q': query})
    req = urllib.request.Request(
        url,
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    )
    try:
        with urllib.request.urlopen(req) as response:
            html = response.read().decode('utf-8')
            
            # Find all title links
            titles = re.findall(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.DOTALL)
            # Find all snippets
            snippets = re.findall(r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>', html, re.DOTALL)
            
            print(f"Titles found: {len(titles)}")
            print(f"Snippets found: {len(snippets)}")
            
            # Combine them
            count = min(len(titles), len(snippets))
            extracted = []
            for i in range(count):
                href, title_raw = titles[i]
                title = clean_html(title_raw)
                snippet = clean_html(snippets[i])
                
                # Decode uddg URL
                target_url = href
                if 'uddg=' in href:
                    parsed = urllib.parse.urlparse(href)
                    query_params = urllib.parse.parse_qs(parsed.query)
                    if 'uddg' in query_params:
                        target_url = query_params['uddg'][0]
                
                extracted.append({
                    "title": title,
                    "url": target_url,
                    "snippet": snippet
                })
                
            print(f"\nExtracted {len(extracted)} results:")
            for idx, item in enumerate(extracted[:3], 1):
                print(f"[{idx}] {item['title']}")
                print(f"    URL: {item['url']}")
                print(f"    Snippet: {item['snippet']}\n")
                
    except Exception as e:
        print("Error:", e)

search_ddg("linked list cycle coding challenge")
