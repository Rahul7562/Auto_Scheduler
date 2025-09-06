# Automation with Discord Integration - Enhanced & Secured Version
# Requirements: pip install discord.py pyautogui pillow pandas opencv-python

import os
import re
import time
import asyncio
import logging
import webbrowser
import pandas as pd
from datetime import datetime, timezone
from typing import Tuple, Optional, Set
import pyautogui as pg
import discord
from discord.ext import commands

# =========================
# LOGGING SETUP
# =========================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('zoom_automation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# =========================
# USER CONFIGURATION
# =========================
class Config:
    # Hardcoded configuration values
    DISCORD_BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"  # Replace with your actual bot token
    TARGET_CHANNEL_ID = 1179389333866823741   # Replace with your channel ID
    ALLOWED_USER_IDS = {488265322772824068}   # Replace with your user ID(s)
    
    # CAPTCHA region coordinates (left, top, width, height)
    CAPTCHA_REGION = (845, 800, 248, 77)
    
    # Image files for UI elements
    CAPTCHA_INPUT_IMAGE = "captcha_input.png"
    LOGIN_BUTTON_IMAGE = "login_button.png"
    ERROR_IMAGE_1 = "image1.png"
    ERROR_IMAGE_2 = "image2.png"
    SUCCESS_IMAGE = "success.png"
    
    # Recognition settings
    CONFIDENCE_LEVEL = 0.8
    
    # File paths
    CSV_PATH = "timings.csv"
    
    # Browser executables
    BROWSERS = ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "chromium.exe"]
    
    # Timing settings
    MAX_RETRY_ATTEMPTS = 10
    PAGE_LOAD_WAIT = 6
    ERROR_CHECK_WAIT = 3
    LOGIN_RESPONSE_WAIT = 4
    SCHEDULER_CHECK_INTERVAL = 5
    STATUS_LOG_INTERVAL = 21600  # 6 hours

# Validate critical configuration
if not Config.DISCORD_BOT_TOKEN or Config.DISCORD_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
    logger.error("Please set your actual Discord bot token in the Config class!")
    raise ValueError("Discord bot token not configured")

# =========================
# DISCORD BOT SETUP
# =========================
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# =========================
# UTILITY FUNCTIONS
# =========================
def clean_url(text: str) -> str:
    """Clean and validate URL from various formats."""
    if not isinstance(text, str):
        return ""
    
    text = text.strip()
    
    # Handle markdown links
    markdown_match = re.match(r"\[.*?\]\((.*?)\)", text)
    if markdown_match:
        return markdown_match.group(1).strip()
    
    # Handle angle bracket URLs
    if text.startswith("<") and text.endswith(">"):
        return text[1:-1].strip()
    
    return text

def join_link(url: str) -> None:
    """Open URL in default browser with error handling."""
    url = clean_url(url)
    if not url:
        logger.warning("Empty URL provided, skipping")
        return
    
    if not re.match(r"^https?://", url, re.IGNORECASE):
        url = f"https://{url}"
    
    logger.info(f"Opening URL: {url}")
    try:
        success = webbrowser.open(url)
        if not success:
            logger.warning("webbrowser.open returned False")
    except Exception as e:
        logger.error(f"Failed to open URL {url}: {e}")

def close_browsers() -> None:
    """Close all browser processes."""
    closed_count = 0
    for browser in Config.BROWSERS:
        try:
            result = os.system(f'taskkill /F /IM "{browser}" /T >nul 2>&1')
            if result == 0:
                closed_count += 1
        except Exception as e:
            logger.error(f"Error closing {browser}: {e}")
    
    logger.info(f"Attempted to close {len(Config.BROWSERS)} browsers, {closed_count} commands executed successfully")

def refresh_page() -> None:
    """Refresh current page using F5 key."""
    try:
        pg.press('f5')
        logger.info("Page refreshed using F5")
    except Exception as e:
        logger.error(f"Error refreshing page: {e}")

