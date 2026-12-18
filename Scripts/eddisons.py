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
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def eddisons(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(5)
        try:
            AuctionDate = driver.find_element_by_css_selector("div[class='ten wide column bidding-countdown type-timed bidding-open']").text
            print(AuctionDate)
        except:
            AuctionDate="N/A"
        try:
            Location=driver.find_element_by_css_selector("div[class='ten wide column']").text
        except:
            Location="N/A"
            
                        
        return pd.Series([AuctionDate,Location])	

    driver.get("https://auctions.eddisons.com/auctions/")
    time.sleep(10)
    driver.find_element_by_css_selector("input[id='header-search']").send_keys(keyword)
    time.sleep(1)
    driver.find_element_by_css_selector("button[class='ui primary button mobile hidden']").click()
    time.sleep(10)
    loop=True
    totalnoofitemsonsite=''
    #print(driver.find_element_by_css_selector("div[class='ui read-only checkbox']").find_element_by_tag_name('label').text)
    try:
        totalnoofitemsonsite=int(driver.find_element_by_css_selector("div[class='ui message']").text.split()[2])
        print(totalnoofitemsonsite)
    except:
        pass

    if totalnoofitemsonsite==0:
        loop=False            
    else:
        driver.find_element_by_css_selector("a[id='lot-list-view-list']").click()
        time.sleep(5)
    #print(loops)
    data = []
    while loop:
        print(len(driver.find_elements_by_css_selector("div[class^='ui grid vertically divided stackable lot-list-item']")))
        for prod in driver.find_elements_by_css_selector("div[class^='ui grid vertically divided stackable lot-list-item']"): 
            #actions.move_to_element(prod).perform()
            try:
                Img_URL=prod.find_element_by_css_selector("img[name='lot-image']").get_attribute('src')
            except:	
                Img_URL="N/A"			
            print(Img_URL)
            Lot_No = prod.find_element_by_css_selector("div[class='ui small header lot-number-header']").text
            print(Lot_No)
            Item_Name = "\""+removeSpecialChars(prod.find_element_by_css_selector("a[name='lot-title']").text)+"\""
            #print(Item_Name)		
            URL = prod.find_element_by_css_selector("a[name='lot-title']").get_attribute('href')			
            Description= "\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='description lot-description']").text)+"\""
            #print("url=", URL)
            Auctioneer = "eddisons"			
            Auction_Type = 'For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Img_URL,Description,Auction_Type,Item_Name,Lot_No, URL, Auctioneer,imageName])
        try:
            #driver.find_elements_by_xpath("//a[contains(text(), '>')]").click()
            driver.find_element_by_css_selector("div[class='ui mini pagination menu mobile hidden']").find_element_by_tag_name("a").find_element_by_css_selector("i[class='right chevron icon']").click()
            time.sleep(10)	
        except:
            pass
        loop=False  
        
    if len(data)==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Img_URL','Description','Auction_Type','Item_Name','Lot_No', 'URL', 'Auctioneer','imageName'])
        lengthOfDataFrame= pd.DataFrame(data, columns=['Img_URL','Description','Auction_Type','Item_Name','Lot_No', 'URL', 'Auctioneer','imageName'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'eddisons_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'eddisons_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]              