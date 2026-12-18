import os
import time
import sys
#os.chdir(r'C:\DataExtraction\Allsurpluse')
from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import pandas as pd
import time
import re
from selenium.webdriver.common.action_chains import ActionChains
import numpy as np
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from datetime import datetime
import glob
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
options = Options()
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from path import Path
import logging
import os
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
dataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
 

def equipmentfacts(keyword):
    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)

        Auction_Type="For Auction"
            
			
        try:
            Location=driver.find_element_by_css_selector("div[class='divider']").find_element_by_xpath("//*[@class='cf']/span").text
            
        except:
            Location=driver.find_element_by_xpath("//*[@id='listing-top-information']/div[2]/div[1]/div[4]/span").text
        
        try:
            AuctionDate=driver.find_element_by_css_selector("div[class='font14']").find_element_by_class_name('nobr').text
        except:
            AuctionDate=driver.find_element_by_xpath("//*[@id='listing-top-information']/div[2]/div[1]/div[2]/span[2]").text
        try:
            Description=driver.find_element_by_css_selector("div[class='information-box']").find_element_by_tag_name('div').text
        except:
            Description=driver.find_element_by_xpath("//*[@id='listing-bottom-information']/div[1]/div").text			
            
                        
        return pd.Series([Auction_Type,Location,AuctionDate,Description])	
    driver.get('https://www.equipmentfacts.com/')
    time.sleep(10)
    driver.find_element_by_name("keywords").send_keys(keyword)
    time.sleep(5)	
    driver.find_element_by_class_name("quick-search-ddmenu").find_element_by_css_selector("input[type='submit']").click()
    time.sleep(10)
    print(driver.find_element_by_css_selector("span[id='listings-matches']").text)
    totalnoofitemsonsite=int(driver.find_element_by_css_selector("span[id='listings-matches']").text)
    print(totalnoofitemsonsite)
    if totalnoofitemsonsite==0:
        loops=0            
    else:
        loops=int(totalnoofitemsonsite/25)+1
    print(loops)            
    data=[]
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements_by_css_selector("div[class='border-bottom p-top-20 p-bottom-10 cf listing click-tracking   ']"):
            actions.move_to_element(prod).perform()
            Lot_No=prod.find_element_by_css_selector("div[class='lot-number']").text
            print(Lot_No)
            Item_Name=prod.find_element_by_css_selector("div[class='listing-name']").find_element_by_tag_name('a').text
            print(Item_Name)
            try:
                Img_URL=prod.find_element_by_css_selector("div[class='col thumb cf crop']").get_attribute('src')
                print(Img_URL)			
            except:
                Img_URL=prod.find_element_by_css_selector("div[class='col thumb cf ']").get_attribute('src')
                print(Img_URL)
            URL=prod.find_element_by_css_selector("div[class='listing-name']").find_element_by_tag_name('a').get_attribute('href')
            print(URL)
            Auctioneer=''
            data.append([Lot_No,Item_Name,Auctioneer,Img_URL,URL])
        try:
            driver.find_element_by_css_selector("div[class='icon icon-chevron-thin-right pagination--control--icon']").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Img_URL','URL'])
        datadf[['Lot_No','Location','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
        datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
        datadf.to_csv(os.path.join(dataFloderpath,'equipmentfacts'+keyword+'.csv'),index=False)
        driver.close()