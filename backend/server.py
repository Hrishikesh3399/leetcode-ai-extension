import os
import json
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Configure Gemini API
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    logger.warning("GEMINI_API_KEY environment variable is not set. Please create a .env file.")
else:
    genai.configure(api_key=api_key)

app = FastAPI(title="LeetCode AI Solver Backend")

# Enable CORS for Chrome Extension requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permits all Chrome extensions or local origins to connect
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SolveRequest(BaseModel):
    title: str
    description: str
    codeTemplate: str = ""
    language: str = "Python"

class SolveResponse(BaseModel):
    code: str
    explanation: str
    timeComplexity: str
    spaceComplexity: str

class KeyRequest(BaseModel):
    key: str

@app.post("/api/save-key")
async def save_key(request: KeyRequest):
    try:
        # Write to .env file in the backend directory
        backend_dir = os.path.dirname(os.path.abspath(__file__))
        env_path = os.path.join(backend_dir, ".env")
        with open(env_path, "w") as f:
            f.write(f"GEMINI_API_KEY={request.key.strip()}\n")
        
        # Configure in memory immediately
        os.environ["GEMINI_API_KEY"] = request.key.strip()
        genai.configure(api_key=request.key.strip())
        logger.info("Successfully updated GEMINI_API_KEY in memory and saved to .env")
        return {"success": True, "message": "API Key saved and loaded successfully."}
    except Exception as e:
        logger.error(f"Failed to save API Key: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save API Key: {str(e)}"
        )

