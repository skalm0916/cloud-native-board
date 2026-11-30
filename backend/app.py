import os
from flask import Flask, request, jsonify
import psycopg
from psycopg.rows import dict_row

app = Flask(__name__)

def db():
    return psycopg.connect(host=os.getenv('DB_HOST', 'postgres'), dbname=os.getenv('POSTGRES_DB', 'board'), user=os.getenv('POSTGRES_USER', 'board'), password=os.environ['POSTGRES_PASSWORD'], connect_timeout=5, row_factory=dict_row)

def init_db():
    with db() as conn:
        conn.execute('SELECT pg_advisory_xact_lock(12345)')
        conn.execute('''CREATE TABLE IF NOT EXISTS posts (
            id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            title VARCHAR(200) NOT NULL, author VARCHAR(50) NOT NULL,
            content TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now())''')

def payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict): return None
    fields = []
    for key, limit in [('title',200),('author',50),('content',10000)]:
        value = data.get(key)
        if not isinstance(value,str) or not value.strip() or len(value.strip()) > limit: return None
        fields.append(value.strip())
    return fields

@app.get('/api/health')
def health():
    try:
        with db() as conn: conn.execute('SELECT 1 FROM posts LIMIT 1')
        return jsonify(status='ok')
    except psycopg.Error: return jsonify(status='unavailable'),503

@app.get('/api/posts')
def list_posts():
    with db() as conn:
        return jsonify(conn.execute('SELECT * FROM posts ORDER BY id DESC').fetchall())

@app.get('/api/posts/<int:post_id>')
def get_post(post_id):
    with db() as conn:
        row = conn.execute('SELECT * FROM posts WHERE id=%s',(post_id,)).fetchone()
    return jsonify(row) if row else (jsonify(error='게시글 없음'),404)

@app.post('/api/posts')
def create_post():
    values = payload()
    if values is None: return jsonify(error='입력값을 확인하세요'),400
    with db() as conn:
        row = conn.execute('INSERT INTO posts(title,author,content) VALUES (%s,%s,%s) RETURNING *', values).fetchone()
    return jsonify(row),201

@app.put('/api/posts/<int:post_id>')
def update_post(post_id):
    values = payload()
    if values is None: return jsonify(error='입력값을 확인하세요'),400
    with db() as conn:
        row = conn.execute('UPDATE posts SET title=%s,author=%s,content=%s,updated_at=now() WHERE id=%s RETURNING *',(*values,post_id)).fetchone()
    return jsonify(row) if row else (jsonify(error='게시글 없음'),404)

@app.delete('/api/posts/<int:post_id>')
def delete_post(post_id):
    with db() as conn:
        row = conn.execute('DELETE FROM posts WHERE id=%s RETURNING id',(post_id,)).fetchone()
    return ('',204) if row else (jsonify(error='게시글 없음'),404)

@app.errorhandler(psycopg.Error)
def database_error(error):
    app.logger.error('Database operation failed: %s', type(error).__name__)
    return jsonify(error='데이터베이스 연결 또는 처리 오류'),503

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0',port=5000)
