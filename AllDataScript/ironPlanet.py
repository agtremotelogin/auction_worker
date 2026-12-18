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
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def ironPlanet(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(3)
        
        try:
            Description = "\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='features']").text)+"\""
        except:
            try:
                Description = "\""+removeSpecialChars(driver.find_elements(By.CSS_SELECTOR,"h1[class='itemdesc']")[1].text)+"\""
            except:
                try:
                    Description = "\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"h1[id='itemTitle']").text)+"\"" 
                except:  
                    Description = "N/A"
        return pd.Series([Description]) 
    driver.get("https://www.ironplanet.com/jsp/s/search.ips?kwtag=navbar#sm=0&l2=USA|CAN&mf=1")
    time.sleep(5)    
    try:
        totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR, "h1[class='sr_results_header']").find_element(By.TAG_NAME,"strong").text.split('items')[0])
        loopNoOfTime=int(totalNoOfItemsOnSite/60)+1
    except:
        totalNoOfItemsOnSite=0
        loopNoOfTime=0
    data=[]
    print(totalNoOfItemsOnSite)
    for lo in range(loopNoOfTime):
        prodrowlen=int(len(driver.find_elements(By.CSS_SELECTOR,"div[class='sr_grid_tile sr_item ']"))/4)
        s=0
        while s<prodrowlen-1:
            driver.find_element(By.CSS_SELECTOR,'body').send_keys(Keys.PAGE_DOWN)
            time.sleep(2)
            s+=1    
        time.sleep(7)        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='sr_grid_tile sr_item ']"):            
            Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='sr_photo_container sr_photo_grid_container']").find_element(By.TAG_NAME,"img").get_attribute('src')
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='sr_equip_desc sr_grid_equip_desc']").text)+"\""            
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='sr_equip_desc sr_grid_equip_desc']").find_element(By.TAG_NAME,"a").get_attribute('href'))
            Location=prod.find_element(By.CSS_SELECTOR,"div[class='sr_location']").text.split('\n')[0].strip()
            Auction_Type='For Auction'
            try:
                Lot_No=URL.split('?h=')[0][-7:]
            except:
                try:
                    Lot_No=URL.split('?invId=')[1][:8]
                except:
                    Lot_No = prod.find_element(By.CSS_SELECTOR,"div[id^='srt_']").get_attribute('id').split('_')[1].split()[0].strip()
            Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='sr_bf_icon sr_bf_icon_grid']").find_element(By.TAG_NAME,"img").get_attribute('src').split('/')[-1].split('-')[0]
            AuctionDateText=""
            AuctionDate=" "
            try:
                try:
                    AuctionDateText=prod.find_element(By.CSS_SELECTOR,"div[class='sr_grid_auc_info']").find_element(By.TAG_NAME,"div[style='padding:5px 0']").text.split('-')[1].strip()
                except:
                    AuctionDateText=prod.find_element(By.CSS_SELECTOR,"div[class='sr_grid_auc_info']").find_element(By.TAG_NAME,"div[style='padding:5px 0']").text.strip()				
                print("AuctionDateText",AuctionDateText)
                try:
                    AuctionDate = datetime.strptime(AuctionDateText, '%b %d %Y').strftime('%m/%d/%Y')
                except:
                    AuctionDate = datetime.strptime(AuctionDateText, '%d %b %Y').strftime('%m/%d/%Y')					
            except:
                try:
                    AuctionDateText=prod.find_element(By.CSS_SELECTOR,"div[class='sr_grid_auc_info']").find_element(By.TAG_NAME,"div[style='padding:5px 0']").text.split('-')[1].strip()	
                    dt=datetime.today()
                    auctiondateRaw = AuctionDateText+' ' +str(dt.year)
                    try:
                        AuctionDate = datetime.strptime(auctiondateRaw, '%b %d %Y').strftime('%m/%d/%Y')
                    except:
                        AuctionDate = datetime.strptime(auctiondateRaw, '%d %b %Y').strftime('%m/%d/%Y')					
                except:
                    try:
                        AuctionDateText=prod.find_element(By.CSS_SELECTOR,"div[class='sr_grid_auc_info']").find_element(By.TAG_NAME,"div[style='padding:5px 0']").text	
                        print("AuctionDateText",AuctionDateText)
                    except:
                        AuctionDateText = ""  			
            if(AuctionDateText!="" and AuctionDate==" "):
                print(" not empty")
                try:
                    dt=datetime.today()
                    auctiondateRaw = AuctionDateText+' ' +str(dt.year)
                    try:
                        AuctionDate = datetime.strptime(auctiondateRaw, '%b %d %Y').strftime('%m/%d/%Y')
                    except:
                        AuctionDate = datetime.strptime(auctiondateRaw, '%d %b %Y').strftime('%m/%d/%Y')					
                except:
                    try:
                        AuctionDateDayTime=""
                        try:
                            AuctionDateDayTime=AuctionDateText.split(',')[0].strip().split()[1]
                        except:
                            AuctionDateDayTime=AuctionDateText.split()[1]
                        print(AuctionDateDayTime)
                        dt=datetime.today()
                        print(dt)
                        if(AuctionDateDayTime!="days"):
                            auctiondateRow = dt
                            AuctionDate = datetime.strptime(str(auctiondateRow).split()[0], '%Y-%m-%d').strftime('%m/%d/%Y')
                            print(AuctionDate)
                        else:
                            AuctionDateDay=""
                            try:
                                AuctionDateDay=AuctionDateText.split(',')[0].split()[0].strip()
                            except:
                                AuctionDateDay=AuctionDateText.split()[0].strip()
                            currentDate=datetime.today()
                            futuredate=currentDate + timedelta(days=int(AuctionDateDay))
                            date_time_str=str(futuredate).split(' ')[0]
                            AuctionDate = datetime.strptime(date_time_str, '%Y-%m-%d').strftime('%m/%d/%Y')
                            print ("AuctionDate", AuctionDate)
                    except:
                        AuctionDate=AuctionDateText
            else:
                AuctionDate=AuctionDate	
            print ("AuctionDateLast", AuctionDate)
            if URL !='Available':            
                data.append([Lot_No,Item_Name,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
            else:
                pass            
        try:
            if lo==0:
                driver.find_element(By.CSS_SELECTOR,"a[class='sj sr_pagination s_top']").click()
            else:
                driver.find_elements(By.CSS_SELECTOR,"a[class='sj sr_pagination s_top']")[1].click()
        except:
            pass        
        time.sleep(5)    
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Location', 'Auction_Type','AuctionDate','Auctioneer', 'URL', 'Img_URL'])        
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Location', 'Auction_Type','AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])        
        if len(datadf)==0:
            driver.close()
        else:    
            datadf['Description'] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
              