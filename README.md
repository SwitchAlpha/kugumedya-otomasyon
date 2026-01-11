# KuguMedya Otomatik Ticket Cevaplama Botu

Bu bot, KuguMedya ticket sistemindeki açık ticketları otomatik olarak kontrol eder ve ChatGPT API kullanarak akıllı cevaplar üretir.

## Özellikler

- ✅ Otomatik ticket kontrolü
- ✅ ChatGPT-4 ile akıllı cevap üretimi
- ✅ Öncelik ve kategori bazlı filtreleme
- ✅ Manuel işlem gerektiren ticketları atlama
- ✅ Mesaj geçmişi analizi
- ✅ Detaylı loglama

## Kurulum

1. **Gerekli paketleri yükleyin:**
```powershell
pip install -r requirements.txt
```

2. **API anahtarlarını yapılandırın:**

`.env.example` dosyasını `.env` olarak kopyalayın:
```powershell
Copy-Item .env.example .env
```

`.env` dosyasını düzenleyip API anahtarlarınızı ekleyin:
- `OPENAI_API_KEY`: OpenAI API anahtarınız (https://platform.openai.com/api-keys)
- `ADMIN_TOKEN`: KuguMedya admin token'ınız
- `STAFF_NAME`: Sistemde kayıtlı admin kullanıcı adınız

3. **Alternatif olarak** `auto.py` dosyasındaki değişkenleri doğrudan düzenleyebilirsiniz:
```python
OPENAI_API_KEY = "sk-..."     # OpenAI API anahtarınız
ADMIN_TOKEN = "..."           # Admin token'ınız
STAFF_NAME = "admin_username" # Admin kullanıcı adınız
```

**ÖNEMLİ:** `STAFF_NAME` KuguMedya sisteminizde kayıtlı olan bir admin kullanıcı adı olmalıdır. Aksi halde "Admin not found" hatası alırsınız.

## Kullanım

Botu çalıştırmak için:
```powershell
python auto.py
```

Bot çalışmaya başladığında:
- Her 30 saniyede bir açık ticketları kontrol eder
- Yeni ticketlara otomatik cevap verir
- Manuel işlem gerektiren ticketları atlar
- Tüm işlemleri loglar

## Yapılandırma

`auto.py` dosyasında aşağıdaki ayarları değiştirebilirsiniz:

- `CHECK_INTERVAL`: Ticket kontrol aralığı (saniye, varsayılan: 30)
- `should_auto_respond()`: Hangi ticketların otomatik cevaplanacağını belirler
- ChatGPT model: `gpt-4` veya `gpt-3.5-turbo`

## Otomatik Cevap Verilmeyen Durumlar

Bot aşağıdaki durumlarda otomatik cevap vermez:
- ❌ Acil/Kritik öncelikli ticketlar
- ❌ Fatura/Ödeme/İptal kategorisindeki ticketlar
- ❌ Son mesaj zaten admin tarafından gönderilmişse

## Güvenlik

- API anahtarlarınızı asla paylaşmayın
- `.env` dosyasını `.gitignore`'a ekleyin
- Production ortamında ortam değişkenlerini kullanın

## Durdurma

Botu durdurmak için `Ctrl+C` tuşlarına basın.

## Sorun Giderme

**"API anahtarı ayarlanmamış" hatası:**
- `.env` dosyasını oluşturun veya `auto.py` içindeki anahtarları düzenleyin

**"Ticket alma hatası":**
- Admin token'ınızı kontrol edin
- İnternet bağlantınızı kontrol edin
- API endpoint'inin doğru olduğundan emin olun

**"AI cevap üretme hatası":**
- OpenAI API anahtarınızı kontrol edin
- OpenAI hesabınızda kredi olduğundan emin olun

## Geliştirme

Bot'u özelleştirmek için:
1. `generate_ai_response()`: AI cevap üretme mantığını değiştirin
2. `should_auto_respond()`: Filtreleme kurallarını ayarlayın
3. `process_ticket()`: Ticket işleme mantığını özelleştirin
