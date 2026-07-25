from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os, hashlib, json
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'inkwell_secret_2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inkwell.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

db = SQLAlchemy(app)
ALLOWED_EXT = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# ─── MODELS ───────────────────────────────────────────────────────────────────

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    bio = db.Column(db.Text, default='')
    avatar = db.Column(db.String(256), default='')
    joined = db.Column(db.DateTime, default=datetime.utcnow)
    works = db.relationship('Work', backref='author', lazy=True)
    favorites = db.relationship('Favorite', backref='user', lazy=True)
    library = db.relationship('Library', backref='user', lazy=True)

class Series(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    cover = db.Column(db.String(256), default='')
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created = db.Column(db.DateTime, default=datetime.utcnow)
    category = db.Column(db.String(50), default='story')
    parts = db.relationship('Work', backref='series', lazy=True, order_by='Work.part_number')

class Work(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    cover = db.Column(db.String(256), default='')
    summary = db.Column(db.Text, default='')
    category = db.Column(db.String(50), nullable=False)  # story, poem, song
    subcategory = db.Column(db.String(50), default='')
    tags = db.Column(db.String(500), default='')
    status = db.Column(db.String(20), default='draft')  # draft, published
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    series_id = db.Column(db.Integer, db.ForeignKey('series.id'), nullable=True)
    part_number = db.Column(db.Integer, default=1)
    created = db.Column(db.DateTime, default=datetime.utcnow)
    updated = db.Column(db.DateTime, default=datetime.utcnow)
    views = db.Column(db.Integer, default=0)
    favorites = db.relationship('Favorite', backref='work', lazy=True)
    library_items = db.relationship('Library', backref='work', lazy=True)

class Favorite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    work_id = db.Column(db.Integer, db.ForeignKey('work.id'), nullable=False)
    added = db.Column(db.DateTime, default=datetime.utcnow)

class Library(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    work_id = db.Column(db.Integer, db.ForeignKey('work.id'), nullable=False)
    added = db.Column(db.DateTime, default=datetime.utcnow)

# ─── HELPERS ──────────────────────────────────────────────────────────────────

def hash_pw(pw): return hashlib.sha256(pw.encode()).hexdigest()
def current_user():
    if 'user_id' in session:
        return User.query.get(session['user_id'])
    return None
def allowed_file(f): return '.' in f and f.rsplit('.', 1)[1].lower() in ALLOWED_EXT

SUBCATEGORIES = {
    'story': ['Short Story', 'Novel', 'Fan Fiction', 'Mystery', 'Romance', 'Sci-Fi', 'Fantasy', 'Horror', 'Adventure', 'Historical'],
    'poem': ['Haiku', 'Sonnet', 'Free Verse', 'Limerick', 'Ballad', 'Ode', 'Elegy', 'Epic', 'Nature', 'Love'],
    'song': ['Pop', 'Rock', 'Hip-Hop', 'Country', 'R&B', 'Folk', 'Indie', 'Blues', 'Jazz', 'Classical']
}

# ─── AUTH ─────────────────────────────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        d = request.json
        if User.query.filter_by(username=d['username']).first():
            return jsonify({'error': 'Username taken'}), 400
        if User.query.filter_by(email=d['email']).first():
            return jsonify({'error': 'Email already registered'}), 400
        u = User(username=d['username'], email=d['email'], password_hash=hash_pw(d['password']))
        db.session.add(u)
        db.session.commit()
        session['user_id'] = u.id
        return jsonify({'ok': True, 'username': u.username})
    return render_template('auth.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        d = request.json
        u = User.query.filter_by(username=d['username']).first()
        if not u or u.password_hash != hash_pw(d['password']):
            return jsonify({'error': 'Invalid credentials'}), 401
        session['user_id'] = u.id
        return jsonify({'ok': True, 'username': u.username})
    return render_template('auth.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# ─── PAGES ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    u = current_user()
    recent = Work.query.filter_by(status='published').order_by(Work.created.desc()).limit(12).all()
    trending = Work.query.filter_by(status='published').order_by(Work.views.desc()).limit(6).all()
    return render_template('index.html', user=u, recent=recent, trending=trending)

@app.route('/explore/<category>')
def explore(category):
    u = current_user()
    sub = request.args.get('sub', '')
    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', 'new')
    q = Work.query.filter_by(status='published', category=category)
    if sub: q = q.filter_by(subcategory=sub)
    if sort == 'popular': q = q.order_by(Work.views.desc())
    elif sort == 'fav': q = q.order_by(Work.id.desc())
    else: q = q.order_by(Work.created.desc())
    works = q.paginate(page=page, per_page=20, error_out=False)
    subs = SUBCATEGORIES.get(category, [])
    return render_template('explore.html', user=u, works=works, category=category, subs=subs, sub=sub, sort=sort)

@app.route('/write')
def write():
    u = current_user()
    if not u: return redirect(url_for('login'))
    series_list = Series.query.filter_by(author_id=u.id).all()
    return render_template('write.html', user=u, series_list=series_list, subcategories=SUBCATEGORIES)

@app.route('/dashboard')
def dashboard():
    u = current_user()
    if not u: return redirect(url_for('login'))
    works = Work.query.filter_by(author_id=u.id).order_by(Work.updated.desc()).all()
    series_list = Series.query.filter_by(author_id=u.id).all()
    favs = Favorite.query.filter_by(user_id=u.id).all()
    lib = Library.query.filter_by(user_id=u.id).all()
    return render_template('dashboard.html', user=u, works=works, series_list=series_list, favs=favs, lib=lib)

@app.route('/work/<int:wid>')
def view_work(wid):
    u = current_user()
    w = Work.query.get_or_404(wid)
    if w.status == 'draft' and (not u or u.id != w.author_id):
        return redirect(url_for('index'))
    w.views += 1
    db.session.commit()
    is_fav = bool(u and Favorite.query.filter_by(user_id=u.id, work_id=wid).first())
    in_lib = bool(u and Library.query.filter_by(user_id=u.id, work_id=wid).first())
    series_parts = []
    if w.series_id:
        series_parts = Work.query.filter_by(series_id=w.series_id, status='published').order_by(Work.part_number).all()
    return render_template('work.html', user=u, work=w, is_fav=is_fav, in_lib=in_lib, series_parts=series_parts)

@app.route('/edit/<int:wid>')
def edit_work(wid):
    u = current_user()
    if not u: return redirect(url_for('login'))
    w = Work.query.get_or_404(wid)
    if w.author_id != u.id: return redirect(url_for('index'))
    series_list = Series.query.filter_by(author_id=u.id).all()
    return render_template('write.html', user=u, work=w, series_list=series_list, subcategories=SUBCATEGORIES)

@app.route('/profile/<username>')
def profile(username):
    u = current_user()
    author = User.query.filter_by(username=username).first_or_404()
    pub = Work.query.filter_by(author_id=author.id, status='published').order_by(Work.created.desc()).all()
    return render_template('profile.html', user=u, author=author, works=pub)

# ─── API ──────────────────────────────────────────────────────────────────────

@app.route('/api/work', methods=['POST'])
def save_work():
    u = current_user()
    if not u: return jsonify({'error': 'Login required'}), 401
    d = request.form
    content = d.get('content', '')
    cover_path = ''
    if 'cover' in request.files:
        f = request.files['cover']
        if f and allowed_file(f.filename):
            fn = secure_filename(f'{u.id}_{int(datetime.utcnow().timestamp())}_{f.filename}')
            os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'covers'), exist_ok=True)
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], 'covers', fn))
            cover_path = f'/uploads/covers/{fn}'
    wid = d.get('work_id')
    if wid:
        w = Work.query.get(int(wid))
        if not w or w.author_id != u.id: return jsonify({'error': 'Not found'}), 404
    else:
        w = Work(author_id=u.id, content='', title='', category='story')
        db.session.add(w)
    w.title = d.get('title', 'Untitled')
    w.content = content
    w.summary = d.get('summary', '')
    w.category = d.get('category', 'story')
    w.subcategory = d.get('subcategory', '')
    w.tags = d.get('tags', '')
    w.status = d.get('status', 'draft')
    w.updated = datetime.utcnow()
    sid = d.get('series_id')
    if sid and sid != '0': w.series_id = int(sid)
    pnum = d.get('part_number')
    if pnum: w.part_number = int(pnum)
    if cover_path: w.cover = cover_path
    db.session.commit()
    return jsonify({'ok': True, 'work_id': w.id, 'status': w.status})

