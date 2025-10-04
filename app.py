import os
import base64
import uuid
from datetime import datetime
from urllib.parse import urlparse, urljoin

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    send_from_directory,
)
from werkzeug.utils import send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user,
)
from flask_socketio import SocketIO, join_room
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from sqlalchemy import func
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "instance", "library.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
COVER_FOLDER = os.path.join(UPLOAD_FOLDER, "covers")
PDF_FOLDER = os.path.join(UPLOAD_FOLDER, "pdfs")

# Update folders to use app.root_path after app creation
ALLOWED_EXTENSIONS = {"pdf"}
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
ALLOWED_CATEGORIES = {
    "python", "ai", "data science", "java", "c++", "other", "cs"
}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DATABASE_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25MB

# Update folders to use app.root_path
PDF_FOLDER = os.path.join(app.root_path, "static", "uploads", "pdfs")
COVER_FOLDER = os.path.join(app.root_path, "static", "uploads", "covers")

socketio = SocketIO(app, async_mode=os.environ.get("SOCKETIO_ASYNC_MODE", "threading"))
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


@app.context_processor
def inject_datetime():
    return {"datetime": datetime}


# Association Tables --------------------------------------------------------
class Bookmark(db.Model):
    __tablename__ = "bookmarks"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Download(db.Model):
    __tablename__ = "downloads"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    title = db.Column(db.String(128))
    message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)


class BookReview(db.Model):
    __tablename__ = "book_reviews"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    review_text = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Feedback(db.Model):
    __tablename__ = "feedback"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    feedback_type = db.Column(db.String(50), nullable=False)
    feedback_text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)


class Announcement(db.Model):
    __tablename__ = "announcements"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    announcement_type = db.Column(db.String(50), default="info")  # info, warning, success, danger
    is_active = db.Column(db.Boolean, default=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = db.relationship("User", backref="announcements")


# Models --------------------------------------------------------------------
class User(db.Model, UserMixin):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="user")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bookmarks = db.relationship("Bookmark", backref="user", cascade="all, delete-orphan")
    downloads = db.relationship("Download", backref="user", cascade="all, delete-orphan")
    reviews = db.relationship("BookReview", backref="user", cascade="all, delete-orphan")
    notifications = db.relationship("Notification", backref="user", cascade="all, delete-orphan")
    feedback = db.relationship("Feedback", backref="user", cascade="all, delete-orphan")

    @property
    def is_admin(self):
        return self.role == "admin"


class Book(db.Model):
    __tablename__ = "books"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(100))
    publication_year = db.Column(db.Integer)
    cover_image = db.Column(db.String(255))
    pdf_file = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bookmarks = db.relationship("Bookmark", backref="book", cascade="all, delete-orphan")
    downloads = db.relationship("Download", backref="book", cascade="all, delete-orphan")
    reviews = db.relationship("BookReview", backref="book", cascade="all, delete-orphan")

    view_count = db.Column(db.Integer, default=0)
    search_hits = db.Column(db.Integer, default=0)

    def average_rating(self):
        if not self.reviews:
            return 0
        return round(sum(review.rating for review in self.reviews) / len(self.reviews), 2)

    def rating_breakdown(self):
        breakdown = {stars: 0 for stars in range(1, 6)}
        for review in self.reviews:
            breakdown[review.rating] += 1
        return breakdown


# Login management ----------------------------------------------------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Utility functions ---------------------------------------------------------
def allowed_file(filename, file_types):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in file_types


def is_safe_url(target):
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return (
        test_url.scheme in ("http", "https")
        and ref_url.netloc == test_url.netloc
    )


def ensure_upload_folders():
    os.makedirs(COVER_FOLDER, exist_ok=True)
    os.makedirs(PDF_FOLDER, exist_ok=True)


