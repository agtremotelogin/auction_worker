import os
import time
#os.chdir(r'C:\\Users\\admin')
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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def aepSurplus(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()	
    def getdescription(URL):
        driver.get(URL)
        time.sleep(5)
        try:            
            Description = "\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='custom_description']").text)+"\""
            #print(Description)	            
        except:
            Description=""       
        try:
            AuctionDate=driver.find_element(By.XPATH,"//*[@class='details_table main_details_table']/div[3]/span[2]").text.split()[0]
        except:
            AuctionDate="N/A"                      
        return pd.Series([Description,AuctionDate])	

    driver.get("https://www.aepsurplus.com/")
    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR,"form[name='toolbar_search_form']").click()
    time.sleep(2)	
    driver.find_element(By.CSS_SELECTOR,"div[class='expand_wrapper']").find_element(By.NAME,"searchWords").send_keys(keyword)
    time.sleep(2)
    try:
        driver.find_element(By.CSS_SELECTOR,"select[name='inVenues']").find_elements(By.TAG_NAME,"option")[1].click()
        time.sleep(2)	
    except:   
        pass
    driver.find_element(By.XPATH,"//form[@name='toolbar_search_form']/i[1]").click()#.find_element_by_class_name("mdi mdi-magnify search_icon")
    time.sleep(5)
	
    #print(driver.find_element_by_css_selector("h2[class='section_header']").text.split('[')[1].split(']')[0])
    totalnoofitemsonsite=int(driver.find_element(By.CSS_SELECTOR,"h2[class='section_header']").text.split('[')[1].split(']')[0])
    #print(totalnoofitemsonsite)
    if totalnoofitemsonsite==0:
        loops=0            
    else:
        loops=int(totalnoofitemsonsite/30)+1
    #print(loops)
    data = []
    for lo in range(loops):
        for prod in driver.find_element(By.CSS_SELECTOR,"div[class='item_results_grid']").find_elements(By.CSS_SELECTOR,"div[id^='item_']"): 
            #actions.move_to_element(prod).perform()
            try:
                Img_URL = prod.find_element(By.CSS_SELECTOR,"a[class='item_grid_element']").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL=''            
            Location = prod.find_element(By.CSS_SELECTOR,"p[class='ellipsis_overflow item_detail']").text
            #print(Location)
            Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='item_label']").text)+"\""
            #print(Item_Name)		
            URL = prod.find_element(By.CSS_SELECTOR,"a[class='item_grid_element']").get_attribute('href')
            #print("url=", URL)
            Auctioneer = "aepsurplus"
            Lot_No = prod.find_element(By.CSS_SELECTOR,"a[class='item_grid_element']").get_attribute('href').split('auctionID=')[1].split('&')[0]
            #print(Lot_No)
            Auction_Type = "For Auction"
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Img_URL,Location,Auction_Type,Item_Name,Lot_No, URL, Auctioneer,imageName])
        try:
            driver.find_element(By.CLASS_NAME,"load_more_container").find_element(By.TAG_NAME,'button').click()
            time.sleep(10)
        except:
            pass
    if loops == 0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Img_URL','Location','Auction_Type','Item_Name','Lot_No', 'URL', 'Auctioneer','imageName'])
        lengthOfDataFrame = pd.DataFrame(data, columns=['Img_URL','Location','Auction_Type','Item_Name','Lot_No', 'URL', 'Auctioneer','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'aepsurplus_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Description','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf
            datadf.to_csv(os.path.join(processeddataFloderpath,'aepsurplus_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]
