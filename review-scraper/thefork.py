import sys
from botasaurus.browser import browser, Driver, Wait
from botasaurus.profiles import Profiles
from botasaurus.user_agent import UserAgent
from botasaurus.soupify import soupify
from datetime import datetime, timedelta
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from scraping import Scraping
import time
import random
from changeip import refresh_connection
import json
import os
import requests

API_TOKEN_PROD="Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJpYXQiOjE3MTc1MjEzNDAsImV4cCI6MzI3MjcyMTM0MCwicm9sZXMiOlsiUk9MRV9FUkVQIiwiUk9MRV9DVVNUT01FUiIsIlJPTEVfQVBJIiwiUk9MRV9VU0VSIl0sInVzZXJuYW1lIjoic2NyYXBAbmV4dGllcy5sYW4ifQ.SOZZSGN2srNGnR79SIlYkxIoi6_4Ei-wLA6uh5tWmbkBDtnQX50uuLO2ZEX_yymEouvC97WQUzWo2-_ArBzXnkyHzHZnAtIbZ23FHN3UGkKoez_z6r6zS3iUQV66xywwiEnPUMGzHK8nfZIy5hLdYzFxG937U3nrQN7IJ2neLnzeIid8VIz-m9rulDkKRkDC_C8BEdg5E_N5KGlyZSb14KqTha0-3WTTBt6wFhQIKY70FsdWClCGB_WwSUaAT_aSCZNZxcbDa6z9IS7Tw_auwCuyJfj8_Pztpy9eHswE_Nw3niHJJQz5yZBZoonpHS7poIPxZCzbF1qGFAmAG_jk4A"
API_ENDPOINT = "https://api.nexties.fr/api/review/multi"




def check_element_by_locator(element:object, locator:dict) -> bool:
    print(f"locator {locator}")
    element_found = False
    if locator['by_tag_only']:
        element_found = bool(element.find(locator['tag']))
    else:
        element_found = bool(element.find(locator['tag'], {locator['attr_key']:locator['attr_value']}))
    return element_found

def create_selector(locator:dict) -> str:
    return f"{locator['tag']}[{locator['attr_key']}='{locator['attr_value']}']"

def get_element_by_locator(element:object, locator:dict) -> object | None:
    if locator['by_tag_only']:
        element_found = element.find(locator['tag'])
        return element_found
    else:
        element_found = element.find(locator['tag'], {locator['attr_key']:locator['attr_value']})
        return element_found

def get_all_element_by_locator(element:object, locator:dict) -> object | None:
    if locator['by_tag_only']:
        element_found = element.find_all(locator['tag'])
        return element_found
    else:
        element_found = element.find_all(locator['tag'], {locator['attr_key']:locator['attr_value']})
        return element_found

def extract_element_by_locator(element:object, locator:dict, default:object=None) -> object | None:
    def clean_text(source:str) -> str:
        try:
            text = source.replace('\xa0', ' ').replace('\u00e9', 'é').replace('\u00a0', '').replace('\u00f3','ó').replace('\u2022', '').strip()
        except:
            pass
        return text

    if not element and not locator:
        return default
    
    if locator['by_tag_only']:
        element = element.find(locator['tag'])
    else:
        element = element.find(locator['tag'], {locator['attr_key']:locator['attr_value']})
    if element:
        match locator['target']:
            case "text":
                return clean_text(element.get_text())
            case "attribute":
                return clean_text(element[locator['value_attr']])
            case "child":
                sub_element = ''
                if locator['child']['by_tag_only']:
                    sub_element = element.find(locator['child']['tag'])
                else:
                    sub_element = element.find(locator['child']['tag'], {locator['child']['attr_key']:locator['child']['attr_value']})
                if locator['child']['target'] == 'attribute':
                    return clean_text(sub_element[locator['child']['value_attr']])
                else:
                    return clean_text(sub_element.get_text().strip())

    else:
        print('element not found')
        return

