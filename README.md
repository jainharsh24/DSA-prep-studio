# LeetCode Interview Prep ⚡

A clean, responsive, local web application to track, review, and organize your LeetCode problem solutions and interview patterns. Built with **Python Flask**, **PostgreSQL (`psycopg2`)**, and plain **HTML/CSS/JS**.

---

## 📁 Project Structure

```text
Leetcode/
├── .env                 # Local environment variables (DATABASE_URL, GROQ_API_KEY, GROQ_MODEL)
├── .env.example         # Template for environment settings
├── requirements.txt     # Python dependencies (flask, psycopg2-binary, python-dotenv, groq)
├── app.py               # Flask application & routes (/problems, /problems/<id>, /explain)
├── db.py                # PostgreSQL connection, schema initialization & CRUD
├── groq_service.py      # Groq AI Interview Coach service with strict JSON output & retry
├── topics.py            # Fixed taxonomy of topics and subtopics
├── cheatsheet_data.py   # Editable reference tables: Data Structures, Sorting, Java, Patterns
├── templates/
│   ├── base.html        # Shared layout, navbar, & flash message toast
│   ├── tree.html        # Home page ("/"): Interactive D3.js collapsible topic tree
│   ├── problems.html    # Problems list page ("/problems"): Table & Add Problem form
│   ├── detail.html      # Detail page: Submissions, code, Approach textarea & Explain Box
│   └── cheatsheet.html  # Cheatsheet size chart ("/cheatsheet") with live search
└── static/
    ├── style.css        # Clean dark-mode developer UI styling
    ├── script.js        # Dynamic subtopics dropdown, tab-indentation & clipboard copy
    └── tree.js          # D3.js topic tree visualization, side panel & zoom/pan controls
```

---

## 🚀 Setup & Run Instructions

### Step 1: Create the PostgreSQL Database

You can create the database using **psql** or **pgAdmin**:

#### Option A: Using `psql` (Terminal / PowerShell)
Open your terminal or PowerShell and run:
```bash
# If psql is in your PATH:
psql -U postgres -c "CREATE DATABASE leetcode_prep;"

# Or on Windows with PostgreSQL 18:
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -c "CREATE DATABASE leetcode_prep;"
```
*(Enter your PostgreSQL `postgres` user password when prompted)*

#### Option B: Using pgAdmin GUI
1. Open **pgAdmin** and connect to your local PostgreSQL server.
2. Right-click on **Databases** → **Create** → **Database...**.
3. Set the database name to `leetcode_prep` and click **Save**.

---

### Step 2: Configure Environment Variables

Open `.env` (or copy `.env.example` to `.env`):
```env
# PostgreSQL Database connection string
DATABASE_URL=postgresql://postgres:password@localhost:5432/leetcode_prep

# Groq API Key & Model for AI Code Explanations
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# Flask App Configuration
FLASK_ENV=development
FLASK_DEBUG=1
SECRET_KEY=dev-secret-key-change-in-production
```

> **Note on GROQ_MODEL**: Configurable in `.env` (e.g. `llama-3.3-70b-versatile`, `openai/gpt-oss-120b`, or `llama-3.1-8b-instant`). If the configured model is unavailable or throws a 404 on your Groq key, `groq_service.py` automatically falls back to an available chat model on your account.

---

### Step 3: Install Dependencies

Make sure Python is installed, then install requirements:
```bash
pip install -r requirements.txt
```

---

### Step 4: Run the Application

Start the Flask server:
```bash
python app.py
```

On startup, `db.py` will automatically create the required database tables:
- `problems(id, leetcode_no UNIQUE, title, topic, subtopic, difficulty, created_at)`
- `submissions(id, problem_id FK, code, language, my_approach, created_at)`
- `explanations(id, submission_id FK, output_json JSONB, created_at)`

