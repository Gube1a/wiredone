import os
import uuid
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from models import db, Article, User, Comment

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

with app.app_context():
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    db.create_all()

    # პირველივე გაშვებისას, თუ ბაზაში მომხმარებელი არცერთი არ არსებობს,
    # იქმნება საწყისი ადმინისტრატორი. ამის შემდეგ ის თავად დაამატებს დანარჩენებს.
    if User.query.count() == 0:
        seed_admin = User(
            username=app.config['DEFAULT_ADMIN_USERNAME'],
            password_hash=generate_password_hash(app.config['DEFAULT_ADMIN_PASSWORD']),
            role='admin'
        )
        db.session.add(seed_admin)
        db.session.commit()


# ---------- დამხმარე ფუნქციები ----------

def allowed_file(filename):
    return (
        '.' in filename
        and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']
    )


def save_uploaded_image(file_storage):
    """
    ინახავს ატვირთულ სურათს უნიკალური სახელით.
    აბრუნებს ფაილის სახელს, ან None თუ ფაილი არ იყო არჩეული.
    შეცდომის შემთხვევაში (დაუშვებელი ტიპი) ისვრის ValueError-ს.
    """
    if not file_storage or file_storage.filename == '':
        return None

    if not allowed_file(file_storage.filename):
        raise ValueError('დაუშვებელი ფაილის ტიპი. დაშვებულია: png, jpg, jpeg, gif, webp')

    original_name = secure_filename(file_storage.filename)
    ext = original_name.rsplit('.', 1)[1].lower()
    unique_name = f'{uuid.uuid4().hex}.{ext}'
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
    file_storage.save(file_path)
    return unique_name


def delete_uploaded_image(filename):
    """შლის სურათს static/uploads საქაღალდედან, თუ ის არსებობს."""
    if not filename:
        return
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(file_path):
        os.remove(file_path)


@app.context_processor
def inject_current_year():
    return {'current_year': datetime.utcnow().year}


def login_required(view_func):
    """მოითხოვს ავტორიზაციას — ხელმისაწვდომია ორივე როლისთვის (admin და editor)."""
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get('user_id'):
            flash('გთხოვთ გაიაროთ ავტორიზაცია.', 'error')
            return redirect(url_for('login', next=request.path))
        return view_func(*args, **kwargs)
    return wrapped_view


def admin_required(view_func):
    """მოითხოვს ავტორიზაციას და 'admin' როლს — მხოლოდ ამ როლს აქვს წვდომა."""
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get('user_id'):
            flash('გთხოვთ გაიაროთ ავტორიზაცია.', 'error')
            return redirect(url_for('login', next=request.path))
        if session.get('role') != 'admin':
            flash('ამ გვერდზე წვდომა მხოლოდ ადმინისტრატორს აქვს.', 'error')
            return redirect(url_for('admin_dashboard'))
        return view_func(*args, **kwargs)
    return wrapped_view


# ---------- საჯარო გვერდები ----------

@app.route('/')
def index():
    articles = Article.query.order_by(Article.created_at.desc()).all()
    return render_template('index.html', articles=articles)


@app.route('/article/<int:article_id>')
def article_detail(article_id):
    article = Article.query.get_or_404(article_id)
    return render_template('article.html', article=article)


@app.route('/article/<int:article_id>/comment', methods=['POST'])
def add_comment(article_id):
    article = Article.query.get_or_404(article_id)

    author_name = request.form.get('author_name', '').strip()
    content = request.form.get('content', '').strip()

    if not author_name or not content:
        flash('სახელი და კომენტარის ტექსტი სავალდებულოა.', 'error')
        return redirect(url_for('article_detail', article_id=article.id) + '#comments')

    comment = Comment(
        article_id=article.id,
        author_name=author_name[:80],
        content=content
    )
    db.session.add(comment)
    db.session.commit()

    flash('კომენტარი დაემატა.', 'success')
    return redirect(url_for('article_detail', article_id=article.id) + '#comments')


@app.route('/admin/comment/<int:comment_id>/delete', methods=['POST'])
@login_required
def delete_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    article_id = comment.article_id
    db.session.delete(comment)
    db.session.commit()
    flash('კომენტარი წაიშალა.', 'success')
    return redirect(url_for('article_detail', article_id=article_id) + '#comments')


# ---------- ავტორიზაცია ----------

