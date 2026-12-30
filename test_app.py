import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test",
        "DATABASE": str(tmp_path / "test.db"),
    })


def gonder(istemci, adres, **veri):
    """CSRF anahtarını ekleyerek form gönderir."""
    istemci.get("/giris")
    with istemci.session_transaction() as oturum:
        veri["csrf"] = oturum["csrf"]
    return istemci.post(adres, data=veri, follow_redirects=True)


def giris_yap(istemci, ad):
    gonder(istemci, "/kayit", ad=ad, sifre="gizli-sifre")
    return gonder(istemci, "/giris", ad=ad, sifre="gizli-sifre")


def test_giris_olmadan_yonlendirir(app):
    yanit = app.test_client().get("/")
    assert yanit.status_code == 302
    assert "/giris" in yanit.headers["Location"]


def test_not_ekle_duzenle_sil(app):
    istemci = app.test_client()
    giris_yap(istemci, "ayse")
    assert "Alışveriş" in gonder(
        istemci, "/", baslik="Alışveriş", icerik="süt").text
    assert "Pazar" in gonder(
        istemci, "/not/1", baslik="Pazar", icerik="ekmek").text
    assert "Henüz notun yok" in gonder(istemci, "/not/1/sil").text


def test_baskasinin_notuna_erisilemez(app):
    ayse, ali = app.test_client(), app.test_client()
    giris_yap(ayse, "ayse")
    gonder(ayse, "/", baslik="Özel", icerik="gizli")
    giris_yap(ali, "ali")
    assert ali.get("/not/1").status_code == 404
    assert gonder(ali, "/not/1/sil").status_code == 404


def test_yanlis_sifre(app):
    istemci = app.test_client()
    giris_yap(istemci, "ayse")
    yanit = gonder(istemci, "/giris", ad="ayse", sifre="yanlis")
    assert "hatalı" in yanit.text


def test_sifre_duz_metin_saklanmaz(app):
    giris_yap(app.test_client(), "ayse")
    with app.app_context():
        from veritabani import db_al
        satir = db_al().execute("SELECT sifre FROM kullanicilar").fetchone()
    assert satir["sifre"] != "gizli-sifre"


def test_csrf_olmadan_reddedilir(app):
    yanit = app.test_client().post("/kayit", data={"ad": "x"})
    assert yanit.status_code == 400