class TheForkPageExtractor():
    def __init__(self, page_data_source:dict, selectors:dict, settings:int, language:str, establishment:str) -> list | None:
        self.page_data_source = page_data_source
        self.selectors = selectors
        self.settings = settings
        self.language = language
        self.establishment = establishment

        self.page_data = []
        self.cleaned_data = []
        self.lang = ''
        self.source = 'thefork'
        self.novisitday = '1'

        self.get_lang()
        self.extract()
        self.normalize_data()
        self.save()

    def get_lang(self) -> None:
        self.lang = urlparse(self.page_data_source['url']).netloc.split('.')[-1].lower()


    def format_date(self, date_str:str) -> object:
        today = datetime.now()
        date = None
        date_str = date_str.lower()
        if 'hier' in date_str:
            date =  (datetime.now() - timedelta(days=-1)).strftime('%d/%m/%Y')
        elif 'il y a' in date_str:
            date_split = date_str.replace('il ','').strip().split(' ')
            if date_split[0] == "1":
                if date_split[1] == "jour":
                    date = datetime.strftime(today + timedelta(days=-1), '%d/%m/%Y')
                if date_split[1] == "semaine":
                    date = datetime.strftime(today + timedelta(days=-7), '%d/%m/%Y')
                if date_split[1] == "mois":
                    date = datetime.strftime(today + timedelta(days=-31), '%d/%m/%Y')
                if date_split[1] == "an":
                    date = datetime.strftime(today + timedelta(days=-365), '%d/%m/%Y')
            else:
                if date_split[1] == "jours":
                    date = datetime.strftime(today + timedelta(days=-(int(date_split[0]))), '%d/%m/%Y')
                if date_split[1] == "semaines":
                    date = datetime.strftime(today + timedelta(days=-7*(int(date_split[0]))), '%d/%m/%Y')
                if date_split[1] == "mois":
                    date = datetime.strftime(today + timedelta(days=-31*(int(date_split[0]))), '%d/%m/%Y')
        #fin format date for new type hotel page 17 12 2024

        return date

    def get_last_date(self) -> datetime:
        return datetime.strptime(self.cleaned_data[-1]['date_review'], '%d/%m/%Y')

    def clean_author(self, author:str) -> object:
        if author and author != "":
            return author
        return None

    def clean_comment(self, comment:str) -> object:
        if comment and comment != "":
            comment.replace('$', 'USD').replace('\n', '').strip()
            return comment
        return None

    def clean_rating(self, rating:str) -> object:
        rating = rating.replace(',', '.')
        return rating

    def clean_date_review(self, date:str) -> object:
        return self.format_date(date)

    def clean_date_visit(self, date:str) -> object:
        return self.format_date(date)

    def clean_url(self, url:str=None) -> str:
        return self.page_data_source['url']

    def normalize_data(self) -> None:
        for data in self.page_data:
            new_data = {}
            for key in list(data.keys()):
                cleaner = getattr(self, f"clean_{key}")
                new_data[key] = cleaner(data[key])

            new_data['source'] = self.source
            new_data['language'] = self.language
            new_data['settings'] = self.settings
            new_data['novisitday'] = self.novisitday
            new_data['establishment'] = self.establishment

            #10 04 2025 , es établissements n'ont pas de langue depuis l'api, et ça bloque le sauvegarde, ajout langue selon site:
            if new_data['language'] == None:
                new_data['language'] = self.lang

            if 'https://' not in new_data['url']:
                new_data['url'] = 'https://' + new_data['url']
            self.cleaned_data.append(new_data)

    def extract(self):
        reviews = get_all_element_by_locator(self.page_data_source['web_page'], self.selectors['reviews'])
        print(f"==> {len(reviews)} cards found")
        if reviews:
            for item in reviews:
                review = {}
                for key in list(self.selectors['review'].keys()):
                    review[key] = extract_element_by_locator(item, self.selectors['review'][key])
                review['url'] = self.page_data_source['url']
                valid_data = True

                for key in list(review.keys()):
                    if review[key] is None:
                        if key == 'url':
                            continue
                        else:
                            valid_data = False
                            print(review)

                if valid_data:
                    self.page_data.append(review)

        self.normalize_data()
        with open(f'./output/data_{self.establishment}.json',encoding='utf-8', mode='a') as openfile:
            openfile.write(json.dumps(self.cleaned_data, indent=4))

    def post_request(self, cleaned_data:list) -> None:
        global API_ENDPOINT, API_TOKEN_PROD
        data = { "data_content": cleaned_data }
        encoded_data = json.dumps(data)
        try:
            response = requests.post(
                url= API_ENDPOINT,
                headers = {
                    'Authorization': API_TOKEN_PROD
                },
                data=encoded_data,
                verify=False,
                timeout=60)
            print(f"server response {response.status_code}")
            print(response.json())
        except Exception as e:
            print(e)

    def post_data(self) -> None:
        """## Post data to the API

        ### Args:
            - `cleaned_data (list)`: data to be sent
        """
        print("data cleaned")
        print(self.cleaned_data)
        cleaned_data = []
        data_count = len(self.cleaned_data)
        if data_count % 50 > 1:
            cleaned_data = self.split_data(self.cleaned_data, by=50)


        for i in cleaned_data:
            self.post_request(i)
            time.sleep(1)

        

    def split_data(self, data_to_split:list, by:int) -> list:
        """## split a large of list of data in to small list

        ### Args:
            - `data_to_split (list)`: list of big data to b
            - `by (int)`: number of peace of list

        ### Returns:
            - `list`: list contains splitted list of data
        """
        return [data_to_split[i:i + by] for i in range(0, len(data_to_split), by)]

    def save(self) -> None:
        """## Post correct data to the API
        """
        print(" ==> saving ...")


        data_count = len(self.cleaned_data)
        print(f" {data_count} data to upload")
        print(self.cleaned_data)
        self.post_data()

