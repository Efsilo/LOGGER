import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime
import os


def logger(path):
    def __logger(old_function):
        def new_function(*args, **kwargs):
            result = old_function(*args, **kwargs)
            timestamp = datetime.now().strftime('%H:%M:%S')
            function_name = old_function.__name__
            if function_name == 'parse_article':
                if result and 'title' in result:
                    with open(path, 'a', encoding='utf-8') as log_file:
                        log_file.write(f'{timestamp} - Проверяем статью: "{result["title"][:50]}..."\n')
            elif function_name == 'check_keywords':
                search_text = args[0] if args else ""
                keywords = args[1] if len(args) > 1 else []
                found = result
                with open(path, 'a', encoding='utf-8') as log_file:
                    if found:
                        log_file.write(
                            f'{timestamp} - ✓ Найдены ключевые слова: {[k for k in keywords if k.lower() in search_text]}\n')
                    else:
                        log_file.write(f'{timestamp} - ✗ Ключевые слова не найдены\n')
            elif function_name == 'parse_habr_articles':
                if isinstance(result, list):
                    with open(path, 'a', encoding='utf-8') as log_file:
                        log_file.write(f'{timestamp} - === Парсинг завершен. Найдено статей: {len(result)} ===\n\n')
            return result
        return new_function
    return __logger

KEYWORDS = ['дизайн', 'фото', 'web', 'python']

@logger('habr_parser.log')
def make_request(url, headers):
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    return response

@logger('habr_parser.log')
def parse_article(article):
    title_element = article.find(['h2', 'h3']) or article.find('a', class_=re.compile(r'title'))
    if not title_element:
        return None
    title = title_element.get_text(strip=True)
    link_element = title_element.find('a') if title_element.name in ['h2', 'h3'] else title_element
    link = link_element.get('href')
    if link and not link.startswith('http'):
        link = 'https://habr.com' + link
    time_element = article.find('time')
    date_str = time_element.get('datetime') if time_element else ''
    formatted_date = "Дата не указана"
    if date_str:
        try:
            date_obj = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            formatted_date = date_obj.strftime('%d.%m.%Y')
        except:
            pass
    return {
        'title': title,
        'link': link,
        'date': formatted_date,
        'element': article
    }

@logger('habr_parser.log')
def extract_search_text(article_data):
    search_text = article_data['title'].lower()
    preview_elements = article_data['element'].find_all(['p', 'div'],
                                                        class_=re.compile(
                                                            r'formatted-body|article-formatted-body|post__text'))
    for elem in preview_elements:
        search_text += ' ' + elem.get_text(strip=True).lower()
    hubs = article_data['element'].find_all('a', class_=re.compile(r'hub-link|tm-publication-hub__link'))
    for hub in hubs:
        search_text += ' ' + hub.get_text(strip=True).lower()
    return search_text

@logger('habr_parser.log')
def check_keywords(search_text, keywords):
    return any(keyword.lower() in search_text for keyword in keywords)

@logger('habr_parser.log')
def parse_habr_articles():
    url = 'https://habr.com/ru/articles/'

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        if os.path.exists('habr_parser.log'):
            os.remove('habr_parser.log')
        with open('habr_parser.log', 'a', encoding='utf-8') as log_file:
            log_file.write(f"=== Начало парсинга Хабра {datetime.now().strftime('%d.%m.%Y %H:%M:%S')} ===\n")
            log_file.write(f"Ключевые слова: {KEYWORDS}\n\n")
        response = make_request(url, headers)
        soup = BeautifulSoup(response.text, 'html.parser')
        articles = soup.find_all('article')
        print("Подходящие статьи:")
        print("-" * 80)
        found_articles = []
        for article in articles:
            article_data = parse_article(article)
            if not article_data:
                continue
            search_text = extract_search_text(article_data)
            if check_keywords(search_text, KEYWORDS):
                print(f"{article_data['date']} – {article_data['title']} – {article_data['link']}")
                found_articles.append(article_data['title'])
        return found_articles
    except Exception as e:
        print(f"Ошибка: {e}")
        return []


if __name__ == "__main__":
    result = parse_habr_articles()
    print(f"\nНайдено статей: {len(result)}")
    print("Логи записаны в файл: habr_parser.log")