def seed_database():
    if User.query.count() > 0:
        return

    ensure_upload_folders()

    placeholder_cover = os.path.join(COVER_FOLDER, "placeholder.png")
    if not os.path.exists(placeholder_cover):
        placeholder_png = (
            b"iVBORw0KGgoAAAANSUhEUgAAASwAAADICAYAAABZ5+QbAAAACXBIWXMAAAsTAAALEwEAmpwY"
            b"AAADP0lEQVR4nO3VMQ0AAAzDsO5fNCA/PJIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
            b"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAsMsBu0AAAWnA8D4AAAAASUVORK5CYII="
        )
        with open(placeholder_cover, "wb") as cover_file:
            cover_file.write(base64.b64decode(placeholder_png))

    # Create Smart Library logo
    logo_path = os.path.join(BASE_DIR, "static", "logo.png")
    if not os.path.exists(logo_path):
        # Simple logo with "SL" text - you can replace this with a proper logo
        logo_png = (
            b"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
        )
        with open(logo_path, "wb") as logo_file:
            logo_file.write(base64.b64decode(logo_png))

    sample_pdf = os.path.join(PDF_FOLDER, "sample.pdf")
    if not os.path.exists(sample_pdf):
        pdf_content = (
            "%PDF-1.1\n"
            "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
            "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
            "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n"
            "4 0 obj << /Length 55 >> stream\nBT /F1 24 Tf 50 100 Td (Smart Library Sample PDF) Tj ET\nendstream endobj\n"
            "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
            "xref\n0 6\n0000000000 65535 f \n0000000010 00000 n \n0000000060 00000 n \n0000000117 00000 n \n0000000277 00000 n \n0000000381 00000 n \n"
            "trailer << /Size 6 /Root 1 0 R >>\nstartxref\n451\n%%EOF"
        )
        with open(sample_pdf, "w", encoding="latin-1") as pdf_file:
            pdf_file.write(pdf_content)

    admin = User(
        name="Admin User",
        email="admin@example.com",
        password_hash=generate_password_hash("AdminPass123", method="pbkdf2:sha256"),
        role="admin",
    )
    user = User(
        name="Demo User",
        email="user@example.com",
        password_hash=generate_password_hash("UserPass123", method="pbkdf2:sha256"),
        role="user",
    )
    db.session.add_all([admin, user])

    seed_books = [
        {
            "title": "Clean Code",
            "author": "Robert C. Martin",
            "description": "Best practices for writing clean, maintainable software.",
            "category": "Programming",
            "publication_year": 2008,
        },
        {
            "title": "The Pragmatic Programmer",
            "author": "Andrew Hunt, David Thomas",
            "description": "From Journeyman to Master - software craftsmanship guidance.",
            "category": "Programming",
            "publication_year": 1999,
        },
        {
            "title": "Design Patterns",
            "author": "Erich Gamma et al.",
            "description": "Elements of reusable object-oriented software.",
            "category": "Software Engineering",
            "publication_year": 1994,
        },
        {
            "title": "Artificial Intelligence: A Modern Approach",
            "author": "Stuart Russell, Peter Norvig",
            "description": "Comprehensive introduction to AI.",
            "category": "AI",
            "publication_year": 2020,
        },
        {
            "title": "Deep Learning",
            "author": "Ian Goodfellow, Yoshua Bengio, Aaron Courville",
            "description": "Foundations of deep learning.",
            "category": "Machine Learning",
            "publication_year": 2016,
        },
        {
            "title": "Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow",
            "author": "Aurélien Géron",
            "description": "Practical ML techniques with Python.",
            "category": "Machine Learning",
            "publication_year": 2022,
        },
        {
            "title": "Fluent Python",
            "author": "Luciano Ramalho",
            "description": "Actionable insights for writing idiomatic Python.",
            "category": "Programming",
            "publication_year": 2022,
        },
        {
            "title": "Data Structures and Algorithms in Python",
            "author": "Michael T. Goodrich",
            "description": "Classic algorithms and data structures with Python implementations.",
            "category": "Algorithms",
            "publication_year": 2013,
        },
        {
            "title": "Introduction to Algorithms",
            "author": "Cormen, Leiserson, Rivest, Stein",
            "description": "CLRS - authoritative algorithms text.",
            "category": "Algorithms",
            "publication_year": 2022,
        },
        {
            "title": "You Don't Know JS Yet",
            "author": "Kyle Simpson",
            "description": "In-depth exploration of modern JavaScript.",
            "category": "Programming",
            "publication_year": 2020,
        },
        {
            "title": "Refactoring",
            "author": "Martin Fowler",
            "description": "Improving the design of existing code for maintainability.",
            "category": "Software Engineering",
            "publication_year": 2018,
        },
        {
            "title": "Site Reliability Engineering",
            "author": "Betsy Beyer, Chris Jones, Jennifer Petoff, Niall Richard Murphy",
            "description": "Google's approach to ensuring reliable, scalable systems.",
            "category": "DevOps",
            "publication_year": 2016,
        },
        {
            "title": "Building Microservices",
            "author": "Sam Newman",
            "description": "Designing fine-grained systems with microservices architecture.",
            "category": "Software Architecture",
            "publication_year": 2021,
        },
        {
            "title": "Designing Data-Intensive Applications",
            "author": "Martin Kleppmann",
            "description": "Big ideas behind scalable, fault-tolerant data systems.",
            "category": "Data Engineering",
            "publication_year": 2017,
        },
        {
            "title": "The Phoenix Project",
            "author": "Gene Kim, Kevin Behr, George Spafford",
            "description": "Lessons on DevOps, business, and winning through IT.",
            "category": "DevOps",
            "publication_year": 2013,
        },
        {
            "title": "Accelerate",
            "author": "Nicole Forsgren, Jez Humble, Gene Kim",
            "description": "Science-backed strategies for high-performing technology organizations.",
            "category": "DevOps",
            "publication_year": 2018,
        },
        {
            "title": "Effective Python",
            "author": "Brett Slatkin",
            "description": "59 specific ways to write better Python.",
            "category": "Programming",
            "publication_year": 2020,
        },
        {
            "title": "Python for Data Analysis",
            "author": "Wes McKinney",
            "description": "Data wrangling with pandas, NumPy, and Jupyter.",
            "category": "Data Science",
            "publication_year": 2022,
        },
        {
            "title": "Natural Language Processing with Python",
            "author": "Steven Bird, Ewan Klein, Edward Loper",
            "description": "Foundational NLP concepts with the NLTK toolkit.",
            "category": "AI",
            "publication_year": 2009,
        },
    ]

    for book_data in seed_books:
        book = Book(
            cover_image=None,
            pdf_file="sample.pdf",
            **book_data,
        )
        db.session.add(book)

    db.session.commit()


