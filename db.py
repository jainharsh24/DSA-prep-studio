"""
Database module for LeetCode Interview Prep.
Handles connection management, table initialization, and CRUD operations using psycopg2.
"""

import os
import json
from contextlib import contextmanager
import psycopg2
from psycopg2.extras import RealDictCursor, Json
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/leetcode_prep"
)


@contextmanager
def get_db():
    """
    Context manager that provides a PostgreSQL connection with RealDictCursor.
    Automatically commits on success or rolls back on exception.
    """
    conn = psycopg2.connect(DATABASE_URL)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """
    Initializes PostgreSQL tables if they don't already exist.
    Tables:
      - problems (id, leetcode_no UNIQUE, title, topic, subtopic, difficulty, created_at)
      - submissions (id, problem_id FK, code, language, my_approach, created_at)
      - explanations (id, submission_id FK, output_json JSONB, created_at)
    """
    ddl_statements = """
    CREATE TABLE IF NOT EXISTS problems (
        id SERIAL PRIMARY KEY,
        leetcode_no INT UNIQUE NOT NULL,
        title VARCHAR(255) NOT NULL,
        topic VARCHAR(100) NOT NULL,
        subtopic VARCHAR(100),
        difficulty VARCHAR(20) NOT NULL,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS submissions (
        id SERIAL PRIMARY KEY,
        problem_id INT NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
        code TEXT NOT NULL,
        language VARCHAR(50) NOT NULL DEFAULT 'Python',
        my_approach TEXT,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS explanations (
        id SERIAL PRIMARY KEY,
        submission_id INT NOT NULL REFERENCES submissions(id) ON DELETE CASCADE,
        output_json JSONB,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    );

    CREATE INDEX IF NOT EXISTS idx_problems_leetcode_no ON problems(leetcode_no);
    CREATE INDEX IF NOT EXISTS idx_problems_topic ON problems(topic);
    CREATE INDEX IF NOT EXISTS idx_problems_difficulty ON problems(difficulty);
    CREATE INDEX IF NOT EXISTS idx_submissions_problem_id ON submissions(problem_id);
    """
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(ddl_statements)


def save_problem_with_submission(
    leetcode_no: int,
    title: str,
    topic: str,
    subtopic: str,
    difficulty: str,
    code: str,
    language: str = "Python",
    my_approach: str = None
) -> int:
    """
    Inserts a problem or updates an existing one by leetcode_no,
    and inserts the initial or new code submission.
    Returns the problem_id.
    """
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # Upsert into problems
            upsert_problem_sql = """
            INSERT INTO problems (leetcode_no, title, topic, subtopic, difficulty)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (leetcode_no) DO UPDATE SET
                title = EXCLUDED.title,
                topic = EXCLUDED.topic,
                subtopic = EXCLUDED.subtopic,
                difficulty = EXCLUDED.difficulty
            RETURNING id;
            """
            cur.execute(
                upsert_problem_sql,
                (leetcode_no, title.strip(), topic.strip(), subtopic.strip() if subtopic else None, difficulty.strip())
            )
            problem_row = cur.fetchone()
            problem_id = problem_row["id"]

            # Insert submission
            insert_submission_sql = """
            INSERT INTO submissions (problem_id, code, language, my_approach)
            VALUES (%s, %s, %s, %s)
            RETURNING id;
            """
            cur.execute(
                insert_submission_sql,
                (problem_id, code.strip(), language.strip(), my_approach.strip() if my_approach else None)
            )

            return problem_id


