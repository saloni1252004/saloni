from flask import Flask, render_template_string, request, redirect, url_for, session, flash, make_response
from datetime import datetime
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)
app.secret_key = 'eod_management_secret_key_2026'

# Pre-loaded Admin
ADMIN_USER = {"username": "admin", "password": "admin123", "name": "Admin Manager"}

# Pre-loaded Operators
OPERATORS = {
    "OP001": {"id": "OP001", "name": "Amit Sharma", "phone": "9876543210", "email": "amit@eod.com", "password": "op123", "status": "Active", "joined": "2025-01-10"},
    "OP002": {"id": "OP002", "name": "Rajesh Verma", "phone": "9123456789", "email": "rajesh@eod.com", "password": "op123", "status": "Active", "joined": "2025-02-15"},
    "OP003": {"id": "OP003", "name": "Pooja Patel", "phone": "8877665544", "email": "pooja@eod.com", "password": "op123", "status": "Active", "joined": "2025-03-01"},
}

# Attendance Records
ATTENDANCE = [
    {"date": "2026-12-14", "op_id": "OP001", "op_name": "Amit Sharma", "status": "Present", "time": "09:15 AM"},
    {"date": "2026-12-14", "op_id": "OP002", "op_name": "Rajesh Verma", "status": "Present", "time": "09:30 AM"},
    {"date": "2026-12-14", "op_id": "OP003", "op_name": "Pooja Patel", "status": "Absent", "time": "-"},
]

# EOD Files & Paisa Records
EOD_FILES = [
    {"id": 1, "date": "2026-12-14", "op_id": "OP001", "op_name": "Amit Sharma", "filename": "EOD_OP001_14Dec.xlsx", "amount": 4500, "status": "Read", "comment": "Verified and reconciled"},
    {"id": 2, "date": "2026-12-14", "op_id": "OP002", "op_name": "Rajesh Verma", "filename": "EOD_OP002_14Dec.xlsx", "amount": 3200, "status": "Pending", "comment": "Verification pending"},
    {"id": 3, "date": "2026-12-13", "op_id": "OP001", "op_name": "Amit Sharma", "filename": "EOD_OP001_13Dec.xlsx", "amount": 5100, "status": "Read", "comment": "Approved"},
    {"id": 4, "date": "2026-12-13", "op_id": "OP003", "op_name": "Pooja Patel", "filename": "EOD_OP003_13Dec.xlsx", "amount": 3800, "status": "Pending", "comment": "Awaiting admin confirmation"},
]