def display_reviews(driver:Driver, from_index:int=0):
    print("displaying reviews")
    cards_elements = []
    try:
        driver.select("div[data-testid='review-list-wrapper']").scroll_into_view()
        driver.short_random_sleep()
        cards_elements = driver.select_all("li[data-testid='restaurant-page-review-item']")
    except Exception as e:
        print("card container not found or selectors invalid")
        pass
    print(f"{len(cards_elements)} reviews found")
    print("card container not found or selectors invalid")

def load_selectors(selector_name:str) -> dict:
    """## Load the selector from the json file
    ### Args:
        - `selector_name (str)`: the key name of the selector to be load
    ### Returns:
        - `dict`: the value of selector
    """

    with open(f"{os.path.abspath(__file__).replace('.py', '.json')}", 'r') as openfile:
        data = json.load(openfile)
        # print(data)
        try:
            return data[selector_name]
        except KeyError:
            return

def build_selectors(page:str, selectors:list) -> dict | None:
    """## generate a selector from multiple selectors saved
    ### Args:
        - `page (str)`: web page source code
        - `selectors (list)`: selectors which has multiple value
    ### Returns:
        - `dict | None`: dictionary contains correct selector for the page or None if not found or missing
    """

    new_selector = {
        "pagination_type": selectors['pagination_type'],
        "reviews": {},
        "review": {}
    }

    print("  ==> checking selectors")
    #check the correct container locator
    for container in selectors['container_locator']:
        if bool(get_element_by_locator(page, container)):
            new_selector['container_locator'] = container
            break

    container = get_element_by_locator(page, new_selector['container_locator'])

    #check the correct paginator locator
    for paginator in selectors['paginator_locator']:
        print('  ==> checking paginator')
        if bool(get_element_by_locator(container, paginator)):
            new_selector['paginator_locator'] = create_selector(paginator)
            break

    #check the reviews locator
    print(f"selectors reviews {selectors['reviews']}")
    for item in selectors['reviews']:
        if check_element_by_locator(page, item):
            new_selector['reviews'] = item
            break

    if bool(new_selector['reviews']):
        reviews = get_all_element_by_locator(container, new_selector['reviews'])
        #get first review in order to check key locator
        review = reviews[0]
        required_review_keys = [item for item in list(selectors['review'].keys()) if item not in selectors['optional_fields']]
        for key in required_review_keys:
            for item_locator in selectors['review'][key]:
                if get_element_by_locator(review, item_locator):
                    # assing the key of review with the correct selector
                    new_selector['review'][key] = item_locator
                    break

        #check missing key of review selector
        current_new_selector_keys = [item for item in list(new_selector['review'].keys()) if item not in selectors['optional_fields']]
        if set(required_review_keys) == set(current_new_selector_keys):
            print(' ==> valid selector generated')
            return new_selector
        else:
            print("  ==> selectors have missing keys")
            for key in required_review_keys:
                if key not in list(new_selector['review'].keys()) and key != 'url':
                    print(f"  => {key} correct selector not found")
                    print(new_selector)
                    return
    print(" ==> No reviews selector valid ")
    print(" ==> please check page and add it on selector file")
    input(" ==> press ctr + C and run again to retry or enter to by pass")


