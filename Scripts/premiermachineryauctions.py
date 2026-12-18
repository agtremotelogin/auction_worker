import os
import time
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
from datetime import timedelta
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
def premiermachineryauctions(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF): 
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    ##########################################################################
    def getdescription(url):
        driver.get(url)
        time.sleep(2)
        Description="\""+removeSpecialChars(driver.find_element_by_css_selector("td[class='description']").text)+"\""
        Location=driver.find_element_by_css_selector("p[class='mt-4']").text		
        driver.find_element_by_css_selector("td[class='titledatetime']").find_element_by_tag_name('a').click()
        time.sleep(2)
        AuctionDate=driver.find_element_by_css_selector("td[class='adatetime']").text
        return pd.Series([Description,AuctionDate,Location])    
    ##########################################################################
    driver.get("https://www.premiermachineryauctions.net/")
    time.sleep(10)
    time.sleep(3)    
    driver.find_element_by_css_selector("input[name='keyword']").send_keys(keyword)
    time.sleep(2)    
    driver.find_element_by_css_selector("input[name='search']").click()
    time.sleep(7)
    if driver.find_elements_by_xpath("//p[contains(text(), 'No data found.  Try another search.')]"):
        totalNoOfItemsInPage=0
        loops=0
    else:
        totalNoOfItemsInPage=int(driver.find_element_by_css_selector("td[class='searchinfo']").text.split('(')[1].split()[0])
        itemsperpage=50
        loops=int(totalNoOfItemsInPage/itemsperpage)+1            
    data=[]
    for loop in range(loops):
        for item in driver.find_element_by_id("DataTable").find_element_by_tag_name('tbody').find_elements_by_css_selector("tr[valign='top']"):
            Lot_No=item.find_elements_by_tag_name('td')[0].find_element_by_tag_name('a').text
            URL=item.find_elements_by_tag_name('td')[0].find_element_by_tag_name('a').get_attribute('href')
            Img_URL=item.find_elements_by_tag_name('td')[1].find_element_by_tag_name('img').get_attribute('src')
            Item_Name="\""+removeSpecialChars(item.find_elements_by_tag_name('td')[2].text)+"\""
            Auction_Type = 'For Auction'
            Auctioneer = 'premiermachineryauctions'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,URL,Img_URL,Item_Name,Auction_Type,Auctioneer,imageName])            
        try:
            driver.find_element_by_link_text("Next page").click()
            time.sleep(3)
        except:
            pass            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Auction_Type','Auctioneer','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Auction_Type','Auctioneer','imageName'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'premiermachineryauctions_'+keyword+'.csv'),index=False)  
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]                        
            datadf.to_csv(os.path.join(processeddataFloderpath,'premiermachineryauctions_'+keyword+'.csv'),index=False)
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf  
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 