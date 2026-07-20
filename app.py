# app.py - 宠物健康管理SaaS系统 主程序
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import re
import config

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = config.SQLALCHEMY_DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = config.SQLALCHEMY_TRACK_MODIFICATIONS
app.config['SECRET_KEY'] = config.SECRET_KEY
# 连接池配置：每次使用前 ping 一下确保连接有效，避免 MySQL 超时断开
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_pre_ping': True,
    'pool_recycle': 3600,
}

db = SQLAlchemy(app)

# ============================================
# 数据模型（Model）
# ============================================

class User(db.Model):
    __tablename__ = 't_user'
    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), default='user')
    license_no = db.Column(db.String(50))
    email = db.Column(db.String(100), unique=True)
    phone = db.Column(db.String(20))
    create_time = db.Column(db.DateTime, default=datetime.now)
    pets = db.relationship('Pet', backref='owner', lazy=True)

class Pet(db.Model):
    __tablename__ = 't_pet'
    pet_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('t_user.user_id', ondelete='CASCADE'), nullable=False)
    pet_name = db.Column(db.String(50), nullable=False)
    species = db.Column(db.String(20), nullable=False)
    breed = db.Column(db.String(50))
    age = db.Column(db.Integer)
    birth_date = db.Column(db.Date)
    gender = db.Column(db.String(4))
    weight = db.Column(db.Numeric(5, 2))
    create_time = db.Column(db.DateTime, default=datetime.now)
    medical_records = db.relationship('MedicalRecord', backref='pet', lazy=True,
                                       cascade='all, delete-orphan')
    reminders = db.relationship('Reminder', backref='pet', lazy=True,
                                 cascade='all, delete-orphan')
    consultations = db.relationship('Consultation', backref='pet', lazy=True,
                                     cascade='all, delete-orphan')

    def age_display(self):
        """根据出生日期计算年龄显示文本"""
        if not self.birth_date:
            return str(self.age) + '岁' if self.age else '-'
        today = date.today()
        years = today.year - self.birth_date.year
        months = today.month - self.birth_date.month
        if months < 0:
            years -= 1
            months += 12
        if years > 0:
            return f'{years}岁{months}个月'
        else:
            return f'{months}个月'

class MedicalRecord(db.Model):
    __tablename__ = 't_medical_record'
    record_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    pet_id = db.Column(db.Integer, db.ForeignKey('t_pet.pet_id', ondelete='CASCADE'), nullable=False)
    consultation_id = db.Column(db.Integer, db.ForeignKey('t_consultation.consultation_id', ondelete='SET NULL'), nullable=True)
    diagnosis = db.Column(db.Text)
    treatment = db.Column(db.Text)
    visit_date = db.Column(db.Date, nullable=False)
    vet_name = db.Column(db.String(50))
    create_time = db.Column(db.DateTime, default=datetime.now)

class Reminder(db.Model):
    __tablename__ = 't_reminder'
    reminder_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    pet_id = db.Column(db.Integer, db.ForeignKey('t_pet.pet_id', ondelete='CASCADE'), nullable=False)
    reminder_type = db.Column(db.String(20), nullable=False)
    reminder_time = db.Column(db.DateTime, nullable=False)
    description = db.Column(db.String(255))
    is_completed = db.Column(db.Boolean, default=False)
    create_time = db.Column(db.DateTime, default=datetime.now)

class Consultation(db.Model):
    __tablename__ = 't_consultation'
    consultation_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    pet_id = db.Column(db.Integer, db.ForeignKey('t_pet.pet_id', ondelete='CASCADE'), nullable=False)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text)
    status = db.Column(db.String(10), default='pending')
    ask_time = db.Column(db.DateTime, default=datetime.now)
    reply_time = db.Column(db.DateTime)


