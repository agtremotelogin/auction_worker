import os
import time
import sys
#os.chdir(r'C:\DataExtraction\Allsurpluse')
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
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
dataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
 
#chromeDriverPath=r'C:\chromedriver_win32\chromedriver.exe'
def exfactoryauction(keyword):
    driver = webdriver.Chrome(executable_path=r'C:\chromedriver_win32\chromedriver.exe')
    driver.maximize_window()
    
    driver.get("https://www.exfactoryauctions.com/")
    time.sleep(5)
    driver.find_element_by_id("txtSearch").send_keys('Router')
    driver.find_element_by_id("btnSearch").click()
    time.sleep(5)
    data=[]
    loop=True
    while loop:
        for prod in driver.find_element_by_id("ContentPlaceHolder1_gvListings").find_elements_by_tag_name("tr")[1:-2]:
            imgurl=prod.find_elements_by_tag_name('td')[0].find_element_by_tag_name('img').get_attribute('src')
            url=prod.find_elements_by_tag_name('td')[1].find_element_by_tag_name('a').get_attribute('href')
            itemname=prod.find_elements_by_tag_name('td')[1].find_element_by_tag_name('a').text
            description=prod.find_elements_by_tag_name('td')[1].find_element_by_css_selector("span[id^='ContentPlaceHolder1_gvListings_lblPartialDesc']").text
            lotno=prod.find_elements_by_tag_name('td')[1].find_elements_by_css_selector("span[id^='ContentPlaceHolder1_gvListings_lblLiqLot']")[1].text
            auctiontype="For Auction"
                
            
            location=prod.find_elements_by_tag_name('td')[1].find_element_by_css_selector("span[id^='ContentPlaceHolder1_gvListings_lblLocation']").text
        
            auctioneer='exfactoryauction'
            auctiondate='Not Available'
            data.append([imgurl,url,itemname,description,lotno,auctiontype,location,auctioneer,auctiondate,'exfactoryauction'+keyword])
        
        try:
            driver.find_element_by_link_text("next »").click()
            time.sleep(5)
        except:
            loop=False
            
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['imgurl','url','itemname','description','lotno','auctiontype','location','auctioneer','auctiondate','keyword'])
        datadf.to_csv(os.path.join(dataFloderpath,'exfactoryauction'+keyword+'.csv'),index=False)
        driver.close()
    