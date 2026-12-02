"""TaskFlow AI - local-first multi-user task planner."""
from datetime import date, datetime, timedelta
import calendar as calendar_module, csv, io, json, os, secrets, hashlib, sqlite3
from functools import wraps
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for, session, g, abort
from werkzeug.security import generate_password_hash, check_password_hash
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE_DIRECTORY=os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH=os.path.join(BASE_DIRECTORY,'data','taskflow.db')
SECRET_FILE=os.path.join(BASE_DIRECTORY,'data','.secret_key')
os.makedirs(os.path.dirname(DATABASE_PATH),exist_ok=True)
if os.environ.get('TASKFLOW_SECRET_KEY'):
    SECRET_KEY=os.environ['TASKFLOW_SECRET_KEY']
else:
    if not os.path.exists(SECRET_FILE):
        with open(SECRET_FILE,'w',encoding='utf-8') as f: f.write(secrets.token_hex(32))
    with open(SECRET_FILE,encoding='utf-8') as f: SECRET_KEY=f.read().strip()
app=Flask(__name__); app.secret_key=SECRET_KEY; app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax')
STATUSES=('To Do','In Progress','Done'); PRIORITIES=('Low','Medium','High'); COLORS=('#8b7cff','#43c6ac','#ffb86b','#ff6b8a','#63a4ff')

def db():
    conn=sqlite3.connect(DATABASE_PATH); conn.row_factory=sqlite3.Row; conn.execute('PRAGMA foreign_keys=ON'); return conn

