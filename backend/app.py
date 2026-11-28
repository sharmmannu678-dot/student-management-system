import os, sys, csv, io
from datetime import datetime, timedelta, date
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, request, jsonify, Response, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required,
    get_jwt_identity, get_jwt
)
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import or_

load_dotenv()
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-only-change-this")
db_url = os.getenv("DATABASE_URL", "sqlite:///sms.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+psycopg://", 1)
elif db_url.startswith("postgresql://") and "+psycopg" not in db_url:
    db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-change-this")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(
    hours=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_HOURS", "8"))
)
db = SQLAlchemy(app)
jwt = JWTManager(app)

origins = [x.strip() for x in os.getenv("FRONTEND_ORIGINS", "*").split(",") if x.strip()]
CORS(app, resources={r"/api/*": {"origins": origins or "*"}})
@app.get("/")
def home():
     return send_from_directory(FRONTEND_DIR, "index.html")
# ------------------------------ Database models ------------------------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")  # admin, teacher, student
    active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def public(self):
        return {"id": self.id, "name": self.name, "email": self.email,
                "role": self.role, "active": self.active}

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True)
    roll_no = db.Column(db.String(50), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30))
    dob = db.Column(db.String(20))
    gender = db.Column(db.String(30))
    address = db.Column(db.Text)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"))
    semester = db.Column(db.String(20))
    admission_date = db.Column(db.String(20))
    user = db.relationship("User", foreign_keys=[user_id])
    course = db.relationship("Course", foreign_keys=[course_id])

    def public(self):
        return {"id": self.id, "user_id": self.user_id,
                "name": self.user.name if self.user else "",
                "email": self.user.email if self.user else "",
                "roll_no": self.roll_no, "phone": self.phone, "dob": self.dob,
                "gender": self.gender, "address": self.address,
                "course_id": self.course_id,
                "course": self.course.name if self.course else "",
                "semester": self.semester, "admission_date": self.admission_date}

class Teacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True)
    phone = db.Column(db.String(30))
    department = db.Column(db.String(100))
    qualification = db.Column(db.String(150))
    user = db.relationship("User", foreign_keys=[user_id])
    def public(self):
        return {"id": self.id, "user_id": self.user_id,
                "name": self.user.name if self.user else "",
                "email": self.user.email if self.user else "",
                "phone": self.phone, "department": self.department,
                "qualification": self.qualification}

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    code = db.Column(db.String(30), unique=True)
    duration = db.Column(db.String(50))
    def public(self):
        return {"id": self.id, "name": self.name, "code": self.code, "duration": self.duration}

class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(30))
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"))
    semester = db.Column(db.String(20))
    teacher_id = db.Column(db.Integer, db.ForeignKey("teacher.id"))
    course = db.relationship("Course")
    teacher = db.relationship("Teacher")
    def public(self):
        return {"id": self.id, "name": self.name, "code": self.code,
                "course_id": self.course_id, "course": self.course.name if self.course else "",
                "semester": self.semester, "teacher_id": self.teacher_id,
                "teacher": self.teacher.user.name if self.teacher and self.teacher.user else ""}

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"))
    attendance_date = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(10), nullable=False)  # Present / Absent
    marked_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    student = db.relationship("Student")
    subject = db.relationship("Subject")
    def public(self):
        return {"id": self.id, "student_id": self.student_id,
                "student": self.student.user.name if self.student and self.student.user else "",
                "roll_no": self.student.roll_no if self.student else "",
                "subject_id": self.subject_id, "subject": self.subject.name if self.subject else "",
                "date": self.attendance_date, "status": self.status}

