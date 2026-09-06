"""HTML parsing for loggator.com private events pages."""

from bs4 import BeautifulSoup


def extract_events_from_page(html, page_url):
    """Parse a page's HTML and return the list of events found on it"""
    soup = BeautifulSoup(html, 'html.parser')
    events = []

    table = soup.find('table')
    if table:
        rows = table.find_all('tr')
        for row in rows:
            cols = row.find_all('td')
            if len(cols) == 4:  # Data rows have 4 td
                event_link = cols[1].find('a')
                name = event_link.get_text(strip=True) if event_link else ''
                event_url = event_link['href'] if event_link else ''
                date_elem = cols[2].find('time')
                date = date_elem.get_text(strip=True) if date_elem else ''
                export_links = cols[3].find_all('a')
                export_url = export_links[1]['href'] if len(export_links) > 1 else ''

                if name:  # Valid event
                    events.append({
                        'name': name,
                        'date': date,
                        'event_url': event_url,
                        'export_url': export_url,
                        'page_url': page_url,
                        'location_data': ''
                    })

    return events


def find_next_page_url(html, current_url):
    """Find the next page URL from pagination"""
    soup = BeautifulSoup(html, 'html.parser')

    next_link = soup.find('a', string='Next ›') or soup.find('a', string='Next')
    if next_link and next_link.get('href'):
        return f"https://loggator.com{next_link['href']}"

    pagination = soup.find('div', class_='pagination') or soup.find_all('a', href=lambda x: x and 'page=' in x)
    if pagination:
        for link in pagination:
            if 'Next' in link.get_text():
                href = link.get('href')
                if href.startswith('/'):
                    return f"https://loggator.com{href}"
                elif href.startswith('http'):
                    return href

    return None