@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('user_id'):
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            flash('წარმატებით შეხვედით სისტემაში.', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('admin_dashboard'))

        flash('არასწორი მომხმარებელი ან პაროლი.', 'error')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('თქვენ გამოხვედით სისტემიდან.', 'success')
    return redirect(url_for('index'))


# ---------- ადმინისტრირება — სტატიები (admin + editor) ----------

@app.route('/admin')
@login_required
def admin_dashboard():
    articles = Article.query.order_by(Article.created_at.desc()).all()
    return render_template('admin.html', articles=articles)


@app.route('/admin/article/new', methods=['GET', 'POST'])
@login_required
def new_article():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        image_file = request.files.get('image')

        if not title or not content:
            flash('სათაური და შინაარსი სავალდებულოა.', 'error')
            return render_template('new_article.html')

        try:
            image_filename = save_uploaded_image(image_file)
        except ValueError as e:
            flash(str(e), 'error')
            return render_template('new_article.html')

        article = Article(title=title, content=content, image_filename=image_filename)
        db.session.add(article)
        db.session.commit()

        flash('სტატია წარმატებით დაემატა.', 'success')
        return redirect(url_for('admin_dashboard'))

    return render_template('new_article.html')


@app.route('/admin/article/<int:article_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_article(article_id):
    article = Article.query.get_or_404(article_id)

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        image_file = request.files.get('image')
        remove_image = request.form.get('remove_image') == 'on'

        if not title or not content:
            flash('სათაური და შინაარსი სავალდებულოა.', 'error')
            return render_template('edit_article.html', article=article)

        try:
            new_image_filename = save_uploaded_image(image_file)
        except ValueError as e:
            flash(str(e), 'error')
            return render_template('edit_article.html', article=article)

        if new_image_filename:
            delete_uploaded_image(article.image_filename)
            article.image_filename = new_image_filename
        elif remove_image and article.image_filename:
            delete_uploaded_image(article.image_filename)
            article.image_filename = None

        article.title = title
        article.content = content
        db.session.commit()

        flash('სტატია წარმატებით განახლდა.', 'success')
        return redirect(url_for('admin_dashboard'))

    return render_template('edit_article.html', article=article)


@app.route('/admin/article/<int:article_id>/delete', methods=['POST'])
@login_required
def delete_article(article_id):
    article = Article.query.get_or_404(article_id)
    delete_uploaded_image(article.image_filename)
    db.session.delete(article)
    db.session.commit()
    flash('სტატია წაიშალა.', 'success')
    return redirect(url_for('admin_dashboard'))


# ---------- მომხმარებლების მართვა (მხოლოდ admin) ----------

@app.route('/admin/users')
@admin_required
def manage_users():
    users = User.query.order_by(User.created_at.asc()).all()
    return render_template('users.html', users=users)


@app.route('/admin/users/new', methods=['GET', 'POST'])
@admin_required
def new_user():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'editor')

        if role not in ('admin', 'editor'):
            role = 'editor'

        if not username or not password:
            flash('მომხმარებლის სახელი და პაროლი სავალდებულოა.', 'error')
            return render_template('new_user.html')

        if len(password) < 6:
            flash('პაროლი უნდა შედგებოდეს მინიმუმ 6 სიმბოლოსგან.', 'error')
            return render_template('new_user.html')

        if User.query.filter_by(username=username).first():
            flash('ეს მომხმარებლის სახელი უკვე დაკავებულია.', 'error')
            return render_template('new_user.html')

        user = User(
            username=username,
            password_hash=generate_password_hash(password),
            role=role
        )
        db.session.add(user)
        db.session.commit()

        flash('მომხმარებელი წარმატებით დაემატა.', 'success')
        return redirect(url_for('manage_users'))

    return render_template('new_user.html')


@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)

    if user.id == session.get('user_id'):
        flash('საკუთარი ანგარიშის წაშლა არ შეიძლება.', 'error')
        return redirect(url_for('manage_users'))

    if user.role == 'admin' and User.query.filter_by(role='admin').count() <= 1:
        flash('ბოლო ადმინისტრატორის წაშლა არ შეიძლება.', 'error')
        return redirect(url_for('manage_users'))

    db.session.delete(user)
    db.session.commit()
    flash('მომხმარებელი წაიშალა.', 'success')
    return redirect(url_for('manage_users'))


if __name__ == '__main__':
    app.run(debug=True)