def load_schedule(csv_path: str = None) -> pd.DataFrame:
    """Load and validate schedule from CSV file."""
    if csv_path is None:
        csv_path = Config.CSV_PATH
    
    try:
        if not os.path.exists(csv_path):
            logger.warning(f"Schedule file {csv_path} not found, creating empty schedule")
            return pd.DataFrame(columns=['action', 'day', 'time', 'value'])
        
        df = pd.read_csv(csv_path)
        df.columns = [col.strip().lower() for col in df.columns]
        
        required_columns = {"action", "day", "time", "value"}
        if not required_columns.issubset(df.columns):
            raise ValueError(f"CSV must have columns: {required_columns}")
        
        # Clean and normalize data
        for col in ["action", "day", "time", "value"]:
            df[col] = df[col].astype(str).str.strip()
        
        df["day_norm"] = df["day"].str.lower()
        
        # Normalize time format
        def normalize_time(time_str: str) -> str:
            time_match = re.match(r"^(\d{1,2}):(\d{1,2})$", time_str.strip())
            if not time_match:
                return time_str.strip()
            hour, minute = int(time_match.group(1)), int(time_match.group(2))
            return f"{hour:02d}:{minute:02d}"
        
        df["time_norm"] = df["time"].map(normalize_time)
        logger.info(f"Loaded schedule with {len(df)} entries from {csv_path}")
        return df
        
    except Exception as e:
        logger.error(f"Error loading schedule from {csv_path}: {e}")
        return pd.DataFrame(columns=['action', 'day', 'time', 'value'])

# =========================
# IMAGE RECOGNITION FUNCTIONS
# =========================
def find_image_on_screen(image_path: str, confidence: float = None) -> Tuple[bool, int, int]:
    """Generic function to find an image on screen."""
    if confidence is None:
        confidence = Config.CONFIDENCE_LEVEL
    
    try:
        if not os.path.exists(image_path):
            logger.warning(f"Image file {image_path} not found")
            return False, 0, 0
        
        location = pg.locateOnScreen(image_path, confidence=confidence)
        if location:
            center_x, center_y = pg.center(location)
            logger.debug(f"Found {image_path} at coordinates ({center_x}, {center_y})")
            return True, center_x, center_y
        
        return False, 0, 0
        
    except pg.ImageNotFoundException:
        logger.debug(f"Image {image_path} not found on screen")
        return False, 0, 0
    except Exception as e:
        logger.error(f"Error finding image {image_path}: {e}")
        return False, 0, 0

def find_captcha_input() -> Tuple[bool, int, int]:
    """Find CAPTCHA input box using image recognition."""
    return find_image_on_screen(Config.CAPTCHA_INPUT_IMAGE)

def find_login_button() -> Tuple[bool, int, int]:
    """Find login button using image recognition."""
    return find_image_on_screen(Config.LOGIN_BUTTON_IMAGE)

def check_success_indicator() -> bool:
    """Check if success indicator appears on screen."""
    found, _, _ = find_image_on_screen(Config.SUCCESS_IMAGE)
    return found

def check_error_messages() -> Tuple[bool, str]:
    """Check for error message images on screen."""
    try:
        time.sleep(Config.ERROR_CHECK_WAIT)
        
        # Check first error image
        found1, _, _ = find_image_on_screen(Config.ERROR_IMAGE_1)
        if found1:
            return True, "Error Type 1 - Login Failed"
        
        # Check second error image
        found2, _, _ = find_image_on_screen(Config.ERROR_IMAGE_2)
        if found2:
            return True, "Error Type 2 - Invalid CAPTCHA"
        
        return False, ""
        
    except Exception as e:
        logger.error(f"Error checking for error messages: {e}")
        return False, ""

def detect_login_status() -> str:
    """Comprehensive login status detection."""
    try:
        # Check for success indicator first
        if check_success_indicator():
            logger.info("Success indicator detected")
            return 'success'
        
        # Check for error messages
        error_found, error_type = check_error_messages()
        if error_found:
            logger.info(f"Error detected: {error_type}")
            return 'error'
        
        # If neither success nor error, status is unclear
        logger.info("Login status unclear - no success or error indicators found")
        return 'unknown'
        
    except Exception as e:
        logger.error(f"Error detecting login status: {e}")
        return 'unknown'