Open your browser at:
👉 **[http://127.0.0.1:5000/](http://127.0.0.1:5000/)** (Interactive Topic Tree)  
👉 **[http://127.0.0.1:5000/cheatsheet](http://127.0.0.1:5000/cheatsheet)** (DSA & Java Size Chart)  
👉 **[http://127.0.0.1:5000/problems](http://127.0.0.1:5000/problems)** (Problem Log)

---

## 📊 DSA & Java Collections Cheatsheet ("/cheatsheet")

Designed like a clean developer **size chart** with color-coded Big-O badges and live instant search:
1. **Data Structures Complexity Table**:
   - Compares **Array, ArrayList, Singly/Doubly LinkedList, Stack, Queue/Deque, HashMap, HashSet, TreeMap/TreeSet, BST (Balanced), Binary Heap / PriorityQueue, Graph, and Trie**.
   - Details Average & Worst-case for **Access, Search, Insert, and Delete**, plus Worst-case **Space** and key characteristics.
2. **Sorting Algorithms Table**:
   - Best, Average, and Worst Time Complexities, Auxiliary Space, Stability (Yes/No), and Method for: **Quick Sort, Merge Sort, Heap Sort, TimSort, Insertion Sort, Selection Sort, Bubble Sort, Counting Sort, Radix Sort, and Bucket Sort**.
3. **Java Collections Framework Methods**:
   - Common interview methods for `List`, `Map`, `Set`, `Queue`, `PriorityQueue`, and `Deque` (e.g., `list.get`, `map.put`, `map.containsKey`, `map.computeIfAbsent`, `pq.offer`, `pq.poll`, `Collections.sort`) with exact Big-O and quick one-click copy buttons.
   - Filterable by interface pills (`List`, `Map`, `Set`, `Queue`, `Deque`).
4. **Common Algorithmic Problem Patterns**:
   - **When to Use & Problem Clues**, baseline Time/Space, Classic LeetCode examples, and Common Pitfalls for: **Two Pointers, Sliding Window, Fast & Slow Pointers, Prefix Sum + HashMap, Binary Search on Answer, Monotonic Stack, Top K Heaps, BFS, DFS/Backtracking, Dynamic Programming, Union-Find, and Interval Merging**.
5. **Configurable Data**:
   - All cheatsheet data is cleanly stored in [`cheatsheet_data.py`](file:///c:/Users/harsh/Desktop/Leetcode/cheatsheet_data.py), making it trivial to add or tweak entries anytime. Also available as raw JSON at `/api/cheatsheet`.

---

## 🌳 Interactive D3.js Topic Tree ("/")

- **Root Node**: `DSA` (showing total solved count across all topics).
- **Topic Branches**: Main topics from `topics.py` (Array, String, HashMap, Tree, Graph, Dynamic Programming, etc.).
- **Sub-branches**: Algorithm patterns and subtopics (e.g., Two Pointers, Sliding Window, DFS, BFS).
- **Visual Status**:
  - Nodes with solved problems (`count > 0`): Glowing indigo/cyan stroke, vibrant pill badge, and crisp labels.
  - Nodes with zero solved problems (`count = 0`): Distinct greyed-out appearance.
- **Interactive Side Panel**:
  - Clicking any node opens a slide-over panel displaying all solved problems under that topic/pattern with LeetCode number, title, difficulty badge, and direct detail links.
  - If a topic has 0 problems solved, an empty state is shown with a quick link to add a problem pre-selecting that topic.
- **Canvas Controls**: Full smooth zoom & pan, "Expand All", "Collapse All", "Show Solved Only", Search filter, and "Reset View".

---

## 🧠 "Explain Approach" (AI Interview Coach) Feature

On the problem detail page (`/problems/<problem_id>`), each submission includes:
1. **Explain your approach in your own words**: A dedicated textarea where you write your thought process (saved to `submissions.my_approach`).
2. **Explain / Process button**: Calls `groq_service.explain(problem_no, title, code, my_approach)` using the Groq API.
3. **Strict Interview Coach Critique**: The model returns strict JSON:
   - `correct_approach`: Optimal algorithmic steps (bullets)
   - `why_this_data_structure`: Data structure trade-off breakdown
   - `time_complexity` & `space_complexity`: Rigorous Big-O analysis
   - `alternative_methods`: Clean comparative table of alternative & brute-force approaches
   - `what_i_missed`: Critique highlighting missing edge cases and reasoning gaps
   - `what_i_got_right`: Acknowledging correct intuitions and clean patterns
   - `pseudo_code`: Optimal logic and pseudocode
4. **Persistent Storage & Regeneration**: The JSON is saved to `explanations.output_json`. If an explanation already exists for a submission, it is immediately displayed and offers a **"Regenerate"** button.
5. **Robust Error Handling**: Handles API errors and invalid JSON gracefully with an automatic 1-time retry and informative flash messages.
