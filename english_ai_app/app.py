from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "english_app.db"
LESSON_PATH = BASE_DIR / "lessons" / "questions.json"

app = Flask(__name__)
app.secret_key = "change-this-secret-key"


def get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                xp INTEGER NOT NULL DEFAULT 0,
                streak INTEGER NOT NULL DEFAULT 0,
                last_study_date TEXT
            );

            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                question_id INTEGER NOT NULL,
                answer TEXT NOT NULL,
                is_correct INTEGER NOT NULL,
                category TEXT NOT NULL,
                skill TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS weak_points (
                user_id INTEGER NOT NULL,
                skill TEXT NOT NULL,
                mistakes INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(user_id, skill)
            );
            """
        )

        conn.execute(
            """
            INSERT OR IGNORE INTO users
            (id, name, xp, streak, last_study_date)
            VALUES (1, 'Learner', 0, 0, NULL)
            """
        )
        conn.commit()


def load_questions() -> list[dict[str, Any]]:
    with LESSON_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_user() -> sqlite3.Row:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
    if row is None:
        raise RuntimeError("User not found")
    return row


def update_streak() -> None:
    today = date.today()
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
        last = user["last_study_date"]

        if not last:
            streak = 1
        else:
            last_date = date.fromisoformat(last)
            if last_date == today:
                return
            if last_date == today - timedelta(days=1):
                streak = user["streak"] + 1
            else:
                streak = 1

        conn.execute(
            """
            UPDATE users
            SET streak = ?, last_study_date = ?
            WHERE id = 1
            """,
            (streak, today.isoformat()),
        )
        conn.commit()


def normalize(text: str) -> str:
    cleaned = text.strip().lower()
    for ch in ".,!?;:'\"":
        cleaned = cleaned.replace(ch, "")
    return " ".join(cleaned.split())


def judge_answer(answer: str, accepted_answers: list[str]) -> tuple[bool, str]:
    normalized_answer = normalize(answer)
    normalized_accepted = [normalize(x) for x in accepted_answers]

    if normalized_answer in normalized_accepted:
        return True, "正解です。"

    # A forgiving starter check: compare word overlap.
    answer_words = set(normalized_answer.split())
    best = 0.0
    best_answer = accepted_answers[0]

    for original, normalized in zip(accepted_answers, normalized_accepted):
        target_words = set(normalized.split())
        if not target_words:
            continue
        overlap = len(answer_words & target_words) / len(target_words)
        if overlap > best:
            best = overlap
            best_answer = original

    if best >= 0.75:
        return False, f"かなり近いです。模範解答: {best_answer}"
    return False, f"もう一度確認しましょう。模範解答: {best_answer}"


def add_attempt(question: dict[str, Any], answer: str, is_correct: bool) -> None:
    xp_gain = 10 if is_correct else 2

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO attempts
            (user_id, question_id, answer, is_correct, category, skill, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                1,
                question["id"],
                answer,
                int(is_correct),
                question["category"],
                question["skill"],
                datetime.now().isoformat(timespec="seconds"),
            ),
        )

        conn.execute(
            "UPDATE users SET xp = xp + ? WHERE id = 1",
            (xp_gain,),
        )

        if not is_correct:
            conn.execute(
                """
                INSERT INTO weak_points (user_id, skill, mistakes)
                VALUES (1, ?, 1)
                ON CONFLICT(user_id, skill)
                DO UPDATE SET mistakes = mistakes + 1
                """,
                (question["skill"],),
            )

        conn.commit()

    update_streak()


@app.route("/")
def home():
    user = get_user()
    level = user["xp"] // 100 + 1
    progress = user["xp"] % 100

    with get_db() as conn:
        weak_points = conn.execute(
            """
            SELECT skill, mistakes
            FROM weak_points
            WHERE user_id = 1
            ORDER BY mistakes DESC
            LIMIT 5
            """
        ).fetchall()

    return render_template(
        "home.html",
        user=user,
        level=level,
        progress=progress,
        weak_points=weak_points,
    )


@app.route("/lesson/<category>")
def lesson(category: str):
    questions = [q for q in load_questions() if q["category"] == category]
    if not questions:
        return redirect(url_for("home"))

    index = int(request.args.get("index", 0))
    index = max(0, min(index, len(questions) - 1))
    question = questions[index]

    return render_template(
        "lesson.html",
        question=question,
        category=category,
        index=index,
        total=len(questions),
    )


@app.post("/check")
def check():
    question_id = int(request.form["question_id"])
    answer = request.form.get("answer", "").strip()
    category = request.form["category"]
    index = int(request.form["index"])

    question = next(q for q in load_questions() if q["id"] == question_id)
    is_correct, feedback = judge_answer(answer, question["accepted_answers"])
    add_attempt(question, answer, is_correct)

    next_index = index + 1
    return render_template(
        "result.html",
        question=question,
        answer=answer,
        is_correct=is_correct,
        feedback=feedback,
        category=category,
        next_index=next_index,
    )


@app.route("/review")
def review():
    with get_db() as conn:
        mistakes = conn.execute(
            """
            SELECT a.*, q.question_text, q.sample_answer
            FROM attempts a
            JOIN (
                SELECT
                    json_extract(value, '$.id') AS id,
                    json_extract(value, '$.question_text') AS question_text,
                    json_extract(value, '$.accepted_answers[0]') AS sample_answer
                FROM json_each(?)
            ) q ON q.id = a.question_id
            WHERE a.user_id = 1 AND a.is_correct = 0
            ORDER BY a.created_at DESC
            LIMIT 20
            """,
            (json.dumps(load_questions(), ensure_ascii=False),),
        ).fetchall()

    return render_template("review.html", mistakes=mistakes)


@app.post("/reset")
def reset():
    with get_db() as conn:
        conn.execute("DELETE FROM attempts WHERE user_id = 1")
        conn.execute("DELETE FROM weak_points WHERE user_id = 1")
        conn.execute(
            """
            UPDATE users
            SET xp = 0, streak = 0, last_study_date = NULL
            WHERE id = 1
            """
        )
        conn.commit()
    return redirect(url_for("home"))


@app.get("/api/stats")
def api_stats():
    user = get_user()
    return jsonify(
        {
            "xp": user["xp"],
            "level": user["xp"] // 100 + 1,
            "streak": user["streak"],
        }
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