# ===== PDF BANANE WALA FUNCTION =====
def make_eod_pdf(f):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=30, bottomMargin=30)
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("<b>EOD Track Pro - EOD Report</b>", styles['Title']))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Generated On: {datetime.now().strftime('%d-%m-%Y %I:%M %p')}", styles['Normal']))
    story.append(Spacer(1, 12))
    data = [
        ["Field", "Details"],
        ["Date", f['date']],
        ["Operator ID", f['op_id']],
        ["Operator Name", f['op_name']],
        ["File Name", f['filename']],
        ["Amount", f"Rs. {f['amount']:,}"],
        ["Status", f['status']],
        ["Comment", f['comment']],
    ]
    t = Table(data, colWidths=[140, 350])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e293b')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#f1f5f9')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))
    story.append(Paragraph("This is a system generated EOD report from EOD Track Pro.", styles['Normal']))
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EOD Track Pro - Management System</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        body { background-color: #f4f7f9; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        .sidebar { min-height: 100vh; background: #1e293b; color: white; padding-top: 20px; }
        .sidebar a { color: #cbd5e1; text-decoration: none; padding: 12px 20px; display: block; border-radius: 6px; margin: 4px 12px; transition: 0.2s; }
        .sidebar a:hover, .sidebar a.active { background: #3b82f6; color: white; }
        .operator-submenu a { padding-left: 45px !important; font-size: 14px; background: #0f172a; }
        .card { border: none; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }
        .navbar { background: white; box-shadow: 0 2px 6px rgba(0,0,0,0.04); }
        .badge-read { background-color: #dcfce7; color: #166534; }
        .badge-pending { background-color: #fef3c7; color: #92400e; }
    </style>
</head>
<body>
<div class="container-fluid">
    <div class="row">
        {% if session.get('role') %}
        <div class="col-md-3 col-lg-2 sidebar px-0">
            <div class="px-4 mb-4">
                <h5 class="fw-bold text-white"><i class="fas fa-chart-line me-2 text-primary"></i>Singh Consultancy</h5>
                <small class="text-muted">{{ 'Admin Portal' if session['role'] == 'admin' else 'Operator Portal' }}</small>
            </div>
            {% if session['role'] == 'admin' %}
                <a href="{{ url_for('admin_dashboard') }}" class="{{ 'active' if active_page == 'dashboard' else '' }}"><i class="fas fa-home me-2"></i>Dashboard</a>
                {% set is_operator_open = 'show' if active_page in ['add_op','update_op','delete_op'] else '' %}
                <a href="#operatorMenu" data-bs-toggle="collapse" aria-expanded="{{ 'true' if is_operator_open else 'false' }}" class="{{ 'active' if active_page in ['add_op','update_op','delete_op'] else '' }}"><i class="fas fa-users me-2"></i>Operator <i class="fas fa-chevron-down ms-auto" style="font-size:10px;"></i></a>
                <div class="collapse {{ is_operator_open }}" id="operatorMenu"><div class="operator-submenu">
                    <a href="{{ url_for('admin_add_operator') }}" class="{{ 'active' if active_page == 'add_op' else '' }}"><i class="fas fa-user-plus me-2"></i>Add Operator</a>
                    <a href="{{ url_for('admin_update_operator') }}" class="{{ 'active' if active_page == 'update_op' else '' }}"><i class="fas fa-user-edit me-2"></i>Update Profile</a>
                    <a href="{{ url_for('admin_delete_operator') }}" class="{{ 'active' if active_page == 'delete_op' else '' }}"><i class="fas fa-user-times me-2"></i>Delete Operator</a>
                </div></div>
                <a href="{{ url_for('admin_upload_eod') }}" class="{{ 'active' if active_page == 'upload_eod' else '' }}"><i class="fas fa-file-upload me-2"></i>4. Upload EOD File</a>
                <a href="{{ url_for('admin_attendance') }}" class="{{ 'active' if active_page == 'attendance' else '' }}"><i class="fas fa-calendar-check me-2"></i>5. Attendance Operator</a>
                <a href="{{ url_for('admin_daily_report') }}" class="{{ 'active' if active_page == 'daily_report' else '' }}"><i class="fas fa-file-invoice-dollar me-2"></i>6. Daily Report Operator</a>
            {% else %}
                <a href="{{ url_for('operator_dashboard') }}" class="{{ 'active' if active_page == 'dashboard' else '' }}"><i class="fas fa-home me-2"></i>My Dashboard</a>
                <a href="{{ url_for('operator_upload_eod') }}" class="{{ 'active' if active_page == 'upload_eod' else '' }}"><i class="fas fa-cloud-upload-alt me-2"></i>1. Upload EOD File</a>
                <a href="{{ url_for('operator_attendance') }}" class="{{ 'active' if active_page == 'attendance' else '' }}"><i class="fas fa-user-check me-2"></i>2. Mark Attendance</a>
                <a href="{{ url_for('operator_daily_report') }}" class="{{ 'active' if active_page == 'daily_report' else '' }}"><i class="fas fa-chart-bar me-2"></i>3. Daily Report</a>
                <a href="{{ url_for('operator_eod_list') }}" class="{{ 'active' if active_page == 'eod_list' else '' }}"><i class="fas fa-list-alt me-2"></i>4. Upload EOD File List</a>
                <a href="{{ url_for('operator_read_pending') }}" class="{{ 'active' if active_page == 'read_pending' else '' }}"><i class="fas fa-wallet me-2"></i>5. Read & Pending Paisa</a>
            {% endif %}
            <hr class="mx-3 text-secondary">
            <a href="{{ url_for('logout') }}" class="text-danger"><i class="fas fa-sign-out-alt me-2"></i>Logout</a>
        </div>
        {% endif %}
        <div class="{{ 'col-md-9 col-lg-10' if session.get('role') else 'col-12' }} px-0">
            {% if session.get('role') %}
            <nav class="navbar navbar-expand-lg px-4 py-3 mb-4"><div class="container-fluid"><span class="navbar-brand fw-semibold text-dark">{{ page_title }}</span><div class="d-flex align-items-center"><span class="badge bg-primary me-3">{{ session['user_name'] }} ({{ session['user_id'] }})</span></div></div></nav>
            {% endif %}
            <div class="container-fluid px-4 pb-5">
                {% with messages = get_flashed_messages(with_categories=true) %}{% if messages %}{% for category, message in messages %}<div class="alert alert-{{ category }} alert-dismissible fade show" role="alert">{{ message }}<button type="button" class="btn-close" data-bs-dismiss="alert"></button></div>{% endfor %}{% endif %}{% endwith %}
                {{ content | safe }}
            </div>
        </div>
    </div>
</div>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        role = request.form.get('role')
        username = request.form.get('username').strip()
        password = request.form.get('password').strip()
        if role == 'admin':
            if username == ADMIN_USER['username'] and password == ADMIN_USER['password']:
                session['role'] = 'admin'; session['user_id'] = 'ADMIN'; session['user_name'] = ADMIN_USER['name']
                return redirect(url_for('admin_dashboard'))
            else: flash('Invalid Admin Credentials!', 'danger')
        elif role == 'operator':
            op = OPERATORS.get(username.upper())
            if op and op['password'] == password:
                session['role'] = 'operator'; session['user_id'] = op['id']; session['user_name'] = op['name']
                return redirect(url_for('operator_dashboard'))
            else: flash('Invalid Operator ID or Password!', 'danger')
    login_html = """
    <div class="row justify-content-center align-items-center" style="min-height: 90vh;"><div class="col-md-5 col-lg-4"><div class="card p-4 shadow-sm"><div class="text-center mb-4"><h3 class="fw-bold text-primary"><i class="fas fa-chart-line me-2"></i>EOD Track Pro</h3><p class="text-muted">Login to your management portal</p></div><form method="POST"><div class="mb-3"><label class="form-label fw-semibold">Select Login Role</label><select name="role" class="form-select" required><option value="admin">Admin Login (All Access)</option><option value="operator">Operator Login (Self Data Only)</option></select></div><div class="mb-3"><label class="form-label fw-semibold">Username / Operator ID</label><input type="text" name="username" class="form-control" placeholder="e.g. admin or OP001" required></div><div class="mb-4"><label class="form-label fw-semibold">Password</label><input type="password" name="password" class="form-control" placeholder="Enter password" required></div><button type="submit" class="btn btn-primary w-100 py-2 fw-semibold">Login Now</button></form><div class="mt-4 p-3 bg-light rounded small"><strong>Demo Credentials:</strong><br>Admin: <code>admin</code> / <code>admin123</code><br>Operator: <code>OP001</code> / <code>op123</code></div></div></div></div>
    """
    return render_template_string(BASE_TEMPLATE, content=login_html, page_title="Login")

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ===== PDF DOWNLOAD ROUTES =====
@app.route('/admin/download-eod-pdf/<int:file_id>')
def admin_download_pdf(file_id):
    if session.get('role') != 'admin': return redirect(url_for('login'))
    f = next((x for x in EOD_FILES if x['id'] == file_id), None)
    if not f: flash('File not found!', 'danger'); return redirect(url_for('admin_dashboard'))
    pdf_data = make_eod_pdf(f)
    resp = make_response(pdf_data)
    resp.headers['Content-Type'] = 'application/pdf'
    resp.headers['Content-Disposition'] = f"attachment; filename=EOD_{f['op_id']}_{f['date']}.pdf"
    return resp

@app.route('/operator/download-eod-pdf/<int:file_id>')
def operator_download_pdf(file_id):
    if session.get('role') != 'operator': return redirect(url_for('login'))
    f = next((x for x in EOD_FILES if x['id'] == file_id and x['op_id'] == session['user_id']), None)
    if not f: flash('You can only download your own file!', 'danger'); return redirect(url_for('operator_dashboard'))
    pdf_data = make_eod_pdf(f)
    resp = make_response(pdf_data)
    resp.headers['Content-Type'] = 'application/pdf'
    resp.headers['Content-Disposition'] = f"attachment; filename=EOD_{f['op_id']}_{f['date']}.pdf"
    return resp

# ================= ADMIN ROUTES =================
@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    total_ops = len(OPERATORS); total_eods = len(EOD_FILES)
    pending_amt = sum(f['amount'] for f in EOD_FILES if f['status'] == 'Pending')
    read_amt = sum(f['amount'] for f in EOD_FILES if f['status'] == 'Read')
    eod_rows = "".join([f"""
        <tr><td>{f['date']}</td><td>{f['op_id']} - {f['op_name']}</td><td>{f['filename']}</td><td class="fw-bold">₹{f['amount']:,}</td><td><span class="badge {'badge-read' if f['status']=='Read' else 'badge-pending'}">{f['status']}</span></td><td>{f['comment']}</td><td><a href="{url_for('admin_download_pdf', file_id=f['id'])}" class="btn btn-sm btn-danger"><i class="fas fa-download me-1"></i>Download PDF</a></td></tr>""" for f in EOD_FILES])
    html = f"""
    <div class="row g-4 mb-4">
        <div class="col-md-3"><div class="card p-3 bg-primary text-white"><h6>Total Operators</h6><h2 class="fw-bold mb-0">{total_ops}</h2></div></div>
        <div class="col-md-3"><div class="card p-3 bg-success text-white"><h6>Total EOD Files</h6><h2 class="fw-bold mb-0">{total_eods}</h2></div></div>
        <div class="col-md-3"><div class="card p-3 bg-info text-white"><h6>Verified (Read) Paisa</h6><h2 class="fw-bold mb-0">₹{read_amt:,}</h2></div></div>
        <div class="col-md-3"><div class="card p-3 bg-warning text-dark"><h6>Pending Paisa</h6><h2 class="fw-bold mb-0">₹{pending_amt:,}</h2></div></div>
    </div>
    <div class="card p-4"><h5 class="fw-bold mb-3">All Uploaded EOD Files (All Operators)</h5><div class="table-responsive"><table class="table table-bordered table-hover align-middle"><thead><tr><th>Date</th><th>Operator</th><th>File Name</th><th>Amount</th><th>Status</th><th>Comment</th><th>Download</th></tr></thead><tbody>{eod_rows}</tbody></table></div></div>
    """
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Admin Dashboard", active_page="dashboard")

@app.route('/admin/add-operator', methods=['GET', 'POST'])
def admin_add_operator():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    if request.method == 'POST':
        op_id = request.form.get('op_id').strip().upper()
        if op_id in OPERATORS: flash('Operator ID already exists!', 'danger')
        else:
            OPERATORS[op_id] = {"id": op_id, "name": request.form.get('name'), "phone": request.form.get('phone'), "email": request.form.get('email'), "password": request.form.get('password'), "status": "Active", "joined": datetime.now().strftime("%Y-%m-%d")}
            flash(f'Operator {op_id} added successfully!', 'success'); return redirect(url_for('admin_add_operator'))
    html = """<div class="card p-4" style="max-width: 600px;"><h5 class="fw-bold mb-3">1. Add New Operator Profile</h5><form method="POST"><div class="mb-3"><label class="form-label">Operator ID (e.g. OP004)</label><input type="text" name="op_id" class="form-control" required></div><div class="mb-3"><label class="form-label">Full Name</label><input type="text" name="name" class="form-control" required></div><div class="mb-3"><label class="form-label">Phone Number</label><input type="text" name="phone" class="form-control" required></div><div class="mb-3"><label class="form-label">Email Address</label><input type="email" name="email" class="form-control" required></div><div class="mb-3"><label class="form-label">Login Password</label><input type="text" name="password" class="form-control" value="op123" required></div><button type="submit" class="btn btn-primary">Register Operator</button></form></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Admin: Add Operator", active_page="add_op")

@app.route('/admin/update-profile', methods=['GET', 'POST'])
def admin_update_operator():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    if request.method == 'POST':
        op_id = request.form.get('op_id')
        if op_id in OPERATORS:
            OPERATORS[op_id]['name'] = request.form.get('name'); OPERATORS[op_id]['phone'] = request.form.get('phone'); OPERATORS[op_id]['email'] = request.form.get('email'); OPERATORS[op_id]['password'] = request.form.get('password')
            flash(f'Operator {op_id} updated successfully!', 'success')
    options = "".join([f'<option value="{k}">{k} - {v["name"]}</option>' for k, v in OPERATORS.items()])
    rows = "".join([f"<tr><td>{v['id']}</td><td>{v['name']}</td><td>{v['phone']}</td><td>{v['email']}</td><td>{v['password']}</td></tr>" for v in OPERATORS.values()])
    html = f"""<div class="row g-4"><div class="col-md-5"><div class="card p-4"><h5 class="fw-bold mb-3">2. Update Operator Profile</h5><form method="POST"><div class="mb-3"><label class="form-label">Select Operator</label><select name="op_id" class="form-select">{options}</select></div><div class="mb-3"><label class="form-label">Updated Name</label><input type="text" name="name" class="form-control" required></div><div class="mb-3"><label class="form-label">Updated Phone</label><input type="text" name="phone" class="form-control" required></div><div class="mb-3"><label class="form-label">Updated Email</label><input type="email" name="email" class="form-control" required></div><div class="mb-3"><label class="form-label">Updated Password</label><input type="text" name="password" class="form-control" required></div><button type="submit" class="btn btn-warning">Update Profile</button></form></div></div><div class="col-md-7"><div class="card p-4"><h5 class="fw-bold mb-3">Current Operators List</h5><table class="table table-bordered"><thead><tr><th>ID</th><th>Name</th><th>Phone</th><th>Email</th><th>Password</th></tr></thead><tbody>{rows}</tbody></table></div></div></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Admin: Update Operator Profile", active_page="update_op")

@app.route('/admin/delete-operator', methods=['GET', 'POST'])
def admin_delete_operator():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    if request.method == 'POST':
        op_id = request.form.get('op_id')
        if op_id in OPERATORS: del OPERATORS[op_id]; flash(f'Operator {op_id} deleted permanently!', 'warning')
    rows = "".join([f"""<tr><td>{v['id']}</td><td>{v['name']}</td><td>{v['phone']}</td><td><form method="POST" style="display:inline;"><input type="hidden" name="op_id" value="{v['id']}"><button type="submit" class="btn btn-sm btn-danger" onclick="return confirm('Delete {v['name']}?')">Delete Profile</button></form></td></tr>""" for v in OPERATORS.values()])
    html = f"""<div class="card p-4"><h5 class="fw-bold mb-3 text-danger">3. Delete Operator Profile</h5><table class="table table-hover"><thead><tr><th>Operator ID</th><th>Name</th><th>Phone</th><th>Action</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Admin: Delete Operator", active_page="delete_op")

@app.route('/admin/upload-eod', methods=['GET', 'POST'])
def admin_upload_eod():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    if request.method == 'POST':
        op_id = request.form.get('op_id'); op_name = OPERATORS[op_id]['name']
        EOD_FILES.insert(0, {"id": len(EOD_FILES) + 1, "date": request.form.get('date'), "op_id": op_id, "op_name": op_name, "filename": request.form.get('filename'), "amount": int(request.form.get('amount')), "status": request.form.get('status'), "comment": "Uploaded by Admin"})
        flash('EOD File uploaded successfully!', 'success')
    options = "".join([f'<option value="{k}">{k} - {v["name"]}</option>' for k, v in OPERATORS.items()])
    html = f"""<div class="card p-4" style="max-width: 600px;"><h5 class="fw-bold mb-3">4. Upload EOD File (Admin)</h5><form method="POST"><div class="mb-3"><label class="form-label">Select Operator</label><select name="op_id" class="form-select">{options}</select></div><div class="mb-3"><label class="form-label">EOD Date</label><input type="date" name="date" class="form-control" value="{datetime.now().strftime('%Y-%m-%d')}" required></div><div class="mb-3"><label class="form-label">File Name (e.g. EOD_Report.xlsx)</label><input type="text" name="filename" class="form-control" required></div><div class="mb-3"><label class="form-label">Amount / Paisa (₹)</label><input type="number" name="amount" class="form-control" required></div><div class="mb-3"><label class="form-label">Verification Status</label><select name="status" class="form-select"><option value="Read">Read (Verified)</option><option value="Pending">Pending</option></select></div><button type="submit" class="btn btn-success">Upload EOD Record</button></form></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Admin: Upload EOD File", active_page="upload_eod")

@app.route('/admin/attendance', methods=['GET', 'POST'])
def admin_attendance():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    rows = "".join([f"<tr><td>{a['date']}</td><td>{a['op_id']}</td><td>{a['op_name']}</td><td><span class='badge bg-{'success' if a['status']=='Present' else 'danger'}'>{a['status']}</span></td><td>{a['time']}</td></tr>" for a in ATTENDANCE])
    html = f"""<div class="card p-4"><h5 class="fw-bold mb-3">5. All Operators Attendance Register</h5><table class="table table-bordered"><thead><tr><th>Date</th><th>Operator ID</th><th>Name</th><th>Status</th><th>Check-in Time</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Admin: Operator Attendance", active_page="attendance")

@app.route('/admin/daily-report', methods=['GET', 'POST'])
def admin_daily_report():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    if request.method == 'POST':
        file_id = int(request.form.get('file_id'))
        for f in EOD_FILES:
            if f['id'] == file_id: f['status'] = 'Read' if f['status'] == 'Pending' else 'Pending'; flash(f"Status updated for {f['filename']}!", "info")
    rows = "".join([f"""<tr><td>{f['date']}</td><td>{f['op_id']} ({f['op_name']})</td><td>{f['filename']}</td><td class="fw-bold">₹{f['amount']:,}</td><td><span class="badge {'badge-read' if f['status']=='Read' else 'badge-pending'}">{f['status']}</span></td><td><form method="POST"><input type="hidden" name="file_id" value="{f['id']}"><button type="submit" class="btn btn-sm btn-outline-primary">Toggle Read/Pending</button></form></td><td><a href="{url_for('admin_download_pdf', file_id=f['id'])}" class="btn btn-sm btn-danger">Download PDF</a></td></tr>""" for f in EOD_FILES])
    html = f"""<div class="card p-4"><h5 class="fw-bold mb-3">6. Daily Report Operator (All Operators Consolidated)</h5><table class="table table-hover align-middle"><thead><tr><th>Date</th><th>Operator</th><th>EOD File</th><th>Amount</th><th>Status</th><th>Admin Action</th><th>Download</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Admin: Daily Report Operator", active_page="daily_report")

# ================= OPERATOR ROUTES =================
@app.route('/operator/dashboard')
def operator_dashboard():
    if session.get('role') != 'operator': return redirect(url_for('login'))
    op_id = session['user_id']; my_info = OPERATORS.get(op_id, {})
    my_files = [f for f in EOD_FILES if f['op_id'] == op_id]
    read_paisa = sum(f['amount'] for f in my_files if f['status'] == 'Read'); pending_paisa = sum(f['amount'] for f in my_files if f['status'] == 'Pending')
    rows = "".join([f"<tr><td>{f['id']}</td><td>{f['date']}</td><td>{f['filename']}</td><td class='fw-bold'>₹{f['amount']:,}</td><td><span class='badge {'badge-read' if f['status']=='Read' else 'badge-pending'}'>{f['status']}</span></td><td><a href=\"{url_for('operator_download_pdf', file_id=f['id'])}\" class=\"btn btn-sm btn-danger\">Download PDF</a></td></tr>" for f in my_files])
    html = f"""
    <div class="alert alert-info"><i class="fas fa-lock me-2"></i><strong>Privacy Mode Active:</strong> You are viewing data strictly for <strong>{session['user_name']} ({op_id})</strong>.</div>
    <div class="card p-4 mb-4"><h5 class="fw-bold mb-3">My Profile Details (Only Yours)</h5><div class="row"><div class="col-md-3"><small class="text-muted">Operator ID</small><p class="fw-bold mb-0">{my_info.get('id','')}</p></div><div class="col-md-3"><small class="text-muted">Name</small><p class="fw-bold mb-0">{my_info.get('name','')}</p></div><div class="col-md-3"><small class="text-muted">Phone</small><p class="fw-bold mb-0">{my_info.get('phone','')}</p></div><div class="col-md-3"><small class="text-muted">Email</small><p class="fw-bold mb-0">{my_info.get('email','')}</p></div></div></div>
    <div class="row g-4 mb-4"><div class="col-md-4"><div class="card p-3 bg-primary text-white"><h6>My Uploaded EOD Files</h6><h2 class="fw-bold">{len(my_files)}</h2></div></div><div class="col-md-4"><div class="card p-3 bg-success text-white"><h6>My Read (Verified) Paisa</h6><h2 class="fw-bold">₹{read_paisa:,}</h2></div></div><div class="col-md-4"><div class="card p-3 bg-warning text-dark"><h6>My Pending Paisa</h6><h2 class="fw-bold">₹{pending_paisa:,}</h2></div></div></div>
    <div class="card p-4"><h5 class="fw-bold mb-3">My Uploaded EOD File List</h5><table class="table table-bordered table-hover"><thead><tr><th>#</th><th>Date</th><th>File Name</th><th>Amount</th><th>Status</th><th>Download</th></tr></thead><tbody>{rows}</tbody></table></div>
    """
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Operator Dashboard", active_page="dashboard")

@app.route('/operator/upload-eod', methods=['GET', 'POST'])
def operator_upload_eod():
    if session.get('role') != 'operator': return redirect(url_for('login'))
    op_id = session['user_id']
    if request.method == 'POST':
        EOD_FILES.insert(0, {"id": len(EOD_FILES) + 1, "date": request.form.get('date'), "op_id": op_id, "op_name": session['user_name'], "filename": request.form.get('filename'), "amount": int(request.form.get('amount')), "status": "Pending", "comment": request.form.get('comment', 'Submitted by Operator')})
        flash('Your EOD File has been uploaded successfully!', 'success'); return redirect(url_for('operator_eod_list'))
    html = f"""<div class="card p-4" style="max-width: 600px;"><h5 class="fw-bold mb-3">1. Upload EOD File ({session['user_name']})</h5><form method="POST"><div class="mb-3"><label class="form-label">Date</label><input type="date" name="date" class="form-control" value="{datetime.now().strftime('%Y-%m-%d')}" required></div><div class="mb-3"><label class="form-label">EOD File Name</label><input type="text" name="filename" class="form-control" placeholder="e.g. EOD_{op_id}_Report.xlsx" required></div><div class="mb-3"><label class="form-label">Total Collection Amount (₹)</label><input type="number" name="amount" class="form-control" required></div><div class="mb-3"><label class="form-label">Remarks</label><textarea name="comment" class="form-control" rows="2"></textarea></div><button type="submit" class="btn btn-primary">Submit EOD File</button></form></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Operator: Upload EOD File", active_page="upload_eod")

@app.route('/operator/attendance', methods=['GET', 'POST'])
def operator_attendance():
    if session.get('role') != 'operator': return redirect(url_for('login'))
    op_id = session['user_id']
    if request.method == 'POST':
        ATTENDANCE.insert(0, {"date": datetime.now().strftime("%Y-%m-%d"), "op_id": op_id, "op_name": session['user_name'], "status": "Present", "time": datetime.now().strftime("%I:%M %p")}); flash('Attendance Marked Present for Today!', 'success')
    my_att = [a for a in ATTENDANCE if a['op_id'] == op_id]
    rows = "".join([f"<tr><td>{a['date']}</td><td><span class='badge bg-success'>{a['status']}</span></td><td>{a['time']}</td></tr>" for a in my_att])
    html = f"""<div class="card p-4"><div class="d-flex justify-content-between align-items-center mb-3"><h5 class="fw-bold mb-0">2. My Attendance Log</h5><form method="POST"><button type="submit" class="btn btn-success"><i class="fas fa-check-circle me-1"></i>Mark Today Present</button></form></div><table class="table table-bordered"><thead><tr><th>Date</th><th>Status</th><th>Time</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Operator: Attendance", active_page="attendance")

@app.route('/operator/daily-report')
def operator_daily_report():
    if session.get('role') != 'operator': return redirect(url_for('login'))
    op_id = session['user_id']; my_files = [f for f in EOD_FILES if f['op_id'] == op_id]
    rows = "".join([f"<tr><td>{f['date']}</td><td>{f['filename']}</td><td>₹{f['amount']:,}</td><td>{f['comment']}</td><td><a href=\"{url_for('operator_download_pdf', file_id=f['id'])}\" class=\"btn btn-sm btn-danger\">Download PDF</a></td></tr>" for f in my_files])
    html = f"""<div class="card p-4"><h5 class="fw-bold mb-3">3. My Daily Report Summary</h5><table class="table table-striped"><thead><tr><th>Date</th><th>Report File</th><th>Reported Amount</th><th>Remarks</th><th>Download</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Operator: Daily Report", active_page="daily_report")

@app.route('/operator/eod-list')
def operator_eod_list():
    if session.get('role') != 'operator': return redirect(url_for('login'))
    op_id = session['user_id']; my_files = [f for f in EOD_FILES if f['op_id'] == op_id]
    rows = "".join([f"<tr><td>{f['id']}</td><td>{f['date']}</td><td>{f['filename']}</td><td>₹{f['amount']:,}</td><td><span class='badge {'badge-read' if f['status']=='Read' else 'badge-pending'}'>{f['status']}</span></td><td><a href=\"{url_for('operator_download_pdf', file_id=f['id'])}\" class=\"btn btn-sm btn-danger\">Download PDF</a></td></tr>" for f in my_files])
    html = f"""<div class="card p-4"><h5 class="fw-bold mb-3">4. My Uploaded EOD File List</h5><table class="table table-bordered"><thead><tr><th>#</th><th>Date</th><th>File Name</th><th>Amount</th><th>Status</th><th>Download</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Operator: EOD File List", active_page="eod_list")

@app.route('/operator/read-pending')
def operator_read_pending():
    if session.get('role') != 'operator': return redirect(url_for('login'))
    op_id = session['user_id']; my_files = [f for f in EOD_FILES if f['op_id'] == op_id]
    read_amt = sum(f['amount'] for f in my_files if f['status'] == 'Read'); pending_amt = sum(f['amount'] for f in my_files if f['status'] == 'Pending')
    rows = "".join([f"<tr><td>{f['date']}</td><td>{f['filename']}</td><td class='fw-bold'>₹{f['amount']:,}</td><td><span class='badge {'badge-read' if f['status']=='Read' else 'badge-pending'}'>{f['status']}</span></td><td><a href=\"{url_for('operator_download_pdf', file_id=f['id'])}\" class=\"btn btn-sm btn-danger\">Download PDF</a></td></tr>" for f in my_files])
    html = f"""<div class="row g-4 mb-4"><div class="col-md-6"><div class="card p-4 border-start border-success border-5"><h6 class="text-muted">Read / Verified Paisa</h6><h2 class="text-success fw-bold">₹{read_amt:,}</h2></div></div><div class="col-md-6"><div class="card p-4 border-start border-warning border-5"><h6 class="text-muted">Pending Paisa</h6><h2 class="text-warning fw-bold">₹{pending_amt:,}</h2></div></div></div><div class="card p-4"><h5 class="fw-bold mb-3">5. Read & Pending Paisa Breakdown</h5><table class="table table-hover"><thead><tr><th>Date</th><th>File Name</th><th>Amount</th><th>Payment/Read Status</th><th>Download</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    return render_template_string(BASE_TEMPLATE, content=html, page_title="Operator: Read & Pending Paisa", active_page="read_pending")

if __name__ == '__main__':
    app.run(debug=True, port=5000)
