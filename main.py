# crash_monitor_RENDER_PRO.py
import os
import asyncio
import logging
from playwright.async_api import async_playwright
import easyocr
from PIL import Image, ImageEnhance, ImageFilter
import time
from datetime import datetime
import re
import random
import numpy as np
import pandas as pd
from collections import deque
from scipy import stats
from telegram import Bot, InputMediaPhoto
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO)
print("🚀 CRASH PRO BOT v2.2 | Render Edition")

# Environment variables
TELEGRAM_TOKEN = os.getenv("7044109545:AAF_2u9_HqVGZzFIubnIWCQ3dFm7MyQfmWw")
TELEGRAM_CHAT_ID = os.getenv("5773032750")
CRASH_URL = "https://1xbet.com/en/allgamesentrance/crash"

# Directories
os.makedirs("screenshots", exist_ok=True)
CSV_FILE = "crash_odds_render.csv"

ODD_REGION = (800, 300, 1100, 550)
reader = easyocr.Reader(['en'], gpu=False)

class CrashPredictor:
    def __init__(self):
        self.history = deque(maxlen=50)
        self.streak = 0
        
    def update(self, odd):
        self.history.append(odd)
        self.streak = self.streak + 1 if odd < 2.0 else 0
        
    def analyze(self):
        if len(self.history) < 10:
            return {"pred": 2.0, "conf": 0.7, "signal": "WAIT"}
        
        data = list(self.history)[-15:]
        avg = np.mean(data)
        slope, _, r, _, _ = stats.linregress(range(15), data)
        
        mult = {6: 2.8, 4: 2.0, 3: 1.5, 2: 1.3, 0: 1.1}.get(self.streak, 1.6)
        pred = round(avg * mult * (1 + slope), 2)
        
        conf = min(0.92, 0.75 + self.streak * 0.03)
        signal = "🚀 BUY" if self.streak >= 4 else "✅ BET" if self.streak >= 2 else "⏳ WAIT"
        
        return {"pred": pred, "conf": conf, "signal": signal, "streak": self.streak}

predictor = CrashPredictor()

async def send_message(msg):
    try:
        bot = Bot(token=TELEGRAM_TOKEN)
        await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=msg, parse_mode='Markdown')
        print("✅ Telegram OK")
    except Exception as e:
        print(f"Telegram error: {e}")

def read_multiplier(image_path):
    try:
        img = Image.open(image_path).convert('RGB')
        cropped = img.crop(ODD_REGION)
        cropped = ImageEnhance.Contrast(cropped).enhance(2.0)
        cropped.save("debug.png")
        
        text = " ".join(reader.readtext("debug.png")).upper()
        match = re.search(r'(\d+\.\d{1,3})[xX]?', text)
        
        if match:
            val = float(match.group(1))
            if 0.8 < val < 50:
                return val
        return None
    except:
        return None

async def monitor():
    print("🌐 Starting browser...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=200)
        context = await browser.new_context(
            viewport={'width': 1440, 'height': 900},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        page = await context.new_page()
        
        await page.goto(CRASH_URL, wait_until='networkidle')
        await asyncio.sleep(15)
        
        await send_message("🎯 **CRASH PRO v2.2 Render** شغال!\nسجّل دخول في المتصفح الصغير 👇")
        
        last_odd = None
        round_count = 0
        
        while True:
            try:
                screenshot = f"screenshots/round_{round_count}.png"
                await page.screenshot(path=screenshot)
                
                odd = read_multiplier(screenshot)
                
                if odd and odd > 0.8:
                    predictor.update(odd)
                    
                    if abs(odd - last_odd) > 0.25 or last_odd is None:
                        round_count += 1
                        with open(CSV_FILE, "a") as f:
                            f.write(f"{datetime.now()},{odd:.3f}\n")
                        
                        analysis = predictor.analyze()
                        msg = f"""🚀 **CRASH #{round_count}**
`{odd:.2f}x` ← قرأت

🎯 **التوقع: {analysis['pred']}x**
💯 **ثقة: {analysis['conf']*100:.0f}%**
🔔 **{analysis['signal']}**
🔥 Streak: {analysis['streak']}"""
                        
                        await send_message(msg)
                    
                    last_odd = odd
                
                await asyncio.sleep(4 + random.uniform(-1, 1))
                
            except Exception as e:
                print(f"Loop error: {e}")
                await asyncio.sleep(15)

if __name__ == "__main__":
    asyncio.run(monitor())
