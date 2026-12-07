"""
Flask Application for LeetCode Interview Prep.
"""

import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from dotenv import load_dotenv
import psycopg2

import db
import topics
import groq_service
import cheatsheet_data

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "leetcode-interview-prep-dev-key")


# Initialize database tables on application startup
def try_init_db():
    try:
        db.init_db()
        print("[SUCCESS] Database tables verified / initialized successfully.")
    except psycopg2.OperationalError as e:
        print(f"[WARNING] Could not connect to PostgreSQL on startup: {e}")
        print("[INFO] Please ensure PostgreSQL is running and DATABASE_URL in .env is correct.")
    except Exception as e:
        print(f"[ERROR] Database initialization failed: {e}")


# Run initial table creation check
try_init_db()


def get_complexity_class(val):
    """Map Big-O strings to color-coded CSS badge classes."""
    if not val:
        return "o-neutral"
    v = str(val).lower()
    if "n^2" in v or "n²" in v:
        return "o-n2"
    if "n log" in v or "nlogn" in v:
        return "o-nlogn"
    if "log" in v:
        return "o-logn"
    if "o(1)" in v or (v.startswith("o(1)") or v == "o(1)"):
        return "o-1"
    if "2^n" in v or "n!" in v:
        return "o-exp"
    if "o(n)" in v or "o(v" in v or "o(l)" in v or "o(k)" in v:
        return "o-n"
    return "o-neutral"


@app.context_processor
def inject_global_data():
    """Make common topic lists, difficulties, and helpers available to all templates."""
    return {
        "topics_map": topics.TOPICS_MAP,
        "topics_list": topics.get_topics(),
        "difficulties": topics.DIFFICULTIES,
        "languages": topics.LANGUAGES,
        "get_complexity_class": get_complexity_class,
    }


@app.route("/")
def index():
    """Home page with interactive D3.js collapsible topic tree."""
    try:
        stats = db.get_stats()
    except Exception:
        stats = {"total": 0, "easy_count": 0, "medium_count": 0, "hard_count": 0}
    return render_template("tree.html", stats=stats)


