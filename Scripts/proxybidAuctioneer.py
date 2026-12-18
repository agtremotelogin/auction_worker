import os
import time
import sys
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
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars
def proxybidAuctioneer(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(url):
        driver.get(url)
        try:
            time.sleep(1)
            websiteName=driver.find_element_by_css_selector("div[class='companyContact']").find_element_by_tag_name("a").get_attribute("href")
            print(websiteName)
            return pd.Series([websiteName])
        except:
            return pd.Series([""])    
    
    driver.get('https://www.proxibid.com/asp/auction-companies.asp')
    time.sleep(5)
    '''driver.find_element_by_id("search-marketplace").send_keys(keyword)
    driver.find_element_by_id("search-button").click()
    time.sleep(10)'''
    
    #totalnoofitems=int(driver.find_element_by_id("resultCount").text.split()[0])
    FinalInsertedCount=0
    totalnoofitems=0
    if totalnoofitems==0:
        loops=27
    else:
        
        loops=int(totalnoofitems/25)+1
        print(loops)
    data=[]
    nextPage=0
    for lo in range(loops):
        print(lo)
        #actions = ActionChains(driver)
        for prod in driver.find_elements_by_css_selector("div[class='AHLine']"):
            #actions.move_to_element(prod).perform()
            #Lot_No=prod.find_element_by_css_selector("span[class='text-uppercase']").find_element_by_xpath('..').text.split(":")[1].strip()
            Item_Name=prod.find_element_by_css_selector("a[class='AHLink']").text
            print("Item_Name",Item_Name)			
            url=prod.find_element_by_css_selector("a[class='AHLink']").get_attribute('href')
            print("url",url)
            Location=prod.find_element_by_css_selector("div[class='SName']").text
            data.append([Item_Name,url,Location])
        try:
            nextPage=nextPage+1
            print("nextPage",nextPage)
            time.sleep(1)			
            driver.find_element_by_css_selector("div[id='AHIndex']").find_elements_by_tag_name("a")[nextPage].click()
            time.sleep(5)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','url','Location'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','url','Location'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'ProxybidAuctioneer_'+keyword+'.csv'),index=False)
        datadf[['websiteName']] = datadf[['url']].apply(lambda x: getdescription(x[0]) , axis=1)
        datadf.to_csv(os.path.join(processeddataFloderpath,'ProxybidAuctioneer_'+keyword+'.csv'),index=False)
        driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount)]         