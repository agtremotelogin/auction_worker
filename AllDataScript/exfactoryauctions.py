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
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def exfactoryauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()        
    driver.get("https://www.exfactoryauctions.com/ShowAuctions.aspx?SearchType=6&SearchText=")
    time.sleep(20)
    driver.find_element(By.LINK_TEXT, "View all listings").click()
    time.sleep(10)    
    data=[]    
    for prod in driver.find_elements(By.CSS_SELECTOR, "td[class='gvInventoryInfoCell']"):        
        Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "a[class='gvListingsHeaderNoUnderline noborder no-uline style9']").text)+"\""
        Description="\""+removeSpecialChars(prod.find_element(By.XPATH, "//u[contains(text(), 'Description:')]").find_element(By.XPATH,"..").text)+"\""
        print(Description)
        print(Item_Name)
        try:
            Img_URL=prod.find_element(By.CSS_SELECTOR, "img[alt='Click Photo for Details']").get_attribute('src')
            print(Img_URL)
        except:
            Img_URL="N/A"    
        try:
            Location=prod.find_element(By.CSS_SELECTOR,"div[class='col-xs-12 col-sm-3 col-md-3 col-lg-3']").text
            print(Location)
        except:
            Location="N/A" 	
        try:
            AuctionDate=prod.find_element(By.XPATH,"//div[@class='col-xs-12 col-sm-7 col-md-7 col-lg-7']/span[2]").text.split('Left:')[1].strip()
            print(AuctionDate)
        except:
            AuctionDate="N/A"		
        Auctioneer='exfactoryauctions'        
        try:
            Lot_No=prod.find_element(By.XPATH,"//*[@class='col-xs-12 col-sm-9 col-md-10 col-lg-10']/div[4]/div/span[4]").text
            print(Lot_No)
        except:			
            Lot_No='N/A'					
        URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='gvListingsHeaderNoUnderline noborder no-uline style9']").get_attribute('href'))
        print(URL)
        Auction_Type = 'For Auction'
        if URL !='Available': 
            data.append([Lot_No,Item_Name,Description,Auctioneer,Location,Auction_Type,Img_URL,AuctionDate,URL])
        else:
            pass         
    
    datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL'])
    lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL'])    
    if len(datadf)==0:
        driver.close()
    else:
        datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
        FinalInsertedCount=datadf             
        FinalInsertedCountDF =datadf           
        driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    

   