

**Zoom/webpage Automation Bot with Discord Integration**

A comprehensive Python automation system that integrates Discord bot functionality with screen automation for handling CAPTCHA-protected logins and scheduled tasks. This bot can automatically join meetings, solve CAPTCHAs through Discord interaction, and execute scheduled actions based on CSV configuration.

## 🚀 Features

### Core Automation Capabilities
- **Automated CAPTCHA Solving**: Takes screenshots of CAPTCHAs and sends them to Discord for human solving
- **Image Recognition**: Uses PyAutoGUI to locate and interact with UI elements (login buttons, input fields)
- **Browser Management**: Automatically opens URLs and manages browser processes
- **Scheduled Tasks**: CSV-based task scheduling with support for daily and specific day execution
- **Error Detection**: Comprehensive error handling with visual feedback detection

### Discord Integration
- **Real-time CAPTCHA Assistance**: Sends CAPTCHA images to specified Discord channels
- **Multiple Test Commands**: Comprehensive testing suite for all automation components  
- **Status Monitoring**: Real-time status updates and error notifications
- **User Permission System**: Configurable user access control

### Smart Retry Logic
- **Automatic Retry**: Up to 10 configurable retry attempts for failed logins
- **Fresh CAPTCHA Generation**: Page refresh and new CAPTCHA retrieval on failures
- **Indefinite Wait**: No timeout on CAPTCHA solving - waits for human response
- **Comprehensive Logging**: Detailed logs for debugging and monitoring

## 📋 Requirements

### Python Dependencies
```
discord.py>=2.0.0
pyautogui>=0.9.54
pillow>=9.0.0
pandas>=1.3.0
opencv-python>=4.5.0
```

### System Requirements
- Windows OS (for browser management commands)
- Screen resolution: 1920x1080 or higher recommended
- Python 3.8 or higher
- Active Discord bot token

## 🛠️ Installation

1. **Clone or download the script**
2. **Install dependencies**:
   ```bash
   pip install discord.py pyautogui pillow pandas opencv-python
   ```
3. **Set up required image files** (see Image Setup section)
4. **Configure the bot** (see Configuration section)

## ⚙️ Configuration

### 1. Discord Bot Setup
```python
class Config:
    DISCORD_BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"  # Replace with your bot token
    TARGET_CHANNEL_ID = 123456789              # Replace with channel ID
    ALLOWED_USER_IDS = {987654321}            # Replace with your user ID(s)
```

### 2. CAPTCHA Region Configuration
Adjust the CAPTCHA screenshot region coordinates:
```python
CAPTCHA_REGION = (845, 800, 248, 77)  # (left, top, width, height)
```

### 3. Image Files Setup
Create and place these image files in the script directory:

**Required Images:**
- `captcha_input.png` - Screenshot of CAPTCHA input field
- `login_button.png` - Screenshot of login button
- `image1.png` - Error message screenshot (type 1)
- `image2.png` - Error message screenshot (type 2)

**Optional Images:**
- `success.png` - Success indicator screenshot

### 4. Schedule Configuration
Create `timings.csv` with the following format:
```csv
action,day,time,value
zoom,monday,09:00,https://zoom.us/j/123456789
iirs,tuesday,14:30,https://iirs-portal.example.com
close,friday,17:00,browsers
```

**Supported Actions:**
- `zoom` - Opens Zoom meeting link
- `iirs` - Opens webportal and performs automated login
- `close` - Closes all browser processes

**Day Options:**
- Specific days: `monday`, `tuesday`, `wednesday`, etc.
- Daily execution: `everyday`

## 🎯 Usage

### Starting the Bot
```bash
python automation_bot.py
```

### Discord Commands

#### Core Commands
- `!solvecaptcha` - Manually trigger CAPTCHA solving process
- `!status` - Display bot status and configuration

#### Testing Commands
- `!testtype <text>` - Test typing functionality with specified text
- `!testinput` - Test CAPTCHA input field detection
- `!testlogin` - Test login button detection
- `!testerror` - Test error message detection
- `!testsuccess` - Test success indicator detection
- `!teststatus` - Test complete login status detection

