import requests
from bs4 import BeautifulSoup
import json
import re

URLS = {
    "ai": "https://abit.itmo.ru/program/master/ai",
    "ai_product": "https://abit.itmo.ru/program/master/ai_product"
}

PDF_LINKS = {
    "ai": "https://abit.itmo.ru/upload/10033-abit.pdf",
    "ai_product": "https://abit.itmo.ru/upload/10130-abit.pdf"
}

def find_academic_plan_link(soup):
    next_data_script = soup.find('script', id='__NEXT_DATA__')
    if next_data_script:
        try:
            data = json.loads(next_data_script.string)
            def find_pdf(obj):
                if isinstance(obj, dict):
                    for v in obj.values():
                        res = find_pdf(v)
                        if res:
                            return res
                elif isinstance(obj, list):
                    for v in obj:
                        res = find_pdf(v)
                        if res:
                            return res
                elif isinstance(obj, str) and ('/plan/abit/pdf' in obj or obj.endswith('.pdf')):
                    return obj
                return None
            pdf_link = find_pdf(data)
            return pdf_link
        except Exception as e:
            print('Ошибка при разборе __NEXT_DATA__:', e)
    return None

def parse_program(url, program_key):
    resp = requests.get(url)
    soup = BeautifulSoup(resp.text, 'html.parser')
    name = soup.find('h1').get_text(strip=True) if soup.find('h1') else ""

    desc = ""
    desc_span = soup.find('span', class_=lambda x: x and 'AboutProgram_aboutProgram__description' in x)
    if desc_span:
        desc = desc_span.get_text(separator='\n', strip=True)
    else:
        desc_block = soup.find('div', class_='about-program__desc')
        if desc_block:
            paragraphs = desc_block.find_all(['p', 'span'])
            for p in paragraphs:
                txt = p.get_text(strip=True)
                if txt:
                    desc = txt
                    break
            if not desc:
                desc_text = desc_block.get_text(separator='\n', strip=True)
                desc = desc_text.split('\n')[0]
        else:
            p = soup.find('p')
            if p:
                desc = p.get_text(strip=True)
    if len(desc) > 1000:
        desc = desc[:1000] + "..."

    duration = ""
    for div in soup.find_all(['div', 'span', 'li']):
        text = div.get_text(strip=True).lower()
        if (not duration) and ("длительность" in text and ("год" in text or "года" in text or "лет" in text)):
            match = re.search(r'(\d+)\s*(год[а]?|лет)', text)
            if match:
                duration = f'{match.group(1)} {match.group(2)}'
                break

    plan_link = find_academic_plan_link(soup)
    if plan_link:
        subjects = [f"Скачать учебный план: {plan_link}"]
    else:
        subjects = ["Учебный план не найден"]

    cost = ""
    for div in soup.find_all(['div', 'span', 'li']):
        text = div.get_text(strip=True).lower()
        if (not cost) and ("стоимость" in text and "₽" in text):
            match = re.search(r'(\d[\d\s]*₽)', text)
            if match:
                cost = match.group(1)

    return {
        "name": name,
        "desc": desc,
        "duration": duration,
        "cost": cost,
        "subjects": subjects
    }

def main():
    data = {}
    for key, url in URLS.items():
        print(f"Парсим {key}...")
        data[key] = parse_program(url, key)
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("Готово! Данные сохранены в data.json")

if __name__ == "__main__":
    main()