class Examination(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    exam_date = db.Column(db.String(20))
    semester = db.Column(db.String(20))

class Mark(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"))
    examination_id = db.Column(db.Integer, db.ForeignKey("examination.id"))
    obtained = db.Column(db.Float, nullable=False)
    maximum = db.Column(db.Float, nullable=False, default=100)
    student = db.relationship("Student")
    subject = db.relationship("Subject")
    examination = db.relationship("Examination")
    def public(self):
        return {"id": self.id, "student_id": self.student_id,
                "student": self.student.user.name if self.student and self.student.user else "",
                "roll_no": self.student.roll_no if self.student else "",
                "subject_id": self.subject_id, "subject": self.subject.name if self.subject else "",
                "examination_id": self.examination_id,
                "exam": self.examination.name if self.examination else "",
                "obtained": self.obtained, "maximum": self.maximum,
                "percentage": round((self.obtained / self.maximum) * 100, 2) if self.maximum else 0}

class Fee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default="Pending")
    due_date = db.Column(db.String(20))
    paid_date = db.Column(db.String(20))
    student = db.relationship("Student")
    def public(self):
        return {"id": self.id, "student_id": self.student_id,
                "student": self.student.user.name if self.student and self.student.user else "",
                "roll_no": self.student.roll_no if self.student else "",
                "title": self.title, "amount": self.amount, "status": self.status,
                "due_date": self.due_date, "paid_date": self.paid_date}

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    body = db.Column(db.Text, nullable=False)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    read_at = db.Column(db.DateTime)
    sender = db.relationship("User", foreign_keys=[sender_id])
    recipient = db.relationship("User", foreign_keys=[recipient_id])
    def public(self):
        return {"id": self.id, "sender_id": self.sender_id,
                "sender": self.sender.name if self.sender else "",
                "recipient_id": self.recipient_id,
                "body": self.body, "sent_at": self.sent_at.isoformat(),
                "read": self.read_at is not None}

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    body = db.Column(db.Text, nullable=False)
    audience = db.Column(db.String(20), default="all")
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def public(self):
        return {"id": self.id, "title": self.title, "body": self.body,
                "audience": self.audience, "created_at": self.created_at.isoformat()}

# ------------------------------ Helpers ---------------------------------------

def error(message, status=400):
    return jsonify({"error": message}), status

def current_user():
    uid = get_jwt_identity()
    return db.session.get(User, int(uid)) if uid else None

def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapped(*args, **kwargs):
            user = current_user()
            if not user or not user.active:
                return error("Account unavailable", 401)
            if user.role not in roles:
                return error("You do not have permission for this action", 403)
            return fn(*args, **kwargs)
        return wrapped
    return decorator

def payload():
    return request.get_json(silent=True) or {}

def require_fields(data, *fields):
    missing = [f for f in fields if data.get(f) in (None, "")]
    if missing:
        return "Required fields: " + ", ".join(missing)
    return None

def get_student_for_user(user):
    return Student.query.filter_by(user_id=user.id).first()

# ------------------------------ Health / Auth ---------------------------------

@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "Student Management System API"})

@app.post("/api/auth/login")
def login():
    data = payload()
    msg = require_fields(data, "email", "password")
    if msg: return error(msg)
    user = User.query.filter_by(email=data["email"].strip().lower()).first()
    if not user or not check_password_hash(user.password_hash, data["password"]) or not user.active:
        return error("Invalid email or password", 401)
    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return jsonify({"access_token": token, "user": user.public()})

@app.get("/api/auth/me")
@jwt_required()
def me():
    user = current_user()
    return jsonify(user.public() if user else {})

@app.post("/api/auth/change-password")
@jwt_required()
def change_password():
    data = payload()
    msg = require_fields(data, "current_password", "new_password")
    if msg: return error(msg)
    user = current_user()
    if not check_password_hash(user.password_hash, data["current_password"]):
        return error("Current password is incorrect", 400)
    if len(data["new_password"]) < 10:
        return error("New password must be at least 10 characters", 400)
    user.password_hash = generate_password_hash(data["new_password"])
    db.session.commit()
    return jsonify({"message": "Password updated"})

# ------------------------------ Dashboard -------------------------------------

@app.get("/api/dashboard")
@jwt_required()
def dashboard():
    user = current_user()
    if user.role == "student":
        st = get_student_for_user(user)
        sid = st.id if st else -1
        total_att = Attendance.query.filter_by(student_id=sid).count()
        present = Attendance.query.filter_by(student_id=sid, status="Present").count()
        return jsonify({"role": "student", "student": st.public() if st else None,
                        "attendance_records": total_att,
                        "attendance_percentage": round(present * 100 / total_att, 1) if total_att else 0,
                        "marks": [m.public() for m in Mark.query.filter_by(student_id=sid).all()],
                        "fees": [f.public() for f in Fee.query.filter_by(student_id=sid).all()]})
    if user.role == "teacher":
        teacher = Teacher.query.filter_by(user_id=user.id).first()
        return jsonify({"role": "teacher", "students": Student.query.count(),
                        "subjects": Subject.query.filter_by(teacher_id=teacher.id).count() if teacher else 0})
    return jsonify({
        "role": "admin", "students": Student.query.count(), "teachers": Teacher.query.count(),
        "courses": Course.query.count(), "subjects": Subject.query.count(),
        "attendance_records": Attendance.query.count(),
        "fee_collected": sum(f.amount for f in Fee.query.filter_by(status="Paid").all())
    })

# ------------------------------ Users -----------------------------------------

