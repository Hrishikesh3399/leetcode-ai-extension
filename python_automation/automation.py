import os
import sys
import asyncio
import argparse
from dotenv import load_dotenv
import google.generativeai as genai
from playwright.async_api import async_playwright

# Load environment variables
load_dotenv()

# Setup Gemini
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)

def get_gemini_solution(title, description, template, language):
    """Call Gemini to generate a solution code."""
    if not api_key:
        print("[-] Error: GEMINI_API_KEY is not set in environment or .env file.")
        sys.exit(1)
        
    print(f"[*] Querying Gemini for '{title}' in {language}...")
    model = genai.GenerativeModel("gemini-2.5-flash")
    
    prompt = f"""You are a world-class algorithm expert. Solve this LeetCode problem.
Problem Title: {title}
Language: {language}

Description:
{description}

Code Template:
{template if template else "(None provided)"}

INSTRUCTIONS:
1. Return ONLY the code solution. Do not include markdown code block syntax (like ```python or ```).
2. The code should strictly use the function/class names from the template.
3. No descriptions, explanations, comments, or test runs. Return only the raw executable code.
"""
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"[-] Gemini API Error: {e}")
        sys.exit(1)

async def run_automation(problem_url, language, run_mode):
    user_data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "playwright_user_data")
    os.makedirs(user_data_dir, exist_ok=True)
    
    print("[*] Launching browser...")
    async with async_playwright() as p:
        # Launch persistent context to preserve cookies and login state
        context = await p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False,  # Run visible so user can see and log in if needed
            args=[
                "--disable-blink-features=AutomationControlled",
                "--start-maximized"
            ]
        )
        
        page = await context.new_page()
        
        # Navigate to target problem page
        print(f"[*] Navigating to {problem_url}...")
        await page.goto(problem_url)
        
        # Wait for LeetCode to render and check login state
        print("[*] Waiting for page elements to load...")
        try:
            # Check if user needs to log in
            login_button_selector = "a[href*='/accounts/login/'], button:has-text('Sign in')"
            await page.wait_for_selector(login_button_selector, timeout=5000)
            print("[!] Detected Sign In button. Please log in to your LeetCode account in the opened browser window.")
            print("[*] Waiting 60 seconds for you to log in...")
            # Wait for login button to disappear or 60s
            for _ in range(60):
                if not await page.query_selector(login_button_selector):
                    print("[+] Logged in successfully!")
                    break
                await asyncio.sleep(1)
        except Exception:
            # Already logged in or selector not found
            print("[*] Presumed logged in (no sign in button detected).")

        # Wait for description content
        desc_selector = "[data-track-load='description_content'], .elfjS, .question-content"
        try:
            await page.wait_for_selector(desc_selector, timeout=15000)
        except Exception:
            print("[-] Timeout waiting for problem description. Is the URL correct?")
            await context.close()
            return
        
        # 1. Extract details
        print("[*] Extracting problem data...")
        title = ""
        title_el = await page.query_selector("span.text-title-large, h1, [data-cy='question-title']")
        if title_el:
            title = await title_el.inner_text()
            title = title.replace("\n", " ").strip()
        else:
            title = await page.title()
            title = title.replace(" - LeetCode", "").strip()

        desc_el = await page.query_selector(desc_selector)
        description = await desc_el.inner_text() if desc_el else ""

        print(f"[+] Found problem: {title}")

        # Extract code template from Monaco Editor lines
        await page.wait_for_selector(".monaco-editor", timeout=10000)
        lines_els = await page.query_selector_all(".monaco-editor .view-line")
        template = ""
        if lines_els:
            lines = [await line.inner_text() for line in lines_els]
            template = "\n".join(lines)
            
        # Get AI generated solution
        solution_code = get_gemini_solution(title, description, template, language)
        print("[+] Generated Solution Code:")
        print("----------------------------------------")
        print(solution_code)
        print("----------------------------------------")

        # 2. Inject code into editor
        print("[*] Injecting code into Monaco Editor...")
        
        # Attempt Monaco API value inject
        injected = await page.evaluate(f"""() => {{
            try {{
                const editorEl = document.querySelector('.monaco-editor');
                if (editorEl) {{
                    const monacoInstance = window.monaco || (editorEl.env && editorEl.env.editor) || null;
                    if (monacoInstance && monacoInstance.editor) {{
                        const models = monacoInstance.editor.getModels();
                        if (models && models.length > 0) {{
                            models[0].setValue({repr(solution_code)});
                            return true;
                        }}
                    }}
                }}
                return false;
            }} catch (e) {{
                return false;
            }}
        }}""")

        if not injected:
            print("[*] Monaco API injection blocked or unavailable. Falling back to keyboard injection...")
            # Click inside the editor to focus
            await page.click(".monaco-editor")
            # Select all and delete
            await page.keyboard.press("Control+A")
            await page.keyboard.press("Backspace")
            
            # Use keyboard copy-paste via clipboard API injection or type-simulated clipboard
            # A highly reliable way in playwright is to set clipboard, but clipboard permissions vary.
            # So let's write it via clip-set or write block
            await page.evaluate(f"navigator.clipboard.writeText({repr(solution_code)})")
            await page.keyboard.press("Control+V")
            
            # Fallback if clipboard fails: type it
            # (Note: we check editor text after a short sleep)
            await asyncio.sleep(1)
            editor_content_el = await page.query_selector(".monaco-editor .view-line")
            if not editor_content_el:
                print("[*] Clipboard paste failed, typing code manually...")
                await page.keyboard.type(solution_code, delay=2)

        print("[+] Code injected.")
        await asyncio.sleep(2)

        # 3. Action: Run or Submit
        if run_mode == "submit":
            print("[*] Clicking 'Submit' button...")
            submit_btn = await page.query_selector("button[data-cy='submit-code-btn'], button:has-text('Submit')")
            if submit_btn:
                await submit_btn.click()
                print("[*] Code submitted. Monitoring execution result...")
                
                # Monitor submission status
                status_selectors = [
                    "span[data-e2e-locator='submission-result']",
                    "div[class*='result-container']",
                    "div:has-text('Accepted')",
                    "div:has-text('Wrong Answer')",
                    "div:has-text('Runtime Error')"
                ]
                
                # Check for updates for up to 30 seconds
                for i in range(30):
                    await asyncio.sleep(1)
                    # Let's inspect the results on screen
                    for sel in status_selectors:
                        el = await page.query_selector(sel)
                        if el:
                            txt = await el.inner_text()
                            if txt.strip():
                                print(f"[+] Submission Status: {txt.strip()}")
                                if "Accepted" in txt or "Success" in txt:
                                    print("[SUCCESS] LeetCode Accepted the solution!")
                                    await context.close()
                                    return
                                elif "Wrong Answer" in txt or "Error" in txt or "Time Limit" in txt:
                                    print(f"[FAILED] Submission did not pass: {txt.strip()}")
                                    await context.close()
                                    return
                print("[!] Timeout waiting for submission result. Check the browser window.")
            else:
                print("[-] Could not find the Submit button on the page.")
        else:
            print("[*] Run mode is 'none' or 'test'. Leaving editor open for review.")
            print("[*] Keeping browser open. Press Enter in terminal to close...")
            await asyncio.get_event_loop().run_in_executor(None, input)
        
        await context.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LeetCode AI Automation Script")
    parser.add_argument("--url", required=True, help="LeetCode problem page URL")
    parser.add_argument("--lang", default="Python3", help="Programming language (e.g. Python3, C++, Java)")
    parser.add_argument("--mode", default="view", choices=["view", "submit"], help="Action: 'view' (only write code) or 'submit' (write and submit)")
    
    args = parser.parse_args()
    
    if not os.path.exists(".env") and not os.getenv("GEMINI_API_KEY"):
        print("[!] Warning: .env file or GEMINI_API_KEY is not found. Creating placeholder .env...")
        with open(".env", "w") as f:
            f.write("GEMINI_API_KEY=your_key_here\n")
        print("[!] Please edit the newly created .env file in python_automation directory and paste your Gemini API Key.")
        sys.exit(1)
        
    asyncio.run(run_automation(args.url, args.lang, args.mode))
