from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from pathlib import Path
app=Flask(__name__);app.secret_key="change-this-secret-key";DB=Path(__file__).with_name("projects.db")
def db():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;return c
def init_db():
 with db() as c:
  c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,username TEXT UNIQUE)")
  c.execute("CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,description TEXT,owner_id INTEGER)")
  c.execute("CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,project_id INTEGER,title TEXT,description TEXT,status TEXT DEFAULT 'To do',assignee TEXT)")
  c.execute("CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY AUTOINCREMENT,task_id INTEGER,username TEXT,content TEXT,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
  if not c.execute("SELECT id FROM users LIMIT 1").fetchone():c.execute("INSERT INTO users(username) VALUES('demo')")
  if not c.execute("SELECT id FROM projects LIMIT 1").fetchone():
   c.execute("INSERT INTO projects(name,description,owner_id) VALUES('Website Launch','Plan and coordinate the new website.',1)")
   c.execute("INSERT INTO tasks(project_id,title,description,status,assignee) VALUES(1,'Create homepage','Prepare the first homepage layout.','In progress','demo')")
def user():
 if "uid" not in session:return None
 with db() as c:return c.execute("SELECT * FROM users WHERE id=?",(session["uid"],)).fetchone()
@app.route("/")
def index():
 u=user()
 with db() as c:
  projects=c.execute("SELECT p.*,u.username owner,(SELECT COUNT(*) FROM tasks t WHERE t.project_id=p.id) task_count FROM projects p JOIN users u ON u.id=p.owner_id ORDER BY p.id DESC").fetchall()
 return render_template("index.html",projects=projects,user=u)
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  name=request.form["username"].strip()
  with db() as c:
   row=c.execute("SELECT * FROM users WHERE username=?",(name,)).fetchone()
   if not row:
    try:
     cur=c.execute("INSERT INTO users(username) VALUES(?)",(name,));row=c.execute("SELECT * FROM users WHERE id=?",(cur.lastrowid,)).fetchone()
    except sqlite3.IntegrityError:row=None
  if row:session["uid"]=row["id"];return redirect(url_for("index"))
  flash("Could not log in.")
 return render_template("login.html")
@app.get("/logout")
def logout():session.clear();return redirect(url_for("index"))
@app.post("/project/create")
def create_project():
 u=user()
 if not u:flash("Log in to create a project.");return redirect(url_for("login"))
 name=request.form["name"].strip()
 if name:
  with db() as c:c.execute("INSERT INTO projects(name,description,owner_id) VALUES(?,?,?)",(name,request.form.get("description",""),u["id"]))
 return redirect(url_for("index"))
@app.route("/project/<int:pid>")
def project(pid):
 u=user()
 with db() as c:
  p=c.execute("SELECT p.*,u.username owner FROM projects p JOIN users u ON u.id=p.owner_id WHERE p.id=?",(pid,)).fetchone()
  if not p:return "Project not found",404
  tasks=c.execute("SELECT * FROM tasks WHERE project_id=? ORDER BY id DESC",(pid,)).fetchall()
  comments={t["id"]:c.execute("SELECT * FROM comments WHERE task_id=? ORDER BY id",(t["id"],)).fetchall() for t in tasks}
 return render_template("project.html",p=p,tasks=tasks,comments=comments,user=u)
@app.post("/project/<int:pid>/task")
def create_task(pid):
 if not user():flash("Log in to add tasks.");return redirect(url_for("login"))
 title=request.form["title"].strip()
 if title:
  with db() as c:c.execute("INSERT INTO tasks(project_id,title,description,assignee) VALUES(?,?,?,?)",(pid,title,request.form.get("description",""),request.form.get("assignee","").strip()))
 return redirect(url_for("project",pid=pid))
@app.post("/task/<int:tid>/status")
def status(tid):
 if not user():return redirect(url_for("login"))
 value=request.form["status"]
 if value in ("To do","In progress","Done"):
  with db() as c:c.execute("UPDATE tasks SET status=? WHERE id=?",(value,tid));row=c.execute("SELECT project_id FROM tasks WHERE id=?",(tid,)).fetchone()
  if row:return redirect(url_for("project",pid=row["project_id"]))
 return redirect(url_for("index"))
@app.post("/task/<int:tid>/comment")
def comment(tid):
 u=user()
 if not u:return redirect(url_for("login"))
 content=request.form["content"].strip()
 with db() as c:
  if content:c.execute("INSERT INTO comments(task_id,username,content) VALUES(?,?,?)",(tid,u["username"],content))
  row=c.execute("SELECT project_id FROM tasks WHERE id=?",(tid,)).fetchone()
 return redirect(url_for("project",pid=row["project_id"])) if row else redirect(url_for("index"))
if __name__=="__main__":init_db();app.run(debug=True)
