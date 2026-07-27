import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'change-this-secret-key-in-production')

    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'news_portal.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB მაქსიმალური ატვირთვის ზომა

    # გამოიყენება მხოლოდ ერთხელ, პირველივე გაშვებისას — თუ ბაზაში
    # არცერთი მომხმარებელი არ არსებობს, იქმნება ეს საწყისი ადმინისტრატორი.
    # შემდეგ ამ ანგარიშით შეძლებ დანარჩენი მომხმარებლების დამატებას პანელიდან,
    # ამიტომ ეს მნიშვნელობები აქ აღარ არის საჭირო/გამოყენებული.
    DEFAULT_ADMIN_USERNAME = 'Richmond'
    DEFAULT_ADMIN_PASSWORD = 'Richmond523'