def add_submission(problem_id: int, code: str, language: str = "Python", my_approach: str = None) -> int:
    """Add a new submission to an existing problem."""
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO submissions (problem_id, code, language, my_approach)
                VALUES (%s, %s, %s, %s)
                RETURNING id;
                """,
                (problem_id, code.strip(), language.strip(), my_approach.strip() if my_approach else None)
            )
            res = cur.fetchone()
            return res["id"]


def get_problems(topic: str = None, difficulty: str = None, search: str = None):
    """
    Fetch all problems with optional filters, along with submission count and latest submission time.
    """
    query = """
    SELECT 
        p.id,
        p.leetcode_no,
        p.title,
        p.topic,
        p.subtopic,
        p.difficulty,
        p.created_at,
        COUNT(s.id) AS submission_count,
        MAX(s.created_at) AS last_submitted_at
    FROM problems p
    LEFT JOIN submissions s ON p.id = s.problem_id
    WHERE 1=1
    """
    params = []

    if topic and topic != "All":
        query += " AND p.topic = %s"
        params.append(topic)

    if difficulty and difficulty != "All":
        query += " AND p.difficulty = %s"
        params.append(difficulty)

    if search and search.strip():
        search_pattern = f"%{search.strip()}%"
        # Check if search is a number
        if search.strip().isdigit():
            query += " AND (p.leetcode_no = %s OR p.title ILIKE %s)"
            params.extend([int(search.strip()), search_pattern])
        else:
            query += " AND (p.title ILIKE %s OR p.topic ILIKE %s OR p.subtopic ILIKE %s)"
            params.extend([search_pattern, search_pattern, search_pattern])

    query += " GROUP BY p.id ORDER BY p.leetcode_no ASC"

    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, tuple(params))
            return cur.fetchall()


def get_problem_by_id(problem_id: int):
    """Fetch single problem by id."""
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, leetcode_no, title, topic, subtopic, difficulty, created_at
                FROM problems
                WHERE id = %s;
                """,
                (problem_id,)
            )
            return cur.fetchone()


def get_submissions_by_problem(problem_id: int):
    """Fetch all submissions for a problem, ordered newest first, including latest explanation."""
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT 
                    s.id,
                    s.problem_id,
                    s.code,
                    s.language,
                    s.my_approach,
                    s.created_at,
                    e.id AS explanation_id,
                    e.output_json AS explanation_json,
                    e.created_at AS explained_at
                FROM submissions s
                LEFT JOIN LATERAL (
                    SELECT id, output_json, created_at
                    FROM explanations
                    WHERE submission_id = s.id
                    ORDER BY created_at DESC
                    LIMIT 1
                ) e ON true
                WHERE s.problem_id = %s
                ORDER BY s.created_at DESC;
                """,
                (problem_id,)
            )
            rows = cur.fetchall()
            for r in rows:
                if r.get("explanation_json") and isinstance(r["explanation_json"], str):
                    try:
                        r["explanation_json"] = json.loads(r["explanation_json"])
                    except Exception:
                        pass
            return rows


def get_submission_by_id(submission_id: int):
    """Fetch single submission by id along with problem information."""
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT 
                    s.id,
                    s.problem_id,
                    s.code,
                    s.language,
                    s.my_approach,
                    s.created_at,
                    p.leetcode_no,
                    p.title,
                    p.topic,
                    p.subtopic,
                    p.difficulty
                FROM submissions s
                JOIN problems p ON s.problem_id = p.id
                WHERE s.id = %s;
                """,
                (submission_id,)
            )
            return cur.fetchone()


def update_submission_approach(submission_id: int, my_approach: str):
    """Update my_approach field on a submission."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE submissions SET my_approach = %s WHERE id = %s;",
                (my_approach.strip() if my_approach else None, submission_id)
            )


def save_or_update_explanation(submission_id: int, output_json: dict) -> int:
    """Save or update the explanation for a submission."""
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id FROM explanations WHERE submission_id = %s ORDER BY created_at DESC LIMIT 1;",
                (submission_id,)
            )
            existing = cur.fetchone()
            if existing:
                cur.execute(
                    """
                    UPDATE explanations
                    SET output_json = %s, created_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    RETURNING id;
                    """,
                    (Json(output_json), existing["id"])
                )
                return existing["id"]
            else:
                cur.execute(
                    """
                    INSERT INTO explanations (submission_id, output_json)
                    VALUES (%s, %s)
                    RETURNING id;
                    """,
                    (submission_id, Json(output_json))
                )
                res = cur.fetchone()
                return res["id"]


def get_explanation_by_submission(submission_id: int):
    """Fetch explanation for a submission."""
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, submission_id, output_json, created_at
                FROM explanations
                WHERE submission_id = %s
                ORDER BY created_at DESC
                LIMIT 1;
                """,
                (submission_id,)
            )
            row = cur.fetchone()
            if row and row.get("output_json") and isinstance(row["output_json"], str):
                try:
                    row["output_json"] = json.loads(row["output_json"])
                except Exception:
                    pass
            return row


