from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import hashlib
import os

app = Flask(__name__)
app.secret_key = "your_secret_key_here"

# ====== DATABASE SETUP ======
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ====== USER MODEL ======
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(15))
    bio = db.Column(db.String(200), default="Hello! I'm using Social Media")
    profile_pic = db.Column(db.String(100), default="default.jpg")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ====== MESSAGE MODEL ======
class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

# ====== VIDEO MODEL ======
class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(200))
    video_file = db.Column(db.String(100), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

# ====== CREATE TABLES ======
with app.app_context():
    db.create_all()
    print("✅ Database created!")

# ====== HELPER FUNCTIONS ======
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def check_password(hashed, password):
    return hashed == hash_password(password)

# ====== HOME PAGE ======
@app.route('/')
def index():
    return render_template('index.html')

# ====== REGISTER ======
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        phone = request.form.get('phone', '')
        
        if User.query.filter_by(username=username).first():
            flash('Username already taken!')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered!')
            return redirect(url_for('register'))
        
        new_user = User(
            username=username,
            password=hash_password(password),
            email=email,
            phone=phone
        )
        db.session.add(new_user)
        db.session.commit()
        
        flash('Account created! Please login.')
        return redirect(url_for('login'))
    
    return render_template('register.html')

# ====== LOGIN ======
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash('Login successful!')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!')
    
    return render_template('login.html')

# ====== LOGOUT ======
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out!')
    return redirect(url_for('index'))

# ====== DASHBOARD ======
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    return render_template('dashboard.html', user=user)

# ====== SEARCH USER ======
@app.route('/search', methods=['GET', 'POST'])
def search():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    results = []
    if request.method == 'POST':
        search_term = request.form['search']
        results = User.query.filter(
            User.username.contains(search_term)
        ).all()
    
    return render_template('search.html', results=results)

# ====== VIEW PROFILE ======
@app.route('/profile/<int:user_id>')
def view_profile(user_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get_or_404(user_id)
    return render_template('profile.html', user=user)

# ====== EDIT PROFILE ======
@app.route('/edit_profile', methods=['GET', 'POST'])
def edit_profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        user.bio = request.form['bio']
        user.phone = request.form['phone']
        db.session.commit()
        flash('Profile updated!')
        return redirect(url_for('dashboard'))
    
    return render_template('edit_profile.html', user=user)

# ====== SEND MESSAGE ======
@app.route('/send_message/<int:receiver_id>', methods=['GET', 'POST'])
def send_message(receiver_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    receiver = User.query.get_or_404(receiver_id)
    
    if request.method == 'POST':
        message = request.form['message']
        new_msg = Message(
            sender_id=session['user_id'],
            receiver_id=receiver_id,
            message=message
        )
        db.session.add(new_msg)
        db.session.commit()
        flash('Message sent!')
        return redirect(url_for('view_profile', user_id=receiver_id))
    
    return render_template('chat.html', receiver=receiver)

# ====== CHAT HISTORY ======
@app.route('/chat/<int:user_id>', methods=['GET', 'POST'])
def chat(user_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        message = request.form['message']
        new_msg = Message(
            sender_id=session['user_id'],
            receiver_id=user_id,
            message=message
        )
        db.session.add(new_msg)
        db.session.commit()
        flash('Message sent!')
        return redirect(url_for('chat', user_id=user_id))
    
    messages = Message.query.filter(
        ((Message.sender_id == session['user_id']) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == session['user_id']))
    ).order_by(Message.timestamp).all()
    
    return render_template('chat.html', user=user, messages=messages)

# ====== UPLOAD VIDEO ======
@app.route('/upload_video', methods=['GET', 'POST'])
def upload_video():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        video_file = request.files['video']
        
        if video_file:
            filename = f"{session['user_id']}_{datetime.now().strftime('%Y%m%d%H%M%S')}.mp4"
            os.makedirs('static/videos', exist_ok=True)
            video_file.save(os.path.join('static/videos', filename))
            
            new_video = Video(
                user_id=session['user_id'],
                title=title,
                description=description,
                video_file=filename
            )
            db.session.add(new_video)
            db.session.commit()
            flash('Video uploaded!')
            return redirect(url_for('dashboard'))
    
    return render_template('upload.html')

# ====== RUN APP ======
if __name__ == '__main__':
    os.makedirs('static/videos', exist_ok=True)
    os.makedirs('static/profile_pics', exist_ok=True)
    app.run(debug=True, host='0.0.0.0', port=5000)