# TF-IDF Search & Recommendations ------------------------------------------
def build_tfidf_matrix(books):
    if not books:
        return None, None

    documents = []
    for book in books:
        combined_text = " ".join(
            part
            for part in [book.title, book.author, book.description or "", book.category or ""]
            if part
        )
        documents.append(combined_text)

    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform(documents)
    return vectorizer, tfidf_matrix


def compute_search_results(query, books, limit=None):
    if not query:
        return []

    vectorizer, tfidf_matrix = build_tfidf_matrix(books)
    if vectorizer is None:
        return []

    query_vec = vectorizer.transform([query])
    cosine_similarities = linear_kernel(query_vec, tfidf_matrix).flatten()
    ranked_books = sorted(zip(books, cosine_similarities), key=lambda x: x[1], reverse=True)
    if limit:
        ranked_books = ranked_books[:limit]
    return ranked_books


def recommend_books(book_id, top_n=5):
    books = Book.query.order_by(Book.id).all()
    vectorizer, tfidf_matrix = build_tfidf_matrix(books)
    if vectorizer is None:
        return []

    index_by_id = {book.id: idx for idx, book in enumerate(books)}
    if book_id not in index_by_id:
        return []

    cosine_sim = linear_kernel(tfidf_matrix, tfidf_matrix)
    idx = index_by_id[book_id]
    sim_scores = list(enumerate(cosine_sim[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    sim_scores = [item for item in sim_scores if item[0] != idx][:top_n]
    return [books[i] for i, _ in sim_scores]


def trending_books(limit=6):
    """
    Calculate trending books based on multiple engagement metrics.
    Weights: Downloads (3x), Bookmarks (2x), Views (0.5x), Search Hits (1x)
    """
    books = Book.query.all()
    if not books:
        return []
    
    scored = []
    for book in books:
        # Calculate weighted score based on engagement metrics
        downloads_score = len(book.downloads) * 3
        bookmarks_score = len(book.bookmarks) * 2
        views_score = (book.view_count or 0) * 0.5
        search_score = (book.search_hits or 0) * 1
        
        total_score = downloads_score + bookmarks_score + views_score + search_score
        
        # Only include books with some engagement
        if total_score > 0:
            scored.append((book, total_score))
    
    # Sort by score in descending order
    scored.sort(key=lambda item: item[1], reverse=True)
    
    # Return top N books
    return [book for book, _ in scored[:limit]]


def get_user_recommendations(user, max_results=8):
    """
    Build personalized recommendations for a user using content-based filtering on
    their most recent bookmarks. Falls back to trending books if no bookmarks exist.
    """
    try:
        # Get the user's most recent bookmarked books (up to 5 seeds)
        recent_bookmarks = (
            Bookmark.query.filter_by(user_id=user.id)
            .order_by(Bookmark.created_at.desc())
            .limit(5)
            .all()
        )
        seed_ids = [b.book_id for b in recent_bookmarks]
        if not seed_ids:
            return trending_books(limit=max_results)

        seen = set(seed_ids)
        results = []
        for seed_id in seed_ids:
            similar = recommend_books(seed_id, top_n=5)
            for book in similar:
                if book.id not in seen:
                    results.append(book)
                    seen.add(book.id)
                    if len(results) >= max_results:
                        return results[:max_results]
        # If we have fewer than desired, top up with trending
        if len(results) < max_results:
            for t in trending_books(limit=max_results * 2):
                if t.id not in seen:
                    results.append(t)
                    seen.add(t.id)
                if len(results) >= max_results:
                    break
        return results[:max_results]
    except Exception:
        # On any failure, gracefully fallback to trending
        return trending_books(limit=max_results)


# Routes --------------------------------------------------------------------
@app.route("/")
def index():
    featured = trending_books(limit=6)
    return render_template("index.html", featured_books=featured)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    next_url = request.args.get("next")
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter(func.lower(User.email) == func.lower(email)).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash("Logged in successfully", "success")
            if next_url and is_safe_url(next_url):
                return redirect(next_url)
            else:
                if user.is_admin:
                    return redirect(url_for("admin_dashboard"))
                else:
                    return redirect(url_for("dashboard"))

        flash("Invalid credentials", "danger")

    return render_template("auth/login.html", next=next_url)


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    next_url = request.args.get("next")
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")

        if User.query.filter(func.lower(User.email) == func.lower(email)).first():
            flash("Email already registered", "warning")
            return redirect(url_for("register", next=next_url))

        hashed_password = generate_password_hash(password, method="pbkdf2:sha256")
        user = User(name=name, email=email, password_hash=hashed_password)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful. Please log in.", "success")
        login_redirect = url_for("login")
        if next_url and is_safe_url(next_url):
            login_redirect = url_for("login", next=next_url)
        return redirect(login_redirect)

    return render_template("auth/register.html", next=next_url)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully", "info")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    latest_books = Book.query.order_by(Book.created_at.desc()).limit(8).all()
    bookmarked_books = [bookmark.book for bookmark in current_user.bookmarks]
    trending = trending_books(limit=6)
    recommended_books = get_user_recommendations(current_user)
    notifications = (
        Notification.query.filter(
            (Notification.user_id == current_user.id) | (Notification.user_id.is_(None))
        )
        .order_by(Notification.created_at.desc())
        .limit(10)
        .all()
    )

    # Fetch user-specific data for dashboard
    user_data = {
        "name": current_user.name,
        "email": current_user.email,
        "role": current_user.role,
    }

    return render_template(
        "dashboard.html",
        latest_books=latest_books,
        bookmarked_books=bookmarked_books,
        trending_books=trending,
        recommended_books=recommended_books,
        notifications=notifications,
        user_data=user_data,
    )


@app.route("/bookmarks")
@login_required
def bookmarks():
    """Display user's bookmarked books"""
    bookmarked_books = [bookmark.book for bookmark in current_user.bookmarks]
    return render_template(
        "bookmarks.html",
        bookmarked_books=bookmarked_books
    )


@app.route("/notifications")
@login_required
def notifications_page():
    """Display user's notifications"""
    notifications = (
        Notification.query.filter(
            (Notification.user_id == current_user.id) | (Notification.user_id.is_(None))
        )
        .order_by(Notification.created_at.desc())
        .all()
    )
    return render_template(
        "notifications.html",
        notifications=notifications
    )


@app.route("/feedback", methods=["GET", "POST"])
@login_required
def feedback():
    """Handle user feedback submission"""
    if request.method == "POST":
        feedback_text = request.form.get("feedback_text")
        feedback_type = request.form.get("feedback_type", "general")
        
        if feedback_text:
            # Create feedback entry for admin review
            new_feedback = Feedback(
                user_id=current_user.id,
                feedback_type=feedback_type,
                feedback_text=feedback_text
            )
            db.session.add(new_feedback)
            db.session.commit()
            flash("Thank you for your feedback!", "success")
            return redirect(url_for("feedback"))
    
    return render_template("feedback.html")


@app.route("/trending")
@login_required
def trending_page():
    """Display trending books page"""
    trending = trending_books(limit=12)
    
    # Calculate engagement stats for display
    trending_with_stats = []
    for book in trending:
        stats = {
            'downloads': len(book.downloads),
            'bookmarks': len(book.bookmarks),
            'views': book.view_count or 0,
            'search_hits': book.search_hits or 0,
            'total_score': (len(book.downloads) * 3) + (len(book.bookmarks) * 2) + 
                          ((book.view_count or 0) * 0.5) + ((book.search_hits or 0) * 1)
        }
        trending_with_stats.append((book, stats))
    
    return render_template(
        "trending.html",
        trending_books=trending_with_stats
    )


@app.route("/books")
@login_required
def all_books():
    query = request.args.get("q", "").strip()
    category = request.args.get("category")

    books_query = Book.query
    if category:
        books_query = books_query.filter(func.lower(Book.category) == func.lower(category))

    books = books_query.order_by(Book.title).all()

    ranked_books = []
    if query:
        search_filter = f"%{query}%"
        books = Book.query.filter(
            (func.lower(Book.title).like(func.lower(search_filter))) |
            (func.lower(Book.author).like(func.lower(search_filter))) |
            (func.lower(Book.category).like(func.lower(search_filter))) |
            (func.lower(Book.description).like(func.lower(search_filter)))
        ).order_by(Book.title).all()
        ranked_books = []

    categories = sorted({book.category for book in Book.query.all() if book.category})
    return render_template(
        "books.html",
        books=books,
        categories=categories,
        query=query,
        selected_category=category,
        ranked_books=ranked_books,
    )


@app.route("/books/<int:book_id>")
@login_required
def book_detail(book_id):
    book = Book.query.get_or_404(book_id)
    book.view_count = (book.view_count or 0) + 1
    db.session.commit()

    reviews = BookReview.query.filter_by(book_id=book_id).order_by(BookReview.updated_at.desc()).all()
    user_review = None
    if current_user.is_authenticated:
        user_review = BookReview.query.filter_by(user_id=current_user.id, book_id=book_id).first()

    recommended = recommend_books(book_id)
    return render_template(
        "book_detail.html",
        book=book,
        reviews=reviews,
        user_review=user_review,
        recommended=recommended,
    )


# API Routes ----------------------------------------------------------------
@app.route("/api/books", methods=["GET"])
def api_books():
    books = Book.query.order_by(Book.title).all()
    return jsonify(
        [
            {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "description": book.description,
                "category": book.category,
                "publication_year": book.publication_year,
                "cover_image": book.cover_image,
                "pdf_file": book.pdf_file,
                "average_rating": book.average_rating(),
            }
            for book in books
        ]
    )


@app.route("/api/books/<int:book_id>", methods=["GET"])
def api_book_detail(book_id):
    book = Book.query.get_or_404(book_id)
    return jsonify(
        {
            "id": book.id,
            "title": book.title,
            "author": book.author,
            "description": book.description,
            "category": book.category,
            "publication_year": book.publication_year,
            "cover_image": book.cover_image,
            "pdf_file": book.pdf_file,
            "average_rating": book.average_rating(),
            "reviews": [
                {
                    "user": review.user.name,
                    "rating": review.rating,
                    "review_text": review.review_text,
                    "updated_at": review.updated_at.isoformat(),
                }
                for review in book.reviews
            ],
        }
    )


@app.route("/api/search")
def search_api():
    """
    API endpoint for TF-IDF based book search with autocomplete suggestions.
    Returns top 5 matching books with similarity scores.
    """
    try:
        query = request.args.get("q", "").strip()
        if not query:
            return jsonify([])

        # Fetch all books for search
        books = Book.query.order_by(Book.id).all()
        if not books:
            return jsonify([])

        # Compute TF-IDF similarity scores
        ranked_books = compute_search_results(query, books, limit=5)

        results = []
        for book, score in ranked_books:
            # Only return books with meaningful similarity scores
            if score > 0:
                # Track search hits for trending calculation
                book.search_hits = (book.search_hits or 0) + 1
                results.append(
                    {
                        "id": book.id,
                        "title": book.title,
                        "author": book.author,
                        "category": book.category or "General",
                        "score": round(float(score), 4),
                    }
                )

        db.session.commit()
        return jsonify(results)
    
    except Exception as e:
        print(f"Search API error: {e}")
        return jsonify({"error": "Search failed"}), 500


@app.route("/api/books/recommend/<int:book_id>")
def recommend_api(book_id):
    recommended_books = recommend_books(book_id)
    return jsonify(
        [
            {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "description": book.description,
            }
            for book in recommended_books
        ]
    )


@app.route("/api/user/bookmark/<int:book_id>", methods=["POST"])
@login_required
def toggle_bookmark(book_id):
    Book.query.get_or_404(book_id)
    bookmark = Bookmark.query.filter_by(user_id=current_user.id, book_id=book_id).first()
    if bookmark:
        db.session.delete(bookmark)
        db.session.commit()
        return jsonify({"bookmarked": False})
    bookmark = Bookmark(user_id=current_user.id, book_id=book_id)
    db.session.add(bookmark)
    db.session.commit()
    return jsonify({"bookmarked": True})


@app.route("/api/books/<int:book_id>/download")
@login_required
def download_book(book_id):
    book = Book.query.get_or_404(book_id)
    if not book.pdf_file:
        return "PDF not available", 404

    download = Download(user_id=current_user.id, book_id=book_id)
    db.session.add(download)
    db.session.commit()

    try:
        return send_from_directory(PDF_FOLDER, book.pdf_file, as_attachment=True)
    except Exception as e:
        return f"PDF file '{book.pdf_file}' not found in {PDF_FOLDER}", 404


@app.route("/cover/<filename>")
def cover(filename):
    try:
        return send_from_directory(COVER_FOLDER, filename)
    except:
        return send_from_directory(COVER_FOLDER, "placeholder.png")


@app.route("/api/books/<int:book_id>/review", methods=["POST"])
@login_required
def submit_review(book_id):
    Book.query.get_or_404(book_id)
    rating = int(request.form.get("rating", 0))
    review_text = request.form.get("review", "")

    if rating < 1 or rating > 5:
        return jsonify({"error": "Invalid rating"}), 400

    review = BookReview.query.filter_by(user_id=current_user.id, book_id=book_id).first()
    if review:
        review.rating = rating
        review.review_text = review_text
    else:
        review = BookReview(
            user_id=current_user.id,
            book_id=book_id,
            rating=rating,
            review_text=review_text,
        )
        db.session.add(review)

    db.session.commit()

    avg = (
        BookReview.query.with_entities(func.avg(BookReview.rating))
        .filter_by(book_id=book_id)
        .scalar()
    )
    return jsonify({"average_rating": round(avg, 2) if avg else None})


@app.route("/api/user/notifications")
@login_required
def notifications_api():
    notifications = (
        Notification.query.filter(
            (Notification.user_id == current_user.id) | (Notification.user_id.is_(None))
        )
        .order_by(Notification.created_at.desc())
        .all()
    )
    return jsonify(
        [
            {
                "id": notification.id,
                "title": notification.title,
                "message": notification.message,
                "created_at": notification.created_at.isoformat(),
                "is_read": notification.is_read,
            }
            for notification in notifications
        ]
    )


# Admin Routes --------------------------------------------------------------
@app.route("/admin")
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash("Access denied", "danger")
        return redirect(url_for("dashboard"))

    total_books = Book.query.count()
    total_downloads = Download.query.count()
    total_feedback = Feedback.query.count()
    total_users = User.query.count()
    total_bookmarks = Bookmark.query.count()
    recent_books = Book.query.order_by(Book.created_at.desc()).limit(5).all()

    # Downloads per day (last 7 days)
    from datetime import timedelta
    downloads_per_day = []
    for i in range(6, -1, -1):
        day = datetime.utcnow() - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        count = Download.query.filter(
            Download.created_at >= day_start,
            Download.created_at < day_end
        ).count()
        downloads_per_day.append({'date': day.strftime('%a'), 'count': count})

    # Bookmarks per day (last 7 days)
    bookmarks_per_day = []
    for i in range(6, -1, -1):
        day = datetime.utcnow() - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        count = Bookmark.query.filter(
            Bookmark.created_at >= day_start,
            Bookmark.created_at < day_end
        ).count()
        bookmarks_per_day.append({'date': day.strftime('%a'), 'count': count})

    # Get recent announcements for dashboard
    announcements = Announcement.query.filter_by(is_active=True).order_by(Announcement.created_at.desc()).limit(3).all()
    
    return render_template(
        "admin/dashboard.html",
        total_books=total_books,
        total_downloads=total_downloads,
        total_feedback=total_feedback,
        total_users=total_users,
        total_bookmarks=total_bookmarks,
        recent_books=recent_books,
        downloads_per_day=downloads_per_day,
        bookmarks_per_day=bookmarks_per_day,
        announcements=announcements,
    )


@app.route("/admin/books")
@login_required
def admin_books():
    if not current_user.is_admin:
        flash("Access denied", "danger")
        return redirect(url_for("dashboard"))

    books = Book.query.order_by(Book.created_at.desc()).all()
    return render_template("admin/manage_books.html", books=books)


@app.route("/admin/feedback")
@login_required
def admin_feedback():
    """Admin feedback management page"""
    if not current_user.is_admin:
        flash("Access denied", "danger")
        return redirect(url_for("dashboard"))

    feedback_list = Feedback.query.order_by(Feedback.created_at.desc()).all()
    return render_template("admin/manage_feedback.html", feedback_list=feedback_list)


@app.route("/api/admin/feedback/<int:feedback_id>/mark-read", methods=["POST"])
@login_required
def mark_feedback_read(feedback_id):
    """Mark feedback as read"""
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403

    feedback_item = Feedback.query.get_or_404(feedback_id)
    feedback_item.is_read = True
    db.session.commit()
    return jsonify({"success": True})


@app.route("/api/admin/feedback/<int:feedback_id>", methods=["DELETE"])
@login_required
def delete_feedback(feedback_id):
    """Delete feedback entry"""
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403

    feedback_item = Feedback.query.get_or_404(feedback_id)
    db.session.delete(feedback_item)
    db.session.commit()
    return jsonify({"success": True})


@app.route("/api/admin/upload", methods=["POST"])
@login_required
def admin_upload():
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403

    title = request.form.get("title")
    author = request.form.get("author")
    description = request.form.get("description")
    category = request.form.get("category")
    publication_year = request.form.get("publication_year")
    cover_file = request.files.get("cover")
    pdf_file = request.files.get("pdf")

    if not all([title, author, description, category, publication_year, cover_file, pdf_file]):
        return jsonify({"error": "All fields are required"}), 400

    if not allowed_file(pdf_file.filename, ALLOWED_EXTENSIONS):
        return jsonify({"error": "Invalid PDF"}), 400

    if pdf_file and not pdf_file.content_type == 'application/pdf':
        return jsonify({"error": "Invalid PDF content"}), 400

    if not allowed_file(cover_file.filename, ALLOWED_IMAGE_EXTENSIONS):
        return jsonify({"error": "Invalid image format"}), 400

    if cover_file and not cover_file.content_type.startswith('image/'):
        return jsonify({"error": "Invalid cover image content"}), 400

    # Enforce category whitelist (programming/CS related)
    if category.lower() not in ALLOWED_CATEGORIES:
        return jsonify({
            "error": "Invalid category. Allowed categories are: " + ", ".join(sorted(ALLOWED_CATEGORIES))
        }), 400

    cover_filename = cover_file.filename
    if '..' in cover_filename or '/' in cover_filename or '\\' in cover_filename:
        return jsonify({"error": "Invalid cover filename"}), 400
    pdf_filename = pdf_file.filename
    if '..' in pdf_filename or '/' in pdf_filename or '\\' in pdf_filename:
        return jsonify({"error": "Invalid PDF filename"}), 400

    ensure_upload_folders()

    # Use normalized filename for saving and database
    cover_path = os.path.join(COVER_FOLDER, cover_filename)
    pdf_path = os.path.join(PDF_FOLDER, pdf_filename)

    print(f"DEBUG: cover_file.filename = {cover_file.filename}")
    print(f"DEBUG: cover_path = {cover_path}")

    # Save cover image file
    try:
        cover_file.save(cover_path)
        cover_image = cover_filename
    except Exception as e:
        print(f"ERROR saving cover image: {e}")
        cover_image = None

    print(f"DEBUG: pdf_file.filename = {pdf_file.filename}")
    print(f"DEBUG: pdf_path = {pdf_path}")

    # Save PDF file
    try:
        pdf_file.save(pdf_path)
        pdf_file_name = pdf_filename
    except Exception as e:
        print(f"ERROR saving PDF file: {e}")
        pdf_file_name = None

    book = Book(
        title=title,
        author=author,
        description=description,
        category=category,
        publication_year=int(publication_year),
        cover_image=cover_image,
        pdf_file=pdf_file_name,
    )

    db.session.add(book)
    db.session.commit()

    socketio.emit(
        "new_book",
        {
            "title": title,
            "author": author,
            "category": category,
        }
    )

    return jsonify({"success": True, "book_id": book.id})


@app.route("/api/admin/books/<int:book_id>", methods=["PUT"])
@login_required
def admin_edit_book(book_id):
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json() or {}
    book = Book.query.get_or_404(book_id)

    for field in ["title", "author", "description", "category", "publication_year"]:
        if field in data and data[field] is not None:
            setattr(book, field, data[field])

    db.session.commit()
    return jsonify({"success": True})


@app.route("/api/admin/books/<int:book_id>", methods=["DELETE"])
@login_required
def admin_delete_book(book_id):
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403

    book = Book.query.get_or_404(book_id)
    cover_path = os.path.join(COVER_FOLDER, book.cover_image) if book.cover_image else None
    pdf_path = os.path.join(PDF_FOLDER, book.pdf_file) if book.pdf_file else None

    db.session.delete(book)
    db.session.commit()

    if cover_path and os.path.exists(cover_path) and os.path.basename(cover_path) != "placeholder.png":
        os.remove(cover_path)
    if pdf_path and os.path.exists(pdf_path) and os.path.basename(pdf_path) != "sample.pdf":
        os.remove(pdf_path)

    return jsonify({"success": True})


@app.route("/api/admin/announcement", methods=["POST"])
@login_required
def admin_announcement():
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403

    title = request.form.get("title")
    message = request.form.get("message")
    user_id = request.form.get("user_id")

    if not title or not message:
        return jsonify({"error": "Title and message are required"}), 400

    notification = Notification(title=title, message=message)
    if user_id and user_id != "all":
        notification.user_id = int(user_id)

    db.session.add(notification)
    db.session.commit()

    socketio.emit(
        "announcement",
        {
            "title": title,
            "message": message,
        }
    )

    return jsonify({"success": True})


@app.route("/admin/users")
@login_required
def admin_users():
    """Admin users management page"""
    if not current_user.is_admin:
        flash("Access denied", "danger")
        return redirect(url_for("dashboard"))

    users = User.query.order_by(User.created_at.desc()).all()
    
    # Get statistics for each user
    user_stats = []
    for user in users:
        stats = {
            'user': user,
            'total_bookmarks': Bookmark.query.filter_by(user_id=user.id).count(),
            'total_downloads': Download.query.filter_by(user_id=user.id).count(),
            'total_reviews': BookReview.query.filter_by(user_id=user.id).count(),
            'total_feedback': Feedback.query.filter_by(user_id=user.id).count()
        }
        user_stats.append(stats)
    
    return render_template("admin/manage_users.html", user_stats=user_stats)


@app.route("/api/admin/users/<int:user_id>/toggle-role", methods=["POST"])
@login_required
def toggle_user_role(user_id):
    """Toggle user role between admin and user"""
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403
    
    if user_id == current_user.id:
        return jsonify({"error": "Cannot modify your own role"}), 400
    
    user = User.query.get_or_404(user_id)
    user.role = "user" if user.role == "admin" else "admin"
    db.session.commit()
    
    return jsonify({"success": True, "new_role": user.role})


@app.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
@login_required
def delete_user(user_id):
    """Delete a user"""
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403
    
    if user_id == current_user.id:
        return jsonify({"error": "Cannot delete yourself"}), 400
    
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    
    return jsonify({"success": True})


@app.route("/admin/announcements")
@login_required
def admin_announcements():
    """Admin announcements management page"""
    if not current_user.is_admin:
        flash("Access denied", "danger")
        return redirect(url_for("dashboard"))

    announcements = Announcement.query.options(db.joinedload(Announcement.user)).order_by(Announcement.created_at.desc()).all()
    users = User.query.all()
    return render_template("admin/manage_announcements.html", announcements=announcements, users=users)


@app.route("/api/admin/announcements", methods=["POST"])
@login_required
def create_announcement():
    """Create a new announcement"""
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403

    title = request.form.get("title")
    content = request.form.get("message")
    user_id = request.form.get("user_id")
    announcement_type = request.form.get("announcement_type", "info")

    if not title or not content:
        return jsonify({"error": "Title and content are required"}), 400

    announcement = Announcement(
        title=title,
        content=content,
        announcement_type=announcement_type,
        user_id=int(user_id) if user_id and user_id != "all" else None
    )
    db.session.add(announcement)
    db.session.commit()

    # Also create a notification for all users or specific user
    notification = Notification(
        title=title,
        message=content,
        user_id=int(user_id) if user_id and user_id != "all" else None
    )
    db.session.add(notification)
    db.session.commit()

    socketio.emit(
        "announcement",
        {
            "title": title,
            "message": content,
            "type": announcement_type
        }
    )

    return jsonify({"success": True, "announcement_id": announcement.id})


@app.route("/api/admin/announcements/<int:announcement_id>", methods=["PUT"])
@login_required
def update_announcement(announcement_id):
    """Update an announcement"""
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403

    announcement = Announcement.query.get_or_404(announcement_id)
    data = request.get_json() or {}

    if "title" in data:
        announcement.title = data["title"]
    if "content" in data:
        announcement.content = data["content"]
    if "announcement_type" in data:
        announcement.announcement_type = data["announcement_type"]
    if "is_active" in data:
        announcement.is_active = data["is_active"]

    db.session.commit()
    return jsonify({"success": True})


@app.route("/api/admin/announcements/<int:announcement_id>", methods=["DELETE"])
@login_required
def delete_announcement(announcement_id):
    """Delete an announcement"""
    if not current_user.is_admin:
        return jsonify({"error": "Unauthorized"}), 403

    announcement = Announcement.query.get_or_404(announcement_id)
    db.session.delete(announcement)
    db.session.commit()

    return jsonify({"success": True})


@app.route("/admin/statistics")
@login_required
def admin_statistics():
    """Admin statistics page with detailed analytics"""
    if not current_user.is_admin:
        flash("Access denied", "danger")
        return redirect(url_for("dashboard"))

    # Basic statistics
    total_users = User.query.count()
    total_books = Book.query.count()
    total_downloads = Download.query.count()
    total_bookmarks = Bookmark.query.count()
    total_reviews = BookReview.query.count()
    total_feedback = Feedback.query.count()

    # User statistics
    admin_count = User.query.filter_by(role="admin").count()
    regular_users = total_users - admin_count

    # Most downloaded books
    most_downloaded = db.session.query(
        Book, func.count(Download.id).label('download_count')
    ).join(Download).group_by(Book.id).order_by(
        func.count(Download.id).desc()
    ).limit(10).all()

    # Most bookmarked books
    most_bookmarked = db.session.query(
        Book, func.count(Bookmark.id).label('bookmark_count')
    ).join(Bookmark).group_by(Book.id).order_by(
        func.count(Bookmark.id).desc()
    ).limit(10).all()

    # Top rated books
    top_rated = db.session.query(
        Book, func.avg(BookReview.rating).label('avg_rating'), func.count(BookReview.id).label('review_count')
    ).join(BookReview).group_by(Book.id).having(
        func.count(BookReview.id) >= 1
    ).order_by(func.avg(BookReview.rating).desc()).limit(10).all()

    # Books by category
    books_by_category = db.session.query(
        Book.category, func.count(Book.id).label('count')
    ).group_by(Book.category).order_by(func.count(Book.id).desc()).all()

    # Recent activity (last 7 days downloads)
    from datetime import timedelta
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_downloads = Download.query.filter(
        Download.created_at >= seven_days_ago
    ).count()

    recent_bookmarks = Bookmark.query.filter(
        Bookmark.created_at >= seven_days_ago
    ).count()

    recent_users = User.query.filter(
        User.created_at >= seven_days_ago
    ).count()

    # Downloads per day (last 7 days)
    downloads_per_day = []
    for i in range(6, -1, -1):
        day = datetime.utcnow() - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        count = Download.query.filter(
            Download.created_at >= day_start,
            Download.created_at < day_end
        ).count()
        downloads_per_day.append({
            'date': day.strftime('%a'),
            'count': count
        })

    # Bookmarks per day (last 7 days)
    bookmarks_per_day = []
    for i in range(6, -1, -1):
        day = datetime.utcnow() - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        count = Bookmark.query.filter(
            Bookmark.created_at >= day_start,
            Bookmark.created_at < day_end
        ).count()
        bookmarks_per_day.append({
            'date': day.strftime('%a'),
            'count': count
        })

    return render_template(
        "admin/statistics.html",
        total_users=total_users,
        total_books=total_books,
        total_downloads=total_downloads,
        total_bookmarks=total_bookmarks,
        total_reviews=total_reviews,
        total_feedback=total_feedback,
        admin_count=admin_count,
        regular_users=regular_users,
        most_downloaded=most_downloaded,
        most_bookmarked=most_bookmarked,
        top_rated=top_rated,
        books_by_category=books_by_category,
        recent_downloads=recent_downloads,
        recent_bookmarks=recent_bookmarks,
        recent_users=recent_users,
        downloads_per_day=downloads_per_day,
        bookmarks_per_day=bookmarks_per_day
    )


# Socket.IO -----------------------------------------------------------------
@socketio.on("connect")
def on_connect():
    if current_user.is_authenticated:
        join_room(f"user_{current_user.id}")


# CLI Commands --------------------------------------------------------------
@app.cli.command("init-db")
def init_db_command():
    db.create_all()
    seed_database()
    print("Database initialized and seeded.")


@app.before_request
def initialize():
    ensure_upload_folders()
    db.create_all()
    seed_database()


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000, debug=True)