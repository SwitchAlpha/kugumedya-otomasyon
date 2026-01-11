import requests
from openai import OpenAI
import time
import json
from datetime import datetime
import os
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()

# Konfigürasyon
KUGUMEDYA_API_BASE = "https://kugumedya.com/adminapi/v2"
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
ADMIN_TOKEN = os.getenv('ADMIN_TOKEN')
STAFF_NAME = os.getenv('STAFF_NAME', 'SwitchAlpha')

# OpenAI client'ı başlat
client = OpenAI(api_key=OPENAI_API_KEY)

# Kontrol aralığı (saniye)
CHECK_INTERVAL = int(os.getenv('CHECK_INTERVAL', '120'))

class TicketBot:
    def __init__(self, base_url, admin_token):
        self.base_url = base_url
        self.headers = {
            "X-Api-Key": admin_token,
            "Content-Type": "application/json"
        }
        self.processed_messages = {}  # {ticket_id: last_processed_message_id}
    
    def get_open_tickets(self):
        """Açık ticketları getirir"""
        try:
            response = requests.get(
                f"{self.base_url}/tickets",
                headers=self.headers,
                params={"status": "pending"}
            )
            print(f"📡 API Yanıt Kodu: {response.status_code}")
            
            response.raise_for_status()
            
            # JSON parse etmeyi dene
            try:
                result = response.json()
                
                # API error kontrolü
                if result.get('error_code', 0) != 0:
                    print(f"❌ API Hatası: {result.get('error_message', 'Bilinmeyen hata')}")
                    return []
                
                # data.list yapısından ticket listesini al
                data = result.get('data', {})
                tickets = data.get('list', [])
                print(f"✅ {len(tickets)} ticket bulundu (Toplam: {data.get('count', 0)})")
                return tickets
                
            except json.JSONDecodeError as je:
                print(f"❌ JSON Parse Hatası: {je}")
                print(f"Yanıt içeriği: {response.text[:500]}")
                return []
        except requests.exceptions.HTTPError as he:
            print(f"❌ HTTP Hatası: {he}")
            try:
                print(f"Yanıt: {response.text[:500]}")
            except:
                pass
            return []
        except Exception as e:
            print(f"❌ Ticket alma hatası: {e}")
            return []
    
    def get_ticket_details(self, ticket_id):
        """Belirli bir ticket'ın detaylarını getirir"""
        try:
            response = requests.get(
                f"{self.base_url}/tickets/{ticket_id}",
                headers=self.headers
            )
            response.raise_for_status()
            
            try:
                result = response.json()
                
                # API error kontrolü
                if result.get('error_code', 0) != 0:
                    print(f"❌ API Hatası: {result.get('error_message', 'Bilinmeyen hata')}")
                    return None
                
                return result.get('data', {})
            except json.JSONDecodeError:
                print(f"❌ Ticket detay JSON parse hatası")
                return None
        except Exception as e:
            print(f"❌ Ticket detay alma hatası: {e}")
            return None
    
    def get_ticket_messages(self, ticket_id):
        """Ticket mesajlarını getirir (ticket detaylarından)"""
        try:
            # Ticket detaylarını al - mesajlar burada olmalı
            ticket_details = self.get_ticket_details(ticket_id)
            if not ticket_details:
                return []
            
            # Mesajları döndür
            messages = ticket_details.get('messages', [])
            return messages if isinstance(messages, list) else []
            
        except Exception as e:
            print(f"❌ Mesaj alma hatası: {e}")
            return []
    
    def send_ticket_reply(self, ticket_id, message, staff_name=STAFF_NAME):
        """Ticket'a cevap gönderir"""
        try:
            payload = {
                "staff_name": staff_name,
                "message": message
            }
            response = requests.post(
                f"{self.base_url}/tickets/{ticket_id}/reply",
                headers=self.headers,
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            
            # API error kontrolü
            if result.get('error_code', 0) != 0:
                print(f"❌ API Hatası: {result.get('error_message', 'Bilinmeyen hata')}")
                return None
                
            return result
        except requests.exceptions.HTTPError as he:
            print(f"Cevap gönderme hatası: {he}")
            try:
                print(f"Yanıt: {response.text[:500]}")
            except:
                pass
            return None
        except Exception as e:
            print(f"Cevap gönderme hatası: {e}")
            return None
    
    def get_order_info(self, order_id):
        """Sipariş bilgilerini getirir"""
        try:
            response = requests.get(
                f"{self.base_url}/orders/{order_id}",
                headers=self.headers
            )
            response.raise_for_status()
            
            result = response.json()
            
            # API error kontrolü
            if result.get('error_code', 0) != 0:
                return None
            
            return result.get('data', {})
        except Exception as e:
            print(f"Sipariş bilgisi alma hatası: {e}")
            return None
    
    def analyze_messages_with_ai(self, messages, analysis_type):
        """AI ile mesajları analiz eder"""
        try:
            # Son 3 mesajı al
            recent_messages = messages[-3:]
            messages_text = "\n".join([
                f"{msg.get('sender_name', 'User')}: {msg.get('message', '')}"
                for msg in recent_messages
            ])
            
            prompts = {
                'cancel_request': """
Aşağıdaki müşteri mesajlarını analiz et ve kullanıcı sipariş iptali talep ediyor mu?

Mesajlar:
{messages}

Eğer kullanıcı siparişini iptal etmek, geri almak, vazgeçmek, durdurmak istiyorsa "YES" yaz.
Eğer sadece sipariş durumunu soruyor, şikayet ediyor ama iptal istemiyor ise "NO" yaz.

Cevap (sadece YES veya NO):""",
                
                'payment_issue': """
Aşağıdaki müşteri mesajlarını analiz et ve ödeme/bakiye/para ile ilgili bir konu var mı?

Mesajlar:
{messages}

Eğer mesajlar ödeme, bakiye, para yatırma, para çekme, İade, kredi, fatura ile ilgiliyse "YES" yaz.
Eğer sadece sipariş durumu, hizmet kalitesi gibi konularsa "NO" yaz.

Cevap (sadece YES veya NO):""",
                
                'extract_order_id': """
Aşağıdaki müşteri mesajlarından sipariş numarasını çıkar.

Mesajlar:
{messages}

Eğer mesajlarda bir sipariş numarası (4+ basamaklı sayı) varsa sadece o numarayı yaz.
Eğer sipariş numarası yoksa "NONE" yaz.

Cevap (sadece numara veya NONE):"""
            }
            
            if analysis_type not in prompts:
                return None
            
            prompt = prompts[analysis_type].format(messages=messages_text)
            
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=10
            )
            
            result = response.choices[0].message.content.strip().upper()
            return result
            
        except Exception as e:
            print(f"AI analiz hatası: {e}")
            return None
    
    def extract_order_id(self, messages):
        """Mesajlardan sipariş numarasını çıkarır (AI ile)"""
        result = self.analyze_messages_with_ai(messages, 'extract_order_id')
        
        if result and result != 'NONE':
            # Sayı olup olmadığını kontrol et
            import re
            match = re.search(r'\d+', result)
            if match:
                return match.group(0)
        
        return None
    
    def close_ticket(self, ticket_id):
        """Ticket'ı kapatır"""
        return self.update_ticket_status(ticket_id, 'closed')
    
    def mark_ticket_answered(self, ticket_id):
        """Ticket'ı cevaplanmış olarak işaretler"""
        return self.update_ticket_status(ticket_id, 'answered')
    
    def update_ticket_status(self, ticket_id, status):
        """Ticket durumunu günceller (answered, closed, locked)"""
        try:
            # API'de PATCH endpoint'i yok, bu yüzden reply ile simüle ediyoruz
            # Gerçek implementasyon için API endpoint'i gerekli
            print(f"ℹ️  Ticket #{ticket_id} durumu '{status}' olarak güncellenmeli (API endpoint bekleniyor)")
            return True
        except Exception as e:
            print(f"Durum güncelleme hatası: {e}")
            return None
    
    def get_user_info(self, username=None, user_id=None, email=None):
        """Kullanıcı bilgilerini getirir"""
        try:
            params = {}
            if username:
                params['username'] = username
            elif user_id:
                params['ids'] = user_id
            elif email:
                params['email'] = email
            else:
                return None
            
            response = requests.get(
                f"{self.base_url}/users",
                headers=self.headers,
                params=params
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get('error_code', 0) != 0:
                return None
            
            users = result.get('data', {}).get('list', [])
            return users[0] if users else None
            
        except Exception as e:
            print(f"Kullanıcı bilgisi alma hatası: {e}")
            return None
    
    def get_user_orders(self, username):
        """Kullanıcının son siparişlerini getirir"""
        try:
            response = requests.get(
                f"{self.base_url}/orders",
                headers=self.headers,
                params={
                    'user': username,
                    'limit': 10,
                    'sort': 'date-desc'
                }
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get('error_code', 0) != 0:
                return []
            
            return result.get('data', {}).get('list', [])
            
        except Exception as e:
            print(f"Kullanıcı siparişleri alma hatası: {e}")
            return []
    
    def request_order_cancel(self, order_id):
        """Sipariş iptal talebi oluşturur"""
        try:
            payload = {
                "order_ids": str(order_id)
            }
            response = requests.post(
                f"{self.base_url}/orders/request-cancel",
                headers=self.headers,
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get('error_code', 0) != 0:
                error_msg = result.get('error_message', 'Bilinmeyen hata')
                print(f"❌ İptal talebi hatası: {error_msg}")
                return False
            
            print(f"✅ Sipariş #{order_id} için iptal talebi oluşturuldu")
            return True
            
        except Exception as e:
            print(f"❌ Sipariş iptal talebi hatası: {e}")
            return False
    
    def detect_cancel_request(self, messages):
        """Mesajlardan iptal talebi tespit eder (AI ile)"""
        result = self.analyze_messages_with_ai(messages, 'cancel_request')
        
        if result == 'YES':
            # Sipariş numarasını bul
            order_id = self.extract_order_id(messages)
            if order_id:
                # Sipariş durumunu kontrol et
                order_info = self.get_order_info(order_id)
                if order_info:
                    status = order_info.get('status', '').lower()
                    # Eğer sipariş zaten iptal/iade durumundaysa iptal talebi oluşturma
                    if status in ['canceled', 'cancelled', 'refunded']:
                        print(f"ℹ️  Sipariş #{order_id} zaten iptal/iade durumunda")
                        return None
                    # Eğer sipariş tamamlandıysa iptal edilemez
                    if status == 'completed':
                        print(f"⚠️  Sipariş #{order_id} tamamlanmış, iptal edilemez")
                        return None
                    # Sadece aktif siparişler için iptal talebi oluştur
                    if status in ['pending', 'processing', 'in_progress', 'inprogress']:
                        return order_id
                else:
                    # Sipariş bulunamadıysa da iptal talebi oluşturma
                    print(f"❌ Sipariş #{order_id} bulunamadı")
                    return None
        
        return None
    
    def generate_ai_response(self, ticket_data, messages, cancel_requested=False):
        """ChatGPT kullanarak akıllı cevap üretir"""
        try:
            # Kullanıcı bilgilerini al
            user_info = ticket_data.get('user', {})
            username = user_info.get('username')
            
            # Sipariş numarası var mı kontrol et
            order_id = self.extract_order_id(messages)
            order_info = None
            user_recent_orders = []
            
            if order_id:
                print(f"📦 Sipariş numarası tespit edildi: #{order_id}")
                order_info = self.get_order_info(order_id)
                if order_info:
                    print(f"✅ Sipariş bilgisi alındı: {order_info.get('status', 'N/A')}")
            
            # Kullanıcının son siparişlerini al (sipariş numarası yoksa)
            if not order_id and username:
                user_recent_orders = self.get_user_orders(username)
                if user_recent_orders:
                    print(f"📋 Kullanıcının son {len(user_recent_orders)} siparişi alındı")
            
            # Ticket bağlamını oluştur
            context = f"""
            Ticket Konusu: {ticket_data.get('subject', 'Belirtilmemiş')}
            Kategori: {ticket_data.get('category', 'Genel')}
            Öncelik: {ticket_data.get('priority', 'Normal')}
            Kullanıcı: {username or 'N/A'}
            """
            
            # İptal talebi oluşturulduysa bildir (sadece aktif siparişler için)
            if cancel_requested:
                context += "\n⚠️  ÖNEMLİ: Kullanıcı AKTIF bir siparişin iptalini talep etti ve talebi yetkili ekibe iletildi. Bunu müşteriye bildir.\n"
            
            # Sipariş bilgisi varsa ekle
            if order_info:
                status_map = {
                    'pending': 'Beklemede',
                    'processing': 'İşleniyor',
                    'in_progress': 'Devam Ediyor',
                    'completed': 'Tamamlandı',
                    'partial': 'Kısmi Tamamlandı',
                    'canceled': 'İptal Edildi',
                    'refunded': 'İade Edildi'
                }
                
                status = order_info.get('status', 'unknown')
                status_tr = status_map.get(status, status)
                
                context += f"""
                
                SİPARİŞ BİLGİSİ (#{order_id}):
                - Durum: {status_tr}
                - Servis: {order_info.get('service', {}).get('name', 'N/A')}
                - Link: {order_info.get('link', 'N/A')}
                - Miktar: {order_info.get('quantity', 'N/A')}
                - Başlangıç: {order_info.get('start_count', 0)}
                - Tamamlanan: {order_info.get('remains', 0) if status == 'completed' else order_info.get('quantity', 0) - order_info.get('remains', 0)}
                - Oluşturma: {order_info.get('created', 'N/A')}
                """
            
            # Kullanıcının son siparişlerini ekle
            if user_recent_orders and not order_info:
                context += "\n\nKULLANICI SON SİPARİŞLERİ:"
                for idx, order in enumerate(user_recent_orders[:5], 1):
                    status = order.get('status', 'unknown')
                    status_map = {
                        'pending': 'Beklemede',
                        'processing': 'İşleniyor',
                        'in_progress': 'Devam Ediyor',
                        'completed': 'Tamamlandı',
                        'partial': 'Kısmi',
                        'canceled': 'İptal',
                        'refunded': 'İade'
                    }
                    status_tr = status_map.get(status, status)
                    context += f"\n{idx}. Sipariş #{order.get('id')} - {status_tr} - {order.get('service', {}).get('name', 'N/A')}"
            
            context += "\n\nMesaj Geçmişi:"
            
            # Mesajları ekle
            for msg in messages[-5:]:  # Son 5 mesaj
                sender_name = msg.get('sender_name', 'Kullanıcı')
                is_staff = msg.get('is_staff', False)
                sender = f"Staff ({sender_name})" if is_staff else f"Kullanıcı ({sender_name})"
                content = msg.get('message', '')
                timestamp = msg.get('created', '')
                context += f"\n[{sender} - {timestamp}]: {content}"
            
            # ChatGPT'den cevap al
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": """Sen KuguMedya SMM (Social Media Marketing) panelinin AI müşteri destek asistanısın.
                        
                        Görevin:
                        - Instagram, TikTok, YouTube, Twitter, Facebook gibi sosyal medya platformları için takipçi, beğeni, izlenme, yorum gibi hizmetler satan bir SMM panelinin desteğini sağlamak
                        - Sipariş durumları, teslimat süreleri, hizmet kalitesi, hesap sorunları gibi konularda yardımcı olmak
                        - Müşterilere kibar, profesyonel ve çözüm odaklı yanıtlar vermek
                        
                        Sipariş Durumları:
                        - **Tamamlandı**: Sipariş başarıyla tamamlanmış, müşteriye teşekkür et
                        - **Beklemede/İşleniyor**: Sipariş sırada, 24-72 saat içinde tamamlanacağını belirt
                        - **Devam Ediyor**: Sipariş aktif olarak işleniyor, güncel durumu paylaş
                        - **Kısmi Tamamlandı**: Siparişin bir kısmı teslim edildi, açıkla
                        - **İptal/İade**: Sipariş iptal edilmiş, nedenini açıkla ve alternatif öner
                        
Önemli Kurallar:
                        1. Sipariş bilgisi verilmişse MUTLAKA kullan ve detaylı açıkla
                        2. Sipariş tamamlandıysa ve müşteri memnunsa veya başka sorusu yoksa cevabının SONUNA şunu ekle: "[TICKET_CLOSE]"
                        3. Müşteri "teşekkürler", "tamam", "anladım" gibi son mesajlar yazdıysa ve sorunu çözüldüyse [TICKET_CLOSE] ekle
                        4. Eğer sorun devam ediyorsa veya müşteri başka soru sorarsa [TICKET_CLOSE] EKLEME
                        5. Kullanıcının son siparişleri gösterilmişse, en son sipariş durumunu kontrol et ve bilgi ver
                        6. Link/hesap problemlerinde sipariş numarasını sor
                        7. Ödeme/bakiye sorunları ASLA senin konun değil - bunlar manuel işlenir
                        
                        İPTAL TALEBİ KURALLARI:
                        - Eğer context'te "iptal talebi yetkili ekibe iletildi" yazıyorsa: "İptal talebinizi yetkili ekibimize ilettim. En kısa sürede değerlendirilip size dönüş yapılacak"
                        - Eğer sipariş durumu zaten "canceled" veya "refunded" ise: "Siparişiniz zaten iptal edilmiş/iade edilmiş durumda"
                        - Eğer sipariş "completed" (tamamlandı) ise ve kullanıcı iptal istiyor: "Siparişiniz tamamlandığı için iptal edilemez. İade talebi için lütfen üst yönetime başvurun"
                        - İptal taleplerini ASLA kendin işleme, sadece durumu açıkla
                        
                        İletişim Stili:
                        - Türkçe konuş, samimi ama profesyonel ol
                        - Kısa, net ve yardımsever cevaplar ver (max 3-4 cümle)
                        - Emoji kullanma
                        - Gereksiz detaylara girme
                        - Teknik jargon kullanma, basit açıkla
                        - Çözemeyeceğin sorunlarda "Üst yönetimimize ileteceğim, en kısa sürede dönüş yapacağız" de
                        
                        [TICKET_CLOSE] Kullanım Örnekleri:
                        ✅ Müşteri: "Teşekkürler" → Yanıt: "Rica ederim, iyi günler! [TICKET_CLOSE]"
                        ✅ Müşteri: "Tamam anladım" → Yanıt: "Harika! Başka sorunuz olursa buradayız. [TICKET_CLOSE]"
                        ✅ Sipariş tamamlandı ve müşteri teşekkür etti → [TICKET_CLOSE] ekle
                        ❌ Müşteri yeni soru soruyor → [TICKET_CLOSE] EKLEME
                        ❌ Sipariş beklemede/işleniyor → [TICKET_CLOSE] EKLEME"""
                    },
                    {
                        "role": "user",
                        "content": context
                    }
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            return response.choices[0].message.content
        
        except Exception as e:
            print(f"AI cevap üretme hatası: {e}")
            return "Üzgünüm, şu anda size yardımcı olamıyorum. Bir yönetici en kısa sürede size dönüş yapacaktır."
    
    def should_auto_respond(self, ticket_data, messages):
        """Otomatik cevap verilip verilmeyeceğini belirler (AI ile)"""
        # Belirli kategorilerde veya öncelikte otomatik cevap verme
        priority = ticket_data.get('priority', '').lower()
        category = ticket_data.get('category', '').lower()
        
        # Yüksek öncelikli ticketlar manuel işlensin
        if priority in ['urgent', 'critical', 'acil', 'kritik']:
            return False
        
        # Belirli kategoriler manuel işlensin
        manual_categories = ['billing', 'fatura', 'ödeme', 'payment']
        if any(cat in category for cat in manual_categories):
            return False
        
        # AI ile ödeme konusu analizi
        payment_detected = self.analyze_messages_with_ai(messages, 'payment_issue')
        
        if payment_detected == 'YES':
            print("⚠️  AI: Ödeme/bakiye konusu tespit edildi, manuel işlem gerekiyor")
            return False
        
        return True
    
    def process_ticket(self, ticket_id):
        """Bir ticket'ı işler"""
        try:
            print(f"\n{'='*60}")
            print(f"Ticket işleniyor: #{ticket_id}")
            print(f"{'='*60}")
            
            # Ticket detaylarını al
            ticket_data = self.get_ticket_details(ticket_id)
            if not ticket_data:
                print("Ticket detayları alınamadı")
                return
            
            print(f"Konu: {ticket_data.get('subject', 'N/A')}")
            print(f"Kategori: {ticket_data.get('category', 'N/A')}")
            print(f"Öncelik: {ticket_data.get('priority', 'N/A')}")
            
            # Mesajları al
            messages = self.get_ticket_messages(ticket_id)
            if not messages:
                print("Mesaj bulunamadı")
                return
            
            # Otomatik cevap verilmeli mi kontrol et (mesajlarla birlikte)
            if not self.should_auto_respond(ticket_data, messages):
                print("⚠️  Bu ticket manuel işlem gerektiriyor, atlanıyor...")
                return
            
            print(f"📨 {len(messages)} mesaj bulundu")
            
            # Son mesajı kontrol et
            last_message = messages[-1] if messages else None
            if not last_message:
                print("Mesaj bulunamadı")
                return
            
            # Mesaj ID'si olarak timestamp kullan (API'de id yok)
            last_message_timestamp = last_message.get('created_timestamp')
            last_message_is_staff = last_message.get('is_staff', False)
            last_message_sender = last_message.get('sender_name', 'Unknown')
            
            if not last_message_timestamp:
                print("⚠️  Mesaj timestamp'i bulunamadı, atlanıyor...")
                return
            
            # Bu mesajı daha önce işledik mi?
            if ticket_id in self.processed_messages:
                if self.processed_messages[ticket_id] == last_message_timestamp:
                    print(f"Bu mesaj zaten işlendi (Timestamp: {last_message_timestamp}), atlanıyor...")
                    return
            
            # Son mesaj staff'dan mı?
            if last_message_is_staff:
                print(f"Son mesaj staff tarafından gönderilmiş ({last_message_sender}, Timestamp: {last_message_timestamp})")
                # Staff mesajını da kaydet ki tekrar işlenmesin
                self.processed_messages[ticket_id] = last_message_timestamp
                return
            
            print(f"Yeni user mesajı tespit edildi ({last_message_sender}, Timestamp: {last_message_timestamp})")
            
            # İptal talebi var mı kontrol et
            cancel_order_id = self.detect_cancel_request(messages)
            cancel_requested = False
            
            if cancel_order_id:
                print(f"🚫 İptal talebi tespit edildi: Sipariş #{cancel_order_id}")
                cancel_result = self.request_order_cancel(cancel_order_id)
                if cancel_result:
                    cancel_requested = True
            
            # AI cevabı üret
            print("🤖 AI cevabı üretiliyor...")
            ai_response = self.generate_ai_response(ticket_data, messages, cancel_requested)
            print(f"✅ Cevap üretildi: {ai_response[:100]}...")
            
            # Ticket kapatma kontrolü
            should_close = '[TICKET_CLOSE]' in ai_response
            if should_close:
                ai_response = ai_response.replace('[TICKET_CLOSE]', '').strip()
                print("🔒 AI ticket'ın kapatılmasını önerdi")
            
            # Cevabı gönder
            result = self.send_ticket_reply(ticket_id, ai_response)
            if result:
                print("✅ Cevap başarıyla gönderildi")
                
                # Ticket'ı kapat (eğer AI öneriyorsa)
                if should_close:
                    close_result = self.mark_ticket_answered(ticket_id)
                    if close_result:
                        print("✅ Ticket 'answered' olarak işaretlendi")
                
                # İşlenmiş mesaj olarak kaydet
                self.processed_messages[ticket_id] = last_message_timestamp
            else:
                print("❌ Cevap gönderilemedi")
        
        except Exception as e:
            print(f"❌ Ticket işleme hatası: {e}")
    
    def run(self):
        """Bot'u sürekli çalıştırır"""
        print("="*60)
        print("🤖 KuguMedya Ticket Bot Başlatılıyor...")
        print("Ready!")
        print("="*60)
        print(f"⏰ Kontrol Aralığı: {CHECK_INTERVAL} saniye")
        print(f"🔗 API: {self.base_url}")
        print("="*60)
        
        while True:
            try:
                current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                print(f"\n[{current_time}] 🔍 Yeni ticketlar kontrol ediliyor...")
                
                # Açık ticketları al
                tickets = self.get_open_tickets()
                
                if not tickets:
                    print("📭 Yeni ticket bulunamadı")
                else:
                    print(f"📬 {len(tickets)} açık ticket bulundu")
                    
                    # Her ticket'ı işle
                    for ticket in tickets:
                        ticket_id = ticket.get('id')
                        
                        # Ticket'ı işle (mesaj bazlı kontrol process_ticket içinde yapılıyor)
                        self.process_ticket(ticket_id)
                        
                        # API rate limit için bekleme
                        time.sleep(2)
                
                # Bir sonraki kontrole kadar bekle
                print(f"\n⏳ {CHECK_INTERVAL} saniye bekleniyor...")
                time.sleep(CHECK_INTERVAL)
            
            except KeyboardInterrupt:
                print("\n\n❌ Bot durduruldu.")
                break
            except Exception as e:
                print(f"\n❌ Hata: {e}")
                print(f"⏳ 60 saniye beklenip tekrar denenecek...")
                time.sleep(60)

def test_api_connection():
    """API bağlantısını test eder"""
    print("\n🔧 API Bağlantısı Test Ediliyor...\n")
    bot = TicketBot(KUGUMEDYA_API_BASE, ADMIN_TOKEN)
    
    # Test 1: Tickets endpoint
    print("Test 1: Tickets endpoint")
    try:
        response = requests.get(
            f"{KUGUMEDYA_API_BASE}/tickets",
            headers=bot.headers
        )
        print(f"  Status: {response.status_code}")
        print(f"  Headers: {dict(response.headers)}")
        print(f"  Yanıt: {response.text[:1000]}\n")
    except Exception as e:
        print(f"  Hata: {e}\n")

def main():
    """Ana fonksiyon"""
    # API anahtarlarını kontrol et
    if not OPENAI_API_KEY:
        print("❌ HATA: OpenAI API anahtarı ayarlanmamış!")
        print("Lütfen .env dosyasında OPENAI_API_KEY değişkenini ayarlayın.")
        return
    
    if not ADMIN_TOKEN:
        print("❌ HATA: Admin token ayarlanmamış!")
        print("Lütfen .env dosyasında ADMIN_TOKEN değişkenini ayarlayın.")
        return
    
    if not STAFF_NAME:
        print("❌ HATA: Staff name (admin kullanıcı adı) ayarlanmamış!")
        print("Lütfen .env dosyasında STAFF_NAME değişkenini sisteminizde kayıtlı bir admin kullanıcı adı olarak ayarlayın.")
        return
    
    # Debug modu kontrolü
    if len(os.sys.argv) > 1 and os.sys.argv[1] == "--test":
        test_api_connection()
        return
    
    # Bot'u başlat
    bot = TicketBot(KUGUMEDYA_API_BASE, ADMIN_TOKEN)
    bot.run()

if __name__ == "__main__":
    main()
