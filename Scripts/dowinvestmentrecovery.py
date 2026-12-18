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
def dowinvestmentrecovery(keyword):
    driver = webdriver.Chrome(executable_path=r'C:\chromedriver_win32\chromedriver.exe')
    driver.maximize_window()
    driver.get("http://www.dowinvestmentrecovery.com/advSearch.cfm")
    time.sleep(5)
    driver.find_element_by_css_selector("input[name='descrkey']").send_keys(keyword)
    driver.find_element_by_css_selector("input[value='SUBMIT']").click()
    time.sleep(5)
    
    if driver.find_elements_by_xpath("""/html/body/div[1]/table[2]/tbody/tr/td/ul/li/span"""):
        totalnoofitems-driver.find_element_by_xpath("""/html/body/div[1]/table[2]/tbody/tr/td/ul/li/span""").text.split()[0]
    else:
        totalnoofitems=0
    data=[]    
    for prod in driver.find_elements_by_css_selector("tr[class='cell']")+driver.find_elements_by_css_selector("tr[class='alt']"):
        # description=prod.find_elements_by_tag_name("td")[4].text
        lotno=prod.find_element_by_css_selector("td[class='itemid']").text
        url=prod.find_element_by_css_selector("td[class='itemid']").find_element_by_tag_name('a').get_attribute('href')  
        imgurl=prod.find_element_by_css_selector("td[class='photo']").find_element_by_tag_name('img').get_attribute('src')
        itemname=prod.find_element_by_css_selector("td[class='txtb']").text
        location=prod.find_element_by_css_selector("td[data-th=' Location: ']").text
        data.append([description,lotno,url,imgurl,itemname,location,'dowinvestmentrecovery','For Auction','Bidding closes on the acceptance of a qualifying bid'])
    
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['description','lotno','url','imgurl','itemname','location','Auctioneer','Auctiontype','Auctiondate'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','Img_URL','URL'])         
        datadf.to_csv(os.path.join(dataFloderpath,'dowinvestmentrecovery'+keyword+'.csv'),index=False)
        driver.close()
    
    