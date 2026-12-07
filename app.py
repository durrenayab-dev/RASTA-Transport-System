import os,sqlite3
from functools import wraps
from flask import Flask,render_template,request,redirect,url_for,session,flash,jsonify
from werkzeug.security import generate_password_hash,check_password_hash
app=Flask(__name__); app.secret_key=os.getenv("SECRET_KEY","dev-only-change-before-deploy")
DB=os.path.join(os.path.dirname(__file__),"rasta.db")
def conn():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def setup():
 c=conn(); c.executescript("""
 CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,password TEXT,role TEXT DEFAULT 'passenger');
 CREATE TABLE IF NOT EXISTS routes(code TEXT PRIMARY KEY,name TEXT,origin TEXT,destination TEXT,distance REAL);
 CREATE TABLE IF NOT EXISTS buses(code TEXT PRIMARY KEY,route TEXT,lat REAL,lng REAL,speed INTEGER,crowd INTEGER,status TEXT,delay INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS stops(name TEXT PRIMARY KEY,lat REAL,lng REAL);
 CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY,user TEXT,category TEXT,bus TEXT,details TEXT,status TEXT DEFAULT 'Pending');
 """)
 routes=[("R-01","Saddar – Clifton","Saddar","Clifton",18.4),("R-05","Gulshan – NIPA – Shahrah-e-Faisal","Gulshan-e-Iqbal","Shahrah-e-Faisal",14.2),("R-11","Gulshan – DHA Phase 6","Gulshan-e-Iqbal","DHA Phase 6",23.5),("R-14","North Nazimabad – Saddar","North Nazimabad","Saddar",19.1)]
 stops=[("Saddar Bus Stop",24.854,67.020),("Clifton",24.813,67.030),("Gulshan-e-Iqbal",24.923,67.090),("NIPA",24.916,67.099),("Shahrah-e-Faisal",24.866,67.075),("DHA Phase 6",24.805,67.071),("North Nazimabad",24.943,67.040),("Millennium Mall",24.926,67.118),("MA Jinnah Road",24.873,67.033)]
 buses=[("102","R-11",24.884,67.061,32,38,"Active",0),("107","R-14",24.927,67.045,26,55,"Active",0),("115","R-05",24.895,67.092,21,78,"Active",4),("120","R-05",24.916,67.099,30,29,"Active",0),("127","R-01",24.840,67.026,18,64,"Delayed",7),("131","R-11",24.812,67.070,25,44,"Active",0),("143","R-14",24.936,67.032,0,51,"Stationary",0),("156","R-05",24.867,67.077,34,22,"Active",0),("164","R-01",24.854,67.020,27,86,"Delayed",5),("172","R-11",24.906,67.082,23,41,"Active",0)]
 c.executemany("INSERT OR IGNORE INTO routes VALUES(?,?,?,?,?)",routes); c.executemany("INSERT OR IGNORE INTO stops VALUES(?,?,?)",stops); c.executemany("INSERT OR IGNORE INTO buses VALUES(?,?,?,?,?,?,?,?)",buses)
 c.execute("INSERT OR IGNORE INTO users(name,email,password,role) VALUES(?,?,?,?)",("RASTA Admin",os.getenv("ADMIN_EMAIL","admin@rasta.demo"),generate_password_hash(os.getenv("ADMIN_PASSWORD","AdminDemo123!")),"admin")); c.commit(); c.close()
setup()
def loginreq(f):
 @wraps(f)
 def w(*a,**k):
  if not session.get("uid"): return redirect(url_for("login"))
  return f(*a,**k)
 return w
def adminreq(f):
 @wraps(f)
 def w(*a,**k):
  if session.get("role")!="admin": return redirect(url_for("dashboard"))
  return f(*a,**k)
 return w
