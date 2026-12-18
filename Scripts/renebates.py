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
def renebates(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(3)
        Auctioneer=driver.find_element(By.CSS_SELECTOR,"div[class='w3-container']").text.split('\n')[0]
        
        date_time_str=driver.find_element(By.CSS_SELECTOR,"div[class='w3-row w3-center w3-small italic']").text.split(':')[1].split('Beginning')[0].strip()			
		
        try:
            AuctionDate = datetime.strptime(date_time_str, '%B %d, %Y').strftime('%m/%d/%Y')
        except:
            AuctionDate = datetime.strptime(date_time_str, '%b %d, %Y').strftime('%m/%d/%Y')
        Img_URL=driver.find_element(By.CSS_SELECTOR,"div[class='w3-row w3-resp']").find_element(By.TAG_NAME,"img").get_attribute('src')
        try:
            Lot_No=driver.find_element(By.CSS_SELECTOR,"div[class='w3-container w3-small jds-line-120']").find_element(By.CSS_SELECTOR,"div[class='w3-container w3-col s1']").text
        except:
            Lot_No=driver.find_element(By.CSS_SELECTOR,"div[class='w3-row w3-small jds-line-120']").find_element(By.CSS_SELECTOR,"div[class='w3-col']").text    
        try:
            Item_Name="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='w3-container w3-small jds-line-120']").find_element(By.CSS_SELECTOR,"div[class='w3-container w3-col']").text.split(";")[0])+"\""
        except:
            try:
                Item_Name="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='w3-row w3-small jds-line-120']").find_elements(By.CSS_SELECTOR,"div[class='w3-col']")[1].text.split(";")[0])+"\""
            except:        
                Item_Name="item name error"                
        driver.find_element(By.PARTIAL_LINK_TEXT,"Auction Details").click()
        time.sleep(5)
        Location=driver.find_element(By.CSS_SELECTOR,"table[class='w3-table w3-small w3-hide-small w3-hide-medium']").find_element(By.TAG_NAME,'td').text
        Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"table[class='w3-table w3-small w3-hide-small w3-hide-medium']").find_elements(By.TAG_NAME,'td')[2].text)+"\""
        Auction_Type='For Auction'
        try:
            imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
        except:
            imageName='Not available'
        return pd.Series([Auctioneer,AuctionDate,Img_URL,Lot_No,Item_Name,Location,Description,Auction_Type,imageName])        
    driver.get("https://www.renebates.com/")
    time.sleep(10)          
    driver.find_element(By.CSS_SELECTOR,"input[name='submit_search']").click()  
    time.sleep(7)   
    driver.find_element(By.XPATH,"//div[@class='w3-container w3-col s3']/input[@name='keywords']").send_keys(keyword)
    time.sleep(2)	
    driver.find_element(By.CSS_SELECTOR,"input[name='submit_search']").click()
    time.sleep(5)   
    if driver.find_elements(By.XPATH,"//*[contains(text(), 'Search returned 0 results.')]"):
        loops=0
    else:
        loop=int(driver.find_element(By.XPATH,"//*[contains(text(), 'Search returned')]").text.split("Search returned")[1].split()[0].strip())
        loops=int(loop/20)+1        
    data=[]
    for lo in range(loops):        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='w3-row w3-small jds-line-120 w3-padding-hor-8 w3-hide-large']")+driver.find_elements(By.CSS_SELECTOR,"div[class='w3-row jds-light-gray-bkg w3-small jds-line-120 w3-padding-hor-8 w3-hide-large']"):            
            URL = prod.find_element(By.CSS_SELECTOR,"div[class='w3-row w3-center']").find_element(By.TAG_NAME,"a").get_attribute('href')
            print(URL)
            data.append([URL])    
        try:
            driver.find_element(By.LINK_TEXT,"Next 20").click()
            time.sleep(5)                        
        except:
            try:
                driver.find_element(By.XPATH,"//a[contains(text(),'Next')]").click()
                time.sleep(5)
            except:
                try:
                    driver.find_element(By.XPATH,"//a[contains(text(),'Last')]").click()
                    time.sleep(5)
                except:                
                    pass 

    if loops==0:
        pass
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['URL'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'ibidder_'+keyword+'.csv'),index=False)        
        print("lengthOfdatadf",len(datadf))        
        if len(datadf)==0:
            driver.close()
        else: 
            datadf[['Auctioneer','AuctionDate','Img_URL','Lot_No','Item_Name','Location','Description','Auction_Type','imageName']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf            
            datadf.to_csv(os.path.join(processeddataFloderpath,'ibidder_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    