"""Kullanıcı girişli not alma uygulaması."""
import os
import secrets
import sqlite3
from functools import wraps
from pathlib import Path

from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from veritabani import db_al, db_kapat, tablolari_olustur

KLASOR = Path(__file__).parent


def gizli_anahtar():
    """Oturum anahtarını okur; yoksa rastgele üretip dosyaya yazar."""
    if os.getenv("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    dosya = KLASOR / "secret.key"
    if not dosya.exists():
        dosya.write_text(secrets.token_hex(32))
    return dosya.read_text().strip()


def giris_gerekli(fonksiyon):
    """Giriş yapmamış kullanıcıyı giriş sayfasına yönlendirir."""
    @wraps(fonksiyon)
    def sarmal(*args, **kwargs):
        if g.kullanici is None:
            return redirect(url_for("giris"))
        return fonksiyon(*args, **kwargs)
    return sarmal


def not_bul(not_id):
    """Notu yalnızca sahibi görebilir."""
    satir = db_al().execute(
        "SELECT * FROM notlar WHERE id = ? AND kullanici_id = ?",
        (not_id, g.kullanici["id"]),
    ).fetchone()
    if satir is None:
        abort(404)
    return satir


def create_app(ayarlar=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE=str(KLASOR / "notlar.db"),
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=100 * 1024,
    )
    app.config.update(ayarlar or {})
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = gizli_anahtar()

    app.teardown_appcontext(db_kapat)
    with app.app_context():
        tablolari_olustur()

    @app.before_request
    def hazirlik():
        # Sahte istek (CSRF) koruması
        if request.method == "POST":
            beklenen = session.get("csrf", "")
            gelen = request.form.get("csrf", "")
            if not beklenen or not secrets.compare_digest(
                    beklenen.encode(), gelen.encode()):
                abort(400)

        g.kullanici = None
        if "kullanici_id" in session:
            g.kullanici = db_al().execute(
                "SELECT id, ad FROM kullanicilar WHERE id = ?",
                (session["kullanici_id"],),
            ).fetchone()

    @app.context_processor
    def csrf_ekle():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        return {"csrf": session["csrf"]}

    @app.route("/kayit", methods=["GET", "POST"])
    def kayit():
        if request.method == "POST":
            ad = request.form.get("ad", "").strip()
            sifre = request.form.get("sifre", "")
            if not 3 <= len(ad) <= 30:
                flash("Kullanıcı adı 3-30 karakter olmalı.")
            elif len(sifre) < 8:
                flash("Şifre en az 8 karakter olmalı.")
            else:
                # Şifre düz metin olarak değil, özet (hash) olarak saklanır
                ozet = generate_password_hash(sifre, method="pbkdf2:sha256")
                try:
                    db = db_al()
                    with db:
                        db.execute(
                            "INSERT INTO kullanicilar (ad, sifre) "
                            "VALUES (?, ?)", (ad, ozet))
                except sqlite3.IntegrityError:
                    flash("Bu kullanıcı adı alınmış.")
                else:
                    flash("Kayıt başarılı. Giriş yapabilirsin.")
                    return redirect(url_for("giris"))
        return render_template("form.html", baslik="Kayıt ol")

    @app.route("/giris", methods=["GET", "POST"])
    def giris():
        if request.method == "POST":
            satir = db_al().execute(
                "SELECT * FROM kullanicilar WHERE ad = ?",
                (request.form.get("ad", "").strip(),),
            ).fetchone()
            if satir and check_password_hash(
                    satir["sifre"], request.form.get("sifre", "")):
                session.clear()
                session["kullanici_id"] = satir["id"]
                return redirect(url_for("ana"))
            flash("Kullanıcı adı veya şifre hatalı.")
        return render_template("form.html", baslik="Giriş yap")

    @app.post("/cikis")
    def cikis():
        session.clear()
        return redirect(url_for("giris"))

    @app.route("/", methods=["GET", "POST"])
    @giris_gerekli
    def ana():
        db = db_al()
        if request.method == "POST":
            baslik = request.form.get("baslik", "").strip()
            icerik = request.form.get("icerik", "").strip()
            if baslik:
                with db:
                    db.execute(
                        "INSERT INTO notlar (kullanici_id, baslik, icerik) "
                        "VALUES (?, ?, ?)",
                        (g.kullanici["id"], baslik, icerik))
                return redirect(url_for("ana"))
            flash("Başlık boş olamaz.")
        notlar = db.execute(
            "SELECT * FROM notlar WHERE kullanici_id = ? ORDER BY id DESC",
            (g.kullanici["id"],),
        ).fetchall()
        return render_template("notlar.html", notlar=notlar)

    @app.route("/not/<int:not_id>", methods=["GET", "POST"])
    @giris_gerekli
    def duzenle(not_id):
        kayit_notu = not_bul(not_id)
        if request.method == "POST":
            baslik = request.form.get("baslik", "").strip()
            if baslik:
                db = db_al()
                with db:
                    db.execute(
                        "UPDATE notlar SET baslik = ?, icerik = ? "
                        "WHERE id = ?",
                        (baslik, request.form.get("icerik", "").strip(),
                         not_id))
                return redirect(url_for("ana"))
            flash("Başlık boş olamaz.")
        return render_template("duzenle.html", kayit=kayit_notu)

    @app.post("/not/<int:not_id>/sil")
    @giris_gerekli
    def sil(not_id):
        not_bul(not_id)
        db = db_al()
        with db:
            db.execute("DELETE FROM notlar WHERE id = ?", (not_id,))
        return redirect(url_for("ana"))

    return app


if __name__ == "__main__":
    create_app().run()
