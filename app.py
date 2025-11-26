from flask import Flask, render_template, request, redirect, url_for, flash, session, Response
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Mail, Message
from camera import VideoCamera
from sqlalchemy import text
from datetime import datetime, date
import os, random
from apscheduler.schedulers.background import BackgroundScheduler

# -------------------- App Setup --------------------
app = Flask(__name__)
app.secret_key = "your_secret_key"

# -------------------- Database Setup --------------------
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///users.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# -------------------- Flask-Mail Setup --------------------
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = 'tryn.on.yrcloset@gmail.com'  
app.config['MAIL_PASSWORD'] = 'bngsxzjsjnvnxcws'           
mail = Mail(app)

# -------------------- User Model --------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    dob = db.Column(db.String(20), nullable=True) 
    password = db.Column(db.String(200), nullable=False)

# -------------------- Initialize DB --------------------
with app.app_context():
    db.create_all()
    inspector = db.inspect(db.engine)
    columns = [c['name'] for c in inspector.get_columns('user')]
    with db.engine.begin() as conn:
        if 'phone' not in columns:
            conn.execute(text('ALTER TABLE user ADD COLUMN phone TEXT;'))
        if 'dob' not in columns:
            conn.execute(text('ALTER TABLE user ADD COLUMN dob TEXT;'))

# -------------------- Global Variables --------------------
CART = []
website_facts = [
    "✨ Our Virtual Trial Room lets you try outfits in AR/VR before buying!",
    "🌟 Experience outfits virtually using AR/VR technology — see how they fit in real time!",
    "👗 Try multiple outfits in your own space with immersive AR/VR experience!",
    "🎉 Our AI-assisted AR/VR trial room gives you a realistic try-on experience!"
]

# -------------------- All Users --------------------
@app.route("/all_users")
def all_users():
    users = User.query.all()
    output = "<h2>All Registered Users:</h2><ul>"
    for u in users:
        output += f"<li>ID: {u.id} | Username: {u.username} | Email: {u.email} | Phone: {u.phone} | DOB: {u.dob}</li>"
    output += "</ul>"
    return output

# -------------------- Index --------------------
@app.route('/')
def index():
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    return render_template('index.html', user=user)