@app.post("/api/solve", response_model=SolveResponse)
async def solve_problem(request: SolveRequest):
    has_api_key = os.getenv("GEMINI_API_KEY") is not None and os.getenv("GEMINI_API_KEY") != "your_gemini_api_key_here"
    
    logger.info(f"Received solve request for problem: {request.title} in {request.language}")
    
    if not has_api_key:
        logger.info("GEMINI_API_KEY is not set. Running in Offline Demo Mode.")
        title_lower = request.title.lower()
        
        # Predefined Demo Solution: Two Sum
        if "two sum" in title_lower:
            if "python" in request.language.lower():
                code = """class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        prevMap = {}  # val -> index
        for i, n in enumerate(nums):
            diff = target - n
            if diff in prevMap:
                return [prevMap[diff], i]
            prevMap[n] = i
        return []"""
            else:
                code = """class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {
        unordered_map<int, int> prevMap;
        for (int i = 0; i < nums.size(); i++) {
            int diff = target - nums[i];
            if (prevMap.find(diff) != prevMap.end()) {
                return {prevMap[diff], i};
            }
            prevMap[nums[i]] = i;
        }
        return {};
    }
};"""
            return SolveResponse(
                code=code,
                explanation="[DEMO MODE] This solution utilizes a Hash Map to store seen elements and their indices. For each element, it checks if the complement (target - num) is already in the map. If yes, it returns the indices. This yields a single-pass O(N) lookup time.",
                timeComplexity="O(N)",
                spaceComplexity="O(N)"
            )
            
        # Predefined Demo Solution: Add Two Numbers
        elif "add two numbers" in title_lower:
            if "python" in request.language.lower():
                code = """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def addTwoNumbers(self, l1: Optional[ListNode], l2: Optional[ListNode]) -> Optional[ListNode]:
        dummy = ListNode()
        cur = dummy
        carry = 0
        while l1 or l2 or carry:
            v1 = l1.val if l1 else 0
            v2 = l2.val if l2 else 0
            val = v1 + v2 + carry
            carry = val // 10
            val = val % 10
            cur.next = ListNode(val)
            cur = cur.next
            l1 = l1.next if l1 else None
            l2 = l2.next if l2 else None
        return dummy.next"""
            else:
                code = """class Solution {
public:
    ListNode* addTwoNumbers(ListNode* l1, ListNode* l2) {
        ListNode* dummy = new ListNode();
        ListNode* cur = dummy;
        int carry = 0;
        while (l1 || l2 || carry) {
            int v1 = l1 ? l1->val : 0;
            int v2 = l2 ? l2->val : 0;
            int val = v1 + v2 + carry;
            carry = val / 10;
            val = val % 10;
            cur->next = new ListNode(val);
            cur = cur->next;
            l1 = l1 ? l1->next : nullptr;
            l2 = l2 ? l2->next : nullptr;
        }
        return dummy->next;
    }
};"""
            return SolveResponse(
                code=code,
                explanation="[DEMO MODE] The algorithm traverses both linked lists digit by digit, carrying over the tens place to the next node. It runs in linear time proportional to the length of the longer list.",
                timeComplexity="O(max(N, M))",
                spaceComplexity="O(max(N, M))"
            )
            
        # General Mock Solution for other problems
        else:
            return SolveResponse(
                code=f"# [DEMO MODE] Predefined solutions are available for 'Two Sum' and 'Add Two Numbers'.\n# To solve '{request.title}', please configure your GEMINI_API_KEY in the backend/.env file.\n\nclass Solution:\n    # Please set up your API Key to generate real solutions!",
                explanation=f"[DEMO MODE] Active. Predefined solutions are configured for 'Two Sum' and 'Add Two Numbers'. To solve '{request.title}' using Generative AI, please configure your GEMINI_API_KEY in backend/.env.",
                timeComplexity="O(1)",
                spaceComplexity="O(1)"
            )
    
    # Standard Gemini LLM Path (runs if API key is present)
    prompt = f"""You are a world-class software engineer and algorithmic expert. Your goal is to solve the LeetCode problem described below.

PROBLEM TITLE: {request.title}
PROGRAMMING LANGUAGE: {request.language}

DESCRIPTION:
{request.description}

CODE TEMPLATE PROVIDED:
{request.codeTemplate if request.codeTemplate else "(None provided. Implement the standard solution function)"}

INSTRUCTIONS:
1. Provide the most optimal solution code (correct time and space complexity).
2. The code must strictly conform to the class/function signatures in the code template (if provided).
3. Do not include any test executions (like `print(solve(...))`) or unnecessary explanation inside the code itself.
4. Provide a brief explanation of the algorithm, complexity, and approach.
5. You MUST return your response in the exact JSON format specified below. Do not wrap the JSON output in markdown blocks. Output raw JSON only.

EXPECTED JSON SCHEMA:
{{
  "code": "The complete source code as a single string. Escaped newlines and indentation must be preserved.",
  "explanation": "A concise explanation of the approach (1-2 paragraphs).",
  "timeComplexity": "Time complexity (e.g. O(N log N))",
  "spaceComplexity": "Space complexity (e.g. O(1) or O(N))"
}}
"""

    try:
        # Using gemini-2.5-flash for fast and smart response
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        
        response_text = response.text.strip()
        
        # Parse the JSON response
        data = json.loads(response_text)
        
        # Validate returned fields
        return SolveResponse(
            code=data.get("code", ""),
            explanation=data.get("explanation", "No explanation provided."),
            timeComplexity=data.get("timeComplexity", "Unknown"),
            spaceComplexity=data.get("spaceComplexity", "Unknown")
        )
        
    except json.JSONDecodeError as je:
        logger.error(f"Failed to parse JSON response from Gemini model. Response was: {response.text}")
        raise HTTPException(
            status_code=500,
            detail=f"Gemini did not return valid JSON. Error: {str(je)}"
        )
    except Exception as e:
        logger.error(f"Error calling Gemini API: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while communicating with Gemini API: {str(e)}"
        )

@app.get("/api/health")
async def health_check():
    key = os.getenv("GEMINI_API_KEY")
    is_configured = key is not None and key != "" and key != "your_gemini_api_key_here"
    return {"status": "healthy", "gemini_configured": is_configured}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
