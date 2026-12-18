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


from filterScripts import filterdataframe,removeSpecialChars

def doBid(keyword,negitivePostiveKeyword):
    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    
    ##########################################################################
    def getdescription(url):
        driver.get(url)
        time.sleep(2)      		
        driver.find_element_by_xpath("//*[@id='TableTop']/tbody/tr/td[2]/a").click()
        time.sleep(2)
        try:
            Location=driver.find_element_by_xpath("//tr[2]/td[2]/table/tbody/tr[3]/td[2]/b/big").text.split('\n')[1]
        except:
            Location='N/A'
        try:
           AuctionDate=driver.find_element_by_xpath("//tr[2]/td[2]/table/tbody/tr[2]/td[2]").text.split('-')[1] 
        except:
           AuctionDate='N/A'
        return pd.Series([AuctionDate,Location])
    
    ##########################################################################
    driver.get("https://www.do-bid.com/")
    time.sleep(10)
    driver.find_element_by_css_selector("input[name='keyword']").send_keys(keyword)
    driver.find_element_by_css_selector("input[name='search']").click()
    time.sleep(5)
    if driver.find_elements_by_xpath("//p[contains(text(), 'No data found.  Try another search.')]"):
        totalNoOfItemsInPage=0
        #ErrorLog.info('SiteName -'+website+',KeyWord - '+keyword +'Total Available Item On Site -'+str(totalNoOfItemsInPage)+', Error Status - Item Not Available For'+ keyword)
        #ExecutionLog.info("Total no of Items for search keyword:"+str(totalNoOfItemsInPage))
        loops=0
        #ExecutionLog.info("No of loops for pages : "+str(loops))
    else:
        totalNoOfItemsInPage=int(driver.find_element_by_xpath("//*[@id='TableTop']/tbody/tr/td[1]").text.split('(')[1].split()[0])
        itemsperpage=50
        #print(totalNoOfItemsInPage)
        loops=int(totalNoOfItemsInPage/itemsperpage)+1
        #ErrorLog.info('SiteName -'+website+',KeyWord - '+keyword +'Total Available Item On Site -'+str(totalNoOfItemsInPage)+', Error Status - Item Not Available For'+ keyword)
        #ExecutionLog.info("No of loops for pages : "+str(loops))
            
    data=[]
    #Sprint(loops)
    #ExecutionLog.info("Started Page Scraping")
    for loop in range(loops):
        for item in driver.find_element_by_id("DataTable").find_element_by_tag_name('tbody').find_elements_by_css_selector("tr[valign='top']"):
            if item.find_elements_by_tag_name('td')[6].text=='Ended':
                pass
            else:		
                Lot_No=item.find_elements_by_tag_name('td')[0].find_element_by_tag_name('a').text
                URL=item.find_elements_by_tag_name('td')[0].find_element_by_tag_name('a').get_attribute('href')
                try:
                    Img_URL=item.find_elements_by_tag_name('td')[1].find_element_by_tag_name('img').get_attribute('src')
                except:
                    Img_URL = 'N/A'
                Item_Name="\""+removeSpecialChars(item.find_elements_by_tag_name('td')[2].text)+"\""
                Description="\""+removeSpecialChars(item.find_elements_by_tag_name('td')[2].text)+"\""
                Auction_Type = 'For Auction'
                Auctioneer = 'doBid'
                data.append([Lot_No,URL,Img_URL,Item_Name,Description,Auction_Type,Auctioneer])
            
        try:
            driver.find_element_by_link_text("Next page").click()
            time.sleep(3)
        except:
            pass
            
    if len(data)==0 or loops == 0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Description','Auction_Type','Auctioneer'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'doBid_'+keyword+'.csv'),index=False)
        #ExecutionLog.info("Total No of items Scraped : "+str(len(datadf)))
        '''if ('totalNoOfItemsInPage' in locals() or 'totalNoOfItemsInPage' in globals()):
            if totalNoOfItemsInPage==len(datadf):
                ExecutionLog.info("scraped records count matched with Total no of items on website")
            elif totalNoOfItemsInPage<len(datadf):
                ErrorLog.info('SiteName -Allsurplus,KeyWord - '+keyword +" scraped records count are more than Total no of items on website")
            elif totalNoOfItemsInPage>len(datadf):
                ErrorLog.info('SiteName -Allsurplus,KeyWord - '+keyword +" scraped records count are less than Total no of items on website")'''
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)		
        if len(datadf)==0:
            driver.close()
        else:
            #logging.info("Started Second Page Scraping")
            datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
            datadf[['AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            #logging.info('Successfully Completed Second page Scraping')
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            datadf.to_csv(os.path.join(processeddataFloderpath,'doBid_'+keyword+'.csv'),index=False)
            #ErrorLog.info('SiteName -'+ website+',KeyWord - '+keyword+' Total Available Item On Site -'+str(totalNoOfItemsInPage)+"Total Scrpae done Sucessfully")
            driver.close()