# ============================================
# 登录验证装饰器
# ============================================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('请先登录', 'warning')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def vet_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('请先登录', 'warning')
            return redirect(url_for('index'))
        if session.get('role') != 'vet':
            flash('仅兽医可访问此页面', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# ============================================
# 路由（Route）
# ============================================

# ---- 首页 / 登录 ----
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.user_id
            session['username'] = user.username
            session['role'] = user.role
            flash('登录成功！', 'success')
            if user.role == 'vet':
                return redirect(url_for('vet_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash('用户名或密码错误', 'danger')
    return render_template('index.html')

# ---- 注册 ----
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role', 'user')
        license_no = request.form.get('license_no', '').strip() if role == 'vet' else None
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()

        if not email or not phone:
            flash('邮箱和手机号均为必填项', 'danger')
            return redirect(url_for('register'))
        if User.query.filter_by(username=username).first():
            flash('用户名已存在', 'danger')
            return redirect(url_for('register'))
        if User.query.filter_by(email=email).first():
            flash('邮箱已被注册', 'danger')
            return redirect(url_for('register'))
        # 兽医需填写执业证书编号并校验格式
        if role == 'vet':
            if not license_no:
                flash('兽医注册请填写执业证书编号', 'danger')
                return redirect(url_for('register'))
            if not re.match(r'^[A-Z]\d{2,4}证字第\d+号$', license_no):
                flash('执业证书编号格式不正确，如：A012021证字第1234号', 'danger')
                return redirect(url_for('register'))
        new_user = User(
            username=username,
            password=generate_password_hash(password),
            role=role,
            license_no=license_no,
            email=email,
            phone=phone
        )
        db.session.add(new_user)
        db.session.commit()
        role_name = '兽医' if role == 'vet' else '宠物主人'
        flash(f'{role_name}注册成功，请登录', 'success')
        return redirect(url_for('index'))
    return render_template('register.html')

# ---- 退出登录 ----
@app.route('/logout')
def logout():
    session.clear()
    flash('已退出登录', 'info')
    return redirect(url_for('index'))

# ---- 忘记密码 ----
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        user = User.query.filter_by(email=email, phone=phone).first()
        if not user:
            flash('邮箱或手机号不匹配', 'danger')
            return redirect(url_for('forgot_password'))
        session['reset_user_id'] = user.user_id
        return redirect(url_for('reset_password'))
    return render_template('forgot_password.html')

# ---- 重置密码 ----
@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    user_id = session.get('reset_user_id')
    if not user_id:
        flash('请先验证身份', 'warning')
        return redirect(url_for('forgot_password'))
    user = User.query.get(user_id)
    if not user:
        session.pop('reset_user_id', None)
        flash('用户不存在', 'danger')
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        if not password or len(password) < 4:
            flash('密码至少4位', 'danger')
            return redirect(url_for('reset_password'))
        if password != confirm:
            flash('两次密码不一致', 'danger')
            return redirect(url_for('reset_password'))
        user.password = generate_password_hash(password)
        db.session.commit()
        session.pop('reset_user_id', None)
        flash('密码重置成功，请登录', 'success')
        return redirect(url_for('index'))

    return render_template('reset_password.html', username=user.username)

# ---- 仪表盘 ----
@app.route('/dashboard')
@login_required
def dashboard():
    if session.get('role') == 'vet':
        return redirect(url_for('vet_dashboard'))
    user_id = session['user_id']
    pet_count = Pet.query.filter_by(user_id=user_id).count()
    due_reminders = Reminder.query.join(Pet).filter(
        Pet.user_id == user_id,
        Reminder.is_completed == False,
        db.func.date(Reminder.reminder_time) <= date.today()
    ).count()
    pending_consultations = Consultation.query.join(Pet).filter(
        Pet.user_id == user_id,
        Consultation.status == 'pending'
    ).count()
    recent_reminders = Reminder.query.join(Pet).filter(
        Pet.user_id == user_id
    ).order_by(Reminder.reminder_time.desc()).limit(5).all()
    recent_consultations = Consultation.query.join(Pet).filter(
        Pet.user_id == user_id
    ).order_by(Consultation.ask_time.desc()).limit(5).all()
    my_pets = Pet.query.filter_by(user_id=user_id).all()
    return render_template('dashboard.html',
                           pet_count=pet_count,
                           due_reminders=due_reminders,
                           pending_consultations=pending_consultations,
                           recent_reminders=recent_reminders,
                           recent_consultations=recent_consultations,
                           my_pets=my_pets)

# ---- 宠物列表 ----
@app.route('/pets')
@login_required
def pet_list():
    pets = Pet.query.filter_by(user_id=session['user_id']).all()
    return render_template('pets.html', pets=pets)

# ---- 添加宠物 ----
@app.route('/pet/add', methods=['GET', 'POST'])
@login_required
def pet_add():
    if request.method == 'POST':
        birth_str = request.form.get('birth_date')

        pet = Pet(
            user_id=session['user_id'],
            pet_name=request.form.get('pet_name'),
            species=request.form.get('species'),
            breed=request.form.get('breed') or None,
            birth_date=datetime.strptime(birth_str, '%Y-%m-%d').date() if birth_str else None,
            gender=request.form.get('gender') or None,
            weight=float(request.form.get('weight', 0)) if request.form.get('weight') else None
        )
        db.session.add(pet)
        db.session.commit()
        flash('宠物添加成功！', 'success')
        return redirect(url_for('pet_list'))
    return render_template('pet_form.html', pet=None)

# ---- 编辑宠物 ----
@app.route('/pet/<int:pet_id>/edit', methods=['GET', 'POST'])
@login_required
def pet_edit(pet_id):
    pet = Pet.query.get_or_404(pet_id)
    if pet.user_id != session['user_id']:
        flash('无权访问', 'danger')
        return redirect(url_for('pet_list'))
    if request.method == 'POST':
        birth_str = request.form.get('birth_date')
        pet.pet_name = request.form.get('pet_name')
        pet.species = request.form.get('species')
        pet.breed = request.form.get('breed') or None
        pet.birth_date = datetime.strptime(birth_str, '%Y-%m-%d').date() if birth_str else None
        pet.gender = request.form.get('gender') or None
        pet.weight = float(request.form.get('weight', 0)) if request.form.get('weight') else None
        db.session.commit()
        flash('宠物信息更新成功！', 'success')
        return redirect(url_for('pet_detail', pet_id=pet_id))
    return render_template('pet_form.html', pet=pet)

# ---- 删除宠物 ----
@app.route('/pet/<int:pet_id>/delete', methods=['POST'])
@login_required
def pet_delete(pet_id):
    pet = Pet.query.get_or_404(pet_id)
    if pet.user_id != session['user_id']:
        flash('无权操作', 'danger')
        return redirect(url_for('pet_list'))
    db.session.delete(pet)
    db.session.commit()
    flash('宠物已删除', 'info')
    return redirect(url_for('pet_list'))

# ---- 宠物详情（含病历） ----
@app.route('/pet/<int:pet_id>')
@login_required
def pet_detail(pet_id):
    pet = Pet.query.get_or_404(pet_id)
    if pet.user_id != session['user_id']:
        flash('无权访问', 'danger')
        return redirect(url_for('pet_list'))
    records = MedicalRecord.query.filter_by(pet_id=pet_id)\
        .order_by(MedicalRecord.visit_date.desc()).all()
    return render_template('pet_detail.html', pet=pet, records=records)

# ---- 添加病历 ----
@app.route('/pet/<int:pet_id>/record/add', methods=['GET', 'POST'])
@login_required
def record_add(pet_id):
    pet = Pet.query.get_or_404(pet_id)
    if pet.user_id != session['user_id']:
        flash('无权访问', 'danger')
        return redirect(url_for('pet_list'))
    if request.method == 'POST':
        record = MedicalRecord(
            pet_id=pet_id,
            diagnosis=request.form.get('diagnosis') or None,
            treatment=request.form.get('treatment') or None,
            visit_date=datetime.strptime(request.form.get('visit_date'), '%Y-%m-%d').date(),
            vet_name=request.form.get('vet_name') or None
        )
        db.session.add(record)
        db.session.commit()
        flash('病历添加成功！', 'success')
        return redirect(url_for('pet_detail', pet_id=pet_id))
    return render_template('record_form.html', pet=pet)

# ---- 删除病历 ----
@app.route('/pet/<int:pet_id>/record/<int:record_id>/delete', methods=['POST'])
@login_required
def record_delete(pet_id, record_id):
    record = MedicalRecord.query.get_or_404(record_id)

    # 校验病历确实属于该宠物
    if record.pet_id != pet_id:
        flash('病历不属于该宠物', 'danger')
        return redirect(request.referrer or url_for('dashboard'))

    pet = Pet.query.get_or_404(pet_id)
    is_owner = pet.user_id == session['user_id']
    is_own_record = session.get('role') == 'vet' and record.vet_name == session.get('username')

    if not (is_owner or is_own_record):
        flash('无权删除此病历', 'danger')
        return redirect(request.referrer or url_for('dashboard'))

    db.session.delete(record)
    db.session.commit()
    flash('病历已删除', 'info')

    # 回到来源页面（兽医回到回复页，主人回到宠物详情）
    if request.referrer:
        return redirect(request.referrer)
    if session.get('role') == 'vet':
        return redirect(url_for('vet_dashboard'))
    return redirect(url_for('pet_detail', pet_id=pet_id))

# ---- 提醒列表 ----
@app.route('/reminders')
@login_required
def reminder_list():
    reminders = Reminder.query.join(Pet).filter(
        Pet.user_id == session['user_id']
    ).order_by(Reminder.is_completed.asc(), Reminder.reminder_time.desc()).all()
    return render_template('reminders.html', reminders=reminders)

# ---- 添加提醒 ----
@app.route('/reminder/add', methods=['GET', 'POST'])
@login_required
def reminder_add():
    pets = Pet.query.filter_by(user_id=session['user_id']).all()
    if request.method == 'POST':
        reminder = Reminder(
            pet_id=int(request.form.get('pet_id')),
            reminder_type=request.form.get('reminder_type'),
            reminder_time=datetime.strptime(request.form.get('reminder_time'), '%Y-%m-%dT%H:%M'),
            description=request.form.get('description') or None
        )
        db.session.add(reminder)
        db.session.commit()
        flash('提醒添加成功！', 'success')
        return redirect(url_for('reminder_list'))
    return render_template('reminder_form.html', pets=pets)

# ---- 切换提醒状态 ----
@app.route('/reminder/<int:reminder_id>/toggle')
@login_required
def reminder_toggle(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    pet = Pet.query.get(reminder.pet_id)
    if pet.user_id != session['user_id']:
        flash('无权操作', 'danger')
        return redirect(url_for('reminder_list'))
    reminder.is_completed = not reminder.is_completed
    db.session.commit()
    return redirect(url_for('reminder_list'))

# ---- 删除提醒 ----
@app.route('/reminder/<int:reminder_id>/delete', methods=['POST'])
@login_required
def reminder_delete(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    pet = Pet.query.get(reminder.pet_id)
    if pet.user_id != session['user_id']:
        flash('无权操作', 'danger')
        return redirect(url_for('reminder_list'))
    db.session.delete(reminder)
    db.session.commit()
    flash('提醒已删除', 'info')
    return redirect(url_for('reminder_list'))

# ---- 问诊列表 ----
@app.route('/consultations')
@login_required
def consultation_list():
    consultations = Consultation.query.join(Pet).filter(
        Pet.user_id == session['user_id']
    ).order_by(Consultation.ask_time.desc()).all()
    return render_template('consultations.html', consultations=consultations)

# ---- 问诊详情 ----
@app.route('/consultation/<int:consultation_id>')
@login_required
def consultation_detail(consultation_id):
    c = Consultation.query.get_or_404(consultation_id)
    pet = c.pet
    if pet.user_id != session['user_id']:
        flash('无权访问', 'danger')
        return redirect(url_for('consultation_list'))
    return render_template('consultation_detail.html', c=c, pet=pet)

# ---- 提交问诊 ----
@app.route('/consultation/add', methods=['GET', 'POST'])
@login_required
def consultation_add():
    pets = Pet.query.filter_by(user_id=session['user_id']).all()
    if request.method == 'POST':
        consultation = Consultation(
            pet_id=int(request.form.get('pet_id')),
            question=request.form.get('question')
        )
        db.session.add(consultation)
        db.session.commit()
        flash('问诊提交成功，请等待兽医回复', 'success')
        return redirect(url_for('consultation_list'))
    return render_template('consultation_form.html', pets=pets)

# ---- 删除问诊 ----
@app.route('/consultation/<int:consultation_id>/delete', methods=['POST'])
@login_required
def consultation_delete(consultation_id):
    c = Consultation.query.get_or_404(consultation_id)
    pet = c.pet
    if pet.user_id != session['user_id']:
        flash('无权删除此问诊', 'danger')
        return redirect(url_for('consultation_list'))
    db.session.delete(c)
    db.session.commit()
    flash('问诊已删除', 'info')
    return redirect(url_for('consultation_list'))

# ---- 个人中心 ----
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = User.query.get(session['user_id'])
    if request.method == 'POST':
        new_username = request.form.get('username', '').strip()
        if new_username and new_username != user.username:
            if User.query.filter_by(username=new_username).first():
                flash('用户名已存在', 'danger')
                return redirect(url_for('profile'))
            user.username = new_username
            session['username'] = new_username
        user.email = request.form.get('email') or None
        user.phone = request.form.get('phone') or None
        db.session.commit()
        flash('个人信息更新成功', 'success')
        return redirect(url_for('profile'))
    return render_template('profile.html', user=user)


# ---- 兽医仪表盘 ----
@app.route('/vet/dashboard')
@vet_required
def vet_dashboard():
    pending = Consultation.query.filter_by(status='pending')\
        .order_by(Consultation.ask_time.desc()).all()
    replied = Consultation.query.filter(Consultation.status != 'pending')\
        .order_by(Consultation.reply_time.desc()).limit(20).all()
    return render_template('vet_dashboard.html', pending=pending, replied=replied)

# ---- 兽医回复问诊 ----
@app.route('/vet/reply/<int:consultation_id>', methods=['GET', 'POST'])
@vet_required
def vet_reply(consultation_id):
    c = Consultation.query.get_or_404(consultation_id)
    pet = c.pet
    owner = pet.owner

    # 从合并的 answer 字段拆出诊断和治疗方案（用于编辑时预填）
    def parse_answer(answer):
        if not answer:
            return '', ''
        if '【治疗方案】' in answer:
            parts = answer.split('【治疗方案】', 1)
            diag = parts[0].replace('【诊断】', '').strip()
            treat = parts[1].strip()
            return diag, treat
        # 旧格式：整个 answer 当诊断
        return answer.strip(), ''

    # 该宠物的历史病历（按就诊日期倒序）
    history_records = MedicalRecord.query.filter_by(pet_id=c.pet_id)\
        .order_by(MedicalRecord.visit_date.desc()).all()

    if request.method == 'POST':
        is_first_reply = c.answer is None
        diagnosis = request.form.get('diagnosis', '').strip()
        treatment = request.form.get('treatment', '').strip() or None

        # 合并存入 answer 字段（兼容旧版展示）
        c.answer = f"【诊断】{diagnosis}"
        if treatment:
            c.answer += f"\n【治疗方案】{treatment}"
        c.status = 'replied'
        c.reply_time = datetime.now()

        # 首次回复：自动创建病历  |  编辑回复：联动更新已关联的病历
        if is_first_reply:
            record = MedicalRecord(
                pet_id=c.pet_id,
                consultation_id=c.consultation_id,
                diagnosis=diagnosis,
                treatment=treatment,
                visit_date=date.today(),
                vet_name=session.get('username')
            )
            db.session.add(record)
        else:
            linked_record = MedicalRecord.query.filter_by(consultation_id=c.consultation_id).first()
            if linked_record:
                linked_record.diagnosis = diagnosis
                linked_record.treatment = treatment
            else:
                record = MedicalRecord(
                    pet_id=c.pet_id,
                    consultation_id=c.consultation_id,
                    diagnosis=diagnosis,
                    treatment=treatment,
                    visit_date=date.today(),
                    vet_name=session.get('username')
                )
                db.session.add(record)

        db.session.commit()
        flash('回复成功！', 'success')
        return redirect(url_for('vet_dashboard'))

    prefill_diagnosis, prefill_treatment = parse_answer(c.answer)
    return render_template('vet_reply.html',
                           c=c, pet=pet, owner=owner,
                           prefill_diagnosis=prefill_diagnosis,
                           prefill_treatment=prefill_treatment,
                           history_records=history_records)

# ---- 兽医查看所有宠物 ----
@app.route('/vet/pets')
@vet_required
def vet_all_pets():
    pets = Pet.query.join(User).order_by(Pet.create_time.desc()).all()
    return render_template('vet_pets.html', pets=pets)


# ============================================
# 程序入口
# ============================================

if __name__ == '__main__':
    app.run(debug=True, port=5000)