def delete_problem(problem_id: int) -> bool:
    """Delete a problem and cascade to submissions."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM problems WHERE id = %s;", (problem_id,))
            return cur.rowcount > 0


def get_stats():
    """Returns total, easy, medium, and hard counts."""
    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT 
                    COUNT(*) as total,
                    COUNT(*) FILTER (WHERE difficulty = 'Easy') as easy_count,
                    COUNT(*) FILTER (WHERE difficulty = 'Medium') as medium_count,
                    COUNT(*) FILTER (WHERE difficulty = 'Hard') as hard_count
                FROM problems;
                """
            )
            return cur.fetchone()


def get_tree_data():
    """
    Builds the hierarchical topic tree with problem counts and problem lists.
    Root: "DSA"
      - Branches: topics from topics.TOPICS_MAP
        - Sub-branches: subtopics from topics.TOPICS_MAP
    """
    import topics
    from collections import defaultdict

    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, leetcode_no, title, topic, subtopic, difficulty, created_at
                FROM problems
                ORDER BY leetcode_no ASC;
                """
            )
            all_problems = cur.fetchall()

    # Format created_at for JSON serialization
    for p in all_problems:
        if p.get("created_at"):
            p["created_at_str"] = p["created_at"].strftime("%b %d, %Y")

    topic_problems = defaultdict(list)
    subtopic_problems = defaultdict(lambda: defaultdict(list))

    for p in all_problems:
        t = (p["topic"] or "Other").strip()
        s = (p["subtopic"] or "General").strip()
        topic_problems[t].append(p)
        subtopic_problems[t][s].append(p)

    children = []
    # Build branches for each topic in TOPICS_MAP
    for topic_name, default_subtopics in topics.TOPICS_MAP.items():
        t_probs = topic_problems.get(topic_name, [])

        sub_children = []
        existing_subs = list(subtopic_problems.get(topic_name, {}).keys())
        all_subs = list(default_subtopics)
        for extra_sub in existing_subs:
            if extra_sub not in all_subs:
                all_subs.append(extra_sub)

        for sub_name in all_subs:
            s_probs = subtopic_problems.get(topic_name, {}).get(sub_name, [])
            sub_children.append({
                "name": sub_name,
                "type": "subtopic",
                "topic": topic_name,
                "count": len(s_probs),
                "problems": s_probs,
            })

        children.append({
            "name": topic_name,
            "type": "topic",
            "count": len(t_probs),
            "problems": t_probs,
            "children": sub_children,
        })

    # Any topics in DB not in TOPICS_MAP (edge cases)
    known_topics = set(topics.TOPICS_MAP.keys())
    for extra_topic, e_probs in topic_problems.items():
        if extra_topic not in known_topics:
            extra_subs = []
            for s_name, s_probs in subtopic_problems[extra_topic].items():
                extra_subs.append({
                    "name": s_name,
                    "type": "subtopic",
                    "topic": extra_topic,
                    "count": len(s_probs),
                    "problems": s_probs
                })
            children.append({
                "name": extra_topic,
                "type": "topic",
                "count": len(e_probs),
                "problems": e_probs,
                "children": extra_subs
            })

    root = {
        "name": "DSA",
        "type": "root",
        "count": len(all_problems),
        "problems": all_problems,
        "children": children
    }
    return root