@app.route("/")
def home(): return redirect(url_for("dashboard") if session.get("uid") else url_for("login"))
@app.route("/signup",methods=["GET","POST"])
def signup():
 if request.method=="POST":
  name=request.form["name"].strip(); email=request.form["email"].strip().lower(); pw=request.form["password"]
  if len(pw)<8: flash("Password must contain at least 8 characters."); return render_template("signup.html")
  c=conn()
  try:
   c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",(name,email,generate_password_hash(pw),"passenger")); c.commit()
   u=c.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone(); session.update(uid=u["id"],name=u["name"],role=u["role"]); return redirect(url_for("dashboard"))
  except sqlite3.IntegrityError: flash("Email already registered.")
  finally: c.close()
 return render_template("signup.html")
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  c=conn(); u=c.execute("SELECT * FROM users WHERE email=?",(request.form["email"].lower(),)).fetchone(); c.close()
  if u and check_password_hash(u["password"],request.form["password"]):
   session.clear(); session.update(uid=u["id"],name=u["name"],role=u["role"]); return redirect(url_for("admin") if u["role"]=="admin" else url_for("dashboard"))
  flash("Invalid email or password.")
 return render_template("login.html")
@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("login"))
@app.route("/dashboard")
@loginreq
def dashboard():
 c=conn(); buses=c.execute("SELECT * FROM buses").fetchall(); routes=c.execute("SELECT * FROM routes").fetchall(); stops=c.execute("SELECT * FROM stops").fetchall(); c.close()
 return render_template("dashboard.html",buses=buses,routes=routes,stops=stops)
@app.route("/api/buses")
@loginreq
def api_buses():
 c=conn(); b=[dict(x) for x in c.execute("SELECT * FROM buses")]; c.close(); return jsonify(b)
@app.route("/api/route")
@loginreq
def route():
 a=request.args.get("from","Saddar"); b=request.args.get("to","Clifton"); c=conn()
 r=c.execute("SELECT * FROM routes WHERE origin LIKE ? AND destination LIKE ? LIMIT 1",(f"%{a}%",f"%{b}%")).fetchone(); c.close()
 if r:return jsonify(code=r["code"],name=r["name"],distance=r["distance"],eta=round(r["distance"]*2.3),transfers=0)
 return jsonify(code="Suggested connection",name=f"{a} → transfer → {b}",distance=12.5,eta=35,transfers=1,note="Illustrative demo route.")
@app.route("/report",methods=["POST"])
@loginreq
def report():
 c=conn(); c.execute("INSERT INTO reports(user,category,bus,details) VALUES(?,?,?,?)",(session["name"],request.form["category"],request.form.get("bus",""),request.form["details"])); c.commit(); c.close(); flash("Report sent to admin demo queue."); return redirect(url_for("dashboard"))
@app.route("/admin")
@loginreq
@adminreq
def admin():
 c=conn(); buses=c.execute("SELECT * FROM buses").fetchall(); routes=c.execute("SELECT * FROM routes").fetchall(); reports=c.execute("SELECT * FROM reports ORDER BY id DESC").fetchall(); c.close(); return render_template("admin.html",buses=buses,routes=routes,reports=reports)
@app.route("/admin/addbus",methods=["POST"])
@loginreq
@adminreq
def addbus():
 c=conn()
 try:c.execute("INSERT INTO buses VALUES(?,?,?,?,?,?,?,0)",(request.form["code"],request.form["route"],float(request.form["lat"]),float(request.form["lng"]),25,35,"Active")); c.commit(); flash("Bus added.")
 except:flash("Bus code already exists or values invalid.")
 c.close(); return redirect(url_for("admin"))
@app.route("/admin/report/<int:i>",methods=["POST"])
@loginreq
@adminreq
def reportstatus(i):
 c=conn(); c.execute("UPDATE reports SET status=? WHERE id=?",(request.form["status"],i)); c.commit(); c.close(); return redirect(url_for("admin"))
@app.route("/health")
def health():return jsonify(status="ok",database="connected")
if __name__=="__main__":app.run()
