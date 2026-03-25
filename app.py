import time
time.sleep(10)  # attend 10 secondes pour que PostgreSQL démarre

from flask import Flask, request, jsonify
import psycopg2
import redis

app = Flask(__name__)


conn = psycopg2.connect(
    host="db",
    database="tasks",
    user="admin",
    password="admin"
)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    title TEXT
)
""")
conn.commit()


r = redis.Redis(host='redis', port=6379, db=0)


@app.route('/')
def home():
    visits = r.get('home_visits')
    if visits is None:
        visits = 0
    else:
        visits = int(visits)
    r.incr('home_visits')
    return jsonify({"message": "Bienvenue sur MiniCloud API!", "home_visits": visits + 1})


@app.route('/tasks', methods=['GET'])
def get_tasks():
    
    r.incr('tasks_visits')

    cur.execute("SELECT * FROM tasks ORDER BY id")
    rows = cur.fetchall()
    visits = int(r.get('tasks_visits'))
    tasks_list = [{"id": row[0], "title": row[1]} for row in rows]
    return jsonify({"visits": visits, "tasks": tasks_list})


@app.route('/tasks', methods=['POST'])
def add_task():
    data = request.json
    if not data or 'title' not in data:
        return jsonify({"error": "Title is required"}), 400

    cur.execute("INSERT INTO tasks (title) VALUES (%s) RETURNING id", (data['title'],))
    task_id = cur.fetchone()[0]
    conn.commit()
    return jsonify({"message": "Task added", "task": {"id": task_id, "title": data['title']}}), 201


@app.route('/tasks/<int:id>', methods=['DELETE'])
def delete_task(id):
    cur.execute("SELECT * FROM tasks WHERE id=%s", (id,))
    row = cur.fetchone()
    if not row:
        return jsonify({"error": "Task not found"}), 404

    cur.execute("DELETE FROM tasks WHERE id=%s", (id,))
    conn.commit()
    return jsonify({"message": "Task deleted", "task": {"id": row[0], "title": row[1]}})

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000)