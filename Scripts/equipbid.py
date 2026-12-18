import os
import time
from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import pandas as pd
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
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def equipbid(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            auctiondateRaw=driver.find_element(By.CSS_SELECTOR,"span[id='lot_scheduled_close']").text.strip()
            date_time_str =  ' '.join(map(str,auctiondateRaw.split(' ')[1:4])).strip()
            print("date_time_str",date_time_str)            
            try:			
                AuctionDate =datetime.strptime(date_time_str, '%B %d, %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate =datetime.strptime(date_time_str, '%b %d, %Y').strftime('%m/%d/%Y')			
            print("AuctionDate",AuctionDate)
        except:
            AuctionDate='N/A'                
        return pd.Series([AuctionDate])         
    driver.get("https://www.equip-bid.com/auction/search?search_phrase="+"+".join(keyword.split()))
    time.sleep(5)
    if driver.find_elements(By.XPATH,"//h4[contains(text(), 'No Results Found...')]"):
        loopNoOfTime=0            
    else:  
        try:
            totalNoOfItemsOnSite=int(driver.find_element(By.XPATH,"//*[@class='lot-list']/div[2]/div[1]").text.split("of")[1].split()[0])
            totalNoOfItemsOnPage=int(driver.find_element(By.XPATH,"//*[@class='lot-list']/div[2]/div[1]").text.split("to")[1].split("of")[0])
            loopNoOfTime=int(totalNoOfItemsOnSite/totalNoOfItemsOnPage)+1
        except:
            totalNoOfItemsOnSite=int(driver.find_element(By.XPATH,"//*[@class='lot-list']/div[2]/div[1]").text.split("of")[1].split()[0])
            loopNoOfTime=int(totalNoOfItemsOnSite/50)+1   
        print(totalNoOfItemsOnSite)
        print(totalNoOfItemsOnPage)		
    Item_Name=[]
    URL=[]
    Img_URL=[]
    Description=[]
    Location=[]
    Auctioneer=[]
    Lot_No=[]
    AuctionDate=[]
   
    for lo in range(loopNoOfTime):
        driver.get("https://www.equip-bid.com/auction/search?search_phrase="+"+".join(keyword.split())+"&page="+str(lo+1))
        time.sleep(5)
        for ti in driver.find_elements(By.CSS_SELECTOR,"h4[id^='itemTitle']"):
            Item_Name.append("\""+removeSpecialChars(ti.text)+"\"")
            URL.append(ti.find_element(By.TAG_NAME,"a").get_attribute('href'))
        for im in driver.find_elements(By.CSS_SELECTOR,"div[class='col-xs-12 col-sm-4']"):
            try:
                Img_URL.append(im.find_element(By.TAG_NAME,'a').find_element(By.TAG_NAME,'img').get_attribute('src'))                
            except:
                Img_URL.append("No Image Available")                             
        for des in driver.find_elements(By.CSS_SELECTOR,"div[class='lot-description description-wrap-fix']"):
            Description.append("\""+removeSpecialChars(des.text)+"\"")        
        for loc in driver.find_elements(By.CSS_SELECTOR,"div[class='col-lg-12']"):
            Location.append(loc.find_elements(By.TAG_NAME,'small')[-2].text)            
        for loc in driver.find_elements(By.CSS_SELECTOR,"div[class='col-lg-12']"):
            Auctioneer.append(loc.find_elements(By.TAG_NAME,'small')[0].text.split('by')[1])            
        for lot in driver.find_elements(By.CSS_SELECTOR,"div[class='col-xs-2']"):
            Lot_No.append(lot.text.split(":")[1].strip())                     
        Auction_Type = 'For Auction' 
        # imageName.append(saveImageInFolder(Img_URL,SiteName,Lot_No))
        imageName=''        
                 
    if loopNoOfTime==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame({'Lot_No':Lot_No,'Item_Name':Item_Name,'Description':Description,'Location':Location,'Auction_Type':Auction_Type,'Auctioneer':Auctioneer,'URL':URL,'Img_URL':Img_URL,'imageName':imageName})
        lengthOfDataFrame=pd.DataFrame({'Lot_No':Lot_No,'Item_Name':Item_Name,'Description':Description,'Location':Location,'Auction_Type':Auction_Type,'Auctioneer':Auctioneer,'URL':URL,'Img_URL':Img_URL,'imageName':imageName})        
        datadf.to_csv(os.path.join(rawdataFloderpath,'equipbid_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf['AuctionDate'] = datadf.apply(lambda row:GetDetailsOfItem(row['URL']) , axis = 1)      
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'equipbid_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 