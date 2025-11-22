import os
import re
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, abort, flash
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from datetime import datetime

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = 'uploads'
# Limit upload size to 2GB for now (can be increased)
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024 * 1024 
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['SECRET_KEY'] = 'your-secret-key-here' # Change this in production
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///nanup.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    files = db.relationship('File', backref='uploader', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class File(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=True)
    filename = db.Column(db.String(255), nullable=True)
    original_filename = db.Column(db.String(255), nullable=True)
    thumbnail_filename = db.Column(db.String(255), nullable=True)
    youtube_id = db.Column(db.String(50), nullable=True)
    file_type = db.Column(db.String(20), default='local') # 'local' or 'youtube'
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Allowed extensions for high-quality audio and video
ALLOWED_EXTENSIONS = {'wav', 'flac', 'aiff', 'mp3', 'aac', 'ogg', 'mp4', 'mov', 'mkv', 'avi'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_youtube_id(url):
    # Simple regex for youtube ID
    regex = r'(?:youtube\.com\/(?:[^\/]+\/.+\/|(?:v|e(?:mbed)?)\/|.*[?&]v=)|youtu\.be\/)([^"&?\/\s]{11})'
    match = re.search(regex, url)
    return match.group(1) if match else None

@app.route('/')
def index():
    files = File.query.order_by(File.upload_date.desc()).all()
    return render_template('index.html', files=files)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists')
            return redirect(url_for('register'))
        
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        login_user(user)
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('index'))
        flash('Invalid username or password')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/upload', methods=['POST'])
def upload_file():
    upload_type = request.form.get('upload_type')
    title = request.form.get('title')
    
    if upload_type == 'youtube':
        youtube_url = request.form.get('youtube_url')
        youtube_id = get_youtube_id(youtube_url)
        
        if not youtube_id:
            flash('Invalid YouTube URL')
            return redirect(url_for('index'))
            
        new_file = File(
            title=title if title else 'YouTube Video',
            file_type='youtube',
            youtube_id=youtube_id
        )
        if current_user.is_authenticated:
            new_file.uploader = current_user
        db.session.add(new_file)
        db.session.commit()
        return redirect(url_for('index'))

    # Local file upload
    if 'file' not in request.files:
        return redirect(request.url)
    file = request.files['file']
    thumbnail = request.files.get('thumbnail')
    
    if file.filename == '':
        return redirect(request.url)
        
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Add timestamp to filename to avoid duplicates
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
        unique_filename = timestamp + filename
        
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))
        
        # Handle thumbnail
        unique_thumbnail_name = None
        if thumbnail and thumbnail.filename != '':
            thumb_filename = secure_filename(thumbnail.filename)
            unique_thumbnail_name = timestamp + 'thumb_' + thumb_filename
            thumbnail.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_thumbnail_name))
        
        new_file = File(
            title=title if title else filename,
            filename=unique_filename, 
            original_filename=filename,
            thumbnail_filename=unique_thumbnail_name,
            file_type='local'
        )
        if current_user.is_authenticated:
            new_file.uploader = current_user
            
        db.session.add(new_file)
        db.session.commit()
        
        return redirect(url_for('index'))
    return 'File type not allowed', 400

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/stream/<filename>')
def stream_file(filename):
    # For simple streaming, send_from_directory supports Range headers which browsers use for seeking
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Create database tables if they don't exist
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
