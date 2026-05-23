class NotesApp {
    constructor() {
        this.notes = [];
        this.currentNote = null;
        this.init();
    }

    init() {
        this.loadNotes();
        this.bindEvents();
    }

    bindEvents() {
        document.getElementById('newNoteBtn').addEventListener('click', () => this.createNewNote());
        document.getElementById('saveNoteBtn').addEventListener('click', () => this.saveNote());
        document.getElementById('cancelEditBtn').addEventListener('click', () => this.cancelEdit());
    }

    async loadNotes() {
        try {
            const response = await fetch('/api/notes');
            this.notes = await response.json();
            this.renderNotes();
        } catch (error) {
            console.error('加载笔记失败:', error);
        }
    }

    renderNotes() {
        const notesList = document.getElementById('notesList');

        if (this.notes.length === 0) {
            notesList.innerHTML = `
                <div class="empty-state">
                    <h3>还没有笔记</h3>
                    <p>点击"新建笔记"开始创建你的第一篇笔记</p>
                </div>
            `;
            return;
        }

        notesList.innerHTML = this.notes.map(note => `
            <div class="note-item" data-id="${note.id}">
                <h3>${this.escapeHtml(note.title)}</h3>
                <p>${this.escapeHtml(note.content)}</p>
                <div class="note-meta">
                    创建于: ${new Date(note.created_at).toLocaleString('zh-CN')}
                </div>
            </div>
        `).join('');

        // 绑定笔记项点击事件
        document.querySelectorAll('.note-item').forEach(item => {
            item.addEventListener('click', (e) => {
                const noteId = parseInt(e.currentTarget.dataset.id);
                this.editNote(noteId);
            });
        });
    }

    createNewNote() {
        this.currentNote = null;
        document.getElementById('editorTitle').textContent = '新建笔记';
        document.getElementById('noteId').value = '';
        document.getElementById('noteTitle').value = '';
        document.getElementById('noteContent').value = '';

        document.getElementById('notesList').style.display = 'none';
        document.getElementById('noteEditor').style.display = 'block';
    }

    async editNote(noteId) {
        try {
            const response = await fetch(`/api/notes/${noteId}`);
            const note = await response.json();

            this.currentNote = note;
            document.getElementById('editorTitle').textContent = '编辑笔记';
            document.getElementById('noteId').value = note.id;
            document.getElementById('noteTitle').value = note.title;
            document.getElementById('noteContent').value = note.content;

            document.getElementById('notesList').style.display = 'none';
            document.getElementById('noteEditor').style.display = 'block';
        } catch (error) {
            console.error('加载笔记失败:', error);
        }
    }

    async saveNote() {
        const noteId = document.getElementById('noteId').value;
        const title = document.getElementById('noteTitle').value.trim();
        const content = document.getElementById('noteContent').value.trim();

        if (!title) {
            alert('请输入标题');
            return;
        }

        try {
            const url = noteId ? `/api/notes/${noteId}` : '/api/notes';
            const method = noteId ? 'PUT' : 'POST';

            const response = await fetch(url, {
                method: method,
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ title, content })
            });

            if (response.ok) {
                this.cancelEdit();
                await this.loadNotes();
            } else {
                alert('保存失败');
            }
        } catch (error) {
            console.error('保存笔记失败:', error);
            alert('保存失败');
        }
    }

    cancelEdit() {
        document.getElementById('notesList').style.display = 'block';
        document.getElementById('noteEditor').style.display = 'none';
        this.currentNote = null;
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// 初始化应用
document.addEventListener('DOMContentLoaded', () => {
    new NotesApp();
});