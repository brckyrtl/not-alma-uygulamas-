# Not Alma Uygulaması

Flask ve SQLite ile yazılmış, kullanıcı girişli not uygulaması.

## Özellikler
- Kayıt olma, giriş ve çıkış
- Şifreleri özet (hash) olarak saklama
- Not ekleme, düzenleme ve silme
- Her kullanıcı yalnızca kendi notlarını görür
- CSRF koruması

## Kurulum
```
pip install -r requirements.txt
```

## Çalıştırma
```
python app.py
```
Tarayıcıda http://127.0.0.1:5000 adresini açın.

## Testler
```
python -m pytest
```

> Not: Öğrenme ve yerel kullanım içindir. İnternette yayınlamadan önce
> HTTPS, giriş denemesi sınırı ve üretim sunucusu eklenmelidir.
