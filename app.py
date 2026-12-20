import os, secrets, uuid
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from flask import Flask, render_template, request, redirect, url_for, flash, abort, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

ROOT = Path(__file__).resolve().parent
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("FLASK_SECRET_KEY", "dev-only-change-me"),
    SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///savii_closet.db"),
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    MAX_CONTENT_LENGTH=12 * 1024 * 1024,
    UPLOAD_FOLDER=str(ROOT / os.getenv("UPLOAD_FOLDER", "static/uploads")),
    OWNER_SETUP_CODE=os.getenv("OWNER_SETUP_CODE", ""),
)
Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "admin_login"
csrf = CSRFProtect(app)

ALLOWED = {"jpg", "jpeg", "png", "webp"}

class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="partner")  # owner / partner / staff
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def set_password(self, value): self.password_hash = generate_password_hash(value)
    def check_password(self, value): return check_password_hash(self.password_hash, value)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    products = db.relationship("Product", backref="category", lazy=True)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    style = db.Column(db.String(120), default="")
    description = db.Column(db.Text, default="")
    price = db.Column(db.Numeric(10,2), nullable=False)
    sizes = db.Column(db.String(250), default="")
    colours = db.Column(db.String(250), default="")
    stock = db.Column(db.Integer, default=0)
    featured = db.Column(db.Boolean, default=False)
    category_id = db.Column(db.Integer, db.ForeignKey("category.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    images = db.relationship("ProductImage", cascade="all, delete-orphan", backref="product", lazy=True)
    @property
    def sold_out(self): return (self.stock or 0) <= 0
    @property
    def main_image(self):
        return next((i for i in self.images if i.is_main), self.images[0] if self.images else None)

class ProductImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    is_main = db.Column(db.Boolean, default=False)

class Enquiry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(24), unique=True, nullable=False, default=lambda: "SC-" + secrets.token_hex(4).upper())
    customer_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    contact_address = db.Column(db.Text, nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"))
    product = db.relationship("Product")
    size = db.Column(db.String(40), default="")
    colour = db.Column(db.String(60), default="")
    quantity = db.Column(db.Integer, default=1)
    message = db.Column(db.Text, default="")
    status = db.Column(db.String(30), default="New")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Activity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey("admin.id"))
    action = db.Column(db.String(250), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    body = db.Column(db.Text, default="")
    read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id): return db.session.get(Admin, int(user_id))

def owner_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.role != "owner":
            abort(403)
        return fn(*args, **kwargs)
    return wrapper

def log_action(message):
    db.session.add(Activity(admin_id=current_user.id, action=message))
    db.session.commit()

def allowed_file(filename):
    return "." in filename and filename.rsplit(".",1)[1].lower() in ALLOWED

@app.context_processor
def inject_globals():
    return {"site_name":"Savii Closet", "tagline":"FASHION ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â¢ STYLE ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â¢ YOU"}

@app.route("/")
def home():
    featured = Product.query.filter_by(featured=True).order_by(Product.created_at.desc()).limit(8).all()
    latest = Product.query.order_by(Product.created_at.desc()).limit(12).all()
    categories = Category.query.order_by(Category.name).all()
    return render_template("home.html", featured=featured, products=latest, categories=categories)

@app.route("/dresses")
def dresses():
    q = request.args.get("q","").strip()
    category_id = request.args.get("category","")
    size = request.args.get("size","").strip()
    colour = request.args.get("colour","").strip()
    query = Product.query
    if q: query = query.filter(Product.name.ilike(f"%{q}%"))
    if category_id.isdigit(): query = query.filter_by(category_id=int(category_id))
    if size: query = query.filter(Product.sizes.ilike(f"%{size}%"))
    if colour: query = query.filter(Product.colours.ilike(f"%{colour}%"))
    sort = request.args.get("sort","latest")
    if sort == "price_low": query = query.order_by(Product.price.asc())
    elif sort == "price_high": query = query.order_by(Product.price.desc())
    else: query = query.order_by(Product.created_at.desc())
    return render_template("dresses.html", products=query.all(), categories=Category.query.all())

@app.route("/dress/<int:product_id>")
def dress_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template("dress_detail.html", product=product)

@app.route("/enquire/<int:product_id>", methods=["POST"])
def enquire(product_id):
    product = Product.query.get_or_404(product_id)
    name = request.form.get("customer_name","").strip()
    phone = request.form.get("phone","").strip()
    address = request.form.get("contact_address","").strip()
    quantity = request.form.get("quantity","1")
    if not name or not phone or not address:
        flash("Please enter your name, phone number and contact address.", "error")
        return redirect(url_for("dress_detail", product_id=product.id))
    try: quantity = max(1, min(20, int(quantity)))
    except ValueError: quantity = 1
    item = Enquiry(customer_name=name, phone=phone, contact_address=address,
                   product=product, size=request.form.get("size",""),
                   colour=request.form.get("colour",""), quantity=quantity,
                   message=request.form.get("message","").strip())
    db.session.add(item)
    db.session.add(Notification(title="New customer enquiry", body=f"{name} is interested in {product.name} ({item.reference})."))
    db.session.commit()
    return render_template("enquiry_success.html", enquiry=item)

@app.route("/wishlist")
def wishlist():
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template("wishlist.html", products=products)

@app.route("/admin/login", methods=["GET","POST"])
def admin_login():
    if current_user.is_authenticated: return redirect(url_for("admin_dashboard"))
    if request.method == "POST":
        username = request.form.get("username","").strip()
        user = Admin.query.filter_by(username=username, active=True).first()
        if user and user.check_password(request.form.get("password","")):
            login_user(user)
            return redirect(url_for("admin_dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("admin/login.html")
@app.route("/admin/first-setup", methods=["GET", "POST"])
def admin_first_setup():
    if Admin.query.count() > 0:
        return "Owner setup is already completed.", 403

    setup_code = app.config.get("OWNER_SETUP_CODE", "")
    if not setup_code:
        return "Owner setup is unavailable.", 404

    if request.method == "POST":
        entered_code = request.form.get("setup_code", "")
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not secrets.compare_digest(entered_code, setup_code):
            flash("Invalid setup code.", "error")
        elif not all([name, email, username, password]):
            flash("Please fill all fields.", "error")
        elif len(password) < 10:
            flash("Password must be at least 10 characters.", "error")
        elif password != confirm_password:
            flash("Passwords do not match.", "error")
        elif Admin.query.filter(
            (Admin.username == username) | (Admin.email == email)
        ).first():
            flash("Username or email already exists.", "error")
        else:
            owner = Admin(
                name=name,
                email=email,
                username=username,
                role="owner",
                active=True
            )
            owner.set_password(password)
            db.session.add(owner)
            db.session.commit()
            flash("Owner account created. Please log in.", "success")
            return redirect(url_for("admin_login"))

    return render_template("admin/first_setup.html")

@app.route("/admin/logout")
@login_required
def admin_logout():
    logout_user()
    return redirect(url_for("home"))

@app.route("/admin")
@login_required
def admin_dashboard():
    return render_template("admin/dashboard.html",
        product_count=Product.query.count(),
        available_count=Product.query.filter(Product.stock > 0).count(),
        sold_count=Product.query.filter(Product.stock <= 0).count(),
        enquiry_count=Enquiry.query.count(),
        new_count=Enquiry.query.filter_by(status="New").count(),
        enquiries=Enquiry.query.order_by(Enquiry.created_at.desc()).limit(8).all(),
        notifications=Notification.query.order_by(Notification.created_at.desc()).limit(8).all())

@app.route("/admin/products")
@login_required
def admin_products():
    return render_template("admin/products.html", products=Product.query.order_by(Product.created_at.desc()).all())

@app.route("/admin/products/new", methods=["GET","POST"])
@login_required
def product_new():
    if request.method == "POST":
        try: price = Decimal(request.form.get("price","0"))
        except InvalidOperation: price = Decimal("0")
        product = Product(name=request.form.get("name","").strip(), style=request.form.get("style","").strip(),
            description=request.form.get("description","").strip(), price=price,
            sizes=request.form.get("sizes",""), colours=request.form.get("colours",""),
            stock=max(0, int(request.form.get("stock",0) or 0)),
            featured=bool(request.form.get("featured")), category_id=request.form.get("category_id") or None)
        if not product.name or price <= 0:
            flash("Dress name and a valid price are required.", "error")
            return redirect(url_for("product_new"))
        db.session.add(product); db.session.flush()
        uploads = request.files.getlist("photos")
        for index, file in enumerate(uploads):
            if file and file.filename and allowed_file(file.filename):
                ext = file.filename.rsplit(".",1)[1].lower()
                filename = f"{uuid.uuid4().hex}.{ext}"
                file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                db.session.add(ProductImage(product_id=product.id, filename=filename, is_main=(index==0)))
        db.session.commit()
        log_action(f"Added product: {product.name}")
        flash("Dress added successfully.", "success")
        return redirect(url_for("admin_products"))
    return render_template("admin/product_form.html", product=None, categories=Category.query.all())

@app.route("/admin/products/<int:product_id>/edit", methods=["GET","POST"])
@login_required
def product_edit(product_id):
    product = Product.query.get_or_404(product_id)
    if request.method == "POST":
        product.name=request.form.get("name","").strip()
        product.style=request.form.get("style","").strip()
        product.description=request.form.get("description","").strip()
        product.price=Decimal(request.form.get("price","0"))
        product.sizes=request.form.get("sizes","")
        product.colours=request.form.get("colours","")
        product.stock=max(0,int(request.form.get("stock",0) or 0))
        product.featured=bool(request.form.get("featured"))
        product.category_id=request.form.get("category_id") or None
        for file in request.files.getlist("photos"):
            if file and file.filename and allowed_file(file.filename):
                ext=file.filename.rsplit(".",1)[1].lower(); filename=f"{uuid.uuid4().hex}.{ext}"
                file.save(os.path.join(app.config["UPLOAD_FOLDER"],filename))
                db.session.add(ProductImage(product_id=product.id,filename=filename,is_main=(not product.images)))
        db.session.commit(); log_action(f"Updated product: {product.name}")
        flash("Product updated.", "success"); return redirect(url_for("admin_products"))
    return render_template("admin/product_form.html", product=product, categories=Category.query.all())

@app.route("/admin/products/<int:product_id>/delete", methods=["POST"])
@login_required
def product_delete(product_id):
    product=Product.query.get_or_404(product_id)
    name=product.name
    db.session.delete(product); db.session.commit(); log_action(f"Deleted product: {name}")
    flash("Product deleted.", "success"); return redirect(url_for("admin_products"))

@app.route("/admin/categories", methods=["GET","POST"])
@login_required
def admin_categories():
    if request.method=="POST":
        name=request.form.get("name","").strip()
        if name and not Category.query.filter_by(name=name).first():
            db.session.add(Category(name=name)); db.session.commit(); log_action(f"Added category: {name}")
        return redirect(url_for("admin_categories"))
    return render_template("admin/categories.html", categories=Category.query.order_by(Category.name).all())

@app.route("/admin/enquiries")
@login_required
def admin_enquiries():
    return render_template("admin/enquiries.html", enquiries=Enquiry.query.order_by(Enquiry.created_at.desc()).all())

@app.route("/admin/enquiries/<int:enquiry_id>/status", methods=["POST"])
@login_required
def enquiry_status(enquiry_id):
    item=Enquiry.query.get_or_404(enquiry_id)
    item.status=request.form.get("status","New")
    db.session.commit(); log_action(f"Changed enquiry {item.reference} to {item.status}")
    return redirect(url_for("admin_enquiries"))

@app.route("/admin/team", methods=["GET","POST"])
@owner_required
def admin_team():
    if request.method=="POST":
        name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower()
        username=request.form.get("username","").strip(); password=request.form.get("password","")
        if len(password)<10 or not name or not email or not username:
            flash("Fill all fields; password must be at least 10 characters.", "error")
        elif Admin.query.filter((Admin.username==username)|(Admin.email==email)).first():
            flash("Username or email already exists.", "error")
        else:
            member=Admin(name=name,email=email,username=username,role="partner")
            member.set_password(password); db.session.add(member); db.session.commit()
            log_action(f"Invited partner admin: {username}")
            flash("Partner account created. Share credentials securely.", "success")
        return redirect(url_for("admin_team"))
    return render_template("admin/team.html", members=Admin.query.order_by(Admin.created_at).all())

@app.route("/admin/settings", methods=["GET","POST"])
@login_required
def admin_settings():
    if request.method=="POST":
        username=request.form.get("username","").strip()
        current=request.form.get("current_password","")
        new=request.form.get("new_password","")
        if not current_user.check_password(current):
            flash("Current password is incorrect.", "error")
        elif username and Admin.query.filter(Admin.username==username,Admin.id!=current_user.id).first():
            flash("Username already taken.", "error")
        elif new and len(new)<10:
            flash("New password must be at least 10 characters.", "error")
        else:
            if username: current_user.username=username
            if new: current_user.set_password(new)
            db.session.commit(); flash("Account settings updated.", "success")
        return redirect(url_for("admin_settings"))
    return render_template("admin/settings.html")

@app.route("/admin/reports")
@login_required
def admin_reports():
    return render_template("admin/reports.html", products=Product.query.order_by(Product.stock.asc()).all(),
        activities=Activity.query.order_by(Activity.created_at.desc()).limit(30).all())



@app.route("/api/assistant", methods=["POST"])
@csrf.exempt
def assistant():
    data = request.get_json(silent=True) or {}
    question = (data.get("message") or "").strip()[:1200]
    lang = (data.get("language") or "en").lower()
    q = question.lower().strip()
    te = lang == "te"

    if not q:
        return jsonify(reply="Please type your question."), 400

    # Friendly conversation
        # Friendly conversation
    clean = re.sub(r"[!?. ,]+", " ", q).strip()

    greetings = [
        "hi", "hii", "hiii", "hello", "hey", "hey savii",
        "hi savii", "hii savii", "hiii savii", "hello savii",
        "good morning", "good afternoon", "good evening",
        "namaste", "namaskaram"
    ]

    if clean in greetings:
        reply = (
            "\u0c39\u0c3e\u0c2f\u0c4d! \u0c38\u0c3e\u0c35\u0c40 \u0c15\u0c4d\u0c32\u0c4b\u0c38\u0c46\u0c1f\u0c4d\u200c\u0c15\u0c41 \u0c38\u0c4d\u0c35\u0c3e\u0c17\u0c24\u0c02! \u0c2e\u0c40\u0c15\u0c41 \u0c0e\u0c32\u0c3e \u0c38\u0c39\u0c3e\u0c2f\u0c02 \u0c1a\u0c47\u0c2f\u0c17\u0c32\u0c28\u0c41?"
            if te else
            "Hiii! Welcome to Savii Closet! How can I help you today?"
        )
        return jsonify(reply=reply, ai_enabled=False, mode="free_catalogue")

    if any(x in clean for x in ["thank you", "thanks", "thankyou", "thank u"]):
        reply = "???? ???????! ??" if te else "You're welcome! ?? Happy to help!"
        return jsonify(reply=reply, ai_enabled=False, mode="free_catalogue")

    if any(x in clean for x in ["how are you", "ela unnav", "ela unnava", "bagunnava"]):
        reply = (
            "\u0c28\u0c47\u0c28\u0c41 \u0c2c\u0c3e\u0c17\u0c41\u0c28\u0c4d\u0c28\u0c3e\u0c28\u0c41! \u0c2e\u0c40\u0c15\u0c41 \u0c0f \u0c21\u0c4d\u0c30\u0c46\u0c38\u0c4d \u0c15\u0c3e\u0c35\u0c3e\u0c32\u0c3f?"
            if te else
            "I'm doing great! How can I help you find a lovely outfit?"
        )
        return jsonify(reply=reply, ai_enabled=False, mode="free_catalogue")
    # Product category matching
       # Product category matching
    products = Product.query.order_by(Product.created_at.desc()).all()

    category_aliases = {
        "Casual Wear": ["casual wear", "casual", "daily wear", "daily use"],
        "Party Wear": ["party wear", "party"],
        "Western Wear": ["western wear", "western"],
        "Ethnic Wear": ["ethnic wear", "ethnic", "traditional"],
        "Kurtis": ["kurtis", "kurti", "kurthi", "kurthilu"],
        "Sarees": ["sarees", "saree"],
        "Dresses": ["dresses", "dress"],
        "Tops": ["tops", "top"],
        "Leggings": ["leggings", "legging"]
    }

    requested_category = None
    requested_size = None

    for category, aliases in category_aliases.items():
        if any(
            re.search(r"(?<![a-z])" + re.escape(alias) + r"(?![a-z])", q)
            for alias in aliases
        ):
            requested_category = category
            break

    requested_color = None
    available_colors = set()

    for p in products:
        for color in (p.colours or "").split(","):
            color = color.strip().lower()
            if color:
                available_colors.add(color)

    for color in sorted(available_colors, key=len, reverse=True):
        if re.search(r"(?<![a-z])" + re.escape(color) + r"(?![a-z])", q):
            requested_color = color
            break

    product_intent = (
        requested_category is not None
        or requested_color is not None
        or any(word in q for word in [
            "kavali", "kaavali", "unnaya", "unnda", "undha", "unda",
            "unnai", "unnayi", "choopinchu", "chupinchu",
            "show", "available", "want", "looking for", "need", "have"
        ])
    )

    if not product_intent:
        reply = (
            "I'm here to help! Ask me about dresses, sarees, kurtis, sizes, colours or prices."
        )
        return jsonify(reply=reply, ai_enabled=False, mode="free_catalogue")

    matches = []

    for p in products:
        actual_category = (p.category.name if p.category else "").strip().lower()

        if requested_category and actual_category != requested_category.lower():
            continue

        if requested_size:
            sizes = [x.strip().upper() for x in (p.sizes or "").split(",")]
            if requested_size not in sizes:
                continue

        if p.sold_out:
            continue

        matches.append(p)


    if requested_category and not matches:
        reply = (
            f"\u0c15\u0c4d\u0c37\u0c2e\u0c3f\u0c02\u0c1a\u0c02\u0c21\u0c3f, \u0c2a\u0c4d\u0c30\u0c38\u0c4d\u0c24\u0c41\u0c24\u0c02 {requested_category} \u0c05\u0c02\u0c26\u0c41\u0c2c\u0c3e\u0c1f\u0c41\u0c32\u0c4b \u0c32\u0c47\u0c35\u0c41."
            if te else
            f"Sorry, no {requested_category} products are currently available."
        )
        return jsonify(reply=reply, ai_enabled=False, mode="free_catalogue")

    if matches:
        rows = []
        for p in matches[:8]:
            category = p.category.name if p.category else "Other"
            rows.append(
                f"\u2022 {p.name} | {category} | \u20b9{p.price} | "
                f"Sizes: {p.sizes or 'Not listed'} | "
                f"Colours: {p.colours or 'Not listed'} | /dress/{p.id}"
            )

        reply = (
            "\u0c07\u0c35\u0c3f \u0c05\u0c02\u0c26\u0c41\u0c2c\u0c3e\u0c1f\u0c41\u0c32\u0c4b \u0c09\u0c28\u0c4d\u0c28 \u0c21\u0c4d\u0c30\u0c46\u0c38\u0c4d\u0c32\u0c41:"
            if te else
            "Here are the matching available dresses:"
        )
        reply += "\n" + "\n".join(rows)
    else:
        reply = (
            "\u0c15\u0c4d\u0c37\u0c2e\u0c3f\u0c02\u0c1a\u0c02\u0c21\u0c3f, \u0c2e\u0c40\u0c15\u0c41 \u0c38\u0c30\u0c3f\u0c2a\u0c4b\u0c2f\u0c47 \u0c21\u0c4d\u0c30\u0c46\u0c38\u0c4d\u0c32\u0c41 \u0c26\u0c4a\u0c30\u0c15\u0c32\u0c47\u0c26\u0c41."
            if te else
            "Sorry, I couldn't find matching available products."
        )

    return jsonify(reply=reply, ai_enabled=False, mode="free_catalogue")
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