@app.get("/api/users")
@roles_required("admin")
def list_users():
    return jsonify([u.public() for u in User.query.order_by(User.name).all()])

@app.post("/api/users")
@roles_required("admin")
def create_user():
    d = payload()
    msg = require_fields(d, "name", "email", "password", "role")
    if msg: return error(msg)
    role = d["role"]
    if role not in ("admin", "teacher", "student"): return error("Invalid role")
    email = d["email"].strip().lower()
    if User.query.filter_by(email=email).first(): return error("Email already exists", 409)
    if len(d["password"]) < 10: return error("Password must be at least 10 characters")
    u = User(name=d["name"].strip(), email=email,
             password_hash=generate_password_hash(d["password"]), role=role)
    db.session.add(u); db.session.flush()
    if role == "student":
        if not d.get("roll_no"): db.session.rollback(); return error("roll_no is required for students")
        if Student.query.filter_by(roll_no=d["roll_no"]).first(): db.session.rollback(); return error("Roll number already exists", 409)
        db.session.add(Student(user_id=u.id, roll_no=d["roll_no"], phone=d.get("phone"),
            dob=d.get("dob"), gender=d.get("gender"), address=d.get("address"),
            course_id=d.get("course_id") or None, semester=d.get("semester"),
            admission_date=d.get("admission_date")))
    elif role == "teacher":
        db.session.add(Teacher(user_id=u.id, phone=d.get("phone"),
            department=d.get("department"), qualification=d.get("qualification")))
    db.session.commit()
    return jsonify({"message": "User created", "user": u.public()}), 201

@app.patch("/api/users/<int:user_id>/active")
@roles_required("admin")
def set_user_active(user_id):
    u = db.session.get(User, user_id)
    if not u: return error("User not found", 404)
    u.active = bool(payload().get("active", True))
    db.session.commit()
    return jsonify(u.public())

# ------------------------------ Students --------------------------------------

@app.get("/api/students")
@jwt_required()
def students_list():
    user = current_user()
    q = Student.query
    if user.role == "student":
        q = q.filter_by(user_id=user.id)
    search = request.args.get("search", "").strip()
    if search and user.role != "student":
        q = q.join(User).filter(or_(User.name.ilike(f"%{search}%"),
                                    Student.roll_no.ilike(f"%{search}%"),
                                    User.email.ilike(f"%{search}%")))
    return jsonify([s.public() for s in q.order_by(Student.id.desc()).all()])

@app.post("/api/students")
@roles_required("admin")
def student_create():
    d = payload()
    msg = require_fields(d, "name", "email", "password", "roll_no")
    if msg: return error(msg)
    d["role"] = "student"
    # Reuse account creation logic in a controlled manner
    email = d["email"].strip().lower()
    if User.query.filter_by(email=email).first(): return error("Email already exists", 409)
    if Student.query.filter_by(roll_no=d["roll_no"]).first(): return error("Roll number already exists", 409)
    if len(d["password"]) < 10: return error("Password must be at least 10 characters")
    u = User(name=d["name"], email=email, password_hash=generate_password_hash(d["password"]), role="student")
    db.session.add(u); db.session.flush()
    s = Student(user_id=u.id, roll_no=d["roll_no"], phone=d.get("phone"), dob=d.get("dob"),
        gender=d.get("gender"), address=d.get("address"), course_id=d.get("course_id") or None,
        semester=d.get("semester"), admission_date=d.get("admission_date"))
    db.session.add(s); db.session.commit()
    return jsonify(s.public()), 201

@app.put("/api/students/<int:sid>")
@roles_required("admin")
def student_update(sid):
    s = db.session.get(Student, sid)
    if not s: return error("Student not found", 404)
    d = payload()
    if s.user:
        s.user.name = d.get("name", s.user.name)
        s.user.email = d.get("email", s.user.email).strip().lower()
    for field in ("roll_no", "phone", "dob", "gender", "address", "course_id", "semester", "admission_date"):
        if field in d: setattr(s, field, d[field] or None)
    db.session.commit()
    return jsonify(s.public())

@app.delete("/api/students/<int:sid>")
@roles_required("admin")
def student_delete(sid):
    s = db.session.get(Student, sid)
    if not s: return error("Student not found", 404)
    u = s.user
    db.session.delete(s)
    if u: db.session.delete(u)
    db.session.commit()
    return jsonify({"message": "Student deleted"})

# ------------------------------ Teachers --------------------------------------

@app.get("/api/teachers")
@jwt_required()
def teachers_list():
    return jsonify([t.public() for t in Teacher.query.all()])