@app.route("/api/tree")
def api_tree():
    """Return topic tree structure with solved problem counts and problems list."""
    try:
        tree_data = db.get_tree_data()
        return jsonify(tree_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/cheatsheet")
def cheatsheet():
    """Static size chart reference: Data Structures, Sorting, Java Collections, and Patterns."""
    return render_template(
        "cheatsheet.html",
        data_structures=cheatsheet_data.DATA_STRUCTURES,
        sorting_algorithms=cheatsheet_data.SORTING_ALGORITHMS,
        java_collections=cheatsheet_data.JAVA_COLLECTIONS,
        problem_patterns=cheatsheet_data.PROBLEM_PATTERNS
    )


@app.route("/api/cheatsheet")
def api_cheatsheet():
    """Returns cheatsheet data as JSON for programmatic consumption or export."""
    return jsonify({
        "data_structures": cheatsheet_data.DATA_STRUCTURES,
        "sorting_algorithms": cheatsheet_data.SORTING_ALGORITHMS,
        "java_collections": cheatsheet_data.JAVA_COLLECTIONS,
        "problem_patterns": cheatsheet_data.PROBLEM_PATTERNS
    })


@app.route("/problems", methods=["GET", "POST"])
def problems_list():
    if request.method == "POST":
        # Process Add Problem form
        try:
            leetcode_no = request.form.get("leetcode_no", "").strip()
            title = request.form.get("title", "").strip()
            difficulty = request.form.get("difficulty", "").strip()
            topic = request.form.get("topic", "").strip()
            subtopic = request.form.get("subtopic", "").strip()
            language = request.form.get("language", "Python").strip()
            code = request.form.get("code", "").strip()
            my_approach = request.form.get("my_approach", "").strip()

            # Validation
            if not leetcode_no or not leetcode_no.isdigit():
                flash("Please provide a valid LeetCode problem number.", "error")
                return redirect(url_for("problems_list"))

            if not title:
                flash("Problem title is required.", "error")
                return redirect(url_for("problems_list"))

            if not topic:
                flash("Topic is required.", "error")
                return redirect(url_for("problems_list"))

            if not difficulty or difficulty not in topics.DIFFICULTIES:
                flash("Valid difficulty (Easy, Medium, Hard) is required.", "error")
                return redirect(url_for("problems_list"))

            if not code:
                flash("Please paste your solution code.", "error")
                return redirect(url_for("problems_list"))

            problem_id = db.save_problem_with_submission(
                leetcode_no=int(leetcode_no),
                title=title,
                topic=topic,
                subtopic=subtopic if subtopic else "General",
                difficulty=difficulty,
                code=code,
                language=language,
                my_approach=my_approach
            )

            flash(f"Problem #{leetcode_no} '{title}' saved successfully!", "success")
            return redirect(url_for("problem_detail", problem_id=problem_id))

        except psycopg2.OperationalError as e:
            flash(f"Database connection error: Make sure PostgreSQL is running. Details: {e}", "error")
            return redirect(url_for("problems_list"))
        except Exception as e:
            flash(f"Failed to save problem: {str(e)}", "error")
            return redirect(url_for("problems_list"))

    # GET Request: Filter & list problems
    topic_filter = request.args.get("topic", "All")
    difficulty_filter = request.args.get("difficulty", "All")
    search_query = request.args.get("search", "").strip()

    try:
        problem_rows = db.get_problems(
            topic=topic_filter,
            difficulty=difficulty_filter,
            search=search_query
        )
        stats = db.get_stats()
    except psycopg2.OperationalError:
        problem_rows = []
        stats = {"total": 0, "easy_count": 0, "medium_count": 0, "hard_count": 0}
        flash(
            "Cannot connect to PostgreSQL. Check your DATABASE_URL in .env and ensure Postgres is running.",
            "error"
        )
    except Exception as e:
        problem_rows = []
        stats = {"total": 0, "easy_count": 0, "medium_count": 0, "hard_count": 0}
        flash(f"Error loading problems: {e}", "error")

    return render_template(
        "problems.html",
        problems=problem_rows,
        stats=stats,
        selected_topic=topic_filter,
        selected_difficulty=difficulty_filter,
        search_query=search_query
    )


@app.route("/problems/<int:problem_id>", methods=["GET", "POST"])
def problem_detail(problem_id: int):
    """View details of a single problem and its code submissions, or add a new submission."""
    try:
        problem = db.get_problem_by_id(problem_id)
        if not problem:
            flash(f"Problem with ID {problem_id} not found.", "warning")
            return redirect(url_for("problems_list"))

        if request.method == "POST":
            # Add a new submission to this problem
            code = request.form.get("code", "").strip()
            language = request.form.get("language", "Python").strip()
            my_approach = request.form.get("my_approach", "").strip()

            if not code:
                flash("Submission code cannot be empty.", "error")
                return redirect(url_for("problem_detail", problem_id=problem_id))

            db.add_submission(
                problem_id=problem_id,
                code=code,
                language=language,
                my_approach=my_approach
            )
            flash("New submission added successfully!", "success")
            return redirect(url_for("problem_detail", problem_id=problem_id))

        submissions = db.get_submissions_by_problem(problem_id)
        return render_template(
            "detail.html",
            problem=problem,
            submissions=submissions
        )

    except psycopg2.OperationalError as e:
        flash(f"Database error: {e}", "error")
        return redirect(url_for("problems_list"))
    except Exception as e:
        flash(f"Unexpected error: {e}", "error")
        return redirect(url_for("problems_list"))


@app.route("/problems/<int:problem_id>/delete", methods=["POST"])
def delete_problem(problem_id: int):
    """Delete problem and all associated submissions."""
    try:
        problem = db.get_problem_by_id(problem_id)
        title = problem["title"] if problem else f"ID {problem_id}"
        db.delete_problem(problem_id)
        flash(f"Problem '{title}' has been deleted.", "success")
    except Exception as e:
        flash(f"Failed to delete problem: {e}", "error")

    return redirect(url_for("problems_list"))


@app.route("/submissions/<int:submission_id>/explain", methods=["POST"])
def process_explanation(submission_id: int):
    """
    Saves candidate's approach explanation and calls Groq to generate
    strict interview coach feedback and alternative methods analysis.
    """
    my_approach = request.form.get("my_approach", "").strip()

    try:
        # 1. Update approach in submissions table
        db.update_submission_approach(submission_id, my_approach)

        # 2. Get full submission and problem details
        sub = db.get_submission_by_id(submission_id)
        if not sub:
            flash("Submission not found.", "error")
            return redirect(url_for("problems_list"))

        # 3. Call Groq service (with automatic 1-time retry)
        explanation_json = groq_service.explain(
            problem_no=sub["leetcode_no"],
            title=sub["title"],
            code=sub["code"],
            my_approach=my_approach,
            language=sub.get("language"),
            topic=sub.get("topic"),
            subtopic=sub.get("subtopic"),
            difficulty=sub.get("difficulty"),
        )

        # 4. Save to explanations table
        db.save_or_update_explanation(submission_id, explanation_json)
        flash("AI Interview Coach explanation generated successfully!", "success")
        return redirect(url_for("problem_detail", problem_id=sub["problem_id"]) + f"#submission-{submission_id}")

    except groq_service.GroqServiceError as e:
        flash(f"Groq API Error: {e}", "error")
        sub = db.get_submission_by_id(submission_id)
        target_url = url_for("problem_detail", problem_id=sub["problem_id"]) if sub else url_for("problems_list")
        return redirect(target_url + f"#submission-{submission_id}")

    except Exception as e:
        flash(f"An unexpected error occurred while generating explanation: {e}", "error")
        sub = db.get_submission_by_id(submission_id)
        target_url = url_for("problem_detail", problem_id=sub["problem_id"]) if sub else url_for("problems_list")
        return redirect(target_url + f"#submission-{submission_id}")


@app.route("/submissions/<int:submission_id>/save-approach", methods=["POST"])
def save_approach_only(submission_id: int):
    """Save updated approach text without re-calling the AI service."""
    my_approach = request.form.get("my_approach", "").strip()
    try:
        db.update_submission_approach(submission_id, my_approach)
        flash("Approach notes saved successfully.", "success")
    except Exception as e:
        flash(f"Failed to save approach notes: {e}", "error")

    sub = db.get_submission_by_id(submission_id)
    target_url = url_for("problem_detail", problem_id=sub["problem_id"]) if sub else url_for("problems_list")
    return redirect(target_url + f"#submission-{submission_id}")


@app.route("/api/topics")
def api_topics():
    """Return topics map as JSON for client-side scripts."""
    return jsonify(topics.TOPICS_MAP)


if __name__ == "__main__":
    # Ensure tables exist before starting server
    try_init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