# =========================
# CAPTCHA AND LOGIN FUNCTIONS
# =========================
async def send_captcha_and_get_reply(channel: discord.TextChannel, attempt_num: int = 1) -> str:
    """Take CAPTCHA screenshot and get solution from user."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    img_path = f"captcha_{timestamp}_attempt_{attempt_num}.png"
    
    try:
        # Take screenshot of CAPTCHA region
        screenshot = pg.screenshot(region=Config.CAPTCHA_REGION)
        screenshot.save(img_path)
        
        # Send CAPTCHA image to Discord
        message_content = (
            "**CAPTCHA detected!** Please reply with the exact text you see:" 
            if attempt_num == 1 
            else f"**Fresh CAPTCHA (Attempt {attempt_num})** Please reply with the exact text you see:"
        )
        
        try:
            await channel.send(
                content=message_content,
                file=discord.File(img_path)
            )
        except discord.errors.HTTPException as e:
            logger.error(f"Failed to send CAPTCHA image: {e}")
            await channel.send("Failed to send CAPTCHA image. Please check manually.")
            return ""
            
    except Exception as e:
        logger.error(f"Error taking CAPTCHA screenshot: {e}")
        await channel.send(f"Error taking CAPTCHA screenshot: {e}")
        return ""
    finally:
        # Clean up screenshot file
        try:
            if os.path.exists(img_path):
                os.remove(img_path)
        except OSError as e:
            logger.warning(f"Failed to remove temporary file {img_path}: {e}")
    
    # Wait for user reply - NO TIMEOUT, wait indefinitely
    def check_reply(msg: discord.Message) -> bool:
        if msg.channel.id != channel.id:
            return False
        if Config.ALLOWED_USER_IDS and msg.author.id not in Config.ALLOWED_USER_IDS:
            return False
        return bool(msg.content.strip())
    
    try:
        # Wait indefinitely for user reply (no timeout parameter)
        reply_msg = await bot.wait_for("message", check=check_reply)
        return reply_msg.content.strip()
    except Exception as e:
        logger.error(f"Error waiting for CAPTCHA reply: {e}")
        await channel.send(f"**Error waiting for reply:** {str(e)}")
        return ""

async def clear_and_type_captcha(solution: str, channel: discord.TextChannel) -> bool:
    """Find CAPTCHA input and type solution."""
    pg.FAILSAFE = True
    
    try:
        await channel.send("Looking for CAPTCHA input box...")
        found, input_x, input_y = find_captcha_input()
        
        if not found:
            await channel.send("**ERROR:** Could not find CAPTCHA input box on screen!")
            return False
        
        await channel.send(f"CAPTCHA input box found at coordinates ({input_x}, {input_y})")
        
        # Click and clear input field
        pg.click(input_x, input_y)
        time.sleep(1)
        
        # Clear existing text
        pg.hotkey('ctrl', 'a')
        time.sleep(0.3)
        pg.press('delete')
        time.sleep(0.3)
        
        # Type solution
        pg.typewrite(solution, interval=0.05)
        time.sleep(0.5)
        
        await channel.send(f"Successfully typed CAPTCHA solution: '{solution}'")
        return True
        
    except Exception as e:
        logger.error(f"Error typing CAPTCHA: {e}")
        await channel.send(f"**Error during CAPTCHA typing:** {str(e)}")
        
        # Try alternative method
        try:
            await channel.send("Trying alternative typing method...")
            found, input_x, input_y = find_captcha_input()
            
            if found:
                pg.click(input_x, input_y)
                time.sleep(1)
                
                # Clear with backspace
                for _ in range(20):
                    pg.press('backspace')
                    time.sleep(0.02)
                
                pg.typewrite(solution, interval=0.08)
                time.sleep(0.5)
                
                await channel.send("Alternative typing method completed")
                return True
            else:
                await channel.send("**ERROR:** Still cannot find CAPTCHA input box!")
                return False
                
        except Exception as e2:
            logger.error(f"Alternative typing method failed: {e2}")
            await channel.send(f"**Critical Error:** All typing methods failed: {str(e2)}")
            return False

async def click_login_button(channel: discord.TextChannel) -> bool:
    """Find and click login button."""
    try:
        await channel.send("Looking for login button...")
        found, button_x, button_y = find_login_button()
        
        if not found:
            await channel.send("**ERROR:** Could not find login button on screen!")
            return False
        
        await channel.send(f"Login button found at coordinates ({button_x}, {button_y})")
        
        pg.click(button_x, button_y)
        await channel.send("Login button clicked successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error clicking login button: {e}")
        await channel.send(f"**Error clicking login button:** {str(e)}")
        return False

async def perform_login_with_retry(channel: discord.TextChannel) -> bool:
    """Perform complete login process with automatic retry."""
    for attempt in range(1, Config.MAX_RETRY_ATTEMPTS + 1):
        try:
            await channel.send(f"**Login attempt {attempt}/{Config.MAX_RETRY_ATTEMPTS}**")
            
            # Get CAPTCHA solution - will wait indefinitely
            solution = await send_captcha_and_get_reply(channel, attempt)
            if not solution:
                logger.warning(f"No CAPTCHA solution received for attempt {attempt}")
                continue
            
            await channel.send(f"Received CAPTCHA solution: `{solution}`")
            
            # Enter CAPTCHA
            await channel.send("Entering CAPTCHA using image recognition...")
            if not await clear_and_type_captcha(solution, channel):
                logger.warning(f"Failed to type CAPTCHA for attempt {attempt}")
                continue
            
            # Click login button
            await channel.send("Clicking login button using image recognition...")
            if not await click_login_button(channel):
                logger.warning(f"Failed to click login button for attempt {attempt}")
                continue
            
            # Wait for response
            await channel.send("Waiting for login response...")
            await asyncio.sleep(Config.LOGIN_RESPONSE_WAIT)
            
            # Check login status
            login_status = detect_login_status()
            
            if login_status == 'success':
                await channel.send("**LOGIN SUCCESSFUL!** Success indicator detected or CAPTCHA disappeared.")
                logger.info("Login successful")
                return True
            elif login_status == 'error':
                _, error_type = check_error_messages()
                await channel.send(f"**ERROR DETECTED:** {error_type}")
                logger.warning(f"Login failed with error: {error_type}")
            else:
                await channel.send("Login status unclear. CAPTCHA still visible.")
                logger.warning("Login status unclear")
            
            # Retry if not on last attempt
            if attempt < Config.MAX_RETRY_ATTEMPTS:
                await channel.send("Refreshing page and getting fresh CAPTCHA...")
                refresh_page()
                await channel.send(f"Page refreshed. Waiting {Config.PAGE_LOAD_WAIT} seconds for page to load...")
                await asyncio.sleep(Config.PAGE_LOAD_WAIT)
                await channel.send("Page loaded. Preparing fresh CAPTCHA...")
            else:
                await channel.send("Maximum attempts reached. Login failed.")
                logger.error("Maximum login attempts reached")
                
        except Exception as e:
            logger.error(f"Error during login attempt {attempt}: {e}")
            await channel.send(f"**Error during login attempt {attempt}:** {str(e)}")
            
            if attempt < Config.MAX_RETRY_ATTEMPTS:
                await channel.send("Refreshing page and retrying...")
                refresh_page()
                await asyncio.sleep(Config.PAGE_LOAD_WAIT)
    
    return False

# =========================
# DISCORD BOT EVENTS AND COMMANDS
# =========================
@bot.event
async def on_ready():
    """Bot ready event handler."""
    logger.info(f"Bot ready as {bot.user} (ID: {bot.user.id})")
    logger.info(f"Using confidence level: {Config.CONFIDENCE_LEVEL}")
    
    # Check for required image files
    image_files = [
        Config.CAPTCHA_INPUT_IMAGE,
        Config.LOGIN_BUTTON_IMAGE,
        Config.ERROR_IMAGE_1,
        Config.ERROR_IMAGE_2
    ]
    
    for image_file in image_files:
        if os.path.exists(image_file):
            logger.info(f"Found required image: {image_file}")
        else:
            logger.warning(f"Missing required image: {image_file}")
    
    if os.path.exists(Config.SUCCESS_IMAGE):
        logger.info(f"Found optional success image: {Config.SUCCESS_IMAGE}")

@bot.event
async def on_error(event, *args, **kwargs):
    """Global error handler for bot events."""
    logger.error(f"Bot error in event {event}: {args}", exc_info=True)

@bot.command(name="solvecaptcha")
async def solve_captcha(ctx: commands.Context):
    """Manual trigger for CAPTCHA solving process."""
    try:
        await ctx.send("**Starting manual CAPTCHA solving process...**")
        success = await perform_login_with_retry(ctx.channel)
        
        if success:
            await ctx.send("**Manual login process completed successfully!**")
        else:
            await ctx.send("**Manual login process failed.**")
            
    except Exception as e:
        logger.error(f"Error in solve_captcha command: {e}")
        await ctx.send(f"**Error:** {str(e)}")

@bot.command(name="testtype")
async def test_type(ctx: commands.Context, *, text: str):
    """Test typing function with given text."""
    try:
        await ctx.send(f"**Testing typing with text: '{text}' using image recognition**")
        success = await clear_and_type_captcha(text, ctx.channel)
        
        if success:
            await ctx.send("**Type test completed successfully**")
        else:
            await ctx.send("**Type test failed**")
            
    except Exception as e:
        logger.error(f"Error in test_type command: {e}")
        await ctx.send(f"**Error:** {str(e)}")

@bot.command(name="testinput")
async def test_input(ctx: commands.Context):
    """Test finding CAPTCHA input box."""
    try:
        await ctx.send("**Testing CAPTCHA input box detection...**")
        found, x, y = find_captcha_input()
        
        if found:
            await ctx.send(f"**CAPTCHA input box found at coordinates: ({x}, {y})**")
        else:
            await ctx.send("**CAPTCHA input box NOT found!**")
            
    except Exception as e:
        logger.error(f"Error in test_input command: {e}")
        await ctx.send(f"**Error:** {str(e)}")

@bot.command(name="testlogin")
async def test_login(ctx: commands.Context):
    """Test finding login button."""
    try:
        await ctx.send("**Testing login button detection...**")
        found, x, y = find_login_button()
        
        if found:
            await ctx.send(f"**Login button found at coordinates: ({x}, {y})**")
        else:
            await ctx.send("**Login button NOT found!**")
            
    except Exception as e:
        logger.error(f"Error in test_login command: {e}")
        await ctx.send(f"**Error:** {str(e)}")

@bot.command(name="testerror")
async def test_error(ctx: commands.Context):
    """Test error detection."""
    try:
        await ctx.send(f"**Testing error detection with confidence {Config.CONFIDENCE_LEVEL}...**")
        error_found, error_type = check_error_messages()
        
        if error_found:
            await ctx.send(f"**Error detected:** {error_type}")
        else:
            await ctx.send("**No errors detected**")
            
    except Exception as e:
        logger.error(f"Error in test_error command: {e}")
        await ctx.send(f"**Error:** {str(e)}")

@bot.command(name="testsuccess")
async def test_success(ctx: commands.Context):
    """Test success detection."""
    try:
        await ctx.send(f"**Testing success detection with confidence {Config.CONFIDENCE_LEVEL}...**")
        success_found = check_success_indicator()
        
        if success_found:
            await ctx.send("**Success indicator detected!**")
        else:
            await ctx.send("**No success indicator detected**")
            
    except Exception as e:
        logger.error(f"Error in test_success command: {e}")
        await ctx.send(f"**Error:** {str(e)}")

@bot.command(name="teststatus")
async def test_status(ctx: commands.Context):
    """Test complete login status detection."""
    try:
        await ctx.send("**Testing complete login status detection...**")
        status = detect_login_status()
        await ctx.send(f"**Login status detected:** {status}")
        
    except Exception as e:
        logger.error(f"Error in test_status command: {e}")
        await ctx.send(f"**Error:** {str(e)}")

@bot.command(name="status")
async def bot_status(ctx: commands.Context):
    """Display bot status and configuration."""
    try:
        status_message = f"""
