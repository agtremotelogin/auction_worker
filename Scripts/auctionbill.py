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
 
#chromeDriverPath=r'C:\chromedriver_win32\chromedriver.exe'
def auctionbill(keyword):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    
    def getdescription(url):
        driver.get(url)
            
        #WebDriverWait(driver, 30).until(expected_conditions.presence_of_element_located((By.ID, "lot-detail-content-container")))
        time.sleep(2)
        imgurls=[]
        for img in driver.find_elements_by_css_selector("div[class='owl-item']"):
            imgurls.append(img.find_element_by_tag_name('img').get_attribute('src'))
        
        try:
            description=driver.find_element_by_css_selector("div[class='main large-6 medium-6 columns']").text
        except:
            description=''
                
        return pd.Series([",".join(imgurls),description])
    
    driver.get("https://www.auctionbill.com/")
    time.sleep(5)
    
    
    driver.find_element_by_css_selector("input[name='keyword']").send_keys(keyword)
    
    driver.find_element_by_xpath("""//*[@id="search-toggle"]/div/div/form/a/i""").click()
    time.sleep(5)
    
    if driver.find_element_by_css_selector("div[class='upcoming-count large-3 medium-4 small-12 columns']").text=='No upcoming auctions are available':
        totalnoofprducts=0
    else:
        totalnoofprducts=int(driver.find_element_by_css_selector("div[class='upcoming-count large-3 medium-4 small-12 columns']").text.split()[0])
        
    
        
    data=[]
    if totalnoofprducts==0:
        driver.close()
    else:
        for prod in driver.find_element_by_id("list-view").find_elements_by_tag_name("li"):
            url=prod.find_element_by_css_selector("a[class='cover']").get_attribute('href')
            itemtitle=prod.find_element_by_css_selector("a[class='cover']").get_attribute('title')
            auctiondate=prod.find_element_by_css_selector("span[itemprop='startDate']").text
            auctioneer=prod.find_element_by_css_selector("span[class='bright single']").text
            auctiontype=prod.find_element_by_css_selector("span[class='gray single']").text.split('-')[1].strip()
            location=prod.find_element_by_css_selector("span[class='dark bottom']").text
            lotno=prod.find_element_by_css_selector("a[class='cover']").get_attribute('href').split('-')[-1].split('.')[0]
            data.append([url,itemtitle,auctiondate,auctioneer,auctiontype,location,lotno,'auctionbill'+keyword])
        datadf=pd.DataFrame(data,columns=['url','itemtitle','auctiondate','auctioneer','auctiontype','location','lotno','keyword'])
        datadf[['imgurl','description']] = datadf[['url']].apply(lambda x: getdescription(x[0]) , axis=1)
        datadf.to_csv(os.path.join(dataFloderpath,'auctionbill'+keyword+'.csv'),index=False)
        driver.close()      