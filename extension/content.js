// LeetCode content script for scraping and interaction

// Listener for messages from the popup or background script
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === "extractProblem") {
    try {
      const problemDetails = extractProblemDetails();
      sendResponse({ success: true, data: problemDetails });
    } catch (error) {
      sendResponse({ success: false, error: error.message });
    }
  } else if (request.action === "injectCode") {
    const success = injectCodeToEditor(request.code);
    sendResponse({ success });
  }
  return true; // Keep message channel open for async response
});

// Helper to extract LeetCode problem details
function extractProblemDetails() {
  // 1. Extract Title
  let title = "";
  const titleSelectors = [
    "span.text-title-large",
    "h1",
    "[data-cy='question-title']",
    "div.flex.layout-row h1"
  ];
  for (const selector of titleSelectors) {
    const el = document.querySelector(selector);
    if (el && el.innerText.trim()) {
      title = el.innerText.trim();
      break;
    }
  }
  if (!title) {
    title = document.title.replace(" - LeetCode", "").trim();
  }

  // 2. Extract Difficulty
  let difficulty = "Medium"; // Default fallback
  const difficultySelectors = [
    ".text-difficulty-easy",
    ".text-difficulty-medium",
    ".text-difficulty-hard",
    "[class*='difficulty-easy']",
    "[class*='difficulty-medium']",
    "[class*='difficulty-hard']"
  ];
  for (const selector of difficultySelectors) {
    const el = document.querySelector(selector);
    if (el) {
      difficulty = el.innerText.trim();
      break;
    }
  }
  // Alternate: search for element containing text Easy, Medium, Hard
  if (!difficulty) {
    const divs = Array.from(document.querySelectorAll("div, span"));
    const matched = divs.find(d => ["Easy", "Medium", "Hard"].includes(d.innerText.trim()));
    if (matched) difficulty = matched.innerText.trim();
  }

  // 3. Extract Description
  let description = "";
  const descSelectors = [
    "[data-track-load='description_content']",
    ".elfjS",
    ".question-content",
    ".question-description"
  ];
  for (const selector of descSelectors) {
    const el = document.querySelector(selector);
    if (el) {
      description = el.innerText.trim();
      break;
    }
  }
  if (!description) {
    // Search for the main body
    const mainBody = document.querySelector("div[class*='question-content']");
    if (mainBody) description = mainBody.innerText.trim();
  }

  // 4. Extract Language
  let language = "Python3";
  // LeetCode's language selection button is typically a dropdown element containing standard languages
  const buttons = Array.from(document.querySelectorAll("button"));
  const langPatterns = ["Python", "Python3", "C++", "Java", "JavaScript", "TypeScript", "Go", "Rust", "C#", "Ruby", "Swift", "Kotlin"];
  for (const btn of buttons) {
    const text = btn.innerText.trim();
    if (langPatterns.includes(text)) {
      language = text;
      break;
    }
  }

  // 5. Extract Code Template (Monaco editor contents)
  let codeTemplate = "";
  const lines = Array.from(document.querySelectorAll(".monaco-editor .view-line"));
  if (lines.length > 0) {
    codeTemplate = lines.map(line => line.textContent || "").join("\n");
  }

  return {
    title,
    difficulty,
    description,
    language,
    codeTemplate
  };
}

// Injects the generated code into the Monaco Editor model
function injectCodeToEditor(code) {
  try {
    // Since content scripts run in an isolated world, we inject a script directly into the page context
    // to access the global Monaco editor instances if available.
    const scriptContent = `
      (function() {
        try {
          // Check if Monaco Editor is available via standard window property or query selector
          const editorEl = document.querySelector('.monaco-editor');
          if (editorEl) {
            // Find monaco instance
            const monacoInstance = window.monaco || (editorEl.env && editorEl.env.editor) || null;
            if (monacoInstance && monacoInstance.editor) {
              const models = monacoInstance.editor.getModels();
              if (models && models.length > 0) {
                models[0].setValue(${JSON.stringify(code)});
                console.log("LeetCode AI: Successfully injected code via Monaco API.");
                window.postMessage({ type: "INJECTION_RESULT", success: true }, "*");
                return;
              }
            }
          }
          window.postMessage({ type: "INJECTION_RESULT", success: false }, "*");
        } catch (e) {
          console.error("LeetCode AI Injection Error:", e);
          window.postMessage({ type: "INJECTION_RESULT", success: false }, "*");
        }
      })();
    `;

    // Listen for the result from the page context
    const handleResult = (event) => {
      if (event.source === window && event.data && event.data.type === "INJECTION_RESULT") {
        window.removeEventListener("message", handleResult);
      }
    };
    window.addEventListener("message", handleResult);

    const script = document.createElement("script");
    script.textContent = scriptContent;
    (document.head || document.documentElement).appendChild(script);
    script.remove();

    // Copy to clipboard as a reliable backup
    navigator.clipboard.writeText(code).then(() => {
      console.log("LeetCode AI: Code also copied to clipboard.");
    });

    return true;
  } catch (err) {
    console.error("Failed to inject code:", err);
    return false;
  }
}