### Automated Workflow

1. **Scheduled Execution**: Bot reads CSV file and executes tasks at specified times
2. **CAPTCHA Detection**: When CAPTCHA appears, bot takes screenshot
3. **Discord Interaction**: Screenshot sent to configured Discord channel
4. **Human Input**: User provides CAPTCHA solution via Discord
5. **Automated Entry**: Bot types solution and clicks login button
6. **Status Verification**: Bot checks for success/error indicators
7. **Retry Logic**: Automatic retry with fresh CAPTCHA if needed

## 📁 File Structure

```
automation-bot/
├── automation_bot.py          # Main script
├── timings.csv               # Schedule configuration
├── captcha_input.png         # CAPTCHA input field image
├── login_button.png          # Login button image  
├── image1.png               # Error message image 1
├── image2.png               # Error message image 2
├── success.png              # Success indicator image (optional)
├── zoom_automation.log      # Application logs
└── README.md               # This file
```

## 🔧 Advanced Configuration

### Timing Settings
```python
MAX_RETRY_ATTEMPTS = 10        # Maximum login attempts
PAGE_LOAD_WAIT = 6            # Seconds to wait for page load
ERROR_CHECK_WAIT = 3          # Seconds to wait before error check
LOGIN_RESPONSE_WAIT = 4       # Seconds to wait for login response
SCHEDULER_CHECK_INTERVAL = 5   # Seconds between schedule checks
```

### Image Recognition Settings
```python
CONFIDENCE_LEVEL = 0.8        # Image matching confidence (0.0-1.0)
```

### Supported Browsers
```python
BROWSERS = ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "chromium.exe"]
```

## 🐛 Troubleshooting

### Common Issues

**1. Image Recognition Failures**
- Ensure screenshots are taken at the same resolution as runtime
- Adjust `CONFIDENCE_LEVEL` (try values between 0.6-0.9)
- Verify image files exist and are correctly named

**2. CAPTCHA Region Issues**
- Use screen measurement tools to get exact coordinates
- Test with `!testinput` command to verify detection
- Adjust `CAPTCHA_REGION` coordinates if needed

**3. Discord Bot Issues**
- Verify bot token is correct and bot is in the target server
- Check channel ID and ensure bot has message permissions
- Confirm user ID is in `ALLOWED_USER_IDS` set

**4. Scheduling Problems**
- Verify CSV file format and column names
- Check time format (HH:MM, 24-hour format)
- Ensure day names match expected format (lowercase)

### Debug Commands
Use the testing commands to isolate issues:
```
!testinput    # Test CAPTCHA input detection
!testlogin    # Test login button detection
!testerror    # Test error detection
!teststatus   # Test complete status detection
```

### Logging
Check `zoom_automation.log` for detailed execution logs and error messages.

## 🔒 Security Considerations

- Store Discord bot token securely (consider environment variables)
- Limit `ALLOWED_USER_IDS` to trusted users only
- Review and validate CSV schedule files regularly
- Monitor logs for unauthorized access attempts
- Consider running in isolated environment for production use

## 📝 License

This project is provided as-is for educational and personal automation purposes. Users are responsible for compliance with platform terms of service and applicable laws.

## 🤝 Contributing

When modifying the code:
1. Test all image recognition components thoroughly
2. Validate Discord integration with test commands
3. Update configuration documentation for any new settings
4. Add appropriate error handling and logging

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review application logs in `zoom_automation.log`
3. Test individual components using Discord commands
4. Verify all configuration settings match your environment
5. If issues pls do mention them down below

---

**⚠️ Important Notes:**
- This tool is designed for legitimate automation purposes
- Ensure compliance with platform terms of service
- Test thoroughly in development environment before production use
- Monitor logs regularly for unexpected behavior

**NOTE**
"DO NOT USE OTHER VARIABLES"
"STILL IN PROGRESS AND NOT RECOMMENDED FOR EVERYONE"
(use if only understood the code and provided parameters)


