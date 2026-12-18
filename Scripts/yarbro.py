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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def yarbro(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)       	
        try:
            Description= driver.find_element(By.XPATH,"//div[@class='active ins_cnt description-info-content']").text
            print(Description)
        except:
            try:		
                Description=driver.find_element(By.CSS_SELECTOR,"div[class='active ins_cnt description-info-content']").find_element(By.TAG_NAME,'ul').text
                print(Description)
            except:	
                Description='N/A'
        
        time.sleep(2)
       	
        Location='N/A'			
        try:
            AuctionDate=driver.find_element(By.XPATH,"//span[@class='right cur_time time-left']/span[2]").text
            print(AuctionDate)
        except:
            AuctionDate='N/A'	                       
        return pd.Series([Location,AuctionDate,Description])
    driver.get("https://bid.yarbro.com/search#")
    time.sleep(15)
    try:
        driver.find_element(By.CSS_SELECTOR,"a[class='magnifying-icon']").click()
        time.sleep(1)
    except:
        pass
    
    driver.find_element(By.CSS_SELECTOR,"input[id='txtSearch']").send_keys(keyword,Keys.ENTER)
    time.sleep(10)        
    try: 
        loops=int(driver.find_element(By.XPATH,"//span[@class='sam_qform_control_paginatorget-ctl']//span[last()-2]/a").text)    
    except:
        try:
            loops=int(driver.find_element(By.XPATH,"//span[@class='sam_qform_control_paginatorget-ctl']//span[@class='selected']").text)
        except:
            loops=0        
    data=[]    
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"li[class='item-block ']"):
            actions.move_to_element(prod).perform()
            Item_Name= prod.find_element(By.CSS_SELECTOR,"a[class='yaaa']").text
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.TAG_NAME,"figure").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.TAG_NAME,"figure").find_element(By.TAG_NAME,'a').get_attribute('href')
            Lot_nu=prod.find_element(By.CSS_SELECTOR,"div[class='bdttle']").find_element(By.TAG_NAME,'a').text
            Lot_No = Lot_nu.strip('LOT #')
            
            print(URL)
            print(Lot_No)
            Auctioneer='yarbro'
            Auction_Type='For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Auctioneer,Auction_Type,Img_URL,URL,imageName])
        try:
            actions = ActionChains(driver)
            actions.move_to_element(driver.find_element_by_link_text(str(lo+2))).perform()
            driver.find_element_by_link_text(str(lo+2)).click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','imageName'])  
        datadf.to_csv(os.path.join(rawdataFloderpath,'yarbro_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'yarbro_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]            