**Bot Status:**
- Bot User: {bot.user}
- Target Channel: {Config.TARGET_CHANNEL_ID}
- Allowed Users: {len(Config.ALLOWED_USER_IDS)} user(s)
- Confidence Level: {Config.CONFIDENCE_LEVEL}
- Max Retry Attempts: {Config.MAX_RETRY_ATTEMPTS}
- Schedule File: {Config.CSV_PATH}
- CAPTCHA Timeout: No timeout (waits indefinitely)
        """
        await ctx.send(status_message)
        
    except Exception as e:
        logger.error(f"Error in bot_status command: {e}")
        await ctx.send(f"**Error:** {str(e)}")

# =========================
# SCHEDULER LOOP
# =========================
async def scheduler_loop():
    """Main scheduler loop for automated tasks."""
    logger.info("Scheduler started (24/7)")
    last_status_log = time.time()
    executed_tasks: Set[str] = set()
    
    while True:
        try:
            # Load fresh schedule data
            schedule_df = load_schedule()
            
            if schedule_df.empty:
                await asyncio.sleep(Config.SCHEDULER_CHECK_INTERVAL)
                continue
            
            # Get current time
            now = datetime.now()
            today_normalized = now.strftime("%A").lower()
            current_time = now.strftime("%H:%M")
            
            # Create unique identifier for this minute
            minute_id = f"{today_normalized}|{current_time}"
            
            # Log status periodically
            if time.time() - last_status_log >= Config.STATUS_LOG_INTERVAL:
                logger.info(f"Scheduler running - {today_normalized} {current_time}")
                last_status_log = time.time()
            
            # Find matching schedule entries
            matching_entries = schedule_df[
                (schedule_df["time_norm"] == current_time) &
                ((schedule_df["day_norm"] == today_normalized) | (schedule_df["day_norm"] == "everyday"))
            ]
            
            if not matching_entries.empty:
                for idx, row in matching_entries.iterrows():
                    # Create unique task key
                    task_key = f"{idx}|{minute_id}"
                    
                    if task_key in executed_tasks:
                        continue
                    
                    executed_tasks.add(task_key)
                    
                    # Execute task based on action type
                    action = row["action"].strip().lower()
                    value = str(row["value"]).strip()
                    
                    logger.info(f"Executing scheduled task: {action} - {value}")
                    
                    try:
                        if action in ("zoom", "iirs"):
                            join_link(value)
                            
                            if action == "iirs":
                                await asyncio.sleep(5)  # Allow page to load
                                
                                channel = bot.get_channel(Config.TARGET_CHANNEL_ID)
                                if channel is None:
                                    logger.warning("Target channel not found; check TARGET_CHANNEL_ID")
                                    continue
                                
                                await channel.send(f"**IIRS login initiated** at {current_time}")
                                success = await perform_login_with_retry(channel)
                                
                                if success:
                                    await channel.send("**Scheduled IIRS login completed successfully!**")
                                    logger.info("Scheduled IIRS login successful")
                                else:
                                    await channel.send("**Scheduled IIRS login failed.** Manual intervention may be required.")
                                    logger.error("Scheduled IIRS login failed")
                        
                        elif action == "close":
                            close_browsers()
                            
                        else:
                            logger.warning(f"Unknown action '{action}' in CSV row {idx}")
                            
                    except Exception as task_error:
                        logger.error(f"Error executing task {action}: {task_error}")
                        
                        # Notify Discord channel if available
                        try:
                            channel = bot.get_channel(Config.TARGET_CHANNEL_ID)
                            if channel:
                                await channel.send(f"**Error executing scheduled task:** {action} - {str(task_error)}")
                        except Exception as notify_error:
                            logger.error(f"Failed to notify error via Discord: {notify_error}")
                
                # Wait until next minute
                wait_seconds = max(1, 65 - now.second)
                await asyncio.sleep(wait_seconds)
            else:
                # No matching entries, check again in a few seconds
                await asyncio.sleep(Config.SCHEDULER_CHECK_INTERVAL)
            
            # Clean up old executed tasks (keep only last hour)
            current_hour = now.strftime("%H")
            executed_tasks = {
                task for task in executed_tasks 
                if task.split("|")[-1].split(":")[0] == current_hour
            }
            
        except Exception as e:
            logger.error(f"Error in scheduler loop: {e}")
            await asyncio.sleep(Config.SCHEDULER_CHECK_INTERVAL)

# =========================
# MAIN EXECUTION
# =========================
async def main_async():
    """Main async function to run bot and scheduler concurrently."""
    try:
        # Validate configuration
        if not os.path.exists(Config.CSV_PATH):
            logger.warning(f"Schedule file {Config.CSV_PATH} not found, creating empty file")
            pd.DataFrame(columns=['action', 'day', 'time', 'value']).to_csv(Config.CSV_PATH, index=False)
        
        logger.info("Starting bot and scheduler...")
        
        # Start bot and scheduler concurrently
        bot_task = asyncio.create_task(bot.start(Config.DISCORD_BOT_TOKEN))
        scheduler_task = asyncio.create_task(scheduler_loop())
        
        # Wait for both tasks
        await asyncio.gather(bot_task, scheduler_task)
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"Fatal error in main: {e}")
    finally:
        logger.info("Application shutdown complete")

if __name__ == "__main__":
    try:
        asyncio.run(main_async())
    except KeyboardInterrupt:
        print("Application interrupted by user")
    except Exception as e:
        print(f"Fatal error: {e}")