# -------------------- Registration --------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        phone = request.form.get('phone')
        dob = request.form.get('dob')
        password = request.form.get('password')

        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            flash('Username or Email already registered. Please login.', 'warning')
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password, method='scrypt')
        new_user = User(username=username, email=email, phone=phone, dob=dob, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        flash('Registration successful! You can now login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

# -------------------- Login --------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username_or_email = request.form['username']
        password = request.form['password']

        user = User.query.filter((User.username == username_or_email) | (User.email == username_or_email)).first()
        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            fact = random.choice(website_facts)
            session['last_fact'] = fact

            flash(f"Thanks for logging in, {user.username}!", "success")
            flash(f"💡 {fact}", "info")

            # 1️⃣ Welcome + Fact Email
            try:
                msg = Message(
                    "👋 Thanks for logging in - Virtual Trial Room",
                    sender=app.config['MAIL_USERNAME'],
                    recipients=[user.email]
                )
                msg.body = f"""
Hello {user.username},

Welcome to our AI-Enhanced Virtual Trial Room!

💡 Interesting Fact:
{fact}

Step into the future of shopping with AR/VR — try outfits in your space before buying and enjoy a seamless, immersive experience!

Best wishes,
Virtual Trial Room Team
"""
                mail.send(msg)
                print(f"📧 Welcome email sent to {user.email}")
            except Exception as e:
                print("⚠️ Failed to send welcome email:", e)

            # 2️⃣ Diwali Offer Email (HTML)
            try:
                html_body = render_template('diwali_offer_email.html', user_name=user.username)
                diwali_msg = Message(
                    "🪔 Diwali Dhamaka Offer Just for You!",
                    sender=app.config['MAIL_USERNAME'],
                    recipients=[user.email]
                )
                diwali_msg.html = html_body
                mail.send(diwali_msg)
                print(f"📧 Diwali offer email sent to {user.email}")
            except Exception as e:
                print("⚠️ Failed to send Diwali email:", e)

            return redirect(url_for('index'))
        else:
            flash("Invalid credentials. Please try again.", "danger")
            return redirect(url_for('login'))
    return render_template('login.html')

# -------------------- Logout --------------------
@app.route('/logout')
def logout():
    session.pop("user_id", None)
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

# -------------------- Virtual Try-On --------------------
@app.route('/tryon/<file_path>', methods=['GET', 'POST'])
def tryon(file_path):
    file_path = file_path.replace(',', '/')
    os.system('python tryOn.py ' + file_path)
    return redirect(url_for('index'))

@app.route('/tryall', methods=['POST', 'GET'])
def tryall():
    if request.method == 'POST':
        cart = request.form['mydata'].replace(',', '/')
        os.system('python test.py ' + cart)
        return redirect(url_for('index'))

@app.route("/cart/<file_path>", methods=['POST', 'GET'])
def cart(file_path):
    global CART
    file_path = file_path.replace(',', '/')
    CART.append(file_path)
    return render_template("checkout.html", cart=CART)

@app.route('/checkOut', methods=['POST', 'GET'])
def checkOut():
    return render_template('checkout.html', cart=CART)

# -------------------- Video Feed --------------------
def gen(camera):
    while True:
        frame = camera.get_frame()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')

@app.route('/video_feed')
def video_feed():
    return Response(gen(VideoCamera()), mimetype='multipart/x-mixed-replace; boundary=frame')

# -------------------- Birthday Email Job --------------------
def send_birthday_emails_job():
    with app.app_context():
        today = datetime.now().strftime("%m-%d")
        users = User.query.all()
        for user in users:
            if user.dob:
                try:
                    dob_mmdd = datetime.strptime(user.dob, "%Y-%m-%d").strftime("%m-%d")
                    if dob_mmdd == today:
                        msg = Message(
                            "🎉 Happy Birthday! Special Offer Just for You 🎁",
                            sender=app.config['MAIL_USERNAME'],
                            recipients=[user.email]
                        )
                        msg.body = f"""
Dear {user.username},

Happy Birthday from AI Virtual Trial Room! 🥳
As a special gift, enjoy an exclusive 25% OFF on your favorite outfits.

🎈 Offer valid only for today.
Visit our virtual store and make your day stylish!

Best wishes,
Virtual Trial Room Team
"""
                        mail.send(msg)
                        print(f"✅ Birthday email sent to {user.email}")
                except Exception as e:
                    print(f"⚠️ Skipped {user.email}: {e}")

# -------------------- Diwali Scheduler --------------------
def send_diwali_offer_scheduler():
    with app.app_context():
        today = date.today()
        if today.month == 10 and today.day == 12:
            users = User.query.all()
            for user in users:
                try:
                    html_body = render_template('diwali_offer_email.html', user_name=user.username)
                    msg = Message(
                        "🪔 Diwali Dhamaka Offer Just for You!",
                        sender=app.config['MAIL_USERNAME'],
                        recipients=[user.email]
                    )
                    msg.html = html_body
                    mail.send(msg)
                    print(f"✅ Diwali scheduler email sent to {user.email}")
                except Exception as e:
                    print(f"⚠️ Failed to send Diwali offer to {user.email}: {e}")

# -------------------- Manual Test Routes --------------------
@app.route('/test_diwali')
def test_diwali():
    users = User.query.all()
    for user in users:
        html_body = render_template('diwali_offer_email.html', user_name=user.username)
        msg = Message(
            "🪔 Diwali Dhamaka Offer Just for You!",
            sender=app.config['MAIL_USERNAME'],
            recipients=[user.email]
        )
        msg.html = html_body
        mail.send(msg)
    return "✅ Test Diwali emails sent to all users!"

@app.route('/test_birthday')
def test_birthday():
    send_birthday_emails_job()
    return "✅ Birthday email job triggered manually!"

# -------------------- APScheduler Setup --------------------
scheduler = BackgroundScheduler()
scheduler.add_job(send_birthday_emails_job, 'cron', hour=9, minute=0)
scheduler.add_job(send_diwali_offer_scheduler, 'cron', month=10, day=12, hour=10, minute=0)
scheduler.start()
print("✅ Birthday and Diwali email schedulers started.")

# -------------------- Run App --------------------
if __name__ == '__main__':
    app.run(debug=True)
