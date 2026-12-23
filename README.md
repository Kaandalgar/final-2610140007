# F1 – ESP32 ve Raspberry Pi ile Uçta Yapay Zekâ Tabanlı Hareket Sınıflandırma

İbrahim Kaan Dalğar | 2610140007 | MAKÜ – İleri Gömülü Sistemler

ESP32, IMU verisini 50 Hz'de Raspberry Pi'ye aktarır. Pi'de çalışan Random Forest modelinin ONNX sürümü durgun, sallama ve döndürme hareketlerini tanır. Kararlı hareket kararına göre ESP32 üzerindeki LED durgunda sönük, sallamada sürekli yanık, döndürmede yaklaşık 0.5 saniye aralıklarla yanıp söner. Mevcut UART LED açma/kapatma komutları kullanılır; ESP32 firmware'i değiştirilmemiştir. İnternet bağlantısı çıkarım için gerekli değildir.

## Donanım ve haberleşme

| Bağlantı | Pin |
|---|---|
| IMU SDA/SCL | ESP32 GPIO21/GPIO22 |
| IMU VCC/GND | 3.3 V/GND |
| ESP32 TX (GPIO17) | Pi RXD GPIO15 (pin 10) |
| ESP32 RX (GPIO18) | Pi TXD GPIO14 (pin 8) |
| Ortak GND | Pi pin 6 – ESP32 GND |
| LED | GPIO4 – 330 Ω direnç – LED – GND |

Bağlantıları güç kapalıyken yapın. Kartlar kendi USB beslemelerini kullanır; besleme hatlarını birbirine bağlamayın. UART 115200 baud, 8N1, XOR kontrol toplamına sahip çerçeveler kullanır. Pi'nin seri konsolu kapalı, donanım UART'ı açık olmalıdır. Sensör plastik kutuya sabitlenir. Firmware MPU-6050 uyumlu kayıt haritasını kullanır; kimlik doğrulaması ve kalibrasyon ayrıca teyit edilmelidir.

## Klasörler

- `esp32/`: vizede kullanılan ESP-IDF firmware kaynakları.
- `pi/`: veri toplama, özellik çıkarma, eğitim, canlı çıkarım, deney ve servis dosyaları.
- `model/`: 1 saniyelik eğitilmiş ONNX modeli ve sınıf etiketleri.
- `veri/`: 15 gerçek CSV kaydı, kayıt defteri.
- `deney/`: deney logları, grafikler, karşılaştırma tabloları, 0.5 s alternatif model, ölçüm tabloları.
- `deney/test_edilen_kodlar/`: Pi'de gerçek donanımla çalıştırılan özgün kod kopyaları.
- `rapor/`: IEEE konferans formatında final raporu.

## Kurulum (düzenlenmiş depo)

ESP-IDF terminalinde `esp32/` klasöründen `idf.py set-target esp32`, `idf.py build`, ardından uygun portla `idf.py -p COM7 flash` (COM7 yalnızca örnektir). Çalışan firmware'i sırf teslim için yeniden yüklemek gerekmez.

Pi'de klasörü `/home/kaan/final-2610140007` olarak yerleştirin. Farklı kullanıcı/dizin kullanılıyorsa servis dosyasını uyarlayın.

```bash
cd ~/final-2610140007
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r pi/gereksinimler.txt
sudo systemctl stop yz.service  # eski servis seri portu kullanmasın
python3 -u pi/cikarim_uc_mod.py --sure 45
```

| Hareket | LED modu |
|---|---|
| Durgun | Sönük |
| Sallama | Sürekli yanık |
| Döndürme | Yanıp söner (yaklaşık 0.5 s açma/kapama aralığı) |

Ctrl+C uygulamayı durdurur. `pi/cikarim_uc_mod.py` üç modlu 1 s ana uygulamadır. Önceki ikili LED çıkışlı sürümler `pi/cikarim.py` ve `pi/cikarim_05s.py` ölçümlerin tekrarlanabilmesi için korunmuştur; bu sürümlerde yalnızca sallama LED'i tetikler. Örnek: `python3 -u pi/cikarim_05s.py --tetik sallama --sure 45`.

Ölçüm dosyalarını ve hazır modeli değiştirmemek için deneyleri depo kopyasında tekrar çalıştırın:

```bash
python3 pi/veri_topla.py --etiket durgun --sure 30 --klasor yeni_veri
python3 pi/egit.py
python3 pi/onnx_dogrula.py
python3 pi/pencere_karsilastir_05s.py
```

Otomatik başlatma (önce elle çalıştırmayı doğrulayın):

```bash
sudo cp pi/yz.service /etc/systemd/system/yz.service
sudo systemctl daemon-reload
sudo systemctl enable yz.service
sudo systemctl restart yz.service
sudo systemctl status yz.service --no-pager
journalctl -u yz.service -f
```

Ctrl+C yalnızca journal takibini sonlandırır; servisi durdurmak için `sudo systemctl stop yz.service`. Kapatma: `sudo poweroff`, ardından kapanışı bekleyip beslemeyi ayırın.

## Sonuçlar