@browser(user_agent=UserAgent.RANDOM,
         headless=False,
         add_arguments=[
                "---disable-translate",
                "--disable-geolocation",
                "--disable-gpu",
                "--disable-fingerprinting"])
def thefork_task(driver: Driver, data:list):
    print(f"path : {os.path.abspath(__file__)}")
    driver.get(data['url'])
    driver.short_random_sleep()
    driver.reload()
    print("sleeping 20s")
    time.sleep(20)

    waiting_time = 1
    while not driver.current_url == f"{data['url']}/avis":
        print(f" waiting for {waiting_time}")
        driver.wait_for_page_to_be(expected_url=f"{data['url']}/avis", wait=Wait.VERY_LONG)
        waiting_time += 1
        if waiting_time >= 10:
            break

    page_index = 1

    selectors = load_selectors('thefork')


    for container_selector in selectors['container_locator']:
        try:
            driver.select(create_selector(container_selector)).scroll_into_view()
        except:
            pass
    
    display_reviews(driver)
    t = None 

    while True:
        print(f"extracting page {page_index}")
        cards_count = len(driver.select("ul[class='css-hgplra elkhwc30']").select_all("li[data-testid='restaurant-page-review-item']"))
        try:
            show_more = driver.select("button[class='css-wpc1ci']")
            if show_more:
                show_more.click(wait=Wait.SHORT)
        except:
            print("No more reviews found or more selector changed")
            break

        valid_selector = build_selectors(soupify(driver.page_html), selectors)
        page_data_source = {'web_page':soupify(driver.select(create_selector(valid_selector['container_locator']))), 'url': driver.current_url}
        
        
        t = TheForkPageExtractor(
        page_data_source=page_data_source,
        selectors=valid_selector,
        settings=data['id'],
        establishment=data['establishment_id'],
        language=data['language'])
        t.post_data()

        if 'paginator_locator' in list(valid_selector.keys()):
            try:
                last_review = driver.select_all("li[data-testid='restaurant-page-review-item]")[-1]
                last_review.scorll_into_view()
                next_page = driver.select(create_selector(valid_selector['paginator_locator']))
                if bool(next_page):
                    next_page.scroll_into_view()
                    driver.short_random_sleep()
                    if (data['last_review_date'] == None) or (data['last_review_date'] == ""):
                        if t.get_last_date() < (datetime.now() - timedelta(days=365)):
                            print(f"{t.get_last_date()} < {(datetime.now() - timedelta(days=365))}")
                            print("Last date valid reached")
                            break

                    page_index += 1
                else:
                    break
            except:
                print("failed to click next")
                pass
        

    driver.short_random_sleep()
    driver.close()

# if __name__=='__main__':
#     providers = [
#         {'id': 32, 'caption': None, 'settings_positioning': None, 'section': None, 'external_url': None, 'no_tracking': None, 'establishment_name': 'Le Simple Goût Des Choses', 'enable': True, 'settings_language': None, 'establishment_id': 10, 'establishment_tag': '654de1cdcf4e9', 'idprovider': 10, 'category': 'Platform', 'source': 'Thefork', 'url': 'https://www.thefork.fr/restaurant/le-simple-gout-des-choses-r380773', 'language': None, 'last_review_date': None, 'last_comment_date': None, 'last_post_date': None}
#     ]

#     thefork_task(providers)