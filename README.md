# LeetCode AI Automation & Solver System

This repository provides a powerful, full-featured automation and AI-assisted solving system for the LeetCode platform, powered by the Google Gemini API.

It consists of:
1. **Local FastAPI Backend (`backend/`):** Listens for problem details from the frontend, queries Gemini, and replies with clean solution code, complexities, and explanations.
2. **Chrome Developer Extension (`extension/`):** A beautiful, glassmorphic dark-mode browser overlay that extracts problem content with one click and injects the AI-generated solution directly into the LeetCode Monaco editor.
3. **Playwright CLI Automation (`python_automation/`):** A hands-free solver script that automates loading LeetCode, extracting problems, solving them via Gemini, typing the code, submitting, and reading the verdict (e.g., Accepted vs Wrong Answer).

---

## 🛠️ Step 1: Clone / Access the Project Workspace

All code has been written and saved in the following local scratch directory on your machine:
`C:\Users\HP\.gemini\antigravity\scratch\leetcode_automation`

We recommend setting this directory as your active workspace in your editor/terminal.

---

## 🔑 Step 2: Configure your Gemini API Key

Both the backend server and the standalone Playwright script require a Gemini API Key.
1. Obtain a free or pay-as-you-go API key from the [Google AI Studio](https://aistudio.google.com/).
2. Create a file named `.env` in the root of the project (or copy it to both `backend/` and `python_automation/` directories) containing your key:
   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key_here
   ```

---

## 🚀 Step 3: Run the Backend Service (Easy Mode)

We have created an automated startup script `start_backend.bat` in the project root to handle environment creation, dependencies installation, and server launching in one click.

1. Open File Explorer and navigate to:
   `C:\Users\HP\.gemini\antigravity\scratch\leetcode_automation`
2. Double-click the **`start_backend.bat`** file.
3. If it is your first time, it will generate a `backend\.env` file and open it in Notepad.
4. **Paste your Gemini API Key** into that file (`GEMINI_API_KEY=your_key_here`), save, and close Notepad.
5. The script will automatically install dependencies and start the backend service.
6. Verify it is running by opening **`http://127.0.0.1:8000/api/health`** in your browser. You should see:
   `{"status":"healthy","gemini_configured":true}`

*Keep the command prompt window open while using the Chrome Extension.*

---

## 🧩 Step 4: Add the Chrome Extension to Chrome

Follow these step-by-step instructions to load the extension into Google Chrome:

1. Open Google Chrome.
2. In the URL bar, type **`chrome://extensions/`** and press **Enter**.
3. In the top-right corner of the Extensions page, toggle the **"Developer mode"** switch to **ON**.
4. In the top-left corner, click the **"Load unpacked"** button.
5. In the file explorer dialog that opens, navigate to:
   `C:\Users\HP\.gemini\antigravity\scratch\leetcode_automation\extension`
6. Click **Select Folder** (or **Open**).
7. The **"LeetCode AI Companion"** card will now appear on your Extensions dashboard!
8. *Recommended:* Click the Extension Puzzle icon in the Chrome toolbar and click the **Pin** icon next to "LeetCode AI Companion" to keep it easily accessible.

### How to use the Extension:
1. Make sure your local backend server is running.
2. Open any problem page on [LeetCode](https://leetcode.com/problems/two-sum/).
3. Click the **LeetCode AI** icon in your toolbar.
4. Review the detected details. Choose your preferred target language.
5. Click **Generate AI Solution**.
6. Once the solution displays, click **Inject Code to Editor** (or **Copy Code** and paste with `Ctrl+V`).

---

## 🤖 Step 5: Run the Standalone Playwright Automation (Optional)

If you want the system to solve problems completely hands-free:
1. Open a new terminal window in the automation directory:
   ```powershell
   cd C:\Users\HP\.gemini\antigravity\scratch\leetcode_automation\python_automation
   ```
2. Install python dependencies and Playwright:
   ```powershell
   pip install -r requirements.txt
   playwright install chromium
   ```
3. Run the automation script by specifying a target LeetCode problem URL:
   * **View/Inject Only Mode (keeps browser open):**
     ```powershell
     python automation.py --url "https://leetcode.com/problems/two-sum/" --lang "Python3" --mode "view"
     ```
   * **Full Solve and Auto-Submit Mode:**
     ```powershell
     python automation.py --url "https://leetcode.com/problems/two-sum/" --lang "Python3" --mode "submit"
     ```

*Note: On your first run of the script, the browser window will open. If you are not logged into LeetCode, type your login details in the browser window. Playwright will store your session inside `playwright_user_data` so you will remain logged in for all future automated runs!*