| Pencere | Doğruluk | Macro F1 | Test pencere | İşlem medyanı* |
|---|---:|---:|---:|---:|
| 0.5 s | %99.73 | 0.99729 | 370 | 0.3559 ms |
| 1 s | %100 | 1.00000 | 177 | 0.3830 ms |

* Özellik çıkarımı + ONNX; ayrı ölçümde yalnız ONNX medyanı 0.0574 ms. Ana uygulama modeli 1 s'dir; 0.5 s daha kısa tahmin adımlı deneysel alternatiftir.

### Son sürüm: üç LED modu (1 s pencere)

23 Aralık 2026 tarihli sallama ve döndürme videolarında, her hareket için 10 tekrar incelenmiştir. Görsel hareket girişiminden (el ve sensör bölgesindeki hareket) LED'in ilk yanışına kadar geçen yaklaşık süre ölçülmüştür. Döndürmede ilk yanış sonraki yanıp sönme döngüsünün başlangıcıdır.

| Ölçüt | Sallama | Döndürme |
|---|---:|---:|
| Minimum | 625 ms | 1601 ms |
| Medyan | 1015 ms | 2876 ms |
| Ortalama | 945 ms | 4162 ms |
| Maksimum | 1321 ms | 13201 ms |
| İlk 5 saniyede tepki | 10/10 | 8/10 |
| Gözlenen toplam tepki | 10/10 | 10/10 |

Döndürmede 5. ve 10. tekrar 5 saniyeyi aşmıştır; bu değerler istatistikten çıkarılmamıştır. İlk 5 saniye, bu deney için betimsel bir değerlendirme aralığıdır; sınıflandırma doğruluğu değildir.

Özgün kare zamanları kullanılmıştır (medyan kare aralığı 4.167 ms; sıkıştırılmış video ile maksimum zaman farkı 2.084 ms). 320×180 görüntüde hareket bölgesindeki ardışık gri kare farkı, 15 kare medyan ve 0.75 eşiği ile; 41 karelik çevrede çoğunluk koşulu ile belirlenmiştir. LED başlangıcı sarı parlaklık (max(min(R,G)-B)>170), 9 kare medyan ve en az 0.1 s yanış ile belirlenmiştir. Yakın hareket parçaları 1.5 s, LED darbeleri 2 s boşluk eşiğiyle birleştirilmiş; hareket bölümleri 0.75 s üzerinde tutulmuştur. Başlangıçlar ve LED yanışları görüntüde kontrol edilmiştir. Hareket başlangıcı el yaklaşımını da içerebildiğinden ölçüm yaklaşık bir değerdir. Ham kare zamanları yerine sonuç tablosu `deney/tepki_uc_mod.csv` olarak saklanır.

22.512 ham örnek, 15 kayıt, her sınıf 5 kayıt. Dosya bazlı bölme: her sınıfın ilk 4 kaydı eğitim, sonuncusu test. Model 100 ağaçlı Random Forest, max_depth=10, seed=0; 28 özellik. Güven eşiği %80, aynı yüksek güvenli tahmin iki kez gerekli. Düşük güven durumunda mevcut karar korunur.

## Deney durumu ve sınırlılıklar

Geliştirilen sistem, gerçek ESP32 ve Raspberry Pi donanımı üzerinde deneysel olarak doğrulanmıştır. Hareket sınıflandırma, UART haberleşmesi, LED kontrolü, ACK doğrulaması, CSV kayıt mekanizması ve otomatik başlatma işlevleri test edilmiştir.

Çalışmanın temel sınırlılığı, veri setinin tek bir kullanıcı ve deney düzeneği üzerinden oluşturulmuş olmasıdır. Bu nedenle modelin farklı kullanıcılar, sensör konumlandırmaları ve hareket karakteristikleri karşısındaki genellenebilirliği henüz değerlendirilmemiştir.

Uçtan uca gecikme ölçümleri, yüksek kare hızlı video kayıtları üzerinden gerçekleştirilmiştir. Hareket başlangıcının görsel olarak belirlenmesi ve hareketlerin manuel uygulanması, ölçümlerde belirli düzeyde belirsizlik oluşturmaktadır.

Döndürme hareketindeki tepki süresi değişkenliğinin sınıflandırma güven eşiği ve ardışık karar mekanizmasıyla ilişkili olabileceği değerlendirilmektedir. Bununla birlikte, söz konusu ilişkinin doğrulanması için eşzamanlı model çıktılarıyla desteklenen ek deneylere ihtiyaç bulunmaktadır.

UART bağlantısının tamamen kesilmesi durumunda çıkış kontrolünün sürekliliği garanti edilememektedir. Gelecek çalışmalarda daha kapsamlı veri setlerinin oluşturulması, karar mekanizmasının optimize edilmesi ve ESP32 tarafında bağımsız bir güvenli çıkış mekanizmasının geliştirilmesi hedeflenebilir.

## Yapay zekâ kullanım beyanı

Kod geliştirme, hata ayıklama, dokümantasyon ve rapor hazırlama süreçlerinde ChatGPT desteğinden yararlanılmıştır. Donanım kurulumu, veri toplama, fiziksel deneyler ve nihai sistem doğrulaması öğrenci tarafından gerçekleştirilmiştir.
