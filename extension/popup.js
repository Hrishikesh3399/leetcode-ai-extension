document.addEventListener("DOMContentLoaded", async () => {
  const lblTitle = document.getElementById("lbl-title");
  const lblDifficulty = document.getElementById("lbl-difficulty");
  const lblDetectedLang = document.getElementById("lbl-detected-lang");
  const langSelectGroup = document.getElementById("lang-select-group");
  const selectLang = document.getElementById("select-lang");
  const btnSolve = document.getElementById("btn-solve");
  const statusBox = document.getElementById("status-box");
  const statusText = document.getElementById("status-text");
  const spinner = document.getElementById("spinner");

  const solutionPanel = document.getElementById("solution-panel");
  const valTime = document.getElementById("val-time");
  const valSpace = document.getElementById("val-space");
  const codeOutput = document.getElementById("code-output");
  const explanationText = document.getElementById("explanation-text");
  const btnCopy = document.getElementById("btn-copy");
  const btnInject = document.getElementById("btn-inject");

  let extractedData = null;
  let generatedSolution = null;

  // Check health of backend server
  async function checkBackendHealth() {
    try {
      const res = await fetch("http://127.0.0.1:8000/api/health");
      if (!res.ok) {
        showStatus("Backend server error.", true);
      }
    } catch (e) {
      showStatus("Error: Cannot connect to server. Is backend running?", true);
    }
  }

  await checkBackendHealth();

  // Initialize: query the active tab and extract problem info
  const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tabs || tabs.length === 0) {
    showStatus("Error: No active tab found.", true);
    return;
  }

  const activeTab = tabs[0];
  const isLeetCode = activeTab.url && activeTab.url.includes("leetcode.com/problems/");

  if (!isLeetCode) {
    showStatus("Please navigate to a LeetCode problem page.", false);
    lblTitle.innerText = "Not on LeetCode problem";
    return;
  }

  showStatus("Extracting problem details...", false, true);

  // Send message to Content Script to extract problem data
  chrome.tabs.sendMessage(activeTab.id, { action: "extractProblem" }, (response) => {
    if (chrome.runtime.lastError) {
      showStatus("Please refresh the LeetCode page to activate the extension.", true);
      lblTitle.innerText = "Extension inactive on this tab";
      return;
    }

    if (response && response.success) {
      extractedData = response.data;
      displayProblemInfo(extractedData);
      showStatus("Problem details loaded. Ready to solve!", false);
      btnSolve.disabled = false;
    } else {
      showStatus("Failed to extract problem details. Refreshing might help.", true);
    }
  });

  // Solve button handler
  btnSolve.addEventListener("click", async () => {
    if (!extractedData) return;

    const chosenLang = selectLang.value;
    showStatus(`Sending problem to local server (${chosenLang})...`, false, true);
    btnSolve.disabled = true;
    solutionPanel.style.display = "none";

    try {
      const response = await fetch("http://127.0.0.1:8000/api/solve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: extractedData.title,
          description: extractedData.description,
          codeTemplate: extractedData.codeTemplate,
          language: chosenLang
        })
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Server error occurred");
      }

      generatedSolution = await response.json();
      displaySolution(generatedSolution);
      showStatus("Solution generated successfully!", false);
    } catch (error) {
      showStatus(`Error: ${error.message}. Is backend server running?`, true);
    } finally {
      btnSolve.disabled = false;
    }
  });

  // Copy code handler
  btnCopy.addEventListener("click", () => {
    if (!generatedSolution) return;
    navigator.clipboard.writeText(generatedSolution.code).then(() => {
      const origText = btnCopy.innerText;
      btnCopy.innerText = "Copied!";
      setTimeout(() => { btnCopy.innerText = origText; }, 1500);
    });
  });

  // Inject code handler
  btnInject.addEventListener("click", () => {
    if (!generatedSolution) return;
    showStatus("Injecting code and copying to clipboard...", false, true);

    chrome.tabs.sendMessage(activeTab.id, {
      action: "injectCode",
      code: generatedSolution.code
    }, (response) => {
      if (response && response.success) {
        showStatus("Code injected! Focused editor updated.", false);
      } else {
        showStatus("Injected! Use Ctrl+V in editor if not visible.", false);
      }
    });
  });

  // Helper: Display problem metadata in popup
  function displayProblemInfo(data) {
    lblTitle.innerText = data.title || "Unknown Problem";
    
    if (data.difficulty) {
      lblDifficulty.innerText = data.difficulty;
      lblDifficulty.className = `tag difficulty-${data.difficulty.toLowerCase()}`;
      lblDifficulty.style.display = "inline-block";
    }
    
    if (data.language) {
      lblDetectedLang.innerText = `Detected: ${data.language}`;
      lblDetectedLang.style.display = "inline-block";
      
      // Auto-select matching dropdown value
      const val = mapLanguageToValue(data.language);
      selectLang.value = val;
    }
    
    langSelectGroup.style.display = "flex";
  }

  // Helper: Display solution in popup
  function displaySolution(solution) {
    valTime.innerText = solution.timeComplexity || "O(N)";
    valSpace.innerText = solution.spaceComplexity || "O(1)";
    codeOutput.innerText = solution.code || "";
    explanationText.innerText = solution.explanation || "";
    solutionPanel.style.display = "flex";
  }

  // Helper: show status text/spinner
  function showStatus(message, isError = false, showSpinner = false) {
    statusText.innerText = message;
    statusText.style.color = isError ? "var(--error-color)" : "var(--text-secondary)";
    spinner.style.display = showSpinner ? "inline-block" : "none";
  }

  // Helper: Map scraped language string to dropdown value
  function mapLanguageToValue(lang) {
    const l = lang.toLowerCase();
    if (l.includes("python")) return "Python3";
    if (l.includes("c++") || l.includes("cpp")) return "C++";
    if (l.includes("java")) return "Java";
    if (l.includes("javascript") || l.includes("js")) return "JavaScript";
    if (l.includes("typescript") || l.includes("ts")) return "TypeScript";
    if (l.includes("go")) return "Go";
    if (l.includes("rust")) return "Rust";
    return "Python3"; // Default fallback
  }
});