@app.route('/api/work/<int:wid>', methods=['DELETE'])
def delete_work(wid):
    u = current_user()
    if not u: return jsonify({'error': 'Login required'}), 401
    w = Work.query.get_or_404(wid)
    if w.author_id != u.id: return jsonify({'error': 'Forbidden'}), 403
    db.session.delete(w)
    db.session.commit()
    return jsonify({'ok': True})

@app.route('/api/series', methods=['POST'])
def create_series():
    u = current_user()
    if not u: return jsonify({'error': 'Login required'}), 401
    d = request.json
    s = Series(title=d['title'], description=d.get('description',''), author_id=u.id, category=d.get('category','story'))
    db.session.add(s)
    db.session.commit()
    return jsonify({'ok': True, 'series_id': s.id, 'title': s.title})

@app.route('/api/favorite/<int:wid>', methods=['POST'])
def toggle_fav(wid):
    u = current_user()
    if not u: return jsonify({'error': 'Login required'}), 401
    f = Favorite.query.filter_by(user_id=u.id, work_id=wid).first()
    if f:
        db.session.delete(f)
        db.session.commit()
        return jsonify({'favorited': False})
    db.session.add(Favorite(user_id=u.id, work_id=wid))
    db.session.commit()
    return jsonify({'favorited': True})

