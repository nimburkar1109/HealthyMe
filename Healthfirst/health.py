# Create a Flask backend scaffold inferred from the static frontend.
import os, textwrap, json, zipfile, shutil, stat

backend_dir = "/mnt/data/Healthfirst_backend"
if os.path.exists(backend_dir):
    shutil.rmtree(backend_dir)
os.makedirs(backend_dir, exist_ok=True)

# Files to create
files = {
    "app.py": textwrap.dedent("""
        from flask import Flask, jsonify, request, send_from_directory
        from flask_sqlalchemy import SQLAlchemy
        from flask_bcrypt import Bcrypt
        from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
        from datetime import datetime, timedelta
        import os

        app = Flask(__name__, static_folder='static', static_url_path='/')
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))

        # Config
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'healthfirst.db')
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        app.config['JWT_SECRET_KEY'] = 'replace-with-a-secure-random-key'

        db = SQLAlchemy(app)
        bcrypt = Bcrypt(app)
        jwt = JWTManager(app)

        # Models
        class User(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            name = db.Column(db.String(120))
            email = db.Column(db.String(120), unique=True, nullable=False)
            password_hash = db.Column(db.String(200), nullable=False)
            created_at = db.Column(db.DateTime, default=datetime.utcnow)

            def to_dict(self):
                return {'id': self.id, 'name': self.name, 'email': self.email, 'created_at': self.created_at.isoformat()}

        class Doctor(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            name = db.Column(db.String(120))
            specialty = db.Column(db.String(120))
            phone = db.Column(db.String(50))
            created_at = db.Column(db.DateTime, default=datetime.utcnow)

            def to_dict(self):
                return {'id': self.id, 'name': self.name, 'specialty': self.specialty, 'phone': self.phone}

        class Appointment(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
            doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=True)
            date = db.Column(db.DateTime, nullable=False)
            reason = db.Column(db.String(300))
            created_at = db.Column(db.DateTime, default=datetime.utcnow)

            def to_dict(self):
                return {'id': self.id, 'user_id': self.user_id, 'doctor_id': self.doctor_id,
                        'date': self.date.isoformat(), 'reason': self.reason, 'created_at': self.created_at.isoformat()}

        # Routes: static files
        @app.route('/')
        def index():
            return send_from_directory(os.path.join(BASE_DIR, 'static'), 'index.html')

        @app.route('/<path:path>')
        def serve_file(path):
            # Serve any static file (css, js, html) from static folder
            if os.path.exists(os.path.join(BASE_DIR, 'static', path)):
                return send_from_directory(os.path.join(BASE_DIR, 'static'), path)
            return send_from_directory(os.path.join(BASE_DIR, 'static'), 'index.html')

        # API: Auth
        @app.route('/api/register', methods=['POST'])
        def register():
            data = request.get_json()
            if not data or 'email' not in data or 'password' not in data:
                return jsonify({'msg': 'Email and password required'}), 400
            if User.query.filter_by(email=data['email']).first():
                return jsonify({'msg': 'Email already registered'}), 400
            pw_hash = bcrypt.generate_password_hash(data['password']).decode('utf-8')
            user = User(name=data.get('name',''), email=data['email'], password_hash=pw_hash)
            db.session.add(user)
            db.session.commit()
            access_token = create_access_token(identity=user.id)
            return jsonify({'access_token': access_token, 'user': user.to_dict()}), 201

        @app.route('/api/login', methods=['POST'])
        def login():
            data = request.get_json()
            if not data or 'email' not in data or 'password' not in data:
                return jsonify({'msg': 'Email and password required'}), 400
            user = User.query.filter_by(email=data['email']).first()
            if not user or not bcrypt.check_password_hash(user.password_hash, data['password']):
                return jsonify({'msg': 'Invalid credentials'}), 401
            access_token = create_access_token(identity=user.id)
            return jsonify({'access_token': access_token, 'user': user.to_dict()})

        # Profile
        @app.route('/api/profile', methods=['GET'])
        @jwt_required()
        def profile_get():
            user_id = get_jwt_identity()
            user = User.query.get(user_id)
            if not user:
                return jsonify({'msg': 'User not found'}), 404
            return jsonify({'user': user.to_dict()})

        @app.route('/api/profile', methods=['PUT'])
        @jwt_required()
        def profile_update():
            user_id = get_jwt_identity()
            user = User.query.get(user_id)
            if not user:
                return jsonify({'msg': 'User not found'}), 404
            data = request.get_json() or {}
            user.name = data.get('name', user.name)
            db.session.commit()
            return jsonify({'user': user.to_dict()})

        # Doctors list
        @app.route('/api/doctors', methods=['GET'])
        def list_doctors():
            docs = Doctor.query.all()
            return jsonify({'doctors': [d.to_dict() for d in docs]})

        # Appointments CRUD
        @app.route('/api/appointments', methods=['GET'])
        @jwt_required()
        def get_appointments():
            user_id = get_jwt_identity()
            appts = Appointment.query.filter_by(user_id=user_id).all()
            return jsonify({'appointments': [a.to_dict() for a in appts]})

        @app.route('/api/appointments', methods=['POST'])
        @jwt_required()
        def create_appointment():
            user_id = get_jwt_identity()
            data = request.get_json() or {}
            if 'date' not in data:
                return jsonify({'msg': 'date required (ISO format)'}), 400
            try:
                date = datetime.fromisoformat(data['date'])
            except Exception as e:
                return jsonify({'msg': 'Invalid date format. Use ISO format.'}), 400
            appt = Appointment(user_id=user_id, doctor_id=data.get('doctor_id'), date=date, reason=data.get('reason',''))
            db.session.add(appt)
            db.session.commit()
            return jsonify({'appointment': appt.to_dict()}), 201

        @app.route('/api/appointments/<int:appt_id>', methods=['DELETE'])
        @jwt_required()
        def delete_appointment(appt_id):
            user_id = get_jwt_identity()
            appt = Appointment.query.get(appt_id)
            if not appt or appt.user_id != user_id:
                return jsonify({'msg': 'Appointment not found'}), 404
            db.session.delete(appt)
            db.session.commit()
            return jsonify({'msg': 'Deleted'})

        # Contact form
        @app.route('/api/contact', methods=['POST'])
        def contact():
            data = request.get_json() or {}
            name = data.get('name')
            email = data.get('email')
            message = data.get('message')
            if not (name and email and message):
                return jsonify({'msg': 'name, email, message required'}), 400
            # For demo, we just store to a file or print
            with open(os.path.join(BASE_DIR, 'contact_messages.txt'), 'a', encoding='utf-8') as f:
                f.write(f"{datetime.utcnow().isoformat()} | {name} | {email} | {message}\\n")
            return jsonify({'msg': 'Message received'}), 201

        # BMI calculation endpoint
        @app.route('/api/bmi', methods=['POST'])
        def bmi_calc():
            data = request.get_json() or {}
            try:
                weight = float(data.get('weight'))
                height = float(data.get('height'))
            except Exception:
                return jsonify({'msg': 'weight and height required numeric'}), 400
            if height <= 0:
                return jsonify({'msg': 'height must be > 0'}), 400
            bmi = weight / (height/100)**2
            category = ''
            if bmi < 18.5:
                category = 'Underweight'
            elif bmi < 25:
                category = 'Normal'
            elif bmi < 30:
                category = 'Overweight'
            else:
                category = 'Obese'
            return jsonify({'bmi': round(bmi,2), 'category': category})

        # Setup DB helper
        @app.cli.command('init-db')
        def init_db():
            db.create_all()
            # Seed some doctors
            if Doctor.query.count() == 0:
                docs = [
                    Doctor(name='Dr. Asha Mehta', specialty='Cardiologist', phone='+91-9876543210'),
                    Doctor(name='Dr. Raj Patel', specialty='General Physician', phone='+91-9123456780'),
                    Doctor(name='Dr. Sunita Rao', specialty='Nutritionist', phone='+91-9988776655'),
                ]
                db.session.bulk_save_objects(docs)
                db.session.commit()
            print('Initialized the database.')

        if __name__ == '__main__':
            app.run(debug=True, host='0.0.0.0', port=5000)
    """).strip(),

    "requirements.txt": textwrap.dedent("""
        Flask==2.2.5
        Flask-SQLAlchemy==3.0.3
        Flask-Bcrypt==1.0.1
        Flask-JWT-Extended==4.4.4
    """).strip(),

    "README.md": textwrap.dedent("""
        # Healthfirst - Backend

        This is a Flask backend scaffold compatible with the static frontend included in the `Healthfirst` folder.

        ## Features
        - User registration & login (JWT)
        - Profile read/update
        - Doctor listing
        - Appointments (create, list, delete)
        - Contact form (stores messages to a file)
        - BMI calculation endpoint
        - Serves static frontend under `/` (place frontend files into `static/`)

        ## Quick start (local)
        1. Create a virtualenv: `python -m venv venv && source venv/bin/activate`
        2. Install: `pip install -r requirements.txt`
        3. Copy the frontend static files into `static/` (a helper step below can do this)
        4. Initialize DB and seed: `flask --app app init-db`
        5. Run: `python app.py`

        ## Notes
        - Change `JWT_SECRET_KEY` in `app.py` before deploying.
        - This is intended as a starting point; add input validation, rate limiting, email sending, and HTTPS for production.
    """).strip(),

    "static/PLACEHOLDER.txt": "Put the frontend files (the Healthfirst folder contents) here. You can copy them from the uploaded zip's Healthfirst/ directory."
}

# Write files and create static dir
for path, content in files.items():
    full = os.path.join(backend_dir, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)

# Copy frontend static files into backend/static
frontend_dir = "/mnt/data/Healthfirst_extracted/Healthfirst"
def copytree(src, dst):
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        dest_root = os.path.join(dst, rel) if rel != '.' else dst
        os.makedirs(dest_root, exist_ok=True)
        for file in files:
            shutil.copy(os.path.join(root, file), os.path.join(dest_root, file))
copytree(frontend_dir, os.path.join(backend_dir, "static"))

# Create a zip of backend
zip_path = "/mnt/data/Healthfirst_backend.zip"
if os.path.exists(zip_path):
    os.remove(zip_path)
shutil.make_archive(zip_path.replace(".zip",""), 'zip', backend_dir)

print("Backend scaffold created at:", backend_dir)
print("Zipped to:", zip_path)

