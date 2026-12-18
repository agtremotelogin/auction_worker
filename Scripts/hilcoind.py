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
def hilcoind(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)        
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='desc_short']").text)+"\""
        except:
            Description='N/A'
        try:
            AuctionDate=driver.find_elements(By.CSS_SELECTOR,"div[id='sale_date']")[0].find_element(By.CSS_SELECTOR,"span[class='auction_info_text']").text
        except:
            AuctionDate='N/A'   
        try:
            Location=driver.find_element(By.XPATH,"//span[contains(text(), 'Location')]").find_element(By.XPATH,'..').text.strip()
        except:
            try:
                Location=driver.find_elements(By.CSS_SELECTOR,"div[id='sale_location']")[1].find_element(By.CSS_SELECTOR,"span[class='auction_info_text']").text  
            except:
                Location="N/A"            
        return pd.Series([Description,AuctionDate,Location])    
    
    driver.get("https://auction-sales.hilcobid.com/search")
    time.sleep(5) 
    try:	
        driver.find_element(By.CSS_SELECTOR,"span[id='overlayClose']").click()
        time.sleep(5)
        print("click")
    except:	
        pass
    try:	
        driver.find_element(By.CSS_SELECTOR,"div[class='col-sm-8 cs-flex cs-flex-middle cs-flex-end nav-bid']").find_elements(By.TAG_NAME,"a")[3].click()
        time.sleep(5)
        print("click search box")
    except:	
        pass		
    driver.find_element(By.CSS_SELECTOR,"input[id='advsKey']").send_keys(keyword)
    time.sleep(2)  	
    try:	
        driver.find_element(By.CSS_SELECTOR,"span[id='advsSort_ctl']").find_element(By.CSS_SELECTOR,"div[class='sbHolder']").find_element(By.CSS_SELECTOR,"a[class='sbSelector']").click() 
    except:	
        pass		
    time.sleep(2)     
    driver.find_element(By.CSS_SELECTOR,"input[id='advsSearch']").click()
    time.sleep(5)    
    try:	
        driver.find_element(By.CSS_SELECTOR,"button[class='leadinModal-close']").click() 
    except:	
        pass	
    try:	
        driver.find_element(By.CSS_SELECTOR,"select[id='lstPageTop']").find_element(By.CSS_SELECTOR,"option[data-id='100']").click() 
    except:	
        pass	
    #print(driver.find_elements(By.CSS_SELECTOR,"div[class='pagintn']")[0].find_element(By.CSS_SELECTOR,"div[class='page']").text.split(':')[1].strip())
    if driver.find_elements(By.CSS_SELECTOR,"div[class='pagintn']")[0].find_element(By.CSS_SELECTOR,"div[class='page']").text.split(':')[1].strip()=='No items found.':
        loopNoOfTime=0 			
    else:
        try:
            totalNoOfItemsOnSite=int(driver.find_elements(By.CSS_SELECTOR,"div[class='pagintn']")[0].find_element(By.CSS_SELECTOR,"div[class='page']").text.split('of')[1].split('.')[0].strip())
            totalNoOfItemsOnPage=int(driver.find_elements(By.CSS_SELECTOR,"div[class='pagintn']")[0].find_element(By.CSS_SELECTOR,"div[class='page']").text.split('-')[1].split('of')[0].strip())
            loopNoOfTime=int(totalNoOfItemsOnSite/totalNoOfItemsOnPage)+1 
            #print("totalNoOfItemsOnSite",totalNoOfItemsOnSite)
            #print("totalNoOfItemsOnPage",totalNoOfItemsOnPage)	
            #print("loopNoOfTime",loopNoOfTime)			
        except:			
            totalNoOfItemsOnPage=int(driver.find_elements(By.CSS_SELECTOR,"div[class='pagintn']")[0].find_element(By.CSS_SELECTOR,"div[class='page']").text.split(':')[1].strip().split(' ')[0].strip())
            loopNoOfTime=int(totalNoOfItemsOnPage/100)+1 
    print("loopNoOfTime",loopNoOfTime)		
    data=[]    
    for lo in range(1):
        for prod in  driver.find_elements(By.CSS_SELECTOR,"li[class='item-block ']"):
            Img_URL=""
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[loading='lazy']").get_attribute('src')
            except:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='list-cols figure-col']").find_element(By.TAG_NAME,'img').get_attribute('src')			
            print(Img_URL)
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"span[class='sale_name']").text)+"\""
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='list-cols figure-col']").find_element(By.TAG_NAME,'a').get_attribute('href')
            Location=""
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"li[class='item-clot_location']").find_element(By.CSS_SELECTOR,"span[class='value']").text
            except:
                Location="N/A"
            Auctioneer=""
            try:
                Auctioneer=prod.find_element(By.CSS_SELECTOR,"a[class='yaaa']").text
            except:
                Auctioneer=""			
            Auction_Type="For Sale"
            Lot_No=URL.split('lot/')[1][0:5]
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Img_URL,Item_Name,URL,Auction_Type,Auctioneer,Lot_No,imageName])
        try:
            driver.find_elements(By.CSS_SELECTOR,"span[class='arrow]")[1].find_element(By.TAG_NAME,'a').click()
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','Item_Name','URL','Auction_Type','Auctioneer','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','Item_Name','URL','Auction_Type','Auctioneer','Lot_No','imageName'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'hilcoind_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','AuctionDate','Location']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf     
            FinalInsertedCountDF=datadf	             
            datadf.to_csv(os.path.join(processeddataFloderpath,'hilcoind_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]    
    

    
    
    