import os
import time
from selenium import webdriver
import pandas as pd
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
options = Options()
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from datetime import datetime
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def bid2buy(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):   
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)			
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"a[id='bw_location']").text
            
        except:
            Location='N/A'                        
        return pd.Series([Location])	
    driver.get('https://www.bid-2-buy.com/')
    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR,"input[name='keywords']").send_keys(keyword)
    time.sleep(3)	
    driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-default']").click()
    time.sleep(8)
    totalnoofitemsonsite = ''
    try:        
        totalnoofitemsonsite=int(driver.find_element(By.CSS_SELECTOR,"div[class='alert alert-info rounded']").text.split('results')[0])
        loops=int(totalnoofitemsonsite/10)+1
    except:
        loops = 0
    
    data=[]
    for lo in range(loops):
        #actions = ActionChains(driver)
        time.sleep(2)        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='row blog blog-medium margin-bottom-40']"):
            #actions.move_to_element(prod).perform()
            Lot_No=prod.find_element(By.TAG_NAME,"h2").find_element(By.TAG_NAME,'a').get_attribute('href').split('item=')[1].strip()
            #print(Lot_No)
            Item_Name="\""+removeSpecialChars(prod.find_element(By.TAG_NAME,"h2").find_element(By.TAG_NAME,'a').text)+"\""
            #print(Item_Name)
            Description="\""+removeSpecialChars(prod.find_element(By.TAG_NAME,"h2").find_element(By.TAG_NAME,'a').text)+"\""			
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='lazyOwl img-responsive']").get_attribute('src')
                #print(Img_URL)			
            except:
                Img_URL=''
            AuctionDateText=prod.find_element(By.CSS_SELECTOR,"ul[class='list-unstyled blog-info']").find_element(By.TAG_NAME,"strong").text.split('(')[0].strip().split(', ')[1:]
            date_time_str =  ' '.join(map(str,AuctionDateText)).strip()
            print("date_time_str",date_time_str)  
            AuctionDate =""            
            try:			
                AuctionDate =datetime.strptime(date_time_str, '%B %d %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate =datetime.strptime(date_time_str, '%b %d %Y').strftime('%m/%d/%Y')			
            print("AuctionDate",AuctionDate)
            print(AuctionDate)
            URL=prod.find_element(By.TAG_NAME,"h2").find_element(By.TAG_NAME,'a').get_attribute('href')
            #print(URL)
            Auctioneer='bid2buy'
            Auction_Type='For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available' 
            data.append([Lot_No,Item_Name,Description,Auction_Type,AuctionDate,Auctioneer,Img_URL,URL,imageName])
        try:
            driver.find_elements(By.XPATH,"//a[contains(text(), '>')]")[0].click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No','Item_Name','Description','Auction_Type','AuctionDate','Auctioneer','Img_URL','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No','Item_Name','Description','Auction_Type','AuctionDate','Auctioneer','Img_URL','URL','imageName'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'bid2buy_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','imageName']]
            FinalInsertedCount=datadf         
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'bid2buy_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]