@app.post("/api/teachers")
@roles_required("admin")
def teacher_create():
    d = payload()
    msg = require_fields(d, "name", "email", "password")
    if msg: return error(msg)
    email = d["email"].strip().lower()
    if User.query.filter_by(email=email).first(): return error("Email already exists", 409)
    if len(d["password"]) < 10: return error("Password must be at least 10 characters")
    u = User(name=d["name"], email=email, password_hash=generate_password_hash(d["password"]), role="teacher")
    db.session.add(u); db.session.flush()
    t = Teacher(user_id=u.id, phone=d.get("phone"), department=d.get("department"), qualification=d.get("qualification"))
    db.session.add(t); db.session.commit()
    return jsonify(t.public()), 201

# ------------------------------ Courses / Subjects ---------------------------

@app.get("/api/courses")
@jwt_required()
def courses_list():
    return jsonify([c.public() for c in Course.query.order_by(Course.name).all()])

@app.post("/api/courses")
@roles_required("admin")
def course_create():
    d = payload(); msg = require_fields(d, "name")
    if msg: return error(msg)
    c = Course(name=d["name"], code=d.get("code"), duration=d.get("duration"))
    db.session.add(c)
    try: db.session.commit()
    except Exception: db.session.rollback(); return error("Course name or code already exists", 409)
    return jsonify(c.public()), 201

@app.delete("/api/courses/<int:cid>")
@roles_required("admin")
def course_delete(cid):
    c = db.session.get(Course, cid)
    if not c: return error("Course not found", 404)
    if Student.query.filter_by(course_id=cid).first(): return error("Move students to another course before deleting")
    db.session.delete(c); db.session.commit()
    return jsonify({"message": "Course deleted"})

@app.get("/api/subjects")
@jwt_required()
def subjects_list():
    return jsonify([s.public() for s in Subject.query.all()])

@app.post("/api/subjects")
@roles_required("admin")
def subject_create():
    d = payload(); msg = require_fields(d, "name")
    if msg: return error(msg)
    s = Subject(name=d["name"], code=d.get("code"), course_id=d.get("course_id") or None,
                semester=d.get("semester"), teacher_id=d.get("teacher_id") or None)
    db.session.add(s); db.session.commit()
    return jsonify(s.public()), 201

# ------------------------------ Attendance ------------------------------------

@app.get("/api/attendance")
@jwt_required()
def attendance_list():
    user = current_user()
    q = Attendance.query
    if user.role == "student":
        st = get_student_for_user(user)
        q = q.filter_by(student_id=st.id if st else -1)
    return jsonify([a.public() for a in q.order_by(Attendance.id.desc()).limit(500).all()])

@app.post("/api/attendance")
@roles_required("admin", "teacher")
def attendance_create():
    d = payload(); msg = require_fields(d, "student_id", "date", "status")
    if msg: return error(msg)
    if d["status"] not in ("Present", "Absent"): return error("Status must be Present or Absent")
    if not db.session.get(Student, int(d["student_id"])): return error("Student not found")
    a = Attendance(student_id=int(d["student_id"]), subject_id=d.get("subject_id") or None,
                   attendance_date=d["date"], status=d["status"], marked_by=int(get_jwt_identity()))
    db.session.add(a); db.session.commit()
    return jsonify(a.public()), 201

# ------------------------------ Exams / Marks ---------------------------------

@app.post("/api/examinations")
@roles_required("admin")
def exam_create():
    d = payload(); msg = require_fields(d, "name")
    if msg: return error(msg)
    e = Examination(name=d["name"], exam_date=d.get("exam_date"), semester=d.get("semester"))
    db.session.add(e); db.session.commit()
    return jsonify({"id": e.id, "name": e.name, "exam_date": e.exam_date, "semester": e.semester}), 201

@app.get("/api/marks")
@jwt_required()
def marks_list():
    user = current_user()
    q = Mark.query
    if user.role == "student":
        st = get_student_for_user(user)
        q = q.filter_by(student_id=st.id if st else -1)
    return jsonify([m.public() for m in q.all()])

@app.post("/api/marks")
@roles_required("admin", "teacher")
def mark_create():
    d = payload(); msg = require_fields(d, "student_id", "obtained", "maximum")
    if msg: return error(msg)
    try:
        obtained, maximum = float(d["obtained"]), float(d["maximum"])
        if maximum <= 0 or obtained < 0 or obtained > maximum: return error("Marks must be between zero and maximum")
    except (TypeError, ValueError): return error("Marks must be numeric")
    m = Mark(student_id=int(d["student_id"]), subject_id=d.get("subject_id") or None,
             examination_id=d.get("examination_id") or None, obtained=obtained, maximum=maximum)
    db.session.add(m); db.session.commit()
    return jsonify(m.public()), 201

