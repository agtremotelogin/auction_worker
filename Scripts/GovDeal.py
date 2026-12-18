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
import sys
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars
def GovDeal(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()     
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            WebDriverWait(driver, 30).until(expected_conditions.presence_of_element_located((By.ID, "container_mst")))
        except TimeoutException as ex:
            driver.refresh()
        return "\""+removeSpecialChars(driver.find_element_by_xpath("""//*[@id="container_mst"]/div[3]/div/table[1]/tbody/tr[2]""").text)+"\""
		
    driver.get("https://www.govdeals.com/")
    time.sleep(5)
    driver.find_element_by_id("f_Item").send_keys(keyword)
    driver.find_element_by_css_selector("button[class='btn btn-custom text-light']").click()
    time.sleep(5)
    try:
        totalNoOfItemsOnPage=int(driver.find_element_by_id("pagination_2").text.split("through")[1].strip().split('of')[0])     
        totalNoOfItemsOnSite=int(driver.find_element_by_id("pagination_2").text.split("of")[1].strip())
        loopNoOfTime=int(totalNoOfItemsOnSite/totalNoOfItemsOnPage)+1
    except:
        try:
            loopNoOfTime=int(driver.find_element_by_id("pagination_2").text.split("Item ")[1].strip().split('of')[0]) 
        except:
            if driver.find_element_by_xpath("//b[contains(text(), 'No items currently listed for sale.')]"):
                totalNoOfItemsOnSite=0
                loopNoOfTime=0        
    print("loopNoOfTime",loopNoOfTime)
    data=[]
    lotlist=[]
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements_by_id("boxx_row"):
            Img_URL=prod.find_element_by_id("result_col_1").find_element_by_tag_name('img').get_attribute('src')
            Item_Name="\""+removeSpecialChars(prod.find_element_by_id("result_col_2").find_element_by_tag_name('a').text)+"\""
            URL=prod.find_element_by_id("result_col_2").find_element_by_tag_name('a').get_attribute('href')
            Location=prod.find_element_by_id("result_col_3").text.strip()
            AuctionDate=prod.find_element_by_id("result_col_4").text.strip()
            Lot_No=prod.find_element_by_class_name("small").text.strip()
            Auction_Type='Not available'
            Auctioneer='GovDeal'
            data.append([Lot_No,Item_Name, Location, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL])        
        try:
            driver.find_elements_by_xpath("//a[contains(text(), '>>')]")[0].click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])      
        datadf.to_csv(os.path.join(rawdataFloderpath,'govdeal_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf['Description'] = datadf.apply(lambda row:GetDetailsOfItem(row['URL']) , axis = 1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'govdeal_'+keyword+'.csv'),index=False)
            driver.close()        
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    
    
    
        
    