def init_db():
    with db() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,first_name TEXT NOT NULL,last_name TEXT NOT NULL,email TEXT NOT NULL COLLATE NOCASE UNIQUE,password_hash TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS user_profiles(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL UNIQUE,phone TEXT DEFAULT '',bio TEXT DEFAULT '',profile_picture TEXT DEFAULT '',FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS password_resets(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,token_hash TEXT NOT NULL UNIQUE,expires_at TEXT NOT NULL,used_at TEXT,created_at TEXT NOT NULL,FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,name TEXT NOT NULL,color TEXT NOT NULL DEFAULT '#8b7cff',created_at TEXT NOT NULL,FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,title TEXT NOT NULL,description TEXT DEFAULT '',project_id INTEGER,category TEXT NOT NULL DEFAULT 'General',priority TEXT NOT NULL DEFAULT 'Medium',status TEXT NOT NULL DEFAULT 'To Do',due_date TEXT NOT NULL,estimated_hours REAL NOT NULL DEFAULT 1,progress INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL,completed_at TEXT,depends_on_id INTEGER,FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE SET NULL,FOREIGN KEY(depends_on_id) REFERENCES tasks(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,task_id INTEGER,kind TEXT NOT NULL,message TEXT NOT NULL,created_at TEXT NOT NULL,read_at TEXT,dedupe_key TEXT NOT NULL UNIQUE,FOREIGN KEY(task_id) REFERENCES tasks(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS recurring_tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,task_id INTEGER NOT NULL,frequency TEXT NOT NULL,interval_value INTEGER NOT NULL DEFAULT 1,next_due_date TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL,FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,FOREIGN KEY(task_id) REFERENCES tasks(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY,applied_at TEXT NOT NULL);
        ''')
        # Upgrade a previous single-user database without exposing its records to new accounts.
        for table in ('projects','tasks'):
            cols={r['name'] for r in c.execute(f'PRAGMA table_info({table})')}
            if 'user_id' not in cols: c.execute(f'ALTER TABLE {table} ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE')
        # Old test rows with NULL owners are intentionally inaccessible and can be cleared safely.
        c.execute('DELETE FROM notifications WHERE task_id IN (SELECT id FROM tasks WHERE user_id IS NULL)')
        c.execute('DELETE FROM tasks WHERE user_id IS NULL'); c.execute('DELETE FROM projects WHERE user_id IS NULL')
        c.execute('INSERT OR IGNORE INTO schema_migrations(version,applied_at) VALUES(1,?)',(datetime.now().isoformat(timespec='seconds'),))

def login_required(fn):
    @wraps(fn)
    def wrapped(*a,**kw):
        if not session.get('user_id'):
            flash('Please log in to continue.','error'); return redirect(url_for('login'))
        return fn(*a,**kw)
    return wrapped

@app.before_request
def load_user():
    g.user=None
    if session.get('user_id'):
        with db() as c: g.user=c.execute('SELECT id,first_name,last_name,email FROM users WHERE id=?',(session['user_id'],)).fetchone()
        if not g.user: session.clear()

@app.context_processor
def inject_globals():
    count=0
    if g.get('user'):
        refresh_notifications()
        with db() as c: count=c.execute('SELECT COUNT(*) FROM notifications n JOIN tasks t ON t.id=n.task_id WHERE t.user_id=? AND n.read_at IS NULL',(g.user['id'],)).fetchone()[0]
    return {'current_user':g.get('user'),'unread_notifications':count}

def synthetic_dataset():
    rows=[]; labels=[]
    for d in range(-7,22):
      for p in (1,2,3):
       for h in (.5,1,2,4,8,12,20):
        for progress in (0,10,25,50,75,90,100):
         score=(2.3 if d<0 else 0)+(1 if d<=1 else 0)+max(h-max(d,0)*2,0)/5+(100-progress)/35-p*.48-max(d,0)*.08
         rows.append([d,p,h,progress]); labels.append(int(score>2.3))
    return rows,labels

def build_model():
    X,y=synthetic_dataset(); xt,xv,yt,yv=train_test_split(X,y,test_size=.25,random_state=42,stratify=y)
    model=Pipeline([('scale',StandardScaler()),('classifier',LogisticRegression(random_state=42,max_iter=1000,class_weight='balanced'))]); model.fit(xt,yt); pred=model.predict(xv); prob=model.predict_proba(xv)[:,1]
    cm=confusion_matrix(yv,pred,labels=[0,1]); metrics={'dataset_type':'Synthetic / rule-labelled demonstration data','records':len(X),'train_records':len(xt),'test_records':len(xv),'accuracy':round(accuracy_score(yv,pred),3),'precision':round(precision_score(yv,pred,zero_division=0),3),'recall':round(recall_score(yv,pred,zero_division=0),3),'f1':round(f1_score(yv,pred,zero_division=0),3),'roc_auc':round(roc_auc_score(yv,prob),3),'confusion_matrix':cm.tolist(),'class_distribution':{'not_late':int(sum(v==0 for v in y)),'late':int(sum(v==1 for v in y))},'interpretation':'These scores measure reproduction of the synthetic labelling rule, not real-world task prediction.'}
    return model,metrics
MODEL,MODEL_METRICS=build_model()

def task_rows(where='',params=(),order='t.due_date ASC,t.id DESC'):
    uid=session['user_id']
    clause=('WHERE t.user_id=? AND '+where[6:] if where.upper().startswith('WHERE ') else 'WHERE t.user_id=?'+((' AND '+where[7:]) if where.upper().startswith(' AND ') else ''))
    with db() as c: return c.execute(f'''SELECT t.*,p.name project_name,p.color project_color,dep.title dependency_title,dep.status dependency_status FROM tasks t LEFT JOIN projects p ON p.id=t.project_id LEFT JOIN tasks dep ON dep.id=t.depends_on_id {clause} ORDER BY {order}''',(uid,*params)).fetchall()
def deadline_label(t):
    if t['status']=='Done': return 'Completed'
    days=(date.fromisoformat(t['due_date'])-date.today()).days
    return f'{abs(days)} day(s) overdue' if days<0 else 'Due today' if days==0 else 'Due tomorrow' if days==1 else f'{days} days left'
def decorate(row):
    x=dict(row); x['deadline_label']=deadline_label(x); days=(date.fromisoformat(x['due_date'])-date.today()).days; p={'Low':1,'Medium':2,'High':3}.get(x['priority'],2); prob=float(MODEL.predict_proba([[days,p,float(x['estimated_hours']),int(x['progress'])]])[0][1]); x['risk']={'probability':round(prob*100),'label':'High' if prob>=.67 else 'Medium' if prob>=.38 else 'Low'} if x['status']!='Done' else {'probability':0,'label':'Completed'}; x['blocked']=bool(x.get('dependency_title') and x.get('dependency_status')!='Done'); return x

def refresh_notifications():
    if not session.get('user_id'): return
    today=date.today()
    with db() as c:
        rows=c.execute("SELECT id,title,due_date FROM tasks WHERE user_id=? AND status!='Done'",(session['user_id'],)).fetchall()
        for r in rows:
            due=date.fromisoformat(r['due_date'])
            if due<today: kind,key,msg='overdue',f"overdue:{r['id']}:{today}",f"'{r['title']}' is overdue (deadline {due})."
            elif due<=today+timedelta(days=3): kind,key,msg='upcoming',f"upcoming:{r['id']}:{due}",f"'{r['title']}' is due {('today' if due==today else 'on '+due.isoformat())}."
            else: continue
            c.execute('INSERT OR IGNORE INTO notifications(task_id,kind,message,created_at,dedupe_key) VALUES(?,?,?,?,?)',(r['id'],kind,msg,datetime.now().isoformat(timespec='seconds'),key))

@app.route('/register',methods=['GET','POST'])
def register():
    if session.get('user_id'): return redirect(url_for('dashboard'))
    if request.method=='POST':
        first=request.form.get('first_name','').strip(); last=request.form.get('last_name','').strip(); email=request.form.get('email','').strip().lower(); pw=request.form.get('password',''); confirm=request.form.get('confirm_password','')
        if not first or not last or '@' not in email: flash('Enter your first name, last name and a valid email.','error')
        elif len(pw)<8 or not any(x.isalpha() for x in pw) or not any(x.isdigit() for x in pw): flash('Password must be at least 8 characters and contain letters and numbers.','error')
        elif pw!=confirm: flash('Passwords do not match.','error')
        else:
            now=datetime.now().isoformat(timespec='seconds')
            try:
                with db() as c:
                    cur=c.execute('INSERT INTO users(first_name,last_name,email,password_hash,created_at,updated_at) VALUES(?,?,?,?,?,?)',(first,last,email,generate_password_hash(pw),now,now)); uid=cur.lastrowid
                    c.execute('INSERT INTO user_profiles(user_id) VALUES(?)',(uid,))
                flash('Account created successfully! Please log in using your email and password.','success'); return redirect(url_for('login'))
            except sqlite3.IntegrityError: flash('An account with this email already exists. Please log in.','error')
    return render_template('auth.html',mode='register')

@app.route('/login',methods=['GET','POST'])
def login():
    if session.get('user_id'): return redirect(url_for('dashboard'))
    if request.method=='POST':
        email=request.form.get('email','').strip().lower(); pw=request.form.get('password','')
        with db() as c: user=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
        if user and check_password_hash(user['password_hash'],pw): session.clear(); session['user_id']=user['id']; flash('Welcome back!','success'); return redirect(url_for('dashboard'))
        flash('Email or password is incorrect.','error')
    return render_template('auth.html',mode='login')

@app.route('/logout',methods=['POST'])
def logout(): session.clear(); flash('You have been logged out.','success'); return redirect(url_for('login'))

@app.route('/forgot-password',methods=['GET','POST'])
def forgot_password():
    reset_url=None
    if request.method=='POST':
        email=request.form.get('email','').strip().lower()
        with db() as c: user=c.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone()
        if user:
            token=secrets.token_urlsafe(32); now=datetime.now(); digest=hashlib.sha256(token.encode()).hexdigest()
            with db() as c:
                c.execute('UPDATE password_resets SET used_at=? WHERE user_id=? AND used_at IS NULL',(now.isoformat(),user['id']))
                c.execute('INSERT INTO password_resets(user_id,token_hash,expires_at,created_at) VALUES(?,?,?,?)',(user['id'],digest,(now+timedelta(minutes=15)).isoformat(),now.isoformat()))
            reset_url=url_for('reset_password',token=token,_external=True)
        flash('If the account exists, a local reset link has been generated below. It expires in 15 minutes and works once.','success')
    return render_template('auth.html',mode='forgot',reset_url=reset_url)

@app.route('/reset-password/<token>',methods=['GET','POST'])
def reset_password(token):
    digest=hashlib.sha256(token.encode()).hexdigest(); now=datetime.now().isoformat()
    with db() as c: record=c.execute('SELECT * FROM password_resets WHERE token_hash=? AND used_at IS NULL AND expires_at>?',(digest,now)).fetchone()
    if not record: flash('This reset link is invalid, expired or already used. Request a new one.','error'); return redirect(url_for('forgot_password'))
    if request.method=='POST':
        pw=request.form.get('password',''); confirm=request.form.get('confirm_password','')
        if len(pw)<8 or not any(x.isalpha() for x in pw) or not any(x.isdigit() for x in pw): flash('Password must be at least 8 characters and contain letters and numbers.','error')
        elif pw!=confirm: flash('Passwords do not match.','error')
        else:
            with db() as c: c.execute('UPDATE users SET password_hash=?,updated_at=? WHERE id=?',(generate_password_hash(pw),now,record['user_id'])); c.execute('UPDATE password_resets SET used_at=? WHERE id=?',(now,record['id']))
            flash('Password reset successfully. Please log in.','success'); return redirect(url_for('login'))
    return render_template('auth.html',mode='reset')

@app.route('/profile',methods=['GET','POST'])
@login_required
def profile():
    with db() as c:
        if request.method=='POST':
            first=request.form.get('first_name','').strip(); last=request.form.get('last_name','').strip(); phone=request.form.get('phone','').strip(); bio=request.form.get('bio','').strip()
            if not first or not last: flash('First and last name are required.','error')
            else:
                c.execute('UPDATE users SET first_name=?,last_name=?,updated_at=? WHERE id=?',(first,last,datetime.now().isoformat(),g.user['id'])); c.execute('UPDATE user_profiles SET phone=?,bio=? WHERE user_id=?',(phone,bio,g.user['id'])); flash('Profile updated.','success')
        user=c.execute('SELECT u.*,p.phone,p.bio FROM users u LEFT JOIN user_profiles p ON p.user_id=u.id WHERE u.id=?',(g.user['id'],)).fetchone()
    return render_template('profile.html',user=user)

@app.route('/change-password',methods=['POST'])
@login_required
def change_password():
    old=request.form.get('current_password',''); new=request.form.get('new_password',''); confirm=request.form.get('confirm_password','')
    with db() as c: user=c.execute('SELECT password_hash FROM users WHERE id=?',(g.user['id'],)).fetchone()
    if not check_password_hash(user['password_hash'],old): flash('Current password is incorrect.','error')
    elif len(new)<8 or not any(x.isalpha() for x in new) or not any(x.isdigit() for x in new): flash('New password must be at least 8 characters and contain letters and numbers.','error')
    elif new!=confirm: flash('New passwords do not match.','error')
    else:
        with db() as c: c.execute('UPDATE users SET password_hash=?,updated_at=? WHERE id=?',(generate_password_hash(new),datetime.now().isoformat(),g.user['id']))
        flash('Password changed successfully.','success')
    return redirect(url_for('profile'))

@app.route('/')
@login_required
def dashboard():
    tasks=[decorate(r) for r in task_rows(order="CASE t.status WHEN 'In Progress' THEN 0 WHEN 'To Do' THEN 1 ELSE 2 END,t.due_date ASC")]
    with db() as c: projects=c.execute('SELECT p.*,COUNT(t.id) task_count,COALESCE(AVG(t.progress),0) average_progress FROM projects p LEFT JOIN tasks t ON t.project_id=p.id WHERE p.user_id=? GROUP BY p.id ORDER BY p.id',(g.user['id'],)).fetchall()
    total=len(tasks); completed=sum(t['status']=='Done' for t in tasks); overdue=sum(t['status']!='Done' and t['due_date']<date.today().isoformat() for t in tasks); progress=round(sum(t['progress'] for t in tasks)/total) if total else 0
    chart={'statusLabels':list(STATUSES),'statusValues':[sum(t['status']==s for t in tasks) for s in STATUSES]}
    return render_template('dashboard.html',tasks=tasks[:6],projects=projects,total_tasks=total,completed_tasks=completed,active_tasks=total-completed,overdue_tasks=overdue,overall_progress=progress,chart_data=json.dumps(chart),today=date.today().isoformat())

@app.route('/tasks')
@login_required
def task_list():
    search=request.args.get('search','').strip(); status=request.args.get('status','').strip(); priority=request.args.get('priority','').strip(); clauses=[]; args=[]
    if search: clauses.append('(t.title LIKE ? OR t.description LIKE ? OR t.category LIKE ?)'); args += [f'%{search}%']*3
    if status in STATUSES: clauses.append('t.status=?'); args.append(status)
    if priority in PRIORITIES: clauses.append('t.priority=?'); args.append(priority)
    where=('WHERE '+' AND '.join(clauses)) if clauses else ''
    tasks=[decorate(r) for r in task_rows(where,args,"CASE t.status WHEN 'In Progress' THEN 0 WHEN 'To Do' THEN 1 ELSE 2 END,t.due_date ASC")]
    with db() as c: projects=c.execute('SELECT id,name FROM projects WHERE user_id=? ORDER BY name',(g.user['id'],)).fetchall(); deps=c.execute('SELECT id,title,status FROM tasks WHERE user_id=? ORDER BY due_date,id',(g.user['id'],)).fetchall()
    return render_template('tasks.html',tasks=tasks,projects=projects,possible_dependencies=deps,search_text=search,selected_status=status,selected_priority=priority,today=date.today().isoformat())

def validate_dependency(c,dep_id,new_id=None):
    if not dep_id:return None
    if dep_id==new_id: raise ValueError('A task cannot depend on itself.')
    row=c.execute('SELECT id FROM tasks WHERE id=? AND user_id=?',(dep_id,g.user['id'])).fetchone()
    if not row: raise ValueError('Selected prerequisite task does not exist in your workspace.')
    cursor=dep_id; seen=set()
    while cursor:
        if cursor==new_id: raise ValueError('This dependency would create a cycle.')
        if cursor in seen: raise ValueError('Existing dependency cycle detected.')
        seen.add(cursor); r=c.execute('SELECT depends_on_id FROM tasks WHERE id=? AND user_id=?',(cursor,g.user['id'])).fetchone(); cursor=r['depends_on_id'] if r else None
    return dep_id

@app.route('/tasks/create',methods=['POST'])
@login_required
def create_task():
    title=request.form.get('title','').strip(); due=request.form.get('due_date','').strip()
    try:
        if not title or not due: raise ValueError('Task title and deadline are required.')
        date.fromisoformat(due); hours=float(request.form.get('estimated_hours',1)); progress=int(request.form.get('progress',0))
        if not .25<=hours<=500 or not 0<=progress<=100: raise ValueError('Check estimated hours and progress values.')
        status=request.form.get('status','To Do'); status=status if status in STATUSES else 'To Do'; priority=request.form.get('priority','Medium'); priority=priority if priority in PRIORITIES else 'Medium'
        if status=='Done' or progress==100: status,progress='Done',100
        with db() as c:
            raw=request.form.get('project_id',''); project=int(raw) if raw.isdigit() else None
            if project and not c.execute('SELECT id FROM projects WHERE id=? AND user_id=?',(project,g.user['id'])).fetchone(): project=None
            raw=request.form.get('depends_on_id',''); dep=validate_dependency(c,int(raw) if raw.isdigit() else None)
            if dep and status=='Done' and c.execute('SELECT status FROM tasks WHERE id=?',(dep,)).fetchone()['status']!='Done': raise ValueError('Finish the prerequisite task first.')
            now=datetime.now().isoformat(timespec='seconds'); c.execute('''INSERT INTO tasks(user_id,title,description,project_id,category,priority,status,due_date,estimated_hours,progress,created_at,completed_at,depends_on_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)''',(g.user['id'],title,request.form.get('description','').strip(),project,request.form.get('category','General').strip() or 'General',priority,status,due,hours,progress,now,now if status=='Done' else None,dep))
        flash('Task created. Dependency and deadline checks are active.','success')
    except (ValueError,TypeError) as e: flash(str(e) or 'Please check your task details.','error')
    return redirect(url_for('task_list'))

@app.route('/tasks/<int:task_id>/update',methods=['POST'])
@login_required
def update_task(task_id):
    try: progress=max(0,min(100,int(request.form.get('progress',0))))
    except ValueError: flash('Progress must be a number.','error'); return redirect(url_for('task_list'))
    status=request.form.get('status','To Do'); status=status if status in STATUSES else 'To Do'
    if status=='Done' or progress==100: status,progress='Done',100
    with db() as c:
        row=c.execute('SELECT * FROM tasks WHERE id=? AND user_id=?',(task_id,g.user['id'])).fetchone()
        if not row: abort(404)
        if status=='Done' and row['depends_on_id']:
            dep=c.execute('SELECT status,title FROM tasks WHERE id=? AND user_id=?',(row['depends_on_id'],g.user['id'])).fetchone()
            if dep and dep['status']!='Done': flash(f"Finish prerequisite first: {dep['title']}",'error'); return redirect(url_for('task_list'))
        if status!='Done' and c.execute("SELECT 1 FROM tasks WHERE depends_on_id=? AND user_id=? AND status='Done' LIMIT 1",(task_id,g.user['id'])).fetchone(): flash('Reopen dependent completed tasks first.','error'); return redirect(url_for('task_list'))
        c.execute('UPDATE tasks SET status=?,progress=?,completed_at=? WHERE id=? AND user_id=?',(status,progress,datetime.now().isoformat() if status=='Done' else None,task_id,g.user['id']))
    flash('Task progress updated.','success'); return redirect(request.referrer or url_for('task_list'))

@app.route('/tasks/<int:task_id>/dependency',methods=['POST'])
@login_required
def update_dependency(task_id):
    raw=request.form.get('depends_on_id','')
    try:
        with db() as c:
            if not c.execute('SELECT id FROM tasks WHERE id=? AND user_id=?',(task_id,g.user['id'])).fetchone(): abort(404)
            dep=validate_dependency(c,int(raw) if raw.isdigit() else None,task_id)
            c.execute('UPDATE tasks SET depends_on_id=? WHERE id=? AND user_id=?',(dep,task_id,g.user['id']))
        flash('Task dependency updated.','success')
    except ValueError as e: flash(str(e),'error')
    return redirect(url_for('task_list'))

@app.route('/tasks/<int:task_id>/delete',methods=['POST'])
@login_required
def delete_task(task_id):
    with db() as c: c.execute('DELETE FROM tasks WHERE id=? AND user_id=?',(task_id,g.user['id']))
    flash('Task deleted.','success'); return redirect(url_for('task_list'))

@app.route('/projects/create',methods=['POST'])
@login_required
def create_project():
    name=request.form.get('name','').strip(); color=request.form.get('color','#8b7cff')
    if not name: flash('Enter a project name.','error'); return redirect(url_for('dashboard'))
    if color not in COLORS: color=COLORS[0]
    with db() as c: c.execute('INSERT INTO projects(user_id,name,color,created_at) VALUES(?,?,?,?)',(g.user['id'],name,color,datetime.now().isoformat(timespec='seconds')))
    flash('Project created.','success'); return redirect(url_for('dashboard')+'#projects')

@app.route('/calendar')
@login_required
def calendar_view():
    today=date.today(); year=request.args.get('year',today.year,type=int); month=request.args.get('month',today.month,type=int)
    if month<1:month=12;year-=1
    if month>12:month=1;year+=1
    try:first=date(year,month,1)
    except ValueError:year,month,first=today.year,today.month,date(today.year,today.month,1)
    prev=first-timedelta(days=1); nxt=(first.replace(day=28)+timedelta(days=4)).replace(day=1)
    tasks=[decorate(r) for r in task_rows('WHERE substr(t.due_date,1,7)=?',(f'{year:04d}-{month:02d}',),'t.due_date ASC')]; by_day={}
    for t in tasks:by_day.setdefault(int(t['due_date'][-2:]),[]).append(t)
    weeks=calendar_module.Calendar(firstweekday=0).monthdayscalendar(year,month)
    return render_template('calendar.html',year=year,month=month,month_name=calendar_module.month_name[month],weeks=weeks,by_day=by_day,previous_year=prev.year,previous_month=prev.month,next_year=nxt.year,next_month=nxt.month,today=today.isoformat())

@app.route('/notifications')
@login_required
def notifications_view():
    refresh_notifications()
    with db() as c: rows=c.execute('SELECT n.*,t.title task_title FROM notifications n JOIN tasks t ON t.id=n.task_id WHERE t.user_id=? ORDER BY n.created_at DESC LIMIT 200',(g.user['id'],)).fetchall()
    return render_template('notifications.html',notifications=rows)
@app.route('/notifications/read-all',methods=['POST'])
@login_required
def notifications_read_all():
    with db() as c:c.execute('UPDATE notifications SET read_at=? WHERE task_id IN (SELECT id FROM tasks WHERE user_id=?) AND read_at IS NULL',(datetime.now().isoformat(),g.user['id']))
    flash('Your notifications have been marked as read.','success');return redirect(url_for('notifications_view'))
@app.route('/notifications/<int:notification_id>/read',methods=['POST'])
@login_required
def notification_read(notification_id):
    with db() as c:c.execute('UPDATE notifications SET read_at=? WHERE id=? AND task_id IN (SELECT id FROM tasks WHERE user_id=?)',(datetime.now().isoformat(),notification_id,g.user['id']))
    return redirect(url_for('notifications_view'))

@app.route('/ml-insights')
@login_required
def ml_insights():return render_template('ml_insights.html',metrics=MODEL_METRICS)
@app.route('/analytics')
@login_required
def analytics():
    with db() as c: rows=c.execute('SELECT status,priority,progress,due_date,created_at,completed_at FROM tasks WHERE user_id=?',(g.user['id'],)).fetchall()
    total=len(rows); done=sum(r['status']=='Done' for r in rows); return render_template('analytics.html',total=total,done=done,overdue=sum(r['status']!='Done' and r['due_date']<date.today().isoformat() for r in rows),average=round(sum(r['progress'] for r in rows)/total) if total else 0,priorities={p:sum(r['priority']==p for r in rows) for p in PRIORITIES},statuses={s:sum(r['status']==s for r in rows) for s in STATUSES})
@app.route('/export/tasks.csv')
@login_required
def export_tasks():
    rows=task_rows(order='t.due_date ASC'); output=io.StringIO(); w=csv.writer(output); w.writerow(['Title','Description','Project','Category','Priority','Status','Due date','Estimated hours','Progress','Created at'])
    for r in rows:w.writerow([r['title'],r['description'],r['project_name'] or '',r['category'],r['priority'],r['status'],r['due_date'],r['estimated_hours'],r['progress'],r['created_at']])
    from flask import Response
    return Response('\ufeff'+output.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=taskflow_tasks.csv'})
@app.route('/api/calendar')
@login_required
def api_calendar():
    start=request.args.get('start','');end=request.args.get('end','')
    try:date.fromisoformat(start);date.fromisoformat(end)
    except ValueError:return jsonify({'error':'Use YYYY-MM-DD for start and end.'}),400
    rows=task_rows('WHERE t.due_date BETWEEN ? AND ?',(start,end));return jsonify([{'id':r['id'],'title':r['title'],'start':r['due_date'],'status':r['status'],'priority':r['priority'],'url':url_for('task_list')} for r in rows])
@app.route('/api/summary')
@login_required
def api_summary():
    with db() as c:rows=c.execute('SELECT status,progress,due_date FROM tasks WHERE user_id=?',(g.user['id'],)).fetchall()
    total=len(rows);done=sum(r['status']=='Done' for r in rows);return jsonify({'total':total,'completed':done,'overdue':sum(r['status']!='Done' and r['due_date']<date.today().isoformat() for r in rows),'progress':round(sum(r['progress'] for r in rows)/total) if total else 0})
@app.errorhandler(404)
def not_found(_):
    if not session.get('user_id'): return redirect(url_for('login'))
    return render_template('404.html'),404
init_db()
if __name__=='__main__':app.run(debug=False)