# ------------------------------ Fees ------------------------------------------

@app.get("/api/fees")
@jwt_required()
def fees_list():
    user = current_user()
    q = Fee.query
    if user.role == "student":
        st = get_student_for_user(user)
        q = q.filter_by(student_id=st.id if st else -1)
    return jsonify([f.public() for f in q.all()])

@app.post("/api/fees")
@roles_required("admin")
def fee_create():
    d = payload(); msg = require_fields(d, "student_id", "title", "amount")
    if msg: return error(msg)
    try: amount = float(d["amount"])
    except (TypeError, ValueError): return error("Amount must be numeric")
    if amount < 0: return error("Amount cannot be negative")
    f = Fee(student_id=int(d["student_id"]), title=d["title"], amount=amount,
            status=d.get("status", "Pending"), due_date=d.get("due_date"))
    db.session.add(f); db.session.commit()
    return jsonify(f.public()), 201

@app.patch("/api/fees/<int:fid>")
@roles_required("admin")
def fee_update(fid):
    f = db.session.get(Fee, fid)
    if not f: return error("Fee record not found", 404)
    status = payload().get("status")
    if status not in ("Paid", "Pending"): return error("Status must be Paid or Pending")
    f.status = status
    f.paid_date = date.today().isoformat() if status == "Paid" else None
    db.session.commit()
    return jsonify(f.public())

# ------------------------------ Chat -------------------------------------------

@app.get("/api/messages/<int:other_user_id>")
@jwt_required()
def messages_list(other_user_id):
    me_id = int(get_jwt_identity())
    msgs = Message.query.filter(
        or_(
            db.and_(Message.sender_id == me_id, Message.recipient_id == other_user_id),
            db.and_(Message.sender_id == other_user_id, Message.recipient_id == me_id)
        )
    ).order_by(Message.sent_at.asc()).all()
    for m in msgs:
        if m.recipient_id == me_id and not m.read_at:
            m.read_at = datetime.utcnow()
    db.session.commit()
    return jsonify([m.public() for m in msgs])

@app.post("/api/messages")
@jwt_required()
def message_send():
    d = payload(); msg = require_fields(d, "recipient_id", "body")
    if msg: return error(msg)
    body = d["body"].strip()
    if not body or len(body) > 4000: return error("Message must be 1–4000 characters")
    recipient = db.session.get(User, int(d["recipient_id"]))
    if not recipient or not recipient.active: return error("Recipient not found", 404)
    m = Message(sender_id=int(get_jwt_identity()), recipient_id=recipient.id, body=body)
    db.session.add(m); db.session.commit()
    return jsonify(m.public()), 201

# ------------------------------ Notifications ---------------------------------

@app.get("/api/notifications")
@jwt_required()
def notifications_list():
    role = current_user().role
    rows = Notification.query.filter(or_(Notification.audience == "all",
                                         Notification.audience == role)).order_by(Notification.created_at.desc()).all()
    return jsonify([n.public() for n in rows])

@app.post("/api/notifications")
@roles_required("admin", "teacher")
def notification_create():
    d = payload(); msg = require_fields(d, "title", "body")
    if msg: return error(msg)
    audience = d.get("audience", "all")
    if audience not in ("all", "student", "teacher"): return error("Invalid audience")
    n = Notification(title=d["title"], body=d["body"], audience=audience,
                     created_by=int(get_jwt_identity()))
    db.session.add(n); db.session.commit()
    return jsonify(n.public()), 201

# ------------------------------ Reports ----------------------------------------

@app.get("/api/reports/students.csv")
@roles_required("admin", "teacher")
def student_report():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Roll Number", "Name", "Email", "Phone", "Course", "Semester"])
    for s in Student.query.all():
        writer.writerow([s.roll_no, s.user.name if s.user else "", s.user.email if s.user else "",
                         s.phone or "", s.course.name if s.course else "", s.semester or ""])
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=students.csv"})

# ------------------------------ Bootstrap --------------------------------------

def create_admin():
    with app.app_context():
        db.create_all()
        email = "admin@example.com"
        if not User.query.filter_by(email=email).first():
            u = User(name="System Administrator", email=email,
                     password_hash=generate_password_hash("ChangeMe123!"), role="admin")
            db.session.add(u); db.session.commit()
            print("Created admin: admin@example.com / ChangeMe123!")
        else:
            print("Admin already exists.")

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    if "--create-admin" in sys.argv:
        create_admin()
    else:
        app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=os.getenv("FLASK_ENV") == "development")
