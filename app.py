from flask import Flask, render_template, request, jsonify, redirect, url_for
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)

# 数据库初始化
def init_db():
    if not os.path.exists('notes.db'):
        conn = sqlite3.connect('notes.db')
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()

# 获取所有笔记
def get_all_notes():
    conn = sqlite3.connect('notes.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, title, content, created_at, updated_at FROM notes ORDER BY updated_at DESC')
    notes = cursor.fetchall()
    conn.close()
    return notes

# 获取单篇笔记
def get_note_by_id(note_id):
    conn = sqlite3.connect('notes.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, title, content, created_at, updated_at FROM notes WHERE id = ?', (note_id,))
    note = cursor.fetchone()
    conn.close()
    return note

# 创建笔记
def create_note(title, content):
    conn = sqlite3.connect('notes.db')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO notes (title, content) VALUES (?, ?)', (title, content))
    conn.commit()
    conn.close()

# 更新笔记
def update_note(note_id, title, content):
    conn = sqlite3.connect('notes.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE notes SET title = ?, content = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                   (title, content, note_id))
    conn.commit()
    conn.close()

# 删除笔记
def delete_note(note_id):
    conn = sqlite3.connect('notes.db')
    cursor = conn.cursor()
    cursor.execute('DELETE FROM notes WHERE id = ?', (note_id,))
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/notes', methods=['GET'])
def get_notes():
    notes = get_all_notes()
    return jsonify([{
        'id': note[0],
        'title': note[1],
        'content': note[2],
        'created_at': note[3],
        'updated_at': note[4]
    } for note in notes])

@app.route('/api/notes/<int:note_id>', methods=['GET'])
def get_note(note_id):
    note = get_note_by_id(note_id)
    if note:
        return jsonify({
            'id': note[0],
            'title': note[1],
            'content': note[2],
            'created_at': note[3],
            'updated_at': note[4]
        })
    return jsonify({'error': 'Note not found'}), 404

@app.route('/api/notes', methods=['POST'])
def create_new_note():
    data = request.json
    title = data.get('title', 'Untitled')
    content = data.get('content', '')
    create_note(title, content)
    return jsonify({'message': 'Note created successfully'}), 201

@app.route('/api/notes/<int:note_id>', methods=['PUT'])
def update_note_route(note_id):
    data = request.json
    title = data.get('title')
    content = data.get('content')
    update_note(note_id, title, content)
    return jsonify({'message': 'Note updated successfully'})

@app.route('/api/notes/<int:note_id>', methods=['DELETE'])
def delete_note_route(note_id):
    delete_note(note_id)
    return jsonify({'message': 'Note deleted successfully'})

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)