@app.route('/api/library/<int:wid>', methods=['POST'])
def toggle_library(wid):
    u = current_user()
    if not u: return jsonify({'error': 'Login required'}), 401
    l = Library.query.filter_by(user_id=u.id, work_id=wid).first()
    if l:
        db.session.delete(l)
        db.session.commit()
        return jsonify({'saved': False})
    db.session.add(Library(user_id=u.id, work_id=wid))
    db.session.commit()
    return jsonify({'saved': True})

@app.route('/api/upload-image', methods=['POST'])
def upload_image():
    u = current_user()
    if not u: return jsonify({'error': 'Login required'}), 401
    if 'image' not in request.files: return jsonify({'error': 'No file'}), 400
    f = request.files['image']
    if not allowed_file(f.filename): return jsonify({'error': 'Invalid type'}), 400
    fn = secure_filename(f'{u.id}_{int(datetime.utcnow().timestamp())}_{f.filename}')
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'content'), exist_ok=True)
    f.save(os.path.join(app.config['UPLOAD_FOLDER'], 'content', fn))
    return jsonify({'url': f'/uploads/content/{fn}'})

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/api/search')
def search():
    q = request.args.get('q', '')
    cat = request.args.get('category', '')
    query = Work.query.filter_by(status='published')
    if cat: query = query.filter_by(category=cat)
    if q:
        query = query.filter(
            Work.title.contains(q) | Work.summary.contains(q) | Work.tags.contains(q)
        )
    results = query.order_by(Work.views.desc()).limit(20).all()
    return jsonify([{
        'id': w.id, 'title': w.title, 'category': w.category,
        'subcategory': w.subcategory, 'author': w.author.username,
        'cover': w.cover, 'summary': w.summary[:100]
    } for w in results])

@app.route('/api/me')
def me():
    u = current_user()
    if not u: return jsonify(None)
    return jsonify({'id': u.id, 